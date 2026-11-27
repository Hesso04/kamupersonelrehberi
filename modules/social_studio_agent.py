"""
Kamu Personel Rehberi — Hibrit Çok Kanallı Sosyal Medya Stüdyosu Otonom Ajanı (v3.0)
====================================================================================
Modlar:
  --mode render-samples : Canlı verilerden 3 şablon için 1080×1350 örnek üretir.
  --mode prepare        : En yüksek öncelikli henüz paylaşılmamış ilan/haberi seçer,
                          1080×1350 görseli üretir, social_publish_queue'ya 'pending_approval'
                          olarak ekler (30 dk sonra otomatik onay veya tam manuel onay) ve
                          Telegram admin önizlemesi yollar.
  --mode publish        : 'approved' (veya hybrid modda süresi dolmuş 'pending_approval') kaydı
                          seçili kanallarda (Instagram + İlk Yorum, Facebook Sayfası, Telegram Kanalı)
                          eş zamanlı yayınlar ve durumunu kaydeder.

Güvenlik Kalkanları:
  - Kill Switch / Acil Durdurma (SOCIAL_AUTOPILOT_EMERGENCY_STOP & social_studio.emergency_stopped)
  - Başvuru süresi dolmuş ilanları yayın öncesi otomatik reddeder
  - Patron Panelinden manuel oluşturulan (image_url boş) kuyruk kayıtlarını anında 1080×1350 HD render eder
  - Token izolasyonu: tüm Meta Graph API çağrıları aynı doğrulanmış token ile yapılır
"""

import argparse
import json
import os
import shutil
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import text
from core.database import engine, get_system_setting
from graphics.html_studio.renderer import (
    _build_multi_rows,
    _clean_city,
    build_template_html,
    render_html_to_image,
    select_best_template_and_payload,
)
from graphics.institution_logos import resolve_institution_brand


def _sync_to_docs(website_file: Path) -> Path:
    rel = website_file.relative_to(ROOT_DIR / "website")
    docs_file = ROOT_DIR / "docs" / rel
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(website_file, docs_file)
    return docs_file


def _load_jobs_and_news() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    jobs_p = ROOT_DIR / "website" / "data" / "jobs.json"
    news_p = ROOT_DIR / "website" / "data" / "editorial_news.json"
    jobs = json.loads(jobs_p.read_text(encoding="utf-8")).get("jobs", []) if jobs_p.exists() else []
    articles = json.loads(news_p.read_text(encoding="utf-8")).get("articles", []) if news_p.exists() else []
    open_jobs = [j for j in jobs if not j.get("is_cancellation") and j.get("status") != "SÜRESİ DOLDU"]
    return open_jobs, articles


def _get_social_config() -> Dict[str, Any]:
    default_cfg: Dict[str, Any] = {
        "enabled": False,
        "emergency_stopped": False,
        "mode": "hybrid_30m",
        "approval_wait_minutes": 30,
        "peak_hours_tsi": ["10:00", "15:00", "20:00"],
        "instagram_publish": True,
        "instagram_first_comment": True,
        "facebook_publish": False,
        "telegram_channel_publish": True,
        "telegram_preview": True,
        "channel": "multi_channel",
    }
    try:
        with engine.connect() as conn:
            val = conn.execute(
                text("SELECT value FROM public.site_feature_flags WHERE key='social_studio'")
            ).scalar()
            if isinstance(val, dict):
                default_cfg.update(val)
    except Exception:
        pass
    return default_cfg


def _is_kill_switch_active(cfg: Dict[str, Any]) -> Tuple[bool, str]:
    if str(get_system_setting("SOCIAL_AUTOPILOT_EMERGENCY_STOP", "false") or "").strip().lower() == "true":
        return True, "Acil Durdurma (Kill Switch) veritabanında aktif!"
    if bool(cfg.get("emergency_stopped", False)):
        return True, "Sosyal Medya Stüdyosu Acil Durdurma modunda."
    if not bool(cfg.get("enabled", False)):
        reason = str(cfg.get("pause_reason") or "Patron Panelinden pasifleştirilmiş.")
        return True, f"Otopilot duraklatılmış: {reason}"
    return False, ""


