"""
Kamu Personel Rehberi — Hibrit Sosyal Medya Stüdyosu Otonom Ajanı (v2.0)
==========================================================================
Modlar:
  --mode render-samples : Canlı verilerden 3 şablon için 1080×1350 örnek üretir.
  --mode prepare        : En yüksek öncelikli henüz paylaşılmamış ilan/haberi seçer,
                          1080×1350 görseli üretir, social_publish_queue'ya 'pending_approval'
                          olarak ekler (30 dk sonra otomatik onay) ve Telegram admin önizlemesi yollar.
  --mode publish        : 'approved' veya bekleme süresi dolmuş 'pending_approval' kaydını
                          Instagram Graph API üzerinden paylaşır ve durumu günceller.
"""

import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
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
    compute_algorithm_score,
    render_html_to_image,
    select_best_template_and_payload,
)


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


def render_three_samples() -> List[Path]:
    """3 Master şablonun her biri için canlı DB/JSON verisinden 1080×1350 örnek üretir."""
    open_jobs, articles = _load_jobs_and_news()
    if not open_jobs:
        raise RuntimeError("Örnek üretim için açık ilan bulunamadı (jobs.json).")

    sorted_jobs = sorted(open_jobs, key=lambda x: int(x.get("total_positions") or 0), reverse=True)
    job1 = sorted_jobs[0]
    # Çoklu kadro örneği için birden fazla unvanı olan ilanı tercih et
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


def _get_social_config() -> Dict[str, Any]:
    default_cfg = {
        "enabled": True,
        "mode": "hybrid_30m",
        "approval_wait_minutes": 30,
        "peak_hours_tsi": ["10:00", "14:30", "19:30"],
        "telegram_preview": True,
        "channel": "instagram_feed",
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


def _recent_queued_sources(days: int = 14) -> set:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    seen = set()
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT source_type, source_id FROM public.social_publish_queue WHERE created_at >= :dt"),
            {"dt": cutoff},
        ).fetchall()
        for r in rows:
            seen.add((str(r[0]), str(r[1])))
    return seen


