"""
Kamu Personel Rehberi — Executive Telegram Patron Komuta Merkezi
================================================================
Mevcut yayın akışını hiç bozmadan yalnızca yetkili TELEGRAM_ADMIN_CHAT_ID
üzerinden çalışan yönetici komuta merkezi:
  1. register_bot_commands() (--mode setup-commands):
     Telegram yerli "/" komut menüsünü (setMyCommands) kaydeder.
  2. send_post_publish_story_kit():
     Her başarılı yayından sonra Story'ye tek dokunuşla yapıştırılacak linki,
     önerilen Link Sticker metnini ve kanal durum özetini gönderir.
  3. send_daily_recommendations() (--mode digest / /oner):
     Henüz paylaşılmamış en yüksek öncelikli 5 açık ilanı geri sayım,
     KPSS şartı, kontenjan, otomatik stok teması ve algoritma skoruyla yollar.
  4. send_news_recommendations() (/haber):
     Henüz paylaşılmamış öne çıkan 5 son dakika resmi haberini tema ve
     tek tık butonlarla gönderir.
  5. process_admin_updates() (--mode poll):
     Yalnızca TELEGRAM_ADMIN_CHAT_ID'den gelen /oner, /haber, /kuyruk,
     /durum, /yayinla, /durdur, /baslat, /yardim komutlarını ve tüm
     etkileşimli kuyruk/yayın callback butonlarını işler.
"""

import argparse
import html
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from core.database import engine, get_system_setting
from graphics.html_studio.renderer import (
    SHOW_QUOTA_IN_SOCIAL_CARDS,
    match_stock_theme,
    select_best_template_and_payload,
    tr_lower,
)

PATRON_BASE_URL = "https://kamupersonelrehberiniz.me/patron/"
TSI_TZ = timezone(timedelta(hours=3))

BOT_COMMANDS: List[Dict[str, str]] = [
    {"command": "oner", "description": "Günün en iyi 5 ilan paylaşım önerisi"},
    {"command": "haber", "description": "Öne çıkan son dakika resmi haber önerileri"},
    {"command": "kuyruk", "description": "Onay bekleyen ve onaylı kuyruk yönetimi"},
    {"command": "durum", "description": "Canlı otopilot, aktif kanallar ve ilan özeti"},
    {"command": "yayinla", "description": "Onaylı kuyruktaki gönderiyi hemen yayınla"},
    {"command": "durdur", "description": "Acil Durdurma (Kill Switch)"},
    {"command": "baslat", "description": "Otopilotu yeniden başlat"},
    {"command": "yardim", "description": "Tüm komutlar ve kullanım kılavuzu"},
]

TR_MONTH_NUMS: Dict[str, int] = {
    "ocak": 1,
    "şubat": 2,
    "subat": 2,
    "mart": 3,
    "nisan": 4,
    "mayıs": 5,
    "mayis": 5,
    "haziran": 6,
    "temmuz": 7,
    "ağustos": 8,
    "agustos": 8,
    "eylül": 9,
    "eylul": 9,
    "ekim": 10,
    "kasım": 11,
    "kasim": 11,
    "aralık": 12,
    "aralik": 12,
}


def _tg_creds() -> Tuple[str, str]:
    bot = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
    admin = (os.getenv("TELEGRAM_ADMIN_CHAT_ID") or get_system_setting("TELEGRAM_ADMIN_CHAT_ID") or "").strip()
    return bot, admin


def _safe_err(ex: Exception, bot_token: str = "") -> str:
    msg = str(ex)
    if bot_token:
        msg = msg.replace(bot_token, "***")
    msg = re.sub(r"bot[0-9]+:[A-Za-z0-9_-]+", "bot***", msg)
    return msg[:220]


def _set_system_setting(key: str, value: str) -> None:
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO public.system_settings (key, value) VALUES (:k, :v) "
                    "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value"
                ),
                {"k": key, "v": value},
            )
    except Exception:
        pass


def _tg_send(
    chat_id: str,
    text_html: str,
    buttons: Optional[List[List[Dict[str, str]]]] = None,
    disable_preview: bool = True,
) -> bool:
    bot, _ = _tg_creds()
    if not bot or not chat_id:
        return False
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": text_html[:4090],
        "parse_mode": "HTML",
        "disable_web_page_preview": disable_preview,
    }
    if buttons:
        payload["reply_markup"] = json.dumps({"inline_keyboard": buttons}, ensure_ascii=False)
    try:
        r = requests.post(f"https://api.telegram.org/bot{bot}/sendMessage", data=payload, timeout=20)
        return r.status_code == 200 and bool(r.json().get("ok"))
    except Exception as ex:
        print(f"⚠️ Telegram mesaj hatası: {_safe_err(ex, bot)}")
        return False


def _tg_answer_callback(cb_id: str, msg: str) -> None:
    bot, _ = _tg_creds()
    if not bot or not cb_id:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{bot}/answerCallbackQuery",
            data={"callback_query_id": cb_id, "text": msg[:180], "show_alert": False},
            timeout=10,
        )
    except Exception:
        pass


def register_bot_commands(force: bool = False) -> bool:
    """
    Telegram native "/" komut menüsünü POST /setMyCommands ile kaydeder.
    force=False olduğunda günde en fazla 1 kez (24 saat throttle) çalışır.
    """
    bot, _ = _tg_creds()
    if not bot:
        print("⚠️ Telegram bot token eksik, komut menüsü kaydedilemedi.")
        return False

    now_utc = datetime.now(timezone.utc)
    if not force:
        last_str = (get_system_setting("TELEGRAM_BOT_COMMANDS_REGISTERED_AT") or "").strip()
        if last_str:
            try:
                last_dt = datetime.fromisoformat(last_str.replace("Z", "+00:00"))
                if last_dt.tzinfo is None:
                    last_dt = last_dt.replace(tzinfo=timezone.utc)
                if (now_utc - last_dt) < timedelta(hours=24):
                    return True
            except Exception:
                pass

    try:
        r = requests.post(
            f"https://api.telegram.org/bot{bot}/setMyCommands",
            json={"commands": BOT_COMMANDS},
            timeout=15,
        )
        ok = r.status_code == 200 and bool(r.json().get("ok"))
        if ok:
            _set_system_setting("TELEGRAM_BOT_COMMANDS_REGISTERED_AT", now_utc.isoformat())
            print(f"✅ Telegram komut menüsü kaydedildi ({len(BOT_COMMANDS)} komut).")
        else:
            print(f"⚠️ Telegram setMyCommands uyarısı: HTTP {r.status_code}")
        return ok
    except Exception as ex:
        print(f"⚠️ Telegram setMyCommands hatası: {_safe_err(ex, bot)}")
        return False