def _recent_queued_sources(days: int = 14) -> set:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    seen = set()
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT source_type, source_id FROM public.social_publish_queue WHERE created_at >= :dt AND status <> 'rejected'"),
            {"dt": cutoff},
        ).fetchall()
        for r in rows:
            seen.add((str(r[0]), str(r[1])))
    return seen


def _send_telegram_admin_preview(image_path: Path, title: str, queue_id: int, wait_min: int, score: int, mode: str) -> bool:
    bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
    admin_chat = (os.getenv("TELEGRAM_ADMIN_CHAT_ID") or get_system_setting("TELEGRAM_ADMIN_CHAT_ID") or "").strip()
    if not bot_token or not admin_chat or not image_path.exists():
        return False
    mode_line = (
        "🛡️ <b>Tam Manuel Onay Modu:</b> Patron Panelinden onaylayana kadar paylaşılmaz."
        if mode == "manual_only"
        else f"⏳ <b>{wait_min} dakika</b> içinde reddedilmezse aktif kanallarda otomatik paylaşılacak."
    )
    caption = (
        f"📸 <b>Sosyal Medya Stüdyosu — Onay Önizlemesi (#{queue_id})</b>\n"
        f"🏛 <b>{title}</b>\n"
        f"📊 Algoritma Skoru: <b>{score}/100</b>\n"
        f"{mode_line}\n\n"
        f"👉 Onayla / İptal / Acil Durdur: https://kamupersonelrehberiniz.me/patron/"
    )
    try:
        with image_path.open("rb") as f:
            r = requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                data={"chat_id": admin_chat, "caption": caption, "parse_mode": "HTML"},
                files={"photo": f},
                timeout=25,
            )
            return r.status_code == 200
    except Exception as e:
        print(f"⚠️ Telegram admin önizleme hatası: {e}")
        return False


def render_three_samples() -> List[Path]:
    """3 Master şablonun her biri için canlı DB/JSON verisinden 1080×1350 örnek üretir."""
    open_jobs, articles = _load_jobs_and_news()
    if not open_jobs:
        raise RuntimeError("Örnek üretim için açık ilan bulunamadı (jobs.json).")

    sorted_jobs = sorted(open_jobs, key=lambda x: int(x.get("total_positions") or 0), reverse=True)
    job1 = sorted_jobs[0]
    job2 = next(
        (j for j in sorted_jobs if len(str(j.get("position") or "").split(",")) >= 2 or "/" in str(j.get("position") or "")),
        sorted_jobs[min(1, len(sorted_jobs) - 1)],
    )
    news1 = articles[0] if articles else {
        "id": 901,
        "headline": "2026 KPSS Atama ve Tercih Takvimi Yayımlandı",
        "institution": "ÖSYM Başkanlığı",
        "category_label": "Atama & Kadro",
        "publish_date_formatted": "27 Kasım 2026",
        "source_name": "ÖSYM",
        "excerpt": "ÖSYM tarafından 2026 yılı merkezi yerleştirme takvimi ve kılavuz esasları paylaşıldı.",
    }

    outputs: List[Path] = []
    specs = [
        ("sample_1_kurumsal.jpg", job1, "job", "kurumsal_ilan"),
        ("sample_2_coklu_kadro.jpg", job2, "job", "coklu_kadro"),
        ("sample_3_son_dakika.jpg", news1, "news", "son_dakika_bulten"),
    ]

    for fname, item, itype, force_tpl in specs:
        res = select_best_template_and_payload(item, item_type=itype)
        payload = res["payload"]
        if force_tpl == "coklu_kadro" and res["template_type"] != "coklu_kadro":
            payload["template_type"] = "coklu_kadro"
            payload["top_badge"] = "GÜNCEL ALIM LİSTESİ"
            payload["top_right_tag"] = "2026 İLAN"
            payload["strips"] = _build_multi_rows(item)
            payload["cta_text"] = "TÜM ŞARTLAR VE KADROLAR HİKAYEMİZDE"
        elif force_tpl == "kurumsal_ilan" and res["template_type"] != "kurumsal_ilan":
            payload["template_type"] = "kurumsal_ilan"
            payload["top_badge"] = "YENİ İLAN GELDİ"
            payload["rows"] = [
                {"label": "Kontenjan", "value": item.get("quota_display") or "Personel Alımı"},
                {"label": "KPSS Şartı", "value": item.get("kpss_requirement") or "Resmi Kılavuzda"},
                {"label": "Son Başvuru", "value": item.get("end_date_str") or "Resmi Kılavuzda"},
                {"label": "Öğrenim Düzeyi", "value": item.get("education_level") or "Resmi Kılavuzda"},
                {"label": "Görev Yeri", "value": _clean_city(item.get("city"))},
            ]

        html_str = build_template_html(force_tpl, payload)
        out_path = ROOT_DIR / "website" / "assets" / "img" / "social_samples" / fname
        render_html_to_image(html_str, out_path)
        _sync_to_docs(out_path)
        outputs.append(out_path)
        print(f"🎨 Örnek 1080×1350 üretildi: {out_path}")
    return outputs


