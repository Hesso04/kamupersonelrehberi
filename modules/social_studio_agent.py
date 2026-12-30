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
from sqlalchemy.exc import OperationalError
from core.database import engine, get_safe_db_diagnostics, get_system_setting
from graphics.html_studio.renderer import (
    _build_multi_rows,
    _clean_city,
    build_template_html,
    match_stock_theme,
    render_html_to_image,
    resolve_stock_photo_data_uri,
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
    today_iso = (datetime.now(timezone.utc) + timedelta(hours=3)).date().isoformat()
    open_jobs = []
    for j in jobs:
        if j.get("is_cancellation") or j.get("status") == "SÜRESİ DOLDU":
            continue
        end_iso = str(j.get("application_end_date") or "").strip()[:10]
        if len(end_iso) == 10 and end_iso < today_iso:
            continue
        open_jobs.append(j)
    return open_jobs, articles


def _load_raw_news() -> List[Dict[str, Any]]:
    raw_p = ROOT_DIR / "website" / "data" / "news.json"
    if not raw_p.exists():
        return []
    try:
        return json.loads(raw_p.read_text(encoding="utf-8")).get("news", [])
    except Exception:
        return []


def _get_social_config() -> Dict[str, Any]:
    default_cfg: Dict[str, Any] = {
        "enabled": False,
        "emergency_stopped": False,
        "mode": "hybrid_30m",
        "approval_wait_minutes": 30,
        "peak_hours_tsi": ["10:00", "15:00", "20:00"],
        "instagram_publish": True,
        "instagram_first_comment": True,
        "instagram_dm_cta": False,
        "instagram_reels_publish": False,
        "youtube_shorts_publish": False,
        "reels_duration_seconds": 12,
        "reels_style": "auto",
        "reels_subtitles": True,
        "reels_music_id": "auto",
        "reels_music_volume": 0.16,
        "reels_voice_enabled": True,
        "reels_voice_id": "tr-TR-AhmetNeural",
        "facebook_publish": False,
        "threads_publish": False,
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


def _strip_dm_cta(text_in: str) -> str:
    """
    Telegram, Facebook, Threads (ve DM engeli süresince Instagram) gönderilerinden
    'yoruma KILAVUZ / LİNK yazın DM'den gönderelim' satırlarını temizler ve
    köşeli parantezli [https://...] linkleri düz tıklanabilir URL'ye çevirir.
    """
    import re as _re
    if not text_in:
        return ""
    cleaned_lines: List[str] = []
    for line in str(text_in).splitlines():
        low = line.lower()
        if (
            ("yoruma" in low and any(k in low for k in ("kılavuz", "kilavuz", "klavuz", "link", "lİnk", "dm")))
            or ("dm'den" in low or "dmden" in low or "dm üzerinden" in low)
        ):
            continue
        # [https://...] şeklindeki köşeli parantezli URL'leri düz URL'ye çevir
        line = _re.sub(r"\[(https?://[^\]]+)\]", r"\1", line)
        cleaned_lines.append(line)
    out = "\n".join(cleaned_lines)
    out = _re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def _ensure_item_on_website(stype: str, sid: str) -> None:
    """
    Yayınlanacak ilan veya haber henüz website/data/*.json içinde yoksa
    WebExporter'ı çalıştırarak web sitesi JSON'larını (ve docs/ aynasını) anında günceller.
    Böylece paylaşılan ?ilan=ID veya /haber/slug/ bağlantısı asla kırık düşmez.
    """
    sid_s = str(sid or "").strip()
    if not sid_s or stype not in ("job", "news", "raw_news"):
        return
    try:
        needs_export = False
        if stype == "job" and sid_s.isdigit():
            jobs_p = ROOT_DIR / "website" / "data" / "jobs.json"
            all_jobs = json.loads(jobs_p.read_text(encoding="utf-8")).get("jobs", []) if jobs_p.exists() else []
            if not any(str(j.get("id")) == sid_s for j in all_jobs):
                needs_export = True
        elif stype == "news":
            _, ed_arts = _load_jobs_and_news()
            if not any(str(a.get("slug")) == sid_s or str(a.get("id")) == sid_s for a in ed_arts):
                needs_export = True
        elif stype == "raw_news":
            raw_list = _load_raw_news()
            if not any(str(n.get("id")) == sid_s for n in raw_list):
                needs_export = True

        if needs_export:
            print(f"🌐 {stype}#{sid_s} web sitesi JSON verisinde bulunamadı — otomatik web senkronizasyonu başlatılıyor...")
            from scripts.export_website_data import export_data
            export_data([
                ROOT_DIR / "website" / "data" / "jobs.json",
                ROOT_DIR / "docs" / "data" / "jobs.json",
            ])
            print("✅ Web sitesi JSON dosyaları (website/data & docs/data) güncellendi.")
    except Exception as ex:
        print(f"⚠️ Web otomatik senkronizasyon uyarısı ({stype}#{sid_s}): {ex}")


def _wait_threads_container(creation_id: str, access_token: str, max_attempts: int = 12) -> Tuple[bool, str]:
    """Threads API medya konteynerinin FINISHED olmasını bekler."""
    url = f"https://graph.threads.net/v1.0/{creation_id}"
    for _ in range(max_attempts):
        try:
            r = requests.get(
                url,
                params={"fields": "status,error_message", "access_token": access_token},
                timeout=15,
            )
            if r.status_code == 200:
                d = r.json()
                st = str(d.get("status") or "").upper()
                if st == "FINISHED":
                    return True, "FINISHED"
                if st in ("ERROR", "EXPIRED"):
                    return False, f"Threads container {st}: {d.get('error_message') or ''}"
        except Exception:
            pass
        time.sleep(2.5)
    return True, "TIMEOUT_FALLBACK"


def _maybe_refresh_threads_token(current_token: str) -> str:
    """
    60 günlük uzun ömürlü Threads tokenını 30 günden eski olduğunda
    graph.threads.net/refresh_access_token üzerinden otomatik yeniler ve
    Supabase system_settings tablosuna kaydeder (sıfır kesinti).
    """
    tok = (current_token or "").strip()
    if not tok:
        return tok
    try:
        last_str = (get_system_setting("THREADS_TOKEN_REFRESHED_AT") or "").strip()
        now_utc = datetime.now(timezone.utc)
        should_refresh = False
        if not last_str:
            # İlk kayıt zamanını damgala (Meta kuralı: en az 24 saatlik token yenilenebilir)
            with engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO public.system_settings (key, value) VALUES ('THREADS_TOKEN_REFRESHED_AT', :v) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value"),
                    {"v": now_utc.isoformat()},
                )
            return tok
        try:
            last_dt = datetime.fromisoformat(last_str.replace("Z", "+00:00"))
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            if (now_utc - last_dt).days >= 30:
                should_refresh = True
        except Exception:
            should_refresh = True

        if not should_refresh:
            return tok

        r = requests.get(
            "https://graph.threads.net/refresh_access_token",
            params={"grant_type": "th_refresh_token", "access_token": tok},
            timeout=15,
        )
        if r.status_code == 200:
            new_tok = str(r.json().get("access_token") or "").strip()
            if new_tok:
                with engine.begin() as conn:
                    conn.execute(
                        text("INSERT INTO public.system_settings (key, value) VALUES ('THREADS_ACCESS_TOKEN', :v) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value"),
                        {"v": new_tok},
                    )
                    conn.execute(
                        text("INSERT INTO public.system_settings (key, value) VALUES ('THREADS_TOKEN_REFRESHED_AT', :v) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value"),
                        {"v": now_utc.isoformat()},
                    )
                print("🔄 Threads Access Token otomatik yenilendi (+60 gün).")
                return new_tok
        else:
            print(f"⚠️ Threads token yenileme atlandı (HTTP {r.status_code}).")
    except Exception as ex:
        print(f"⚠️ Threads token yenileme uyarısı: {ex}")
    return tok


def _is_kill_switch_active(cfg: Dict[str, Any]) -> Tuple[bool, str]:
    if str(get_system_setting("SOCIAL_AUTOPILOT_EMERGENCY_STOP", "false") or "").strip().lower() == "true":
        return True, "Acil Durdurma (Kill Switch) veritabanında aktif!"
    if bool(cfg.get("emergency_stopped", False)):
        return True, "Sosyal Medya Stüdyosu Acil Durdurma modunda."
    if not bool(cfg.get("enabled", False)):
        reason = str(cfg.get("pause_reason") or "Patron Panelinden pasifleştirilmiş.")
        return True, f"Otopilot duraklatılmış: {reason}"
    return False, ""


def _recent_queued_sources(days: int = 365) -> set:
    """Paylaşılmış veya onay/durak kuyruğundaki tüm ilan/haberleri kalıcı olarak döner."""
    seen = set()
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT source_type, source_id FROM public.social_publish_queue "
                "WHERE status IN ('published', 'approved', 'pending_approval', 'paused')"
            )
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
    """
    4 vitrin örneği üretir (1080×1350, website/ & docs/ senkronize):
      1. sample_1_kurumsal_gorselsiz.jpg -> Görselsiz Kurumsal Mod (Jandarma / MSB / savunma)
      2. sample_2_kurumsal_gorselli.jpg  -> Doğrulanmış Fotoğraflı Kurum İlanı
      3. sample_3_coklu_kadro.jpg        -> Çoklu Kadro / Pozisyon Vitrini
      4. sample_4_son_dakika.jpg         -> Son Dakika Resmi Bülteni
    """
    import re

    open_jobs, articles = _load_jobs_and_news()
    if not open_jobs:
        raise RuntimeError("Örnek üretim için açık ilan bulunamadı (jobs.json).")

    sorted_jobs = sorted(open_jobs, key=lambda x: int(x.get("total_positions") or 0), reverse=True)

    # 1. Görselsiz Kurumsal Mod (Jandarma / MSB / Sahil Güvenlik / Enerji / AFAD / boş tema)
    job_imageless = next(
        (
            j for j in sorted_jobs
            if not (resolve_institution_brand(j.get("institution"), j.get("title")).get("photo_theme") or "").strip()
        ),
        sorted_jobs[0],
    )

    # 2. Doğrulanmış Fotoğraflı Kurum (Sağlık, Belediye, Adalet, Üniversite, MEB öncelikli)
    preferred_photo_slugs = ("saglik", "belediye", "adalet", "universite", "meb", "icisleri")
    job_with_photo = next(
        (
            j for j in sorted_jobs
            if resolve_institution_brand(j.get("institution"), j.get("title")).get("slug") in preferred_photo_slugs
            and (resolve_institution_brand(j.get("institution"), j.get("title")).get("photo_theme") or "").strip()
        ),
        None,
    ) or next(
        (
            j for j in sorted_jobs
            if (resolve_institution_brand(j.get("institution"), j.get("title")).get("photo_theme") or "").strip()
        ),
        sorted_jobs[min(1, len(sorted_jobs) - 1)],
    )

    # 3. Çoklu Kadro Vitrini (gerçek virgül/eğik çizgi ayrımı olan çoklu pozisyon ilanı öncelikli)
    def _has_real_multi_sep(j: Dict[str, Any]) -> bool:
        pos_s = re.sub(r"\b4\s*/\s*[bB]\b", "4B", str(j.get("position") or ""))
        inst_s = str(j.get("institution") or "")
        if inst_s and pos_s.lower().startswith(inst_s.lower()) and len(pos_s) > len(inst_s) + 4:
            pos_s = pos_s[len(inst_s):].strip(" -–—:")
        parts = [p for p in re.split(r"[,/;•|]+", pos_s) if len(p.strip()) >= 3]
        return len(parts) >= 2

    used_ids = {job_imageless.get("id"), job_with_photo.get("id")}
    job_multi = next(
        (j for j in sorted_jobs if j.get("id") not in used_ids and _has_real_multi_sep(j)),
        None,
    ) or next(
        (j for j in sorted_jobs if _has_real_multi_sep(j)),
        sorted_jobs[min(2, len(sorted_jobs) - 1)],
    )

    # 4. Son Dakika Resmi Bülten
    news1 = articles[0] if articles else {
        "id": 901,
        "headline": "2026 KPSS Atama ve Tercih Takvimi Yayımlandı",
        "institution": "ÖSYM Başkanlığı",
        "category_label": "Atama & Kadro",
        "publish_date_formatted": "27 Kasım 2026",
        "source_name": "ÖSYM",
        "excerpt": "ÖSYM tarafından 2026 yılı merkezi yerleştirme takvimi ve kılavuz esasları paylaşıldı.",
    }

    for folder in (
        ROOT_DIR / "website" / "assets" / "img" / "social_samples",
        ROOT_DIR / "docs" / "assets" / "img" / "social_samples",
    ):
        if folder.exists():
            for old_f in folder.glob("*.jpg"):
                old_f.unlink()

    outputs: List[Path] = []
    specs = [
        ("sample_1_kurumsal_gorselsiz.jpg", job_imageless, "job", "kurumsal_ilan"),
        ("sample_2_kurumsal_gorselli.jpg", job_with_photo, "job", "kurumsal_ilan"),
        ("sample_3_coklu_kadro.jpg", job_multi, "job", "coklu_kadro"),
        ("sample_4_son_dakika.jpg", news1, "news", "son_dakika_bulten"),
    ]

    for fname, item, itype, force_tpl in specs:
        res = select_best_template_and_payload(item, item_type=itype)
        payload = res["payload"]
        if force_tpl == "coklu_kadro":
            payload["template_type"] = "coklu_kadro"
            payload["top_badge"] = "ÇOKLU ALIM"
            payload["eyebrow_text"] = "ÇOKLU KADRO DUYURUSU"
            payload["strips"] = _build_multi_rows(item)
        elif force_tpl == "kurumsal_ilan":
            payload["template_type"] = "kurumsal_ilan"
            payload["top_badge"] = "YENİ İLAN"

        html_str = build_template_html(force_tpl, payload)
        out_path = ROOT_DIR / "website" / "assets" / "img" / "social_samples" / fname
        render_html_to_image(html_str, out_path)
        _sync_to_docs(out_path)
        outputs.append(out_path)
        print(f"🎨 V1 Master 1080×1350 örnek üretildi [{payload.get('photo_theme')}]: {out_path}")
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
        {"title": r.get("label", ""), "meta": r.get("meta", ""), "quota": r.get("quota") or r.get("value", "")}
        for r in rows[:5]
    ]

    # Arka plan seçimi: Patron Panelinden manuel seçilen photo_url > akıllı keyword eşleme > varsayılan bakanlık
    raw_photo_url = str(raw_payload.get("photo_url") or "").strip()
    eff_theme = str(raw_payload.get("photo_theme") or "").strip()
    if not raw_photo_url or raw_photo_url == "__NONE__":
        matched_theme, matched_url, _ = match_stock_theme(
            institution=str(raw_payload.get("institution_chip") or row.get("title") or ""),
            title=str(row.get("title") or ""),
            position=str(row.get("subtitle") or ""),
            item_type="news" if tpl == "son_dakika_bulten" else "job",
        )
        eff_theme = eff_theme or matched_theme
        raw_photo_url = matched_url
    photo_uri = resolve_stock_photo_data_uri(photo_theme=eff_theme, seed=qid, explicit_rel_url=raw_photo_url)

    payload = {
        "template_type": tpl,
        "top_badge": raw_payload.get("top_badge") or ("SON DAKİKA" if tpl == "son_dakika_bulten" else "YENİ İLAN"),
        "date_text": raw_payload.get("date_text") or "",
        "eyebrow_text": raw_payload.get("eyebrow_text") or "",
        "institution_chip": raw_payload.get("institution_chip") or brand["short_name"],
        "headline": row.get("title") or "KAMU PERSONEL DUYURUSU",
        "subheadline": row.get("subtitle") or "RESMİ ALIM & KILAVUZ DETAYLARI",
        "line1": raw_payload.get("line1") or "",
        "line2": raw_payload.get("line2") or "",
        "line3": raw_payload.get("line3") or "",
        "line3_manual": bool(raw_payload.get("line3_manual")),
        "is_upcoming": bool(raw_payload.get("is_upcoming")),
        "application_start_date": raw_payload.get("application_start_date") or "",
        "start_date_str": raw_payload.get("start_date_str") or "",
        "line3_upcoming": raw_payload.get("line3_upcoming") or "",
        "meta_items": raw_payload.get("meta_items") or [],
        "cue_prefix": raw_payload.get("cue_prefix") or "",
        "cue_highlight": raw_payload.get("cue_highlight") or "",
        "source_text": raw_payload.get("source_text") or f"Kaynak: {raw_payload.get('institution_chip') or brand['short_name']}",
        "headline_scale": raw_payload.get("headline_scale", 1.0),
        "bg_pos_y": raw_payload.get("bg_pos_y", 20),
        "scrim_strength": raw_payload.get("scrim_strength", 1.0),
        "show_watermark": raw_payload.get("show_watermark", True),
        "rows": rows,
        "strips": strips,
        "table_rows": raw_payload.get("table_rows") or rows,
        "photo_theme": eff_theme,
        "photo_url": raw_photo_url,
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
                params={"fields": "status_code,status", "access_token": ig_token},
                timeout=12,
            )
            if r.status_code == 200:
                j = r.json()
                sc = j.get("status_code")
                if sc == "FINISHED":
                    return True, "FINISHED"
                if sc == "ERROR":
                    return False, f"Meta medya işleme hatası: {j.get('status') or r.text[:160]}"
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
        if source_type == "raw_news":
            raw_news = _load_raw_news()
            chosen_item = next((n for n in raw_news if str(n.get("id")) == str(source_id)), None)
            chosen_type = "raw_news"
        elif source_type == "news":
            chosen_item = next((a for a in articles if str(a.get("slug")) == source_id or str(a.get("id")) == source_id), None)
            chosen_type = "news"
            if chosen_item is None:
                raw_news = _load_raw_news()
                chosen_item = next((n for n in raw_news if str(n.get("id")) == str(source_id)), None)
                if chosen_item is not None:
                    chosen_type = "raw_news"
        else:
            chosen_item = next((j for j in open_jobs if str(j.get("id")) == str(source_id)), None)
            chosen_type = "job"
    else:
        today_tsi_d = (datetime.now(timezone.utc) + timedelta(hours=3)).date()

        def _auto_job_rank(j: Dict[str, Any]) -> Tuple[int, int]:
            quota = int(j.get("total_positions") or 0)
            age_d = 30
            rc = str(j.get("created_at") or j.get("sort_timestamp") or "").strip()
            if rc:
                try:
                    age_d = max(0, (today_tsi_d - datetime.fromisoformat(rc.replace("Z", "+00:00")).date()).days)
                except Exception:
                    pass
            fresh_b = 4000 if age_d <= 3 else (2500 if age_d <= 7 else (1000 if age_d <= 14 else 0))
            ver_b = 800 if j.get("date_verified") else 0
            return (fresh_b + ver_b + min(quota, 1500) + (300 if j.get("inferred_is_kpss_free") else 0), int(j.get("id") or 0))

        ranked_jobs = sorted(open_jobs, key=_auto_job_rank, reverse=True)
        if source_type in ("auto", "job"):
            chosen_item = next((j for j in ranked_jobs if ("job", str(j.get("id"))) not in seen), None)
            chosen_type = "job"
        if not chosen_item and source_type in ("auto", "news"):
            chosen_item = next((a for a in articles if ("news", str(a.get("slug") or a.get("id"))) not in seen), None)
            chosen_type = "news"
        if not chosen_item and source_type == "raw_news":
            raw_news = _load_raw_news()
            chosen_item = next((n for n in raw_news if ("raw_news", str(n.get("id"))) not in seen), None)
            chosen_type = "raw_news"

    if not chosen_item:
        print("ℹ️ Kuyruğa eklenecek yeni aday ilan/haber bulunamadı.")
        return None

    render_item_type = "news" if chosen_type in ("news", "raw_news") else chosen_type
    bundle = select_best_template_and_payload(chosen_item, item_type=render_item_type)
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
    if chosen_type == "raw_news":
        from modules.content_hygiene import is_private_or_competitor_source
        raw_src_url = str(chosen_item.get("source_url") or "").strip()
        if raw_src_url.startswith("http") and not is_private_or_competitor_source(source_url=raw_src_url):
            slim_payload["portal_link"] = raw_src_url
        else:
            slim_payload["portal_link"] = "https://kamupersonelrehberiniz.me/haberler/"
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

    # 1.5 Yayınlanacak ilan/haber henüz web JSON'ında yoksa otomatik export et (sıfır kırık link)
    _ensure_item_on_website(stype, sid)

    raw_payload = row_dict.get("payload_json") or {}
    if isinstance(raw_payload, str):
        try:
            raw_payload = json.loads(raw_payload)
        except Exception:
            raw_payload = {}
    explicit_portal = str(raw_payload.get("portal_link") or "").strip() if isinstance(raw_payload, dict) else ""

    from modules.content_hygiene import is_private_or_competitor_source

    if explicit_portal.startswith("http") and not is_private_or_competitor_source(source_url=explicit_portal):
        portal_link = explicit_portal
    elif stype == "raw_news":
        raw_match = next((n for n in _load_raw_news() if str(n.get("id")) == sid), None)
        raw_u = str((raw_match or {}).get("source_url") or "").strip()
        portal_link = raw_u if (raw_u.startswith("http") and not is_private_or_competitor_source(source_url=raw_u)) else "https://kamupersonelrehberiniz.me/haberler/"
    elif stype == "news":
        # Sayısal ID gelirse editorial_news slug'ına çöz; yoksa haberler sayfasına yönlendir (asla 404 /haber/580/ üretme!)
        if sid and not sid.isdigit():
            portal_link = f"https://kamupersonelrehberiniz.me/haber/{sid}/"
        else:
            _, ed_arts = _load_jobs_and_news()
            ed_match = next((a for a in ed_arts if str(a.get("id")) == sid and a.get("slug")), None)
            if ed_match:
                portal_link = f"https://kamupersonelrehberiniz.me/haber/{ed_match['slug']}/"
            else:
                raw_match = next((n for n in _load_raw_news() if str(n.get("id")) == sid), None)
                raw_u = str((raw_match or {}).get("source_url") or "").strip()
                portal_link = raw_u if (raw_u.startswith("http") and not is_private_or_competitor_source(source_url=raw_u)) else "https://kamupersonelrehberiniz.me/haberler/"
    elif stype == "custom":
        portal_link = "https://kamupersonelrehberiniz.me/"
    else:
        portal_link = f"https://kamupersonelrehberiniz.me/?ilan={sid}" if sid else "https://kamupersonelrehberiniz.me/"

    caption_raw = row_dict.get("caption") or row_dict.get("title") or "Kamu Personel Rehberi"
    clean_caption = _strip_dm_cta(caption_raw)
    want_ig = cfg.get("instagram_publish", True) is not False
    want_ig_comment = cfg.get("instagram_first_comment", True) is not False
    want_ig_dm_cta = bool(cfg.get("instagram_dm_cta", False))
    want_reels = bool(cfg.get("instagram_reels_publish", False))
    want_yt_shorts = bool(cfg.get("youtube_shorts_publish", False))
    reels_dur = max(10, min(18, int(cfg.get("reels_duration_seconds") or 14)))
    want_fb = bool(cfg.get("facebook_publish", False))
    want_threads = bool(cfg.get("threads_publish", False))
    want_tg = cfg.get("telegram_channel_publish", True) is not False

    if not (want_ig or want_reels or want_yt_shorts or want_fb or want_threads or want_tg):
        msg = "Hiçbir yayın kanalı (Instagram / Reels / YouTube Shorts / Facebook / Threads / Telegram) aktif değil."
        print(f"⚠️ #{qid}: {msg}")
        return False

    # Meta CDN URL'sini IG veya Threads aktifse hazırla (FB ve TG doğrudan lokal dosyayı yükler)
    public_img_url = ""
    if want_ig or want_threads:
        from publishers.meta_helper import MetaHelper
        try:
            up_url, up_host = MetaHelper.upload_media_multi_host(local_img)
            if up_url:
                public_img_url = up_url
                print(f"☁️ #{qid} Meta CDN görseli yüklendi ({up_host}): {public_img_url[:100]}")
            else:
                print(f"⚠️ #{qid} CDN yükleme uyarısı: {up_host}")
        except Exception as up_err:
            print(f"⚠️ #{qid} MetaHelper CDN yükleme istisnası: {up_err}")
        if not public_img_url and rel_img:
            cand_raw = f"https://raw.githubusercontent.com/Hesso04/kamupersonelrehberi/main/website/{rel_img.lstrip('/')}"
            cand_live = f"https://kamupersonelrehberiniz.me/{rel_img.lstrip('/')}"
            if MetaHelper.verify_public_media_url(cand_raw, expect_prefix="image/"):
                public_img_url = cand_raw
            elif MetaHelper.verify_public_media_url(cand_live, expect_prefix="image/"):
                public_img_url = cand_live
            else:
                public_img_url = cand_live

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
                ig_caption = caption_raw if want_ig_dm_cta else clean_caption
                r_c = requests.post(
                    f"https://graph.facebook.com/v19.0/{ig_acc}/media",
                    data={"image_url": public_img_url, "caption": ig_caption, "access_token": ig_token},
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
                            f"👉 {portal_link}"
                        )
                        if want_ig_dm_cta:
                            first_comment += "\n\n💬 Yoruma KILAVUZ veya LİNK yazarak da bağlantıyı anında alabilirsiniz."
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

    # --- ORTAK 9:16 DİKEY VİDEO ÜRETİMİ (INSTAGRAM REELS + YOUTUBE SHORTS) ---
    if want_reels or want_yt_shorts:
        ig_token = (os.getenv("INSTAGRAM_ACCESS_TOKEN") or get_system_setting("INSTAGRAM_ACCESS_TOKEN") or "").strip() if want_reels else ""
        ig_acc = (os.getenv("INSTAGRAM_ACCOUNT_ID") or get_system_setting("INSTAGRAM_ACCOUNT_ID") or "").strip() if want_reels else ""
        ig_reels_ready = False
        if want_reels:
            if not ig_token or not ig_acc:
                err = "REELS token/ID eksik"
                channel_results["instagram_reels"] = {"ok": False, "error": err}
                errors.append(err)
            else:
                ig_reels_ready = True

        yt_pub = None
        yt_shorts_ready = False
        if want_yt_shorts:
            from publishers.youtube import YouTubeShortsPublisher
            yt_pub = YouTubeShortsPublisher()
            if not yt_pub.has_credentials():
                err = "YT OAuth bilgileri eksik (YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN)"
                channel_results["youtube_shorts"] = {"ok": False, "error": err}
                errors.append(err)
            else:
                yt_shorts_ready = True

        if ig_reels_ready or yt_shorts_ready:
            tmp_mp4_reels = ROOT_DIR / "website" / "assets" / "img" / "social_queue" / f"_tmp_reels_q{qid}.mp4"
            tmp_mp4_shorts = ROOT_DIR / "website" / "assets" / "img" / "social_queue" / f"_tmp_shorts_q{qid}.mp4"
            rp = raw_payload if isinstance(raw_payload, dict) else {}
            is_news_item = stype in ("news", "raw_news")
            try:
                from graphics.html_studio.reels_studio import (
                    build_reels_voiceover_script,
                    render_reels_video,
                )
                from graphics.html_studio.renderer import resolve_job_start_state

                eff_dur = max(10, min(18, int(rp.get("reels_duration_seconds") or reels_dur or 14)))
                eff_music_id = str(rp.get("reels_music_id") or cfg.get("reels_music_id") or "auto").strip()
                eff_music_vol = float(
                    rp.get("reels_music_volume")
                    if rp.get("reels_music_volume") is not None
                    else cfg.get("reels_music_volume", 0.16)
                )
                eff_voice_on = (
                    bool(rp.get("reels_voice_enabled"))
                    if rp.get("reels_voice_enabled") is not None
                    else bool(cfg.get("reels_voice_enabled", True))
                )
                eff_voice_id = str(rp.get("reels_voice_id") or cfg.get("reels_voice_id") or "tr-TR-EmelNeural").strip()
                eff_voice_custom = str(rp.get("reels_voice_text") or "").strip()
                eff_reels_style = str(rp.get("reels_style") or cfg.get("reels_style") or "auto").strip()
                eff_cam = str(rp.get("reels_camera_mode") or cfg.get("reels_camera_mode") or "gimbal_orbit").strip()
                eff_subtitles = (
                    bool(rp.get("reels_subtitles"))
                    if rp.get("reels_subtitles") is not None
                    else bool(cfg.get("reels_subtitles", True))
                )

                is_upcoming_item = bool(rp.get("is_upcoming"))
                start_short_tr = str(rp.get("start_date_str") or "").strip()
                kpss_free_item = False

                if not is_news_item and stype == "job" and sid:
                    try:
                        jobs_all = json.loads((ROOT_DIR / "website" / "data" / "jobs.json").read_text(encoding="utf-8")).get("jobs", [])
                        j_match = next((j for j in jobs_all if str(j.get("id")) == sid), None)
                        if j_match:
                            st_info = resolve_job_start_state(j_match)
                            is_upcoming_item = st_info["is_upcoming"]
                            start_short_tr = st_info["start_short_tr"] or start_short_tr
                            kpss_free_item = bool(j_match.get("inferred_is_kpss_free"))
                    except Exception:
                        pass

                vo_kwargs = dict(
                    title=str(rp.get("headline") or row_dict.get("title") or ""),
                    subtitle=str(rp.get("line2") or rp.get("subheadline") or row_dict.get("subtitle") or ""),
                    is_news=is_news_item,
                    is_upcoming=is_upcoming_item,
                    start_short_tr=start_short_tr,
                    kpss_free=kpss_free_item,
                    custom_text=eff_voice_custom,
                    raw_title=str(rp.get("raw_institution") or rp.get("raw_headline") or rp.get("headline") or row_dict.get("title") or ""),
                    raw_subtitle=str(rp.get("raw_position") or rp.get("line2") or rp.get("subheadline") or row_dict.get("subtitle") or ""),
                )

                # --- KANAL 1B: INSTAGRAM REELS (Tam Ekran 9:16 + Frame-0 Kapak + Takip Kapanışı) ---
                if ig_reels_ready:
                    from publishers.meta_helper import MetaHelper
                    supa_obj_name: Optional[str] = None
                    try:
                        vo_script_reels = build_reels_voiceover_script(**vo_kwargs, platform="reels")
                        render_info_reels = render_reels_video(
                            cover_image_path=local_img,
                            output_mp4_path=tmp_mp4_reels,
                            duration_sec=eff_dur,
                            is_news=is_news_item,
                            music_id=eff_music_id,
                            music_volume=eff_music_vol,
                            custom_music_url=str(rp.get("reels_music_url") or ""),
                            custom_music_data_uri=str(rp.get("reels_music_data_uri") or ""),
                            voiceover_enabled=eff_voice_on,
                            voiceover_text=vo_script_reels,
                            voiceover_voice=eff_voice_id,
                            payload=rp,
                            reels_style=eff_reels_style,
                            camera_mode=eff_cam,
                            show_subtitles=eff_subtitles,
                            platform_profile="reels",
                        )
                        actual_dur_reels = int(render_info_reels.get("duration_sec") or eff_dur)
                        reels_caption = caption_raw if want_ig_dm_cta else clean_caption

                        # Katman 1 (Birincil — 0 dış host): Meta Native Resumable Upload (rupload.facebook.com)
                        rcid, upload_host = MetaHelper.create_and_upload_ig_reels_resumable(
                            ig_account_id=ig_acc,
                            ig_token=ig_token,
                            video_path=tmp_mp4_reels,
                            caption=reels_caption,
                            share_to_feed=True,
                            thumb_offset=0,
                        )

                        # Katman 2 (Yedek): Kendi Supabase Storage -> Çoklu CDN üzerinden video_url
                        if not rcid:
                            print(f"ℹ️ #{qid} Meta Native Resumable yedeğe düşüyor ({upload_host})")
                            reels_cdn_url, reels_host, supa_obj_name = MetaHelper.upload_via_supabase_storage(tmp_mp4_reels)
                            if not reels_cdn_url:
                                reels_cdn_url, reels_host = MetaHelper.upload_media_multi_host(tmp_mp4_reels)
                            if not reels_cdn_url:
                                raise RuntimeError(f"Reels video yüklenemedi (rupload: {upload_host} | cdn: {reels_host})")
                            upload_host = reels_host
                            r_rc = requests.post(
                                f"https://graph.facebook.com/v19.0/{ig_acc}/media",
                                data={
                                    "media_type": "REELS",
                                    "video_url": reels_cdn_url,
                                    "caption": reels_caption,
                                    "share_to_feed": "true",
                                    "thumb_offset": "0",
                                    "access_token": ig_token,
                                },
                                timeout=45,
                            )
                            if r_rc.status_code not in (200, 201):
                                raise RuntimeError(f"Container HTTP {r_rc.status_code}: {r_rc.text[:140]}")
                            rcid = r_rc.json().get("id")
                            if not rcid:
                                raise RuntimeError(f"Reels creation_id alınamadı: {r_rc.text[:120]}")

                        print(
                            f"🎬 #{qid} Reels MP4 ({actual_dur_reels}s, müzik={render_info_reels.get('music_track')}, "
                            f"spiker={'✓ ' + str(render_info_reels.get('voiceover_voice')) if render_info_reels.get('voiceover_used') else 'kapalı'}) "
                            f"yüklendi ({upload_host})"
                        )

                        ok_rw, rw_msg = _wait_ig_container(rcid, ig_token, max_attempts=35)
                        if not ok_rw:
                            raise RuntimeError(rw_msg)

                        r_rp = requests.post(
                            f"https://graph.facebook.com/v19.0/{ig_acc}/media_publish",
                            data={"creation_id": rcid, "access_token": ig_token},
                            timeout=30,
                        )
                        if r_rp.status_code not in (200, 201):
                            raise RuntimeError(f"Publish HTTP {r_rp.status_code}: {r_rp.text[:140]}")

                        reels_post_id = str(r_rp.json().get("id") or "")
                        r_cmt_ok = False
                        if want_ig_comment and reels_post_id:
                            try:
                                r_first_cmt = (
                                    f"📌 {row_dict['title']} — Resmi Kılavuz ve Başvuru Bağlantısı:\n"
                                    f"👉 {portal_link}"
                                )
                                if want_ig_dm_cta:
                                    r_first_cmt += "\n\n💬 Yoruma KILAVUZ veya LİNK yazarak da bağlantıyı anında alabilirsiniz."
                                rcm2 = requests.post(
                                    f"https://graph.facebook.com/v19.0/{reels_post_id}/comments",
                                    data={"message": r_first_cmt, "access_token": ig_token},
                                    timeout=15,
                                )
                                r_cmt_ok = rcm2.status_code in (200, 201)
                            except Exception:
                                pass
                        channel_results["instagram_reels"] = {
                            "ok": True,
                            "id": reels_post_id,
                            "duration": actual_dur_reels,
                            "platform_profile": "reels",
                            "upload_host": upload_host,
                            "music_track": render_info_reels.get("music_track"),
                            "voiceover_used": bool(render_info_reels.get("voiceover_used")),
                            "voiceover_voice": render_info_reels.get("voiceover_voice") or "",
                            "comment_ok": r_cmt_ok,
                        }
                        if not ig_post_id:
                            ig_post_id = reels_post_id
                        print(f"🎬 #{qid} Instagram Reels ({actual_dur_reels}s) yayınlandı (ID: {reels_post_id})")
                    except Exception as re_err:
                        err = f"REELS: {str(re_err)[:140]}"
                        channel_results["instagram_reels"] = {"ok": False, "error": err}
                        errors.append(err)
                    finally:
                        if supa_obj_name:
                            try:
                                MetaHelper.delete_from_supabase_storage(supa_obj_name)
                            except Exception:
                                pass

                # --- KANAL 5: YOUTUBE SHORTS (YT Güvenli Alan + Abone Kapanışı) ---
                if yt_shorts_ready and yt_pub is not None:
                    try:
                        vo_script_shorts = build_reels_voiceover_script(**vo_kwargs, platform="shorts")
                        render_info_shorts = render_reels_video(
                            cover_image_path=local_img,
                            output_mp4_path=tmp_mp4_shorts,
                            duration_sec=eff_dur,
                            is_news=is_news_item,
                            music_id=eff_music_id,
                            music_volume=eff_music_vol,
                            custom_music_url=str(rp.get("reels_music_url") or ""),
                            custom_music_data_uri=str(rp.get("reels_music_data_uri") or ""),
                            voiceover_enabled=eff_voice_on,
                            voiceover_text=vo_script_shorts,
                            voiceover_voice=eff_voice_id,
                            payload=rp,
                            reels_style=eff_reels_style,
                            camera_mode=eff_cam,
                            show_subtitles=eff_subtitles,
                            platform_profile="shorts",
                        )
                        actual_dur_shorts = int(render_info_shorts.get("duration_sec") or eff_dur)
                        yt_meta = yt_pub.build_shorts_metadata(
                            title=str(rp.get("headline") or row_dict.get("title") or "Kamu Personel Rehberi"),
                            caption=clean_caption,
                            portal_link=portal_link,
                            is_news=is_news_item,
                        )
                        yt_res = yt_pub.upload_short(
                            video_path=tmp_mp4_shorts,
                            title=yt_meta["title"],
                            description=yt_meta["description"],
                            tags=yt_meta["tags"],
                        )
                        if yt_res.get("ok"):
                            channel_results["youtube_shorts"] = {
                                "ok": True,
                                "id": yt_res.get("id"),
                                "url": yt_res.get("url"),
                                "duration": actual_dur_shorts,
                                "platform_profile": "shorts",
                                "privacy_status": yt_res.get("privacy_status"),
                                "music_track": render_info_shorts.get("music_track"),
                                "voiceover_used": bool(render_info_shorts.get("voiceover_used")),
                                "voiceover_voice": render_info_shorts.get("voiceover_voice") or "",
                            }
                            print(f"▶️ #{qid} YouTube Shorts ({actual_dur_shorts}s) yayınlandı: {yt_res.get('url')}")
                        else:
                            err = f"YT: {str(yt_res.get('error') or 'Bilinmeyen hata')[:140]}"
                            channel_results["youtube_shorts"] = {"ok": False, "error": err}
                            errors.append(err)
                    except Exception as yt_err:
                        err = f"YT: {str(yt_err)[:140]}"
                        channel_results["youtube_shorts"] = {"ok": False, "error": err}
                        errors.append(err)
            finally:
                for p_tmp in (tmp_mp4_reels, tmp_mp4_shorts):
                    try:
                        if p_tmp.exists():
                            p_tmp.unlink()
                    except Exception:
                        pass

    # --- KANAL 2: FACEBOOK SAYFASI (EŞ ZAMANLI, DM İBARESİ YOK) ---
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
                fb_cap = clean_caption if (portal_link in clean_caption) else f"{clean_caption}\n\n🌐 Resmi Kılavuz & Detay: {portal_link}"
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

    # --- KANAL 3: TELEGRAM KANALI (URL BUTONLU, DM İBARESİ YOK) ---
    if want_tg:
        tg_bot = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
        tg_ch = (os.getenv("TELEGRAM_CHANNEL_ID") or get_system_setting("TELEGRAM_CHANNEL_ID") or "").strip()
        if not tg_bot or not tg_ch:
            err = "TG bot token/kanal eksik"
            channel_results["telegram"] = {"ok": False, "error": err}
            errors.append(err)
        else:
            try:
                tg_cap = clean_caption[:980]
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

    # --- KANAL 4: THREADS HESABI (EŞ ZAMANLI, DM İBARESİ YOK, ≤500 KARAKTER) ---
    if want_threads:
        th_tok = _maybe_refresh_threads_token(
            (os.getenv("THREADS_ACCESS_TOKEN") or get_system_setting("THREADS_ACCESS_TOKEN") or "").strip()
        )
        th_uid = (os.getenv("THREADS_ACCOUNT_ID") or get_system_setting("THREADS_ACCOUNT_ID") or "29876727898598794").strip()
        if not th_tok or not th_uid:
            err = "Threads token eksik (THREADS_ACCESS_TOKEN tanımlanmalı)"
            channel_results["threads"] = {"ok": False, "error": err}
            errors.append(err)
        else:
            try:
                # Threads API metin limiti 500 karakter: linki koruyarak akıllıca kısalt
                th_base = clean_caption
                if portal_link not in th_base:
                    th_suffix = f"\n\n🌐 Resmi Kılavuz: {portal_link}"
                    max_body = max(80, 495 - len(th_suffix))
                    th_text = (th_base[:max_body].rstrip() + ("…" if len(th_base) > max_body else "")) + th_suffix
                else:
                    th_text = th_base if len(th_base) <= 495 else (th_base[:492].rstrip() + "…")

                r_tc = requests.post(
                    f"https://graph.threads.net/v1.0/{th_uid}/threads",
                    data={
                        "media_type": "IMAGE",
                        "image_url": public_img_url,
                        "text": th_text,
                        "access_token": th_tok,
                    },
                    timeout=30,
                )
                if r_tc.status_code not in (200, 201):
                    raise RuntimeError(f"Container HTTP {r_tc.status_code}: {r_tc.text[:140]}")
                th_cid = r_tc.json().get("id")
                if not th_cid:
                    raise RuntimeError(f"Threads creation_id alınamadı: {r_tc.text[:120]}")

                ok_tw, tw_msg = _wait_threads_container(th_cid, th_tok, max_attempts=12)
                if not ok_tw:
                    raise RuntimeError(tw_msg)

                r_tp = requests.post(
                    f"https://graph.threads.net/v1.0/{th_uid}/threads_publish",
                    data={"creation_id": th_cid, "access_token": th_tok},
                    timeout=25,
                )
                if r_tp.status_code not in (200, 201):
                    raise RuntimeError(f"Publish HTTP {r_tp.status_code}: {r_tp.text[:140]}")

                th_post_id = str(r_tp.json().get("id") or "")
                channel_results["threads"] = {"ok": True, "id": th_post_id}
                print(f"🧵 #{qid} Threads'e yayınlandı (ID: {th_post_id})")
            except Exception as the:
                err = f"TH: {str(the)[:140]}"
                channel_results["threads"] = {"ok": False, "error": err}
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

    # Yayın sonrası Admin Telegram sohbetine anlık Story Link Kiti bildirimi
    if any_ok and cfg.get("telegram_preview", True) is not False:
        try:
            from modules.telegram_patron_bot import send_post_publish_story_kit
            send_post_publish_story_kit(
                queue_id=qid,
                title=str(row_dict.get("title") or "Kamu Duyurusu"),
                portal_link=portal_link,
                channel_results=channel_results,
            )
        except Exception as sk_err:
            print(f"⚠️ Story Kiti bildirim uyarısı: {sk_err}")

    return any_ok


