"""
Kamu Personel Rehberi — Akıllı Telegram Patron Asistan Botu
===========================================================
Mevcut yayın akışını hiç bozmadan TELEGRAM_ADMIN_CHAT_ID üzerinden çalışır:
  1. send_post_publish_story_kit():
     Her başarılı yayından sonra Story'ye 5 saniyede yapıştırılacak linki,
     önerilen Link Sticker metnini ve kanal durum özetini gönderir.
  2. send_daily_recommendations() (--mode digest):
     Henüz paylaşılmamış en yüksek kontenjanlı/yeni ilanlar + öne çıkan haberlerden
     Top 5 öneriyi seçer; her biri için "🚀 Panelde Aç & Yayınla" (tek tıkla
     Patron Stüdyosunda açan derin bağlantı) ve "⚡ Hemen Kuyruğa Al" butonları yollar.
  3. process_admin_updates() (--mode poll):
     Yalnızca yetkili TELEGRAM_ADMIN_CHAT_ID'den gelen /oner, /gunluk, /durum,
     /kuyruk komutlarını ve "⚡ Hemen Kuyruğa Al" buton tıklamalarını işler.
"""

import argparse
import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone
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
from graphics.html_studio.renderer import select_best_template_and_payload, tr_upper

PATRON_BASE_URL = "https://kamupersonelrehberiniz.me/patron/"


def _tg_creds() -> Tuple[str, str]:
    bot = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
    admin = (os.getenv("TELEGRAM_ADMIN_CHAT_ID") or get_system_setting("TELEGRAM_ADMIN_CHAT_ID") or "").strip()
    return bot, admin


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
        "text": text_html,
        "parse_mode": "HTML",
        "disable_web_page_preview": disable_preview,
    }
    if buttons:
        payload["reply_markup"] = json.dumps({"inline_keyboard": buttons}, ensure_ascii=False)
    try:
        r = requests.post(f"https://api.telegram.org/bot{bot}/sendMessage", data=payload, timeout=20)
        return r.status_code == 200 and bool(r.json().get("ok"))
    except Exception as ex:
        print(f"⚠️ Telegram mesaj hatası: {ex}")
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
    return _tg_send(admin_chat, msg, buttons=buttons, disable_preview=True)


def _load_candidates_for_digest(limit_jobs: int = 4, limit_news: int = 1) -> List[Dict[str, Any]]:
    jobs_p = ROOT_DIR / "website" / "data" / "jobs.json"
    news_p = ROOT_DIR / "website" / "data" / "editorial_news.json"
    jobs = json.loads(jobs_p.read_text(encoding="utf-8")).get("jobs", []) if jobs_p.exists() else []
    articles = json.loads(news_p.read_text(encoding="utf-8")).get("articles", []) if news_p.exists() else []

    seen = set()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=14)
        with engine.connect() as conn:
            rows = conn.execute(
                text("SELECT source_type, source_id FROM public.social_publish_queue WHERE created_at >= :dt AND status <> 'rejected'"),
                {"dt": cutoff},
            ).fetchall()
            for r in rows:
                seen.add((str(r[0]), str(r[1])))
    except Exception:
        pass

    open_jobs = [
        j for j in jobs
        if not j.get("is_cancellation")
        and j.get("status") != "SÜRESİ DOLDU"
        and ("job", str(j.get("id"))) not in seen
    ]

    def _job_rank(j: Dict[str, Any]) -> Tuple[int, float, int]:
        quota = int(j.get("total_positions") or 0)
        kpss_free = 1 if j.get("inferred_is_kpss_free") else 0
        ts = 0.0
        raw_ts = j.get("sort_key") or j.get("sort_timestamp") or 0
        try:
            ts = float(raw_ts)
        except Exception:
            try:
                ts = datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00")).timestamp()
            except Exception:
                ts = 0.0
        score = min(quota, 5000) + (250 if kpss_free else 0)
        return (score, ts, int(j.get("id") or 0))

    open_jobs.sort(key=_job_rank, reverse=True)
    picks: List[Dict[str, Any]] = []
    for j in open_jobs[:limit_jobs]:
        q = int(j.get("total_positions") or 0)
        q_lbl = f"{q:,}".replace(",", ".") + " Kişi" if q > 0 else "Personel Alımı"
        dl = str(j.get("end_date_str") or "Resmi Kılavuzda")
        picks.append({
            "type": "job",
            "id": str(j.get("id")),
            "title": f"{j.get('institution') or 'Kamu Kurumu'} — {q_lbl}",
            "meta": f"Son Başvuru: {dl} • {j.get('kpss_requirement') or 'Kılavuzda'}",
            "raw": j,
        })

    fresh_news = [a for a in articles if ("news", str(a.get("slug") or a.get("id"))) not in seen]
    for a in fresh_news[:limit_news]:
        slug = str(a.get("slug") or a.get("id"))
        picks.append({
            "type": "news",
            "id": slug,
            "title": str(a.get("headline") or "Resmi Kamu Gündemi"),
            "meta": f"Resmi Bülten • {a.get('publish_date_formatted') or 'Güncel'}",
            "raw": a,
        })
    return picks