def _render_queue_row_image_if_missing(row: Dict[str, Any]) -> Tuple[Optional[Path], str]:
    """
    Patron Panelinden manuel kuyruğa eklenen (image_url boş) veya yerel dosyası silinmiş
    gönderiler için payload_json'dan anında 1080×1350 Ultra-HD JPG üretir ve DB'ye yazar.
    """
    rel_img = str(row.get("image_url") or "").lstrip("/")
    if rel_img:
        existing = ROOT_DIR / "website" / rel_img
        if existing.exists():
            return existing, f"/{rel_img}"

    qid = int(row["id"])
    tpl = str(row.get("template_type") or "kurumsal_ilan")
    islug = str(row.get("institution_slug") or "tc_genel")
    raw_payload = row.get("payload_json") or {}
    if isinstance(raw_payload, str):
        try:
            raw_payload = json.loads(raw_payload)
        except Exception:
            raw_payload = {}

    brand = resolve_institution_brand(row.get("title"), row.get("subtitle"), force_slug=islug)
    rows = raw_payload.get("rows") or []
    strips = raw_payload.get("strips") or [
        {"title": r.get("label", ""), "badge": r.get("value", "")} for r in rows[:5]
    ]

    # Yerel fotoğrafı data URI'ye çevir (Playwright file:// yerine kesin yükleme)
    import base64
    photo_rel = str(raw_payload.get("photo_url") or "/assets/img/stock_library/kamu_resmi/kamu_resmi_01.webp").lstrip("/")
    photo_path = ROOT_DIR / "website" / photo_rel
    photo_uri = ""
    if photo_path.exists():
        ext = photo_path.suffix.lower().lstrip(".")
        mime = "image/webp" if ext == "webp" else ("image/png" if ext == "png" else "image/jpeg")
        b64 = base64.b64encode(photo_path.read_bytes()).decode("ascii")
        photo_uri = f"data:{mime};base64,{b64}"

    payload = {
        "template_type": tpl,
        "top_badge": raw_payload.get("top_badge") or ("SON DAKİKA" if tpl == "son_dakika_bulten" else "YENİ İLAN GELDİ"),
        "top_right_tag": raw_payload.get("top_right_tag") or f"TEYİTLİ • {brand['abbr']}",
        "institution_chip": raw_payload.get("institution_chip") or brand["short_name"],
        "headline": row.get("title") or "KAMU PERSONEL DUYURUSU",
        "subheadline": row.get("subtitle") or "RESMİ ALIM & KILAVUZ DETAYLARI",
        "cta_text": raw_payload.get("cta_text") or "BAŞVURU LİNKİ HİKAYEMİZDE",
        "rows": rows,
        "strips": strips,
        "photo_data_uri": photo_uri,
        "logo_data_uri": brand["logo_data_uri"],
    }

    fname = f"post_q{qid}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.jpg"
    out_path = ROOT_DIR / "website" / "assets" / "img" / "social_queue" / fname
    html_str = build_template_html(tpl, payload)
    render_html_to_image(html_str, out_path)
    _sync_to_docs(out_path)

    new_rel = f"/assets/img/social_queue/{fname}"
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE public.social_publish_queue SET image_url=:img, updated_at=:now_u WHERE id=:id"),
            {"img": new_rel, "now_u": datetime.now(timezone.utc), "id": qid},
        )
    print(f"🎨 #{qid} kuyruk kaydı için anlık 1080×1350 HD görsel üretildi: {new_rel}")
    return out_path, new_rel


