"""
Kamu Personel Rehberi — Patron Destek & Şikayet Telegram Bildirim Köprüsü
=========================================================================
Supabase `public.member_support_threads` tablosunda okunmamış ve henüz Telegram'a
iletilmemiş üye destek/istek/şikayet/KVKK mesajlarını yönetici Telegram hesabına
HTML formatında bildirir. Gizli anahtarlar/chat ID'ler asla loglanmaz.

Kullanım:
  python scripts/notify_patron_support.py
  python scripts/notify_patron_support.py --dry-run
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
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

PATRON_INBOX_URL = "https://kamupersonelrehberiniz.me/patron/?tab=robot&sub=inbox"
MAX_TELEGRAM_CHARS = 3900

CATEGORY_LABELS: Dict[str, str] = {
    "destek": "💬 Canlı Destek",
    "istek": "💡 İstek / Öneri",
    "sikayet": "⚠️ Şikayet / Hata",
    "ilan_hatasi": "📄 İlan / PDF Hatası",
    "kvkk": "🔒 KVKK / Hesap Talebi",
    "patron_duyuru": "📢 Duyuru",
    "patron_uyari": "🚨 Uyarı",
    "patron_mesaj": "✉️ Yönetim Mesajı",
}

PRIORITY_LABELS: Dict[str, str] = {
    "urgent": "ACİL",
    "high": "YÜKSEK",
    "normal": "Normal",
}


def safe_err(ex: Exception, secret: str = "") -> str:
    msg = str(ex)
    if secret:
        msg = msg.replace(secret, "***")
    msg = re.sub(r"bot[0-9]+:[A-Za-z0-9_-]+", "bot***", msg)
    msg = re.sub(r"postgresql://[^\s]+", "postgresql://***", msg)
    return msg[:220]


def format_support_alert_html(threads: List[Dict[str, Any]]) -> str:
    count = len(threads)
    lines: List[str] = [
        f"<b>📬 Patron Destek Gelen Kutusu ({count} yeni bildirim)</b>",
        "",
    ]
    for row in threads[:10]:
        cat_raw = str(row.get("category") or "destek")
        cat_lbl = CATEGORY_LABELS.get(cat_raw, cat_raw)
        prio_raw = str(row.get("priority") or "normal")
        prio_tag = f" [{PRIORITY_LABELS.get(prio_raw, prio_raw)}]" if prio_raw in ("urgent", "high") else ""
        name = html.escape(str(row.get("member_name") or "Üye").strip()[:80])
        email = html.escape(str(row.get("member_email") or "").strip()[:100])
        subj = html.escape(str(row.get("subject") or "Konusuz").strip()[:120])
        prev = html.escape(str(row.get("last_message_preview") or "").strip()[:120])
        who = f"{name} ({email})" if email else name
        lines.append(f"<b>{html.escape(cat_lbl)}{html.escape(prio_tag)}</b> — {subj}")
        lines.append(f"👤 {who}")
        if prev:
            lines.append(f"<i>{prev}</i>")
        lines.append("")

    if count > 10:
        lines.append(f"<i>... ve {count - 10} bildirim daha.</i>")
        lines.append("")

    lines.append(f'👉 <a href="{PATRON_INBOX_URL}">Patron Destek Kutusunu Aç</a>')

    text_out = "\n".join(lines).strip()
    if len(text_out) > MAX_TELEGRAM_CHARS:
        text_out = text_out[: MAX_TELEGRAM_CHARS - 20] + "...\n" + f'👉 <a href="{PATRON_INBOX_URL}">Paneli Aç</a>'
    return text_out


def send_telegram_alert(token: str, chat_id: str, html_text: str) -> Tuple[bool, Optional[str]]:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": html_text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=15)
        if resp.status_code == 200:
            data = resp.json() if resp.content else {}
            if data.get("ok"):
                return True, None
            return False, str(data.get("description") or "Telegram API ok=false")[:180]
        return False, f"HTTP {resp.status_code}"
    except Exception as ex:
        return False, safe_err(ex, secret=token)


def fetch_pending_threads(conn: Any, limit: int = 20) -> Tuple[bool, List[Dict[str, Any]]]:
    from sqlalchemy import text

    exists = conn.execute(
        text("SELECT to_regclass('public.member_support_threads') IS NOT NULL")
    ).scalar()
    if not exists:
        return False, []

    rows = conn.execute(
        text("""
            SELECT
                id,
                category,
                priority,
                member_name,
                member_email,
                subject,
                last_message_preview,
                last_message_at,
                unread_by_patron
            FROM public.member_support_threads
            WHERE unread_by_patron > 0
              AND initiated_by <> 'broadcast'
              AND (
                  patron_telegram_notified_at IS NULL
                  OR last_message_at > patron_telegram_notified_at
              )
            ORDER BY
                CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 ELSE 2 END,
                last_message_at DESC
            LIMIT :lim
        """),
        {"lim": int(max(1, min(limit, 50)))},
    ).mappings().all()
    return True, [dict(r) for r in rows]


def mark_threads_notified(conn: Any, thread_ids: List[int]) -> int:
    from sqlalchemy import text

    if not thread_ids:
        return 0
    res = conn.execute(
        text("""
            UPDATE public.member_support_threads
            SET patron_telegram_notified_at = timezone('utc'::text, now())
            WHERE id = ANY(:ids)
        """),
        {"ids": thread_ids},
    )
    return int(res.rowcount or 0)


def main() -> int:
    parser = argparse.ArgumentParser(description="Patron destek gelen kutusu Telegram bildirim köprüsü")
    parser.add_argument("--dry-run", action="store_true", help="Telegram mesajı göndermez ve DB güncellemez")
    parser.add_argument("--limit", type=int, default=20, help="Maksimum kontrol edilecek bildirim sayısı")
    args = parser.parse_args()

    from core.database import engine, get_system_setting

    with engine.connect() as conn:
        table_exists, pending = fetch_pending_threads(conn, limit=args.limit)

    if not table_exists:
        print("ℹ️ member_support_threads henüz yok, atlanıyor.")
        return 0

    if not pending:
        print("✅ Bildirilmeyi bekleyen yeni destek/şikayet mesajı yok.")
        return 0

    msg_html = format_support_alert_html(pending)
    if args.dry_run:
        print(f"🔎 [DRY-RUN] {len(pending)} bekleyen destek mesajı tespit edildi:")
        print(msg_html)
        return 0

    token = (os.getenv("TELEGRAM_BOT_TOKEN") or get_system_setting("TELEGRAM_BOT_TOKEN") or "").strip()
    admin_chat = (os.getenv("TELEGRAM_ADMIN_CHAT_ID") or get_system_setting("TELEGRAM_ADMIN_CHAT_ID") or "").strip()
    if not token or not admin_chat:
        print("⚠️ TELEGRAM_BOT_TOKEN veya TELEGRAM_ADMIN_CHAT_ID eksik; destek bildirimi atlandı.")
        return 0

    ok, err = send_telegram_alert(token, admin_chat, msg_html)
    if not ok:
        print(f"⚠️ Patron destek Telegram bildirimi gönderilemedi: {err}")
        return 0

    ids = [int(r["id"]) for r in pending if r.get("id") is not None]
    with engine.begin() as conn:
        updated = mark_threads_notified(conn, ids)
    print(f"✅ Patron Telegram destek bildirimi gönderildi ({updated} kayıt işaretlendi).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