def send_post_publish_story_kit(
    queue_id: int,
    title: str,
    portal_link: str,
    channel_results: Dict[str, Any],
) -> bool:
    """Yayın sonrası Admin sohbetine tek dokunuşla kopyalanabilir Story Link Kiti yollar."""
    bot, admin_chat = _tg_creds()
    if not bot or not admin_chat:
        return False

    badges: List[str] = []
    label_map = [
        ("instagram", "IG"),
        ("instagram_reels", "REELS"),
        ("youtube_shorts", "YT"),
        ("facebook", "FB"),
        ("threads", "TH"),
        ("telegram", "TG"),
    ]
    for key, short in label_map:
        if key in channel_results:
            ok = bool(channel_results[key].get("ok"))
            badges.append(f"{short} {'✅' if ok else '❌'}")

    status_line = "  |  ".join(badges) or "Yayınlandı"
    safe_title = html.escape(title[:90])
    safe_link = html.escape(portal_link)
    msg = (
        f"🚀 <b>Yayın Tamamlandı (#{queue_id})</b>\n"
        f"🏛 <b>{safe_title}</b>\n"
        f"📡 {status_line}\n\n"
        f"📲 <b>Instagram Story Link Sticker Kiti</b>\n"
        f"<i>(Tek dokunuşla kopyalayıp Hikayeye yapıştırın):</i>\n"
        f"🔗 Link:\n<code>{safe_link}</code>\n\n"
        f"🏷️ Önerilen Sticker Yazısı:\n<code>RESMİ KILAVUZ &amp; BAŞVURU 🔗</code>"
    )
    buttons = [
        [
            {"text": "🌐 İlanı Sitede Aç", "url": portal_link},
            {"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"},
        ]
    ]
    yt_res = channel_results.get("youtube_shorts") or {}
    yt_url = str(yt_res.get("url") or "").strip()
    if yt_res.get("ok") and yt_url:
        buttons.append([{"text": "▶️ YouTube Shorts", "url": yt_url}])
    return _tg_send(admin_chat, msg, buttons=buttons, disable_preview=True)


def _fetch_recent_seen_sources(days: int = 365) -> Tuple[set, set]:
    """
    Paylaşılmış veya onay/durak kuyruğunda bekleyen (published, approved, pending_approval, paused)
    TÜM ilan ve haberleri kalıcı olarak döner (14 gün sınırı yok; paylaşılan asla tekrar önerilmez).
    """
    seen_ids = set()
    seen_fingerprints = set()
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT source_type, source_id, title, subtitle FROM public.social_publish_queue "
                    "WHERE status IN ('published', 'approved', 'pending_approval', 'paused')"
                )
            ).fetchall()
            for r in rows:
                st = str(r[0] or "").strip().lower()
                sid = str(r[1] or "").strip()
                if st and sid:
                    seen_ids.add((st, sid))
                ttl = re.sub(r"[^a-z0-9çğıöşü]", "", tr_lower(r[2] or ""))[:40]
                sub = re.sub(r"[^a-z0-9çğıöşü]", "", tr_lower(r[3] or ""))[:32]
                if len(ttl) >= 8 and len(sub) >= 4:
                    seen_fingerprints.add((st, ttl, sub))
    except Exception:
        pass
    return seen_ids, seen_fingerprints


def _parse_deadline_date(job: Dict[str, Any]) -> Optional[date]:
    raw_iso = str(job.get("application_end_date") or "").strip()
    if raw_iso:
        m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", raw_iso)
        if m_iso:
            try:
                return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
            except ValueError:
                pass

    raw_str = str(job.get("end_date_str") or "").strip()
    if raw_str:
        m_dmy = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b", raw_str)
        if m_dmy:
            try:
                return date(int(m_dmy.group(3)), int(m_dmy.group(2)), int(m_dmy.group(1)))
            except ValueError:
                pass

        low = tr_lower(raw_str)
        m_tr = re.search(r"\b(\d{1,2})\s+([a-zçğıöşü]+)\s+(\d{4})\b", low)
        if m_tr:
            month_num = TR_MONTH_NUMS.get(m_tr.group(2))
            if month_num:
                try:
                    return date(int(m_tr.group(3)), month_num, int(m_tr.group(1)))
                except ValueError:
                    pass
    return None


def _format_deadline_countdown(job: Dict[str, Any], today_tsi: date) -> Tuple[Optional[int], str]:
    dl_date = _parse_deadline_date(job)
    raw_end = str(job.get("end_date_str") or "").strip()
    clean_end = raw_end if (raw_end and "belirtil" not in tr_lower(raw_end)) else ""

    if dl_date is not None:
        days_left = (dl_date - today_tsi).days
        if days_left < 0:
            return days_left, "Süresi Doldu"
        if days_left == 0:
            return 0, "🔥 Son Gün! (Bugün)"
        if days_left == 1:
            return 1, "⏳ 1 gün kaldı! (Yarın Son)"
        if clean_end:
            return days_left, f"⏳ {days_left} gün kaldı! ({clean_end})"
        return days_left, f"⏳ {days_left} gün kaldı!"

    if not clean_end or "kılavuz" in tr_lower(clean_end):
        return None, "🗓 Başvuru Takvimi: Resmi Kılavuzda"
    return None, f"🗓 Son Başvuru: {clean_end}"


def _format_kpss_badge(job: Dict[str, Any]) -> str:
    if job.get("inferred_is_kpss_free"):
        return "KPSS Şartsız"
    raw_k = str(job.get("kpss_requirement") or "").strip()
    if raw_k and "belirtil" not in tr_lower(raw_k):
        return raw_k[:34]
    min_k = job.get("inferred_min_kpss")
    if min_k:
        try:
            f_val = float(min_k)
            val_s = str(int(f_val)) if f_val.is_integer() else f"{f_val:.1f}"
        except Exception:
            val_s = str(min_k)
        return f"KPSS {val_s}+"
    return "Resmi Kılavuzda"


def _format_quota_label(job: Dict[str, Any]) -> str:
    if not SHOW_QUOTA_IN_SOCIAL_CARDS:
        cat = str(job.get("category") or "").strip()
        if cat:
            return cat[:28]
        return "Resmî Personel Alımı"
    q = int(job.get("total_positions") or 0)
    if q > 0:
        return f"{q:,}".replace(",", ".") + " Kişi"
    q_disp = str(job.get("quota_display") or "").strip()
    if q_disp and "belirtil" not in tr_lower(q_disp):
        return q_disp[:28]
    return "Personel Alımı"