def send_daily_recommendations(chat_id: Optional[str] = None) -> int:
    """Günün en yüksek etkileşim potansiyelli 5 paylaşım önerisini tek tık butonlarla Telegram'a gönderir."""
    bot, admin_chat = _tg_creds()
    target = (chat_id or admin_chat or "").strip()
    if not bot or not target:
        print("⚠️ Telegram bot token veya admin chat ID eksik.")
        return 0

    picks = _load_candidates_for_digest(limit_jobs=4, limit_news=1)
    if not picks:
        _tg_send(target, "ℹ️ Bugün için kuyruğa alınmamış yeni öneri ilanı bulunamadı.")
        return 0

    now_tsi = datetime.now(timezone(timedelta(hours=3)))
    header = (
        f"✨ <b>Günün Paylaşım Önerileri ({now_tsi.strftime('%d.%m.%Y')})</b>\n"
        f"<i>Aşağıdaki butonlardan istediğinizi tek tıkla Patron Paneli Stüdyosunda "
        f"(V1 Master kapak + otomatik stok arka planıyla hazır) açıp paylaşabilirsiniz:</i>\n\n"
    )
    lines: List[str] = [header]
    buttons: List[List[Dict[str, str]]] = []

    for idx, p in enumerate(picks, start=1):
        icon = "📢" if p["type"] == "job" else "🚨"
        short_lbl = p["title"][:42]
        lines.append(
            f"<b>{idx}. {icon} {html.escape(p['title'][:85])}</b>\n"
            f"    └ {html.escape(p['meta'][:80])}\n"
        )
        pick_param = f"{p['type']}:{p['id']}"
        patron_url = f"{PATRON_BASE_URL}?tab=social&pick={pick_param}"
        buttons.append([
            {"text": f"🚀 {idx}. Panelde Aç: {short_lbl[:24]}", "url": patron_url},
            {"text": f"⚡ {idx}. Kuyruğa Al", "callback_data": f"kpr_enq:{pick_param}"[:64]},
        ])

    buttons.append([
        {"text": "🎛️ Tüm Stüdyoyu Aç", "url": f"{PATRON_BASE_URL}?tab=social"},
        {"text": "🌐 Canlı Site", "url": "https://kamupersonelrehberiniz.me/"},
    ])
    ok = _tg_send(target, "\n".join(lines), buttons=buttons, disable_preview=True)
    print(f"{'✅' if ok else '❌'} Telegram günlük öneri özeti gönderildi ({len(picks)} öneri).")
    return len(picks) if ok else 0


def _enqueue_from_telegram(stype: str, sid: str) -> Tuple[bool, str]:
    """Telegram callback ile seçilen ilan/haberi hemen 'approved' olarak social_publish_queue'ya ekler."""
    jobs_p = ROOT_DIR / "website" / "data" / "jobs.json"
    news_p = ROOT_DIR / "website" / "data" / "editorial_news.json"
    item = None
    if stype == "job" and jobs_p.exists():
        jobs = json.loads(jobs_p.read_text(encoding="utf-8")).get("jobs", [])
        item = next((j for j in jobs if str(j.get("id")) == sid), None)
    elif stype == "news" and news_p.exists():
        arts = json.loads(news_p.read_text(encoding="utf-8")).get("articles", [])
        item = next((a for a in arts if str(a.get("slug") or a.get("id")) == sid), None)

    if not item:
        return False, "Kayıt güncel JSON listesinde bulunamadı."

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
                "sid": sid,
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
    return True, f"#{qid} onaylı kuyruğa eklendi ({payload.get('headline', '')[:45]})."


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
            open_jobs = conn.execute(text("SELECT count(*) FROM public.jobs")).scalar() or 0
    except Exception as ex:
        _tg_send(chat_id, f"⚠️ Durum sorgulanamadı: {html.escape(str(ex)[:160])}")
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

    msg = (
        f"📊 <b>Kamu Personel Rehberi — Canlı Durum</b>\n\n"
        f"• Otopilot: <b>{'🟢 AKTİF' if cfg.get('enabled') else '🟡 MANUEL / DURAK'}</b> ({cfg.get('mode', 'manual_only')})\n"
        f"• Aktif Kanallar: <b>{', '.join(ch) or 'Yok'}</b>\n"
        f"• Veritabanı İlan: <b>{open_jobs}</b>\n"
        f"• Kuyruk: Onaylı <b>{counts.get('approved', 0)}</b> | "
        f"Bekleyen <b>{counts.get('pending_approval', 0)}</b> | "
        f"Yayında <b>{counts.get('published', 0)}</b>\n\n"
        f"Komutlar: <code>/oner</code> • <code>/durum</code> • <code>/kuyruk</code>"
    )
    _tg_send(chat_id, msg, buttons=[[{"text": "🎛️ Patron Paneli", "url": f"{PATRON_BASE_URL}?tab=social"}]])