def _send_telegram_admin_preview(image_path: Path, title: str, queue_id: int, wait_min: int, score: int) -> bool:
    bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
    admin_chat = (os.getenv("TELEGRAM_ADMIN_CHAT_ID") or get_system_setting("TELEGRAM_ADMIN_CHAT_ID") or "").strip()
    if not bot_token or not admin_chat or not image_path.exists():
        return False
    caption = (
        f"📸 <b>Sosyal Medya Stüdyosu — Onay Önizlemesi (#{queue_id})</b>\n"
        f"🏛 <b>{title}</b>\n"
        f"📊 Algoritma Skoru: <b>{score}/100</b>\n"
        f"⏳ <b>{wait_min} dakika</b> içinde Patron Panelinden reddedilmezse Instagram Feed'e otomatik paylaşılacak.\n\n"
        f"👉 İptal / Hemen Paylaş: https://kamupersonelrehberiniz.me/patron/"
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


def prepare_next_post(source_type: str = "auto", source_id: str = "") -> Optional[int]:
    cfg = _get_social_config()
    if not cfg.get("enabled", True):
        print("⏸️ Sosyal Medya Stüdyosu otopilotu Patron Panelinden pasifleştirilmiş.")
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
    # Küçük payload (base64 data URI'leri DB'de şişirmemek için temiz kopya sakla)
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
        _send_telegram_admin_preview(out_path, payload.get("headline", ""), int(qid), wait_min, score)
    return int(qid)


def publish_due_posts() -> bool:
    """Süresi dolmuş 'pending_approval' veya 'approved' ilk kaydı Instagram Feed'e paylaşır."""
    cfg = _get_social_config()
    if not cfg.get("enabled", True):
        print("⏸️ Sosyal Medya Stüdyosu otopilotu pasif; yayın atlandı.")
        return False

    now_utc = datetime.now(timezone.utc)
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT id, title, caption, image_url, source_type, source_id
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

    qid = int(row["id"])
    ig_token = (os.getenv("INSTAGRAM_ACCESS_TOKEN") or get_system_setting("INSTAGRAM_ACCESS_TOKEN") or "").strip()
    ig_acc = (os.getenv("INSTAGRAM_ACCOUNT_ID") or get_system_setting("INSTAGRAM_ACCOUNT_ID") or "").strip()

    if not ig_token or not ig_acc:
        msg = "INSTAGRAM_ACCESS_TOKEN veya INSTAGRAM_ACCOUNT_ID tanımlı değil (GitHub Secrets veya DB Settings kontrol edin)."
        print(f"⚠️ #{qid} yayınlanamadı: {msg}")
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE public.social_publish_queue SET status='failed', error_message=:msg, updated_at=:now_u WHERE id=:id"),
                {"msg": msg, "now_u": now_utc, "id": qid},
            )
        return False

    rel_img = str(row["image_url"] or "").lstrip("/")
    local_img = ROOT_DIR / "website" / rel_img
    public_img_url = ""
    if local_img.exists():
        try:
            from publishers.meta_helper import MetaHelper
            up_url, _ = MetaHelper.upload_media_multi_host(local_img)
            if up_url:
                public_img_url = up_url
        except Exception:
            pass
    if not public_img_url and rel_img:
        public_img_url = f"https://kamupersonelrehberiniz.me/{rel_img}"

    if not public_img_url:
        msg = "Paylaşılacak görsel URL'si bulunamadı."
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE public.social_publish_queue SET status='failed', error_message=:msg, updated_at=:now_u WHERE id=:id"),
                {"msg": msg, "now_u": now_utc, "id": qid},
            )
        return False

    try:
        from publishers.instagram import InstagramPublisher
        ig = InstagramPublisher()
        r_c = requests.post(
            f"https://graph.facebook.com/v19.0/{ig_acc}/media",
            data={"image_url": public_img_url, "caption": row["caption"] or row["title"], "access_token": ig_token},
            timeout=30,
        )
        if r_c.status_code not in (200, 201):
            raise RuntimeError(f"Container HTTP {r_c.status_code}: {r_c.text[:160]}")
        cid = r_c.json().get("id")
        if not cid:
            raise RuntimeError(f"Creation ID alınamadı: {r_c.text[:120]}")

        ig._wait_for_media_processing(cid, max_attempts=15)
        r_p = requests.post(
            f"https://graph.facebook.com/v19.0/{ig_acc}/media_publish",
            data={"creation_id": cid, "access_token": ig_token},
            timeout=25,
        )
        if r_p.status_code not in (200, 201):
            raise RuntimeError(f"Publish HTTP {r_p.status_code}: {r_p.text[:160]}")

        post_id = str(r_p.json().get("id") or "")
        sid = str(row.get("source_id") or "").strip()
        stype = str(row.get("source_type") or "job")
        if stype == "news":
            portal_link = f"https://kamupersonelrehberiniz.me/haber/{sid}/" if sid else "https://kamupersonelrehberiniz.me/haberler/"
        else:
            portal_link = f"https://kamupersonelrehberiniz.me/?ilan={sid}" if sid else "https://kamupersonelrehberiniz.me/"

        # 1. Instagram Sabit İlk Yorum (Sitedeki doğrudan link + DM çağrısı)
        try:
            first_comment = (
                f"📌 {row['title']} — Resmi Kılavuz ve Başvuru Bağlantısı:\n"
                f"👉 {portal_link}\n\n"
                f"💬 Yoruma KILAVUZ veya LİNK yazarak da bağlantıyı anında alabilirsiniz."
            )
            requests.post(
                f"https://graph.facebook.com/v19.0/{post_id}/comments",
                data={"message": first_comment, "access_token": ig_token},
                timeout=15,
            )
        except Exception as ce:
            print(f"⚠️ Instagram ilk yorum uyarısı: {ce}")

        # 2. Telegram Kanalı Eş Zamanlı Paylaşımı (URL Butonlu)
        if cfg.get("telegram_channel_publish", True):
            tg_bot = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
            tg_ch = (os.getenv("TELEGRAM_CHANNEL_ID") or get_system_setting("TELEGRAM_CHANNEL_ID") or "").strip()
            if tg_bot and tg_ch and local_img.exists():
                try:
                    tg_cap = (row.get("caption") or row["title"])[:980]
                    kb = json.dumps({"inline_keyboard": [[{"text": "🌐 Resmi Kılavuz & Sitede Gör", "url": portal_link}]]})
                    with local_img.open("rb") as f_tg:
                        requests.post(
                            f"https://api.telegram.org/bot{tg_bot}/sendPhoto",
                            data={"chat_id": tg_ch, "caption": tg_cap, "reply_markup": kb},
                            files={"photo": f_tg},
                            timeout=25,
                        )
                    print(f"✈️ #{qid} Telegram kanalına da gönderildi ({tg_ch}).")
                except Exception as te:
                    print(f"⚠️ Telegram kanal paylaşım uyarısı: {te}")

        with engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE public.social_publish_queue
                    SET status='published', instagram_media_id=:mid, published_at=:now_u, error_message='', updated_at=:now_u
                    WHERE id=:id
                """),
                {"mid": post_id, "now_u": datetime.now(timezone.utc), "id": qid},
            )
        print(f"🚀 #{qid} Instagram'a yayınlandı (Media ID: {post_id})")
        return True
    except Exception as exc:
        err_msg = str(exc)[:300]
        print(f"❌ #{qid} Instagram yayın hatası: {err_msg}")
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE public.social_publish_queue SET status='failed', error_message=:msg, updated_at=:now_u WHERE id=:id"),
                {"msg": err_msg, "now_u": datetime.now(timezone.utc), "id": qid},
            )
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi — Sosyal Medya Stüdyosu Ajanı")
    parser.add_argument("--mode", choices=["render-samples", "prepare", "publish"], required=True)
    parser.add_argument("--source-type", default="auto", choices=["auto", "job", "news"])
    parser.add_argument("--source-id", default="")
    args = parser.parse_args()

    if args.mode == "render-samples":
        render_three_samples()
    elif args.mode == "prepare":
        prepare_next_post(source_type=args.source_type, source_id=args.source_id.strip())
    elif args.mode == "publish":
        publish_due_posts()


if __name__ == "__main__":
    main()