def _compute_item_score_and_theme(item: Dict[str, Any], item_type: str) -> Tuple[int, str]:
    theme_label = "Kamu Resmi"
    try:
        if item_type == "news":
            _, _, theme_label = match_stock_theme(
                institution=str(item.get("institution") or ""),
                title=str(item.get("headline") or item.get("title") or ""),
                category=str(item.get("category_label") or item.get("category") or ""),
                item_type="news",
                seed=int(item.get("id") or 2),
            )
        else:
            _, _, theme_label = match_stock_theme(
                institution=str(item.get("institution") or ""),
                title=str(item.get("title") or ""),
                position=str(item.get("position") or item.get("title") or ""),
                category=str(item.get("category") or ""),
                item_type="job",
                seed=int(item.get("id") or 2),
            )
    except Exception:
        theme_label = "Kamu Resmi"

    algo_score = 85
    try:
        bundle = select_best_template_and_payload(item, item_type=item_type)
        algo_score = int((bundle.get("algo") or {}).get("score") or 85)
        lbl = str((bundle.get("payload") or {}).get("photo_theme_label") or "").strip()
        if lbl:
            theme_label = lbl
    except Exception:
        pass
    return algo_score, theme_label


def _load_top_job_candidates(limit: int = 5) -> List[Dict[str, Any]]:
    jobs_p = ROOT_DIR / "website" / "data" / "jobs.json"
    jobs = json.loads(jobs_p.read_text(encoding="utf-8")).get("jobs", []) if jobs_p.exists() else []
    seen_ids, seen_fingerprints = _fetch_recent_seen_sources()
    today_tsi = datetime.now(TSI_TZ).date()

    open_jobs: List[Dict[str, Any]] = []
    for j in jobs:
        if j.get("is_cancellation") or j.get("status") == "SÜRESİ DOLDU":
            continue
        jid_str = str(j.get("id") or "")
        if ("job", jid_str) in seen_ids:
            continue
        inst_norm = re.sub(r"[^a-z0-9çğıöşü]", "", tr_lower(j.get("institution") or ""))[:40]
        quota_n = int(j.get("total_positions") or 0) if SHOW_QUOTA_IN_SOCIAL_CARDS else 0
        sub_cand = f"{quota_n} personel alımı" if (SHOW_QUOTA_IN_SOCIAL_CARDS and quota_n > 0) else str(j.get("position") or j.get("title") or "")
        sub_norm = re.sub(r"[^a-z0-9çğıöşü]", "", tr_lower(sub_cand))[:32]
        if inst_norm and sub_norm and ("job", inst_norm, sub_norm) in seen_fingerprints:
            continue
        days_left, _ = _format_deadline_countdown(j, today_tsi)
        if days_left is not None and days_left < 0:
            continue
        open_jobs.append(j)

    def _job_rank(j: Dict[str, Any]) -> Tuple[int, float, int]:
        quota = int(j.get("total_positions") or 0)
        kpss_free = 1 if j.get("inferred_is_kpss_free") else 0
        ts = 0.0
        age_days = 30
        raw_created = str(j.get("created_at") or j.get("sort_timestamp") or "").strip()
        if raw_created:
            try:
                dt_c = datetime.fromisoformat(raw_created.replace("Z", "+00:00"))
                ts = dt_c.timestamp()
                age_days = max(0, (today_tsi - dt_c.date()).days)
            except Exception:
                pass
        # Tazelik öncelikli puanlama: yeni eklenen ilanlar eski yüksek kontenjanlıların önünde gelsin
        fresh_bonus = 4000 if age_days <= 3 else (2500 if age_days <= 7 else (1000 if age_days <= 14 else 0))
        score = fresh_bonus + min(quota, 1500) + (300 if kpss_free else 0)
        return (score, ts, int(j.get("id") or 0))

    open_jobs.sort(key=_job_rank, reverse=True)
    picks: List[Dict[str, Any]] = []
    for j in open_jobs[:limit]:
        days_left, deadline_lbl = _format_deadline_countdown(j, today_tsi)
        start_iso = str(j.get("application_start_date") or "").strip()[:10]
        if len(start_iso) == 10 and start_iso > today_tsi.isoformat():
            st_lbl = str(j.get("start_date_str") or start_iso).strip()
            deadline_lbl = f"🕒 Başlangıç: {st_lbl} • {deadline_lbl}"
        quota_lbl = _format_quota_label(j)
        kpss_lbl = _format_kpss_badge(j)
        algo_score, theme_label = _compute_item_score_and_theme(j, item_type="job")
        inst = str(j.get("institution") or "Kamu Kurumu").strip()
        picks.append({
            "type": "job",
            "id": str(j.get("id")),
            "institution": inst,
            "quota": quota_lbl,
            "kpss": kpss_lbl,
            "deadline": deadline_lbl,
            "days_left": days_left,
            "theme": theme_label,
            "score": algo_score,
            "title": f"{inst} — {quota_lbl}",
            "raw": j,
        })
    return picks


def _load_top_news_candidates(limit: int = 5) -> List[Dict[str, Any]]:
    news_p = ROOT_DIR / "website" / "data" / "editorial_news.json"
    articles = json.loads(news_p.read_text(encoding="utf-8")).get("articles", []) if news_p.exists() else []
    seen_ids, _ = _fetch_recent_seen_sources()

    picks: List[Dict[str, Any]] = []
    for a in articles:
        slug = str(a.get("slug") or "").strip()
        aid = str(a.get("id") or "").strip()
        canonical_id = slug or aid
        if not canonical_id:
            continue
        if ("news", canonical_id) in seen_ids or (aid and ("news", aid) in seen_ids) or (aid and ("raw_news", aid) in seen_ids):
            continue

        headline = str(a.get("headline") or a.get("title") or "Resmi Kamu Gündemi").strip()
        pub_date = str(a.get("publish_date_formatted") or "").strip()
        if not pub_date:
            raw_pub = str(a.get("publish_date") or "").strip()
            pub_date = raw_pub[:10] if len(raw_pub) >= 10 else "Güncel"
        from modules.content_hygiene import sanitize_public_source
        pub_sn, pub_inst, _ = sanitize_public_source(
            source_name=str(a.get("source_name") or "").strip(),
            institution=str(a.get("institution") or "").strip(),
            source_url=str(a.get("source_url") or "").strip(),
            title=headline,
        )
        source_lbl = pub_inst or pub_sn or "Kamu Gündemi"

        algo_score, theme_label = _compute_item_score_and_theme(a, item_type="news")
        cb_id = aid if aid else canonical_id[:45]
        picks.append({
            "type": "news",
            "id": canonical_id,
            "cb_id": cb_id,
            "title": headline,
            "pub_date": pub_date,
            "source": source_lbl[:55],
            "theme": theme_label,
            "score": algo_score,
            "raw": a,
        })
        if len(picks) >= limit:
            break
    return picks