def _send_queue_list(chat_id: str) -> None:
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT id, status, title FROM public.social_publish_queue "
                    "WHERE status IN ('approved', 'pending_approval') ORDER BY id DESC LIMIT 6"
                )
            ).fetchall()
    except Exception as ex:
        _tg_send(chat_id, f"⚠️ Kuyruk okunamadı: {html.escape(str(ex)[:140])}")
        return

    if not rows:
        _tg_send(chat_id, "📭 Şu an onay bekleyen veya onaylı kuyruk kaydı yok. <code>/oner</code> yazarak yeni öneri alabilirsiniz.")
        return

    lines = ["📋 <b>Aktif Paylaşım Kuyruğu</b>\n"]
    for r in rows:
        st_icon = "✅" if r[1] == "approved" else "⏳"
        lines.append(f"{st_icon} <b>#{r[0]}</b> — {html.escape(str(r[2])[:60])} (<i>{r[1]}</i>)")
    _tg_send(chat_id, "\n".join(lines), buttons=[[{"text": "🚀 Panelde Yönet & Yayınla", "url": f"{PATRON_BASE_URL}?tab=social"}]])


def process_admin_updates() -> int:
    """Admin sohbetinden gelen /oner, /durum, /kuyruk komutlarını ve tek tık kuyruk butonlarını işler."""
    bot, admin_chat = _tg_creds()
    if not bot or not admin_chat:
        print("⚠️ Telegram bot token veya admin chat ID eksik.")
        return 0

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
        print(f"⚠️ Telegram poll hatası: {ex}")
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

        # 1. Inline callback butonları
        cb = upd.get("callback_query")
        if cb:
            from_chat = str((cb.get("message") or {}).get("chat", {}).get("id") or "")
            if from_chat != str(admin_chat):
                continue
            data = str(cb.get("data") or "")
            if data.startswith("kpr_enq:"):
                parts = data.split(":", 2)
                if len(parts) == 3:
                    ok_e, msg_e = _enqueue_from_telegram(parts[1], parts[2])
                    _tg_answer_callback(cb.get("id", ""), msg_e)
                    _tg_send(
                        admin_chat,
                        f"{'✅' if ok_e else '⚠️'} {html.escape(msg_e)}\n<i>Patron Panelinden tek tıkla hemen yayınlayabilirsiniz.</i>",
                        buttons=[[{"text": "🚀 Patron Panelinde Yayınla", "url": f"{PATRON_BASE_URL}?tab=social"}]],
                    )
                    handled += 1
            continue

        # 2. Metin komutları
        msg = upd.get("message") or {}
        from_chat = str((msg.get("chat") or {}).get("id") or "")
        if from_chat != str(admin_chat):
            continue
        txt = str(msg.get("text") or "").strip().lower()
        if not txt:
            continue
        if any(txt.startswith(cmd) for cmd in ("/oner", "/gunluk", "/start", "/yardim", "öner", "gunluk")):
            send_daily_recommendations(admin_chat)
            handled += 1
        elif txt.startswith("/durum") or txt == "durum":
            _send_status_summary(admin_chat)
            handled += 1
        elif txt.startswith("/kuyruk") or txt == "kuyruk":
            _send_queue_list(admin_chat)
            handled += 1

    if max_uid >= 0:
        try:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO public.system_settings (key, value) VALUES ('TELEGRAM_BOT_LAST_UPDATE_ID', :v) "
                        "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value"
                    ),
                    {"v": str(max_uid)},
                )
        except Exception:
            pass

    print(f"🤖 Telegram Patron Botu: {handled} admin komutu/isteği işlendi (son update_id={max_uid}).")
    return handled


def main() -> None:
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi — Akıllı Telegram Patron Asistan Botu")
    parser.add_argument("--mode", choices=["digest", "poll"], required=True)
    args = parser.parse_args()
    if args.mode == "digest":
        send_daily_recommendations()
    elif args.mode == "poll":
        process_admin_updates()


if __name__ == "__main__":
    main()