def process_instagram_comments(force: bool = False) -> int:
    """Instagram gönderilerindeki KILAVUZ / LİNK yorumlarını otomatik DM + yorum yanıtıyla işler."""
    cfg = _get_social_config()
    if not bool(cfg.get("instagram_dm_cta", False)) and not force:
        print("⏸️ Instagram DM/Kılavuz yorum yanıtlayıcı kapalı (instagram_dm_cta=false).")
        return 0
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
    parser.add_argument("--mode", choices=["render-samples", "prepare", "publish", "comments", "test-youtube"], required=True)
    parser.add_argument("--source-type", default="auto", choices=["auto", "job", "news", "raw_news"])
    parser.add_argument("--source-id", default="")
    parser.add_argument("--queue-id", type=int, default=0)
    parser.add_argument("--force", action="store_true", help="Manuel Patron tetiklemesinde otopilot duraklatma bayrağını aşar")
    args = parser.parse_args()

    try:
        if args.mode == "render-samples":
            render_three_samples()
        elif args.mode == "prepare":
            _maybe_refresh_threads_token((os.getenv("THREADS_ACCESS_TOKEN") or get_system_setting("THREADS_ACCESS_TOKEN") or "").strip())
            prepare_next_post(source_type=args.source_type, source_id=args.source_id.strip(), force=args.force)
        elif args.mode == "publish":
            publish_due_posts(queue_id=(args.queue_id or None), force=args.force)
        elif args.mode == "comments":
            process_instagram_comments(force=args.force)
        elif args.mode == "test-youtube":
            from publishers.youtube import YouTubeShortsPublisher
            ok_yt, msg_yt = YouTubeShortsPublisher().test_connection()
            print(f"{'✅' if ok_yt else '❌'} {msg_yt}")
            if not ok_yt:
                sys.exit(1)
    except OperationalError:
        print(f"🔎 [DB BAĞLANTI TEŞHİSİ — ŞİFRESİZ]: {get_safe_db_diagnostics()}")
        raise


if __name__ == "__main__":
    main()