def send_daily_recommendations(chat_id: Optional[str] = None) -> int:
    """Günün en yüksek etkileşim potansiyelli 5 açık ilan önerisini zengin metrikler ve tek tık butonlarla gönderir."""
    bot, admin_chat = _tg_creds()
    target = (chat_id or admin_chat or "").strip()
    if not bot or not target:
        print("⚠️ Telegram bot token veya admin chat ID eksik.")
        return 0

    register_bot_commands(force=False)

    picks = _load_top_job_candidates(limit=5)
    if not picks:
        _tg_send(
            target,
            "ℹ️ Bugün için kuyruğa alınmamış yeni açık ilan önerisi bulunamadı. "
            "Resmi haber önerileri için <code>/haber</code> yazabilirsiniz.",
            buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
        )
        return 0

    now_tsi = datetime.now(TSI_TZ)
    header = (
        f"✨ <b>Günün En İyi 5 İlan Önerisi ({now_tsi.strftime('%d.%m.%Y')})</b>\n"
        f"<i>V1 Master kapak + otomatik stok arka planıyla tek tıkla Stüdyoda açın veya onaylı kuyruğa alın:</i>\n"
    )
    lines: List[str] = [header]
    buttons: List[List[Dict[str, str]]] = []

    for idx, p in enumerate(picks, start=1):
        safe_title = html.escape(p["title"][:84])
        safe_dl = html.escape(p["deadline"][:48])
        safe_kpss = html.escape(p["kpss"][:32])
        safe_quota = html.escape(p["quota"][:24])
        safe_theme = html.escape(p["theme"][:28])
        lines.append(
            f"<b>{idx}. 📢 {safe_title}</b>\n"
            f"   ├ {safe_dl}\n"
            f"   ├ 👥 {safe_quota} • 📋 {safe_kpss}\n"
            f"   └ 🎨 Tema: <i>{safe_theme}</i> • 📊 Skor: <b>{p['score']}/100</b>"
        )
        pick_param = f"job:{p['id']}"
        patron_url = f"{PATRON_BASE_URL}?tab=social&pick={pick_param}"
        short_inst = p["institution"][:22]
        buttons.append([
            {"text": f"🚀 {idx}. Panelde Aç: {short_inst}", "url": patron_url},
            {"text": f"⚡ {idx}. Kuyruğa Al", "callback_data": f"kpr_enq:job:{p['id']}"[:64]},
        ])

    buttons.append([
        {"text": "🎛️ Tüm Stüdyoyu Aç", "url": f"{PATRON_BASE_URL}?tab=social"},
        {"text": "🌐 Canlı Site", "url": "https://kamupersonelrehberiniz.me/"},
    ])
    ok = _tg_send(target, "\n\n".join(lines), buttons=buttons, disable_preview=True)
    print(f"{'✅' if ok else '❌'} Telegram günlük ilan öneri özeti gönderildi ({len(picks)} öneri).")
    return len(picks) if ok else 0


def send_news_recommendations(chat_id: Optional[str] = None) -> int:
    """Henüz paylaşılmamış öne çıkan 5 son dakika resmi haberini tema ve tek tık butonlarla gönderir."""
    bot, admin_chat = _tg_creds()
    target = (chat_id or admin_chat or "").strip()
    if not bot or not target:
        print("⚠️ Telegram bot token veya admin chat ID eksik.")
        return 0

    picks = _load_top_news_candidates(limit=5)
    if not picks:
        _tg_send(
            target,
            "ℹ️ Şu an kuyruğa alınmamış yeni resmi haber önerisi bulunamadı. "
            "Açık ilanlar için <code>/oner</code> yazabilirsiniz.",
            buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
        )
        return 0

    now_tsi = datetime.now(TSI_TZ)
    header = (
        f"🚨 <b>Son Dakika Resmi Haber Önerileri ({now_tsi.strftime('%d.%m.%Y')})</b>\n"
        f"<i>Henüz paylaşılmamış en güncel 5 resmi bülten — tek tıkla Stüdyoda açın veya onaylı kuyruğa alın:</i>\n"
    )
    lines: List[str] = [header]
    buttons: List[List[Dict[str, str]]] = []

    for idx, p in enumerate(picks, start=1):
        safe_title = html.escape(p["title"][:92])
        safe_date = html.escape(p["pub_date"][:28])
        safe_src = html.escape(p["source"][:44])
        safe_theme = html.escape(p["theme"][:28])
        lines.append(
            f"<b>{idx}. 📰 {safe_title}</b>\n"
            f"   ├ 🗓 {safe_date} • 🏛 {safe_src}\n"
            f"   └ 🎨 Tema: <i>{safe_theme}</i> • 📊 Skor: <b>{p['score']}/100</b>"
        )
        patron_url = f"{PATRON_BASE_URL}?tab=social&pick=news:{p['id']}"
        buttons.append([
            {"text": f"🚀 {idx}. Panelde Aç", "url": patron_url},
            {"text": f"⚡ {idx}. Kuyruğa Al", "callback_data": f"kpr_enq:news:{p['cb_id']}"[:64]},
        ])

    buttons.append([
        {"text": "🎛️ Tüm Stüdyoyu Aç", "url": f"{PATRON_BASE_URL}?tab=social"},
        {"text": "📰 Haberler Sayfası", "url": "https://kamupersonelrehberiniz.me/haberler/"},
    ])
    ok = _tg_send(target, "\n\n".join(lines), buttons=buttons, disable_preview=True)
    print(f"{'✅' if ok else '❌'} Telegram haber öneri özeti gönderildi ({len(picks)} öneri).")
    return len(picks) if ok else 0