def _wait_ig_container(creation_id: str, ig_token: str, max_attempts: int = 15) -> Tuple[bool, str]:
    """Meta Graph API container işlenmesini aynı token ile güvenli şekilde bekler."""
    for _ in range(max_attempts):
        time.sleep(2)
        try:
            r = requests.get(
                f"https://graph.facebook.com/v19.0/{creation_id}",
                params={"fields": "status_code", "access_token": ig_token},
                timeout=12,
            )
            if r.status_code == 200:
                sc = r.json().get("status_code")
                if sc == "FINISHED":
                    return True, "FINISHED"
                if sc == "ERROR":
                    return False, f"Meta medya işleme hatası: {r.text[:160]}"
        except Exception:
            pass
    return True, "TIMEOUT_CONTINUE"


def _is_job_expired(source_type: str, source_id: str) -> Tuple[bool, str]:
    if source_type != "job" or not source_id:
        return False, ""
    jobs_p = ROOT_DIR / "website" / "data" / "jobs.json"
    if not jobs_p.exists():
        return False, ""
    try:
        jobs = json.loads(jobs_p.read_text(encoding="utf-8")).get("jobs", [])
        match = next((j for j in jobs if str(j.get("id")) == str(source_id)), None)
        if not match:
            return False, ""
        if match.get("status") == "SÜRESİ DOLDU":
            return True, "İlan durumu SÜRESİ DOLDU"
        end_iso = str(match.get("application_end_date") or "").strip()[:10]
        if len(end_iso) == 10:
            ed = date.fromisoformat(end_iso)
            if ed < date.today():
                return True, f"Son başvuru tarihi ({end_iso}) geçti"
    except Exception:
        pass
    return False, ""


def prepare_next_post(source_type: str = "auto", source_id: str = "", force: bool = False) -> Optional[int]:
    cfg = _get_social_config()
    if not force:
        stopped, why = _is_kill_switch_active(cfg)
        if stopped:
            print(f"⏸️ Hazırlık atlandı — {why}")
            return None

    open_jobs, articles = _load_jobs_and_news()
    seen = _recent_queued_sources(days=14)

    chosen_item: Optional[Dict[str, Any]] = None
    chosen_type = "job"

    if source_id:
        if source_type == "news":
            chosen_item = next((a for a in articles if str(a.get("slug")) == source_id or str(a.get("id")) == source_id), None)
            chosen_type = "news"
        else:
            chosen_item = next((j for j in open_jobs if str(j.get("id")) == str(source_id)), None)
            chosen_type = "job"
    else:
        ranked_jobs = sorted(open_jobs, key=lambda x: int(x.get("total_positions") or 0), reverse=True)
        if source_type in ("auto", "job"):
            chosen_item = next((j for j in ranked_jobs if ("job", str(j.get("id"))) not in seen), None)
            chosen_type = "job"
        if not chosen_item and source_type in ("auto", "news"):
            chosen_item = next((a for a in articles if ("news", str(a.get("slug") or a.get("id"))) not in seen), None)
            chosen_type = "news"

    if not chosen_item:
        print("ℹ️ Kuyruğa eklenecek yeni aday ilan/haber bulunamadı.")
        return None

    bundle = select_best_template_and_payload(chosen_item, item_type=chosen_type)
    payload = bundle["payload"]
    tpl = bundle["template_type"]
    caption = bundle["caption"]
    score = int(bundle["algo"]["score"])

    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    fname = f"post_{ts_tag}.jpg"
    out_path = ROOT_DIR / "website" / "assets" / "img" / "social_queue" / fname
    html_str = build_template_html(tpl, payload)
    render_html_to_image(html_str, out_path)
    _sync_to_docs(out_path)

    rel_img_url = f"/assets/img/social_queue/{fname}"
    slim_payload = {k: v for k, v in payload.items() if k not in ("photo_data_uri", "logo_data_uri")}
    sid = str(chosen_item.get("slug") or chosen_item.get("id") or "")
    wait_min = int(cfg.get("approval_wait_minutes", 30))
    now_utc = datetime.now(timezone.utc)
    auto_at = now_utc + timedelta(minutes=wait_min)

    with engine.begin() as conn:
        qid = conn.execute(
            text("""
                INSERT INTO public.social_publish_queue (
                    source_type, source_id, template_type, institution_slug,
                    title, subtitle, payload_json, caption, image_url,
                    algo_score, status, auto_publish_at, created_at, updated_at
                )
                VALUES (
                    :stype, :sid, :tpl, :islug,
                    :title, :sub, CAST(:pjson AS jsonb), :cap, :img,
                    :score, 'pending_approval', :auto_at, :now_u, :now_u
                )
                RETURNING id
            """),
            {
                "stype": chosen_type,
                "sid": sid,
                "tpl": tpl,
                "islug": bundle["brand"]["slug"],
                "title": payload.get("headline", "Kamu İlanı"),
                "sub": payload.get("subheadline", ""),
                "pjson": json.dumps(slim_payload, ensure_ascii=False),
                "cap": caption,
                "img": rel_img_url,
                "score": score,
                "auto_at": auto_at,
                "now_u": now_utc,
            },
        ).scalar()

    print(f"✅ Kuyruğa eklendi (#{qid}) [{tpl}] {payload.get('headline')} -> otomatik yayın: {auto_at.isoformat()}")
    if cfg.get("telegram_preview", True):
        _send_telegram_admin_preview(out_path, payload.get("headline", ""), int(qid), wait_min, score, str(cfg.get("mode", "hybrid_30m")))
    return int(qid)