def _enqueue_from_telegram(stype: str, sid: str) -> Tuple[bool, str, Optional[int], str]:
    """Telegram callback ile seçilen ilan/haberi hemen 'approved' olarak social_publish_queue'ya ekler."""
    jobs_p = ROOT_DIR / "website" / "data" / "jobs.json"
    news_p = ROOT_DIR / "website" / "data" / "editorial_news.json"
    item = None
    canonical_sid = sid

    if stype == "job" and jobs_p.exists():
        jobs = json.loads(jobs_p.read_text(encoding="utf-8")).get("jobs", [])
        item = next((j for j in jobs if str(j.get("id")) == sid), None)
        if item:
            canonical_sid = str(item.get("id"))
    elif stype == "news" and news_p.exists():
        arts = json.loads(news_p.read_text(encoding="utf-8")).get("articles", [])
        item = next(
            (a for a in arts if str(a.get("slug") or "") == sid or str(a.get("id") or "") == sid),
            None,
        )
        if not item and sid:
            item = next((a for a in arts if str(a.get("slug") or "").startswith(sid)), None)
        if item:
            canonical_sid = str(item.get("slug") or item.get("id") or sid)

    if not item:
        return False, "Kayıt güncel JSON listesinde bulunamadı.", None, canonical_sid

    res = select_best_template_and_payload(item, item_type=("news" if stype == "news" else "job"))
    payload = dict(res["payload"])
    payload.pop("photo_data_uri", None)
    payload.pop("logo_data_uri", None)
    now_utc = datetime.now(timezone.utc)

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
                    :title, :sub, CAST(:pjson AS jsonb), :cap, '',
                    :score, 'approved', :now_u, :now_u, :now_u
                )
                RETURNING id
            """),
            {
                "stype": stype,
                "sid": canonical_sid,
                "tpl": res["template_type"],
                "islug": res["brand"]["slug"],
                "title": payload.get("headline") or "Kamu Duyurusu",
                "sub": payload.get("subheadline") or "",
                "pjson": json.dumps(payload, ensure_ascii=False),
                "cap": res["caption"],
                "score": int(res["algo"].get("score") or 85),
                "now_u": now_utc,
            },
        ).scalar()
    qid_int = int(qid)
    headline_short = str(payload.get("headline") or "Kamu Duyurusu")[:50]
    return True, f"#{qid_int} onaylı kuyruğa eklendi ({headline_short}).", qid_int, canonical_sid


def _update_queue_status(qid: int, new_status: str) -> Tuple[bool, str]:
    now_utc = datetime.now(timezone.utc)
    try:
        with engine.begin() as conn:
            if new_status == "approved":
                row = conn.execute(
                    text(
                        "UPDATE public.social_publish_queue "
                        "SET status = 'approved', auto_publish_at = :now_u, updated_at = :now_u "
                        "WHERE id = :id AND status <> 'published' "
                        "RETURNING id, title"
                    ),
                    {"id": qid, "now_u": now_utc},
                ).first()
            else:
                row = conn.execute(
                    text(
                        "UPDATE public.social_publish_queue "
                        "SET status = :st, updated_at = :now_u "
                        "WHERE id = :id AND status <> 'published' "
                        "RETURNING id, title"
                    ),
                    {"id": qid, "st": new_status, "now_u": now_utc},
                ).first()
        if not row:
            return False, f"#{qid} bulunamadı veya zaten yayınlanmış."
        return True, str(row[1] or f"Kayıt #{qid}")[:65]
    except Exception as ex:
        return False, f"Veritabanı hatası: {_safe_err(ex)}"


def _publish_queue_item(chat_id: str, qid: int) -> bool:
    """Belirli bir kuyruk kaydını publish_due_posts(queue_id=qid, force=True) ile hemen yayınlar."""
    try:
        from modules.social_studio_agent import publish_due_posts

        ok = bool(publish_due_posts(queue_id=qid, force=True))
    except Exception as ex:
        _tg_send(
            chat_id,
            f"❌ <b>Yayın Hatası (#{qid})</b>\n<code>{html.escape(_safe_err(ex))}</code>",
            buttons=[[{"text": "🎛️ Patron Panelinde İncele", "url": f"{PATRON_BASE_URL}?tab=social"}]],
        )
        return False

    st = ""
    err_msg = ""
    title = f"Kayıt #{qid}"
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT status, error_message, title FROM public.social_publish_queue WHERE id = :id"
                ),
                {"id": qid},
            ).first()
            if row:
                st = str(row[0] or "")
                err_msg = str(row[1] or "")
                title = str(row[2] or title)
    except Exception:
        pass

    safe_title = html.escape(title[:70])
    if ok:
        _tg_send(
            chat_id,
            f"✅ <b>Yayın Başarıyla Tamamlandı (#{qid})</b>\n"
            f"🏛 {safe_title}\n"
            f"<i>Durum: {html.escape(st or 'published')}</i>",
            buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
        )
        return True

    reason = err_msg or f"Kayıt yayınlanamadı (durum: {st or 'bilinmiyor'})."
    _tg_send(
        chat_id,
        f"⚠️ <b>Yayın Gerçekleştirilemedi (#{qid})</b>\n"
        f"🏛 {safe_title}\n"
        f"📌 Detay: <code>{html.escape(reason[:240])}</code>",
        buttons=[[{"text": "🎛️ Patron Panelinde Kontrol Et", "url": f"{PATRON_BASE_URL}?tab=social"}]],
    )
    return False


def _handle_publish_command(chat_id: str, raw_text: str) -> None:
    """/yayinla [opsiyonel_id] komutunu işler."""
    parts = raw_text.strip().split()
    explicit_qid: Optional[int] = None
    if len(parts) >= 2 and parts[1].lstrip("#").isdigit():
        explicit_qid = int(parts[1].lstrip("#"))

    if explicit_qid:
        _tg_send(chat_id, f"🚀 <b>#{explicit_qid}</b> yayına alınıyor, lütfen bekleyin...")
        _publish_queue_item(chat_id, explicit_qid)
        return

    try:
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT id, title FROM public.social_publish_queue "
                    "WHERE status = 'approved' ORDER BY id DESC LIMIT 1"
                )
            ).first()
    except Exception as ex:
        _tg_send(chat_id, f"⚠️ Onaylı kuyruk sorgulanamadı: <code>{html.escape(_safe_err(ex))}</code>")
        return

    if not row:
        _tg_send(
            chat_id,
            "📭 <b>Yayına hazır onaylı gönderi bulunamadı.</b>\n"
            "• Yeni ilan seçmek için: <code>/oner</code> veya <code>/haber</code>\n"
            "• Bekleyen kayıtları onaylamak için: <code>/kuyruk</code>",
            buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
        )
        return

    qid = int(row[0])
    title = html.escape(str(row[1] or "")[:70])
    _tg_send(chat_id, f"🚀 <b>#{qid}</b> ({title}) aktif kanallara yayınlanıyor...")
    _publish_queue_item(chat_id, qid)


def _handle_emergency_stop(chat_id: str) -> None:
    """/durdur — Acil Durdurma (Kill Switch) devreye alır ve bekleyen/onaylı kuyruğu duraklatır."""
    now_utc = datetime.now(timezone.utc)
    paused_count = 0
    try:
        with engine.begin() as conn:
            existing = conn.execute(
                text("SELECT value FROM public.site_feature_flags WHERE key = 'social_studio'")
            ).scalar()
            cfg: Dict[str, Any] = dict(existing) if isinstance(existing, dict) else {}
            cfg["emergency_stopped"] = True
            cfg["enabled"] = False
            cfg["pause_reason"] = "Telegram /durdur Acil Durdurma (Kill Switch)"

            conn.execute(
                text(
                    "INSERT INTO public.site_feature_flags (key, value, updated_at) "
                    "VALUES ('social_studio', CAST(:val AS jsonb), :now_u) "
                    "ON CONFLICT (key) DO UPDATE SET value = CAST(:val AS jsonb), updated_at = :now_u"
                ),
                {"val": json.dumps(cfg, ensure_ascii=False), "now_u": now_utc},
            )
            conn.execute(
                text(
                    "INSERT INTO public.system_settings (key, value) "
                    "VALUES ('SOCIAL_AUTOPILOT_EMERGENCY_STOP', 'true') "
                    "ON CONFLICT (key) DO UPDATE SET value = 'true'"
                )
            )
            res = conn.execute(
                text(
                    "UPDATE public.social_publish_queue "
                    "SET status = 'paused', updated_at = :now_u "
                    "WHERE status IN ('pending_approval', 'approved')"
                ),
                {"now_u": now_utc},
            )
            paused_count = int(res.rowcount or 0)
    except Exception as ex:
        _tg_send(chat_id, f"⚠️ Acil durdurma uygulanamadı: <code>{html.escape(_safe_err(ex))}</code>")
        return

    _tg_send(
        chat_id,
        "🛑 <b>ACİL DURDURMA DEVREDE!</b>\n\n"
        "• <code>emergency_stopped = true</code> ve <code>enabled = false</code> olarak kilitlendi.\n"
        f"• Duraklatılan kuyruk kaydı: <b>{paused_count}</b>\n"
        "• Tüm otomatik hazırlık ve yayın akışları durduruldu.\n\n"
        "▶️ Yeniden devreye almak için <code>/baslat</code> yazabilirsiniz.",
        buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
    )


def _handle_resume_autopilot(chat_id: str) -> None:
    """/baslat — Acil Durdurma kilidini kaldırır ve otopilotu yeniden aktif eder."""
    now_utc = datetime.now(timezone.utc)
    mode = "hybrid_30m"
    try:
        with engine.begin() as conn:
            existing = conn.execute(
                text("SELECT value FROM public.site_feature_flags WHERE key = 'social_studio'")
            ).scalar()
            cfg: Dict[str, Any] = dict(existing) if isinstance(existing, dict) else {}
            cfg["emergency_stopped"] = False
            cfg["enabled"] = True
            cfg.pop("pause_reason", None)
            mode = str(cfg.get("mode") or "hybrid_30m")

            conn.execute(
                text(
                    "INSERT INTO public.site_feature_flags (key, value, updated_at) "
                    "VALUES ('social_studio', CAST(:val AS jsonb), :now_u) "
                    "ON CONFLICT (key) DO UPDATE SET value = CAST(:val AS jsonb), updated_at = :now_u"
                ),
                {"val": json.dumps(cfg, ensure_ascii=False), "now_u": now_utc},
            )
            conn.execute(
                text(
                    "INSERT INTO public.system_settings (key, value) "
                    "VALUES ('SOCIAL_AUTOPILOT_EMERGENCY_STOP', 'false') "
                    "ON CONFLICT (key) DO UPDATE SET value = 'false'"
                )
            )
    except Exception as ex:
        _tg_send(chat_id, f"⚠️ Otopilot başlatılamadı: <code>{html.escape(_safe_err(ex))}</code>")
        return

    _tg_send(
        chat_id,
        "🟢 <b>OTOPİLOT YENİDEN BAŞLATILDI!</b>\n\n"
        "• Acil Durdurma kilidi kaldırıldı (<code>emergency_stopped = false</code>).\n"
        f"• Otopilot durumu: <b>AKTİF</b> (mod: <code>{html.escape(mode)}</code>)\n"
        "• Canlı özet için <code>/durum</code>, kuyruk için <code>/kuyruk</code> yazabilirsiniz.",
        buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
    )


def _send_help_card(chat_id: str) -> None:
    """/yardim — Executive Komuta Merkezi komut kılavuzu."""
    msg = (
        "🧭 <b>Kamu Personel Rehberi — Patron Komuta Merkezi</b>\n"
        "<i>Tüm sosyal medya otopilotu ve kuyruk yönetimini doğrudan Telegram'dan kontrol edin:</i>\n\n"
        "📢 <code>/oner</code> — Günün en iyi 5 ilan paylaşım önerisi (geri sayım + skor)\n"
        "📰 <code>/haber</code> — Öne çıkan 5 son dakika resmi haber önerisi\n"
        "📋 <code>/kuyruk</code> — Bekleyen/onaylı kuyruğu görüntüle, onayla, duraklat veya yayınla\n"
        "🚀 <code>/yayinla</code> — Onaylı en güncel gönderiyi hemen yayınla (<code>/yayinla ID</code>)\n"
        "📊 <code>/durum</code> — Canlı otopilot, aktif kanallar ve ilan özeti\n"
        "🛑 <code>/durdur</code> — Acil Durdurma (Kill Switch + kuyruğu duraklat)\n"
        "🟢 <code>/baslat</code> — Acil durdurmayı kaldır ve otopilotu başlat\n"
        "ℹ️ <code>/yardim</code> — Bu komut referans kartını gösterir"
    )
    buttons = [
        [
            {"text": "🎛️ Patron Panelini Aç", "url": f"{PATRON_BASE_URL}?tab=social"},
            {"text": "🌐 Canlı Site", "url": "https://kamupersonelrehberiniz.me/"},
        ]
    ]
    _tg_send(chat_id, msg, buttons=buttons, disable_preview=True)


def _send_status_summary(chat_id: str) -> None:
    try:
        with engine.connect() as conn:
            counts = dict(
                conn.execute(
                    text("SELECT status, count(*) FROM public.social_publish_queue GROUP BY status")
                ).fetchall()
            )
            cfg = conn.execute(
                text("SELECT value FROM public.site_feature_flags WHERE key='social_studio'")
            ).scalar() or {}
            open_jobs = conn.execute(
                text("SELECT count(*) FROM public.job_announcements WHERE application_end_date IS NULL OR application_end_date >= CURRENT_DATE")
            ).scalar() or 0
    except Exception as ex:
        _tg_send(chat_id, f"⚠️ Durum sorgulanamadı: {html.escape(_safe_err(ex)[:160])}")
        return

    ch = []
    if cfg.get("instagram_publish", True) is not False:
        ch.append("IG Feed")
    if cfg.get("instagram_reels_publish"):
        ch.append(f"Reels ({cfg.get('reels_duration_seconds', 12)}s)")
    if cfg.get("facebook_publish"):
        ch.append("Facebook")
    if cfg.get("threads_publish"):
        ch.append("Threads")
    if cfg.get("telegram_channel_publish", True) is not False:
        ch.append("Telegram")

    kill_env = str(get_system_setting("SOCIAL_AUTOPILOT_EMERGENCY_STOP", "false") or "").strip().lower() == "true"
    if cfg.get("emergency_stopped") or kill_env:
        autopilot_lbl = "🛑 ACİL DURDURMA"
    elif cfg.get("enabled"):
        autopilot_lbl = "🟢 AKTİF"
    else:
        autopilot_lbl = "🟡 MANUEL / DURAK"

    paused_cnt = counts.get("paused", 0)
    paused_part = f" | Durak: <b>{paused_cnt}</b>" if paused_cnt else ""

    msg = (
        f"📊 <b>Kamu Personel Rehberi — Canlı Durum</b>\n\n"
        f"• Otopilot: <b>{autopilot_lbl}</b> ({html.escape(str(cfg.get('mode', 'manual_only')))})\n"
        f"• Aktif Kanallar: <b>{html.escape(', '.join(ch) or 'Yok')}</b>\n"
        f"• Veritabanı İlan: <b>{open_jobs}</b>\n"
        f"• Kuyruk: Onaylı <b>{counts.get('approved', 0)}</b> | "
        f"Bekleyen <b>{counts.get('pending_approval', 0)}</b> | "
        f"Yayında <b>{counts.get('published', 0)}</b>{paused_part}\n\n"
        f"Komutlar: <code>/oner</code> • <code>/haber</code> • <code>/kuyruk</code> • <code>/yayinla</code> • <code>/durdur</code> • <code>/yardim</code>"
    )
    _tg_send(chat_id, msg, buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]])


def _send_queue_list(chat_id: str) -> None:
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT id, status, title, algo_score, source_type, source_id "
                    "FROM public.social_publish_queue "
                    "WHERE status IN ('approved', 'pending_approval') "
                    "ORDER BY id DESC LIMIT 5"
                )
            ).fetchall()
    except Exception as ex:
        _tg_send(chat_id, f"⚠️ Kuyruk okunamadı: {html.escape(_safe_err(ex)[:140])}")
        return

    if not rows:
        _tg_send(
            chat_id,
            "📭 Şu an onay bekleyen veya onaylı kuyruk kaydı yok.\n"
            "<code>/oner</code> veya <code>/haber</code> yazarak yeni paylaşım ekleyebilirsiniz.",
            buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
        )
        return

    lines = ["📋 <b>Aktif Paylaşım Kuyruğu (İlk 5 Kayıt)</b>\n<i>Doğrudan aşağıdaki butonlarla onaylayın, duraklatın, reddedin veya hemen yayınlayın:</i>\n"]
    buttons: List[List[Dict[str, str]]] = []

    for r in rows:
        qid = int(r[0])
        st = str(r[1] or "")
        title = html.escape(str(r[2] or "Kamu Duyurusu")[:62])
        score = int(r[3] or 85)
        st_lbl = "✅ Onaylı" if st == "approved" else "⏳ Onay Bekliyor"
        lines.append(f"{st_lbl} — <b>#{qid}</b> | 📊 <b>{score}/100</b>\n   └ {title}")

        if st == "pending_approval":
            buttons.append([
                {"text": f"✅ Onayla (#{qid})", "callback_data": f"kpr_app:{qid}"},
                {"text": f"❌ Reddet (#{qid})", "callback_data": f"kpr_rej:{qid}"},
                {"text": "🚀 Şimdi Yayınla", "callback_data": f"kpr_pub:{qid}"},
            ])
        else:
            buttons.append([
                {"text": f"🚀 Şimdi Yayınla (#{qid})", "callback_data": f"kpr_pub:{qid}"},
                {"text": "⏸️ Duraklat", "callback_data": f"kpr_pause:{qid}"},
                {"text": "❌ Reddet", "callback_data": f"kpr_rej:{qid}"},
            ])

    buttons.append([{"text": "🎛️ Patron Panelinde Yönet", "url": f"{PATRON_BASE_URL}?tab=social"}])
    _tg_send(chat_id, "\n\n".join(lines), buttons=buttons, disable_preview=True)


def _handle_callback_query(cb: Dict[str, Any], admin_chat: str) -> int:
    from_chat = str((cb.get("message") or {}).get("chat", {}).get("id") or "")
    if str(from_chat) != str(admin_chat):
        return 0

    cb_id = str(cb.get("id") or "")
    data = str(cb.get("data") or "").strip()
    if not data:
        return 0

    if data.startswith("kpr_enq:"):
        parts = data.split(":", 2)
        if len(parts) == 3:
            stype, sid = parts[1], parts[2]
            ok_e, msg_e, qid, canonical_sid = _enqueue_from_telegram(stype, sid)
            _tg_answer_callback(cb_id, msg_e)
            if ok_e and qid:
                pick_param = f"{stype}:{canonical_sid}"
                btns = [
                    [
                        {"text": f"🚀 Şimdi Yayınla (#{qid})", "callback_data": f"kpr_pub:{qid}"},
                        {"text": "🎛️ Panelde Özelleştir", "url": f"{PATRON_BASE_URL}?tab=social&pick={pick_param}"},
                    ]
                ]
                _tg_send(
                    admin_chat,
                    f"✅ {html.escape(msg_e)}\n<i>Tek dokunuşla şimdi yayınlayabilir veya Stüdyoda özelleştirebilirsiniz.</i>",
                    buttons=btns,
                )
            else:
                _tg_send(
                    admin_chat,
                    f"⚠️ {html.escape(msg_e)}",
                    buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]],
                )
            return 1
        return 0

    if data.startswith("kpr_app:"):
        raw_id = data.split(":", 1)[1].strip()
        if raw_id.isdigit():
            qid = int(raw_id)
            ok_u, info = _update_queue_status(qid, "approved")
            _tg_answer_callback(cb_id, f"#{qid} onaylandı!" if ok_u else info)
            if ok_u:
                _tg_send(
                    admin_chat,
                    f"✅ <b>#{qid} Onaylandı!</b>\n🏛 {html.escape(info)}\n<i>Hemen yayınlamak için aşağıdaki butona dokunabilirsiniz.</i>",
                    buttons=[
                        [
                            {"text": f"🚀 Şimdi Yayınla (#{qid})", "callback_data": f"kpr_pub:{qid}"},
                            {"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"},
                        ]
                    ],
                )
            else:
                _tg_send(admin_chat, f"⚠️ {html.escape(info)}")
            return 1
        return 0

    if data.startswith("kpr_pause:"):
        raw_id = data.split(":", 1)[1].strip()
        if raw_id.isdigit():
            qid = int(raw_id)
            ok_u, info = _update_queue_status(qid, "paused")
            _tg_answer_callback(cb_id, f"#{qid} duraklatıldı." if ok_u else info)
            if ok_u:
                _tg_send(
                    admin_chat,
                    f"⏸️ <b>#{qid} Duraklatıldı.</b>\n🏛 {html.escape(info)}",
                    buttons=[
                        [
                            {"text": f"✅ Tekrar Onayla (#{qid})", "callback_data": f"kpr_app:{qid}"},
                            {"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"},
                        ]
                    ],
                )
            else:
                _tg_send(admin_chat, f"⚠️ {html.escape(info)}")
            return 1
        return 0

    if data.startswith("kpr_rej:"):
        raw_id = data.split(":", 1)[1].strip()
        if raw_id.isdigit():
            qid = int(raw_id)
            ok_u, info = _update_queue_status(qid, "rejected")
            _tg_answer_callback(cb_id, f"#{qid} reddedildi." if ok_u else info)
            if ok_u:
                _tg_send(admin_chat, f"❌ <b>#{qid} Reddedildi ve Kuyruktan Çıkarıldı.</b>\n🏛 {html.escape(info)}")
            else:
                _tg_send(admin_chat, f"⚠️ {html.escape(info)}")
            return 1
        return 0

    if data.startswith("kpr_pub:"):
        raw_id = data.split(":", 1)[1].strip()
        if raw_id.isdigit():
            qid = int(raw_id)
            _tg_answer_callback(cb_id, f"🚀 #{qid} yayına alınıyor...")
            _tg_send(admin_chat, f"🚀 <b>#{qid}</b> aktif kanallara yayınlanıyor, lütfen bekleyin...")
            _publish_queue_item(admin_chat, qid)
            return 1
        return 0

    return 0


def process_admin_updates() -> int:
    """
    Yalnızca yetkili TELEGRAM_ADMIN_CHAT_ID'den gelen tüm komutları
    (/oner, /haber, /kuyruk, /durum, /yayinla, /durdur, /baslat, /yardim)
    ve etkileşimli callback butonlarını işler.
    """
    bot, admin_chat = _tg_creds()
    if not bot or not admin_chat:
        print("⚠️ Telegram bot token veya admin chat ID eksik.")
        return 0

    register_bot_commands(force=False)

    last_id_str = (get_system_setting("TELEGRAM_BOT_LAST_UPDATE_ID", "0") or "0").strip()
    offset = (int(last_id_str) + 1) if last_id_str.isdigit() and int(last_id_str) > 0 else 0

    try:
        r = requests.get(
            f"https://api.telegram.org/bot{bot}/getUpdates",
            params={"offset": offset, "limit": 25, "timeout": 1},
            timeout=15,
        )
        if r.status_code != 200 or not r.json().get("ok"):
            print(f"⚠️ Telegram getUpdates uyarısı: HTTP {r.status_code}")
            return 0
        updates = r.json().get("result") or []
    except Exception as ex:
        print(f"⚠️ Telegram poll hatası: {_safe_err(ex, bot)}")
        return 0

    if not updates:
        print("ℹ️ İşlenecek yeni Telegram admin komutu yok.")
        return 0

    max_uid = offset - 1
    handled = 0
    for upd in updates:
        uid = int(upd.get("update_id") or 0)
        if uid > max_uid:
            max_uid = uid

        # 1. Inline callback butonları (sıkı admin_chat doğrulamalı)
        cb = upd.get("callback_query")
        if cb:
            from_chat = str((cb.get("message") or {}).get("chat", {}).get("id") or "")
            if str(from_chat) != str(admin_chat):
                continue
            handled += _handle_callback_query(cb, admin_chat)
            continue

        # 2. Metin komutları (sıkı admin_chat doğrulamalı)
        msg = upd.get("message") or {}
        from_chat = str((msg.get("chat") or {}).get("id") or "")
        if str(from_chat) != str(admin_chat):
            continue
        raw_txt = str(msg.get("text") or "").strip()
        if not raw_txt:
            continue

        first_tok = raw_txt.split()[0]
        cmd = tr_lower(first_tok.split("@")[0])

        if cmd in ("/oner", "/gunluk", "öner", "oner", "gunluk", "günlük"):
            send_daily_recommendations(admin_chat)
            handled += 1
        elif cmd in ("/haber", "/haberler", "haber", "haberler"):
            send_news_recommendations(admin_chat)
            handled += 1
        elif cmd in ("/kuyruk", "kuyruk"):
            _send_queue_list(admin_chat)
            handled += 1
        elif cmd in ("/durum", "durum"):
            _send_status_summary(admin_chat)
            handled += 1
        elif cmd in ("/yayinla", "yayinla", "yayınla"):
            _handle_publish_command(admin_chat, raw_txt)
            handled += 1
        elif cmd in ("/durdur", "durdur"):
            _handle_emergency_stop(admin_chat)
            handled += 1
        elif cmd in ("/baslat", "baslat", "başlat"):
            _handle_resume_autopilot(admin_chat)
            handled += 1
        elif cmd in ("/yardim", "/help", "/start", "yardim", "yardım"):
            _send_help_card(admin_chat)
            handled += 1

    if max_uid >= 0:
        _set_system_setting("TELEGRAM_BOT_LAST_UPDATE_ID", str(max_uid))

    print(f"🤖 Telegram Patron Botu: {handled} admin komutu/isteği işlendi (son update_id={max_uid}).")
    return handled


def main() -> None:
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi — Executive Telegram Patron Komuta Merkezi")
    parser.add_argument("--mode", choices=["digest", "poll", "setup-commands"], required=True)
    args = parser.parse_args()
    if args.mode == "setup-commands":
        ok = register_bot_commands(force=True)
        if not ok:
            sys.exit(1)
    elif args.mode == "digest":
        send_daily_recommendations()
    elif args.mode == "poll":
        process_admin_updates()


if __name__ == "__main__":
    main()