def publish_due_posts(queue_id: Optional[int] = None, force: bool = False) -> bool:
    """
    Onaylanmış (veya hybrid modda süresi dolmuş) ilk kaydı aktif kanallara
    (Instagram + İlk Yorum, Facebook Sayfası, Telegram Kanalı) eş zamanlı yayınlar.
    """
    cfg = _get_social_config()
    if not force:
        stopped, why = _is_kill_switch_active(cfg)
        if stopped:
            print(f"⏸️ Yayın atlandı — {why}")
            return False

    now_utc = datetime.now(timezone.utc)
    manual_only = str(cfg.get("mode") or "hybrid_30m") == "manual_only"

    with engine.connect() as conn:
        if queue_id:
            row = conn.execute(
                text("""
                    SELECT id, title, subtitle, template_type, institution_slug, payload_json,
                           caption, image_url, source_type, source_id, status
                    FROM public.social_publish_queue
                    WHERE id = :qid AND status IN ('approved', 'pending_approval', 'failed')
                    LIMIT 1
                """),
                {"qid": int(queue_id)},
            ).mappings().first()
        elif manual_only:
            row = conn.execute(
                text("""
                    SELECT id, title, subtitle, template_type, institution_slug, payload_json,
                           caption, image_url, source_type, source_id, status
                    FROM public.social_publish_queue
                    WHERE status = 'approved'
                    ORDER BY created_at ASC
                    LIMIT 1
                """)
            ).mappings().first()
        else:
            row = conn.execute(
                text("""
                    SELECT id, title, subtitle, template_type, institution_slug, payload_json,
                           caption, image_url, source_type, source_id, status
                    FROM public.social_publish_queue
                    WHERE status = 'approved'
                       OR (status = 'pending_approval' AND auto_publish_at <= :now_u)
                    ORDER BY created_at ASC
                    LIMIT 1
                """),
                {"now_u": now_utc},
            ).mappings().first()

    if not row:
        print("ℹ️ Yayına hazır bekleyen sosyal medya gönderisi yok.")
        return False

    row_dict = dict(row)
    qid = int(row_dict["id"])
    sid = str(row_dict.get("source_id") or "").strip()
    stype = str(row_dict.get("source_type") or "job")

    # 0. Süresi geçmiş ilan koruma kalkanı
    expired, exp_reason = _is_job_expired(stype, sid)
    if expired:
        print(f"🛑 #{qid} yayınlanmadı: {exp_reason}")
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE public.social_publish_queue SET status='rejected', error_message=:msg, updated_at=:now_u WHERE id=:id"),
                {"msg": exp_reason, "now_u": now_utc, "id": qid},
            )
        return False

    # 1. Görsel yoksa Patron payload_json'dan anlık 1080×1350 HD render et
    local_img, rel_img = _render_queue_row_image_if_missing(row_dict)
    if not local_img or not local_img.exists():
        msg = "Paylaşılacak 1080×1350 görsel üretilemedi."
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE public.social_publish_queue SET status='failed', error_message=:msg, updated_at=:now_u WHERE id=:id"),
                {"msg": msg, "now_u": now_utc, "id": qid},
            )
        return False

    if stype == "news":
        portal_link = f"https://kamupersonelrehberiniz.me/haber/{sid}/" if sid else "https://kamupersonelrehberiniz.me/haberler/"
    elif stype == "custom":
        portal_link = "https://kamupersonelrehberiniz.me/"
    else:
        portal_link = f"https://kamupersonelrehberiniz.me/?ilan={sid}" if sid else "https://kamupersonelrehberiniz.me/"

    caption = row_dict.get("caption") or row_dict.get("title") or "Kamu Personel Rehberi"
    want_ig = cfg.get("instagram_publish", True) is not False
    want_ig_comment = cfg.get("instagram_first_comment", True) is not False
    want_fb = bool(cfg.get("facebook_publish", False))
    want_tg = cfg.get("telegram_channel_publish", True) is not False

    if not (want_ig or want_fb or want_tg):
        msg = "Hiçbir yayın kanalı (Instagram / Facebook / Telegram) aktif değil."
        print(f"⚠️ #{qid}: {msg}")
        return False

    # Meta CDN URL'sini yalnızca IG veya FB aktifse hazırla
    public_img_url = ""
    if want_ig or want_fb:
        try:
            from publishers.meta_helper import MetaHelper
            up_url, _ = MetaHelper.upload_media_multi_host(local_img)
            if up_url:
                public_img_url = up_url
        except Exception:
            pass
        if not public_img_url and rel_img:
            public_img_url = f"https://kamupersonelrehberiniz.me/{rel_img.lstrip('/')}"

    channel_results: Dict[str, Any] = {}
    errors: List[str] = []
    ig_post_id = ""
    fb_post_id = ""
    tg_msg_id = ""

    # --- KANAL 1: INSTAGRAM FEED (+ İLK YORUM) ---
    if want_ig:
        ig_token = (os.getenv("INSTAGRAM_ACCESS_TOKEN") or get_system_setting("INSTAGRAM_ACCESS_TOKEN") or "").strip()
        ig_acc = (os.getenv("INSTAGRAM_ACCOUNT_ID") or get_system_setting("INSTAGRAM_ACCOUNT_ID") or "").strip()
        if not ig_token or not ig_acc:
            err = "IG token/ID eksik"
            channel_results["instagram"] = {"ok": False, "error": err}
            errors.append(err)
        else:
            try:
                r_c = requests.post(
                    f"https://graph.facebook.com/v19.0/{ig_acc}/media",
                    data={"image_url": public_img_url, "caption": caption, "access_token": ig_token},
                    timeout=30,
                )
                if r_c.status_code not in (200, 201):
                    raise RuntimeError(f"Container HTTP {r_c.status_code}: {r_c.text[:140]}")
                cid = r_c.json().get("id")
                if not cid:
                    raise RuntimeError(f"Creation ID alınamadı: {r_c.text[:120]}")

                ok_wait, wait_msg = _wait_ig_container(cid, ig_token, max_attempts=15)
                if not ok_wait:
                    raise RuntimeError(wait_msg)

                r_p = requests.post(
                    f"https://graph.facebook.com/v19.0/{ig_acc}/media_publish",
                    data={"creation_id": cid, "access_token": ig_token},
                    timeout=25,
                )
                if r_p.status_code not in (200, 201):
                    raise RuntimeError(f"Publish HTTP {r_p.status_code}: {r_p.text[:140]}")

                ig_post_id = str(r_p.json().get("id") or "")
                if ig_post_id and stype == "job" and sid.isdigit():
                    try:
                        from publishers.meta_helper import MetaHelper
                        MetaHelper.save_post_job_mapping(ig_post_id, int(sid))
                    except Exception:
                        pass
                comment_ok = False
                if want_ig_comment and ig_post_id:
                    try:
                        first_comment = (
                            f"📌 {row_dict['title']} — Resmi Kılavuz ve Başvuru Bağlantısı:\n"
                            f"👉 {portal_link}\n\n"
                            f"💬 Yoruma KILAVUZ veya LİNK yazarak da bağlantıyı anında alabilirsiniz."
                        )
                        rcm = requests.post(
                            f"https://graph.facebook.com/v19.0/{ig_post_id}/comments",
                            data={"message": first_comment, "access_token": ig_token},
                            timeout=15,
                        )
                        comment_ok = rcm.status_code in (200, 201)
                    except Exception:
                        pass
                channel_results["instagram"] = {"ok": True, "id": ig_post_id, "comment_ok": comment_ok}
                print(f"📸 #{qid} Instagram'a yayınlandı (ID: {ig_post_id})")
            except Exception as ie:
                err = f"IG: {str(ie)[:140]}"
                channel_results["instagram"] = {"ok": False, "error": err}
                errors.append(err)

    # --- KANAL 2: FACEBOOK SAYFASI (EŞ ZAMANLI) ---
    if want_fb:
        fb_raw_tok = (
            os.getenv("FACEBOOK_ACCESS_TOKEN")
            or get_system_setting("FACEBOOK_ACCESS_TOKEN")
            or os.getenv("INSTAGRAM_ACCESS_TOKEN")
            or get_system_setting("INSTAGRAM_ACCESS_TOKEN")
            or ""
        ).strip()
        fb_page_id = (os.getenv("FACEBOOK_PAGE_ID") or get_system_setting("FACEBOOK_PAGE_ID") or "").strip()
        if not fb_raw_tok or not fb_page_id:
            err = "FB token/Page ID eksik"
            channel_results["facebook"] = {"ok": False, "error": err}
            errors.append(err)
        else:
            try:
                from publishers.meta_helper import MetaHelper
                ok_pt, page_tok, _ = MetaHelper.resolve_page_access_token(fb_raw_tok, fb_page_id)
                eff_tok = page_tok if (ok_pt and page_tok) else fb_raw_tok
                fb_cap = f"{caption}\n\n🌐 Resmi Kılavuz & Detay: {portal_link}"
                with local_img.open("rb") as f_fb:
                    r_fb = requests.post(
                        f"https://graph.facebook.com/v19.0/{fb_page_id}/photos",
                        data={"caption": fb_cap, "access_token": eff_tok},
                        files={"source": f_fb},
                        timeout=35,
                    )
                if r_fb.status_code in (200, 201):
                    fb_data = r_fb.json()
                    fb_post_id = str(fb_data.get("post_id") or fb_data.get("id") or "")
                    channel_results["facebook"] = {"ok": True, "id": fb_post_id}
                    print(f"📘 #{qid} Facebook Sayfasına yayınlandı (ID: {fb_post_id})")
                else:
                    raise RuntimeError(f"HTTP {r_fb.status_code}: {r_fb.text[:140]}")
            except Exception as fe:
                err = f"FB: {str(fe)[:140]}"
                channel_results["facebook"] = {"ok": False, "error": err}
                errors.append(err)

    # --- KANAL 3: TELEGRAM KANALI (URL BUTONLU) ---
    if want_tg:
        tg_bot = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
        tg_ch = (os.getenv("TELEGRAM_CHANNEL_ID") or get_system_setting("TELEGRAM_CHANNEL_ID") or "").strip()
        if not tg_bot or not tg_ch:
            err = "TG bot token/kanal eksik"
            channel_results["telegram"] = {"ok": False, "error": err}
            errors.append(err)
        else:
            try:
                tg_cap = caption[:980]
                kb = json.dumps({"inline_keyboard": [[{"text": "🌐 Resmi Kılavuz & Sitede Gör", "url": portal_link}]]})
                with local_img.open("rb") as f_tg:
                    r_tg = requests.post(
                        f"https://api.telegram.org/bot{tg_bot}/sendPhoto",
                        data={"chat_id": tg_ch, "caption": tg_cap, "reply_markup": kb},
                        files={"photo": f_tg},
                        timeout=25,
                    )
                if r_tg.status_code == 200 and r_tg.json().get("ok"):
                    tg_msg_id = str(r_tg.json().get("result", {}).get("message_id") or "")
                    channel_results["telegram"] = {"ok": True, "id": tg_msg_id}
                    print(f"✈️ #{qid} Telegram kanalına gönderildi ({tg_ch}, msg={tg_msg_id})")
                else:
                    raise RuntimeError(f"HTTP {r_tg.status_code}: {r_tg.text[:140]}")
            except Exception as te:
                err = f"TG: {str(te)[:140]}"
                channel_results["telegram"] = {"ok": False, "error": err}
                errors.append(err)

    any_ok = any(v.get("ok") for v in channel_results.values())
    final_status = "published" if any_ok else "failed"
    err_summary = " | ".join(errors)[:300]

    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE public.social_publish_queue
                SET status = :st,
                    instagram_media_id = :ig_id,
                    facebook_post_id = :fb_id,
                    telegram_message_id = :tg_id,
                    channels_json = CAST(:cjson AS jsonb),
                    published_at = CASE WHEN :st = 'published' THEN :now_u ELSE published_at END,
                    error_message = :err,
                    updated_at = :now_u
                WHERE id = :id
            """),
            {
                "st": final_status,
                "ig_id": ig_post_id,
                "fb_id": fb_post_id,
                "tg_id": tg_msg_id,
                "cjson": json.dumps(channel_results, ensure_ascii=False),
                "now_u": datetime.now(timezone.utc),
                "err": err_summary,
                "id": qid,
            },
        )
    print(f"{'🚀' if any_ok else '❌'} #{qid} tamamlandı -> status={final_status} | kanallar={list(channel_results.keys())}")
    return any_ok


def process_instagram_comments(force: bool = False) -> int:
    """Instagram gönderilerindeki KILAVUZ / LİNK yorumlarını otomatik DM + yorum yanıtıyla işler."""
    cfg = _get_social_config()
    if not force:
        stopped, why = _is_kill_switch_active(cfg)
        if stopped:
            print(f"⏸️ Yorum yanıtlayıcı atlandı — {why}")
            return 0
    from modules.instagram_growth import InstagramGrowthManager
    mgr = InstagramGrowthManager()
    res = mgr.process_live_comments(limit_media=12)
    if res.get("success"):
        print(f"💬 Instagram KILAVUZ/LİNK yorum yanıtlayıcı: {res.get('processed_count', 0)} yeni yanıt işlendi.")
        return int(res.get("processed_count", 0))
    print(f"⚠️ Instagram yorum yanıtlayıcı uyarısı: {res.get('message')}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi — Çok Kanallı Sosyal Medya Stüdyosu Ajanı v3.0")
    parser.add_argument("--mode", choices=["render-samples", "prepare", "publish", "comments"], required=True)
    parser.add_argument("--source-type", default="auto", choices=["auto", "job", "news"])
    parser.add_argument("--source-id", default="")
    parser.add_argument("--queue-id", type=int, default=0)
    parser.add_argument("--force", action="store_true", help="Manuel Patron tetiklemesinde otopilot duraklatma bayrağını aşar")
    args = parser.parse_args()

    if args.mode == "render-samples":
        render_three_samples()
    elif args.mode == "prepare":
        prepare_next_post(source_type=args.source_type, source_id=args.source_id.strip(), force=args.force)
    elif args.mode == "publish":
        publish_due_posts(queue_id=(args.queue_id or None), force=args.force)
    elif args.mode == "comments":
        process_instagram_comments(force=args.force)


if __name__ == "__main__":
    main()
