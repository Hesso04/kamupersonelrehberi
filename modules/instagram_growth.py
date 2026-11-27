"""
Kamu Personel Rehberi — Başsız (Headless) Instagram Yorum-DM Yanıtlayıcı (v3.0)
===============================================================================
Streamlit'ten tamamen arındırılmış saf Meta Graph API v19.0 motoru.
Son gönderilerdeki 'KILAVUZ', 'LİNK', 'BAŞVURU' vb. yorumları tarar:
  1. Özel DM (Private Reply) ile ilanın doğrudan kamupersonelrehberiniz.me/?ilan=ID linkini iletir.
  2. Herkese açık dinamik varyasyonlu yorum yanıtı bırakır (anti-spam rotasyonlu).
  3. Aynı kullanıcıya aynı gönderide en fazla 1 kez yanıt verir (1-e-1 kuralı).
"""

import json
import os
import random
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import requests
from loguru import logger

from core.database import get_db, get_system_setting
from core.models import JobAnnouncement
from publishers.meta_helper import MetaHelper

ROOT_DIR = Path(__file__).resolve().parent.parent

PUBLIC_REPLY_VARIANTS = [
    "@{username} Harika! {institution} için resmi başvuru kılavuzu ve şartlar DM kutunuza iletildi 📩 Sitemizden hemen inceleyin: {portal_url} 🚀",
    "@{username} Bilgiler hazır! Resmi başvuru kılavuzu ve kadro şartnamesi DM gelen kutunuzda 📩 İlan detayları web sitemizde: {portal_url} 🎯",
    "@{username} Selam! {institution} alım detayları ve doğrudan başvuru linki DM'den teslim edildi 📬 Sitemizden ulaşabilirsiniz: {portal_url} ⚡",
    "@{username} Talebiniz alındı! Başvuru kılavuzu DM kutunuzda 📩 Detaylı şartlar sitemizde yayında: {portal_url} 🌟",
    "@{username} {institution} ilanının tüm şartları ve başvuru adımları DM'den iletildi 📩 Resmi portalımız: {portal_url} 🇹🇷",
]

PUBLIC_TAG_FRIEND_VARIANTS = [
    "@{username} Harika bir dayanışma! Arkadaşınızı etiketlediğiniz için teşekkürler 👏 {institution} resmi başvuru linki DM kutunuza iletildi 📩 Sitemizden inceleyin: {portal_url}",
    "@{username} Arkadaşınızla paylaştığınız için teşekkürler! Kadro kılavuzu ve resmi başvuru ekranı DM'den iletildi 🚀 İlan linki: {portal_url}",
]

DM_TEXT_VARIANTS = [
    (
        "👋 Merhaba @{username}!\n\n"
        "Kamu Personel Rehberi resmi asistanınızdan talep ettiğiniz kadro detayları:\n\n"
        "🏛️ Kurum: {institution}\n"
        "📋 Kadro / Pozisyon: {position}\n"
        "👥 Kontenjan: {quota} Kişi\n"
        "🗓️ Son Başvuru Tarihi: {deadline}\n\n"
        "🔗 Resmi İlan Detayları & Doğrudan Başvuru Ekranı:\n"
        "{portal_url}\n\n"
        "🇹🇷 Doğrulanmış resmi kamu ilanıdır. Başvurunuzda başarılar dileriz!\n"
        "📢 Yeni kamu alımlarını kaçırmamak için takipte kalın: @kamupersonelrehberi"
    ),
    (
        "👋 Selam @{username}!\n\n"
        "İlgilendiğiniz kamu personeli alımı için resmi başvuru bağlantınız hazırlandı:\n\n"
        "🏛️ Kurum: {institution}\n"
        "📢 Pozisyon: {position}\n"
        "👥 Kontenjan: {quota} Kişi\n"
        "🗓️ Son Başvuru: {deadline}\n\n"
        "🌐 İlan Detayları & Resmi Kılavuz:\n"
        "{portal_url}\n\n"
        "🎯 Atanma sürecinizde başarılar dileriz! @kamupersonelrehberi"
    ),
]


def _fmt_date(dt: Any) -> str:
    if not dt:
        return "Resmi Kılavuzda"
    if isinstance(dt, datetime):
        months = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
        return f"{dt.day:02d} {months[dt.month]} {dt.year}"
    return str(dt)


class InstagramGrowthManager:
    """Headless Meta Graph API Instagram profil ve KILAVUZ/LİNK yorum-DM yanıtlayıcı."""

    def _data_path(self, fname: str) -> Path:
        p = ROOT_DIR / "data"
        p.mkdir(parents=True, exist_ok=True)
        return p / fname

    def _read_set(self, fname: str) -> set:
        f = self._data_path(fname)
        if f.exists():
            try:
                return set(json.loads(f.read_text(encoding="utf-8")))
            except Exception:
                return set()
        return set()

    def _write_set(self, fname: str, items: set) -> None:
        try:
            self._data_path(fname).write_text(
                json.dumps(list(items)[-10000:], ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def add_comment_log(self, entry: Dict[str, Any]) -> None:
        f = self._data_path("ig_comment_actions.json")
        logs: List[Dict[str, Any]] = []
        if f.exists():
            try:
                logs = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                logs = []
        logs.insert(0, entry)
        try:
            f.write_text(json.dumps(logs[:50], ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def parse_post_job_details(self, media_id: str, shortcode: str, caption: str) -> Dict[str, Any]:
        matched_job = None
        job_id = None

        map_f = self._data_path("ig_post_job_map.json")
        if map_f.exists():
            try:
                p_map = json.loads(map_f.read_text(encoding="utf-8"))
                job_id = p_map.get(str(media_id)) or p_map.get(str(shortcode))
            except Exception:
                pass

        with get_db() as db:
            if job_id and str(job_id).isdigit():
                matched_job = db.query(JobAnnouncement).filter(JobAnnouncement.id == int(job_id)).first()

            if not matched_job and caption:
                m_url = re.search(r"[?&]ilan=(\d+)", caption)
                if m_url:
                    matched_job = db.query(JobAnnouncement).filter(JobAnnouncement.id == int(m_url.group(1))).first()

            if not matched_job and caption:
                m_ref = re.search(r"(?:#KPR|İlan Ref: #|İlan No: #?)(\d+)", caption)
                if m_ref:
                    matched_job = db.query(JobAnnouncement).filter(JobAnnouncement.id == int(m_ref.group(1))).first()

            lines = [l.strip() for l in (caption or "").split("\n") if l.strip()]
            inst_parsed = ""
            pos_parsed = ""
            deadline_parsed = ""
            quota_parsed = ""

            for l in lines:
                if ("🏛" in l or "PERSONEL ALIMI" in l) and not inst_parsed:
                    inst_parsed = l.replace("🏛", "").replace("PERSONEL ALIMI", "").strip()
                elif "📢" in l and not pos_parsed:
                    pos_parsed = l.replace("📢", "").strip()
                elif "Son Başvuru:" in l and not deadline_parsed:
                    deadline_parsed = l.split("Son Başvuru:", 1)[-1].strip()
                elif "Kontenjan:" in l and not quota_parsed:
                    quota_parsed = l.split("Kontenjan:", 1)[-1].strip()

            if not matched_job and inst_parsed:
                stop = {"GENEL", "MÜDÜRLÜĞÜ", "MUDURLUGU", "BAKANLIĞI", "BAKANLIGI", "ÜNİVERSİTESİ", "UNIVERSITESI", "BAŞKANLIĞI"}
                words = [w for w in re.split(r"[\s,.-]+", inst_parsed) if len(w) > 2 and w.upper() not in stop]
                if words:
                    q = db.query(JobAnnouncement)
                    for w in words[:2]:
                        q = q.filter(JobAnnouncement.institution.ilike(f"%{w}%"))
                    matched_job = q.order_by(JobAnnouncement.id.desc()).first()

        # Haber linki caption'da varsa onu koru
        news_m = re.search(r"https://kamupersonelrehberiniz\.me/haber/[a-z0-9-]+/?", caption or "")
        if matched_job and getattr(matched_job, "id", None):
            portal_url = f"https://kamupersonelrehberiniz.me/?ilan={matched_job.id}"
        elif news_m:
            portal_url = news_m.group(0)
        else:
            portal_url = "https://kamupersonelrehberiniz.me/"

        return {
            "institution": (matched_job.institution if matched_job else inst_parsed) or "Kamu Kurumu",
            "position": (matched_job.position if matched_job else pos_parsed) or "Personel Alımı",
            "deadline": (_fmt_date(matched_job.application_end_date) if matched_job else deadline_parsed) or "Resmi Kılavuzda",
            "quota": (str(matched_job.total_positions) if matched_job and matched_job.total_positions else quota_parsed) or "Kılavuzda",
            "portal_url": portal_url,
            "job_id": matched_job.id if matched_job else None,
        }

    def process_live_comments(self, limit_media: int = 12) -> Dict[str, Any]:
        token = (os.getenv("INSTAGRAM_ACCESS_TOKEN") or get_system_setting("INSTAGRAM_ACCESS_TOKEN") or "").strip()
        acc_id = (os.getenv("INSTAGRAM_ACCOUNT_ID") or get_system_setting("INSTAGRAM_ACCOUNT_ID") or "").strip()
        fb_page_id = (os.getenv("FACEBOOK_PAGE_ID") or get_system_setting("FACEBOOK_PAGE_ID") or "").strip()

        if not token or not acc_id:
            return {"success": False, "message": "Instagram token veya Account ID eksik.", "processed_count": 0}

        page_token = token
        if fb_page_id:
            ok_pt, resolved_pt, _ = MetaHelper.resolve_page_access_token(token, fb_page_id)
            if ok_pt and resolved_pt:
                page_token = resolved_pt

        processed_ids = self._read_set("processed_ig_comments.json")
        responded_post_users = self._read_set("processed_ig_post_users.json")

        try:
            r = requests.get(
                f"https://graph.facebook.com/v19.0/{acc_id}/media",
                params={
                    "fields": "id,caption,shortcode,comments{id,text,username,timestamp,replies{id,username}}",
                    "limit": limit_media,
                    "access_token": token,
                },
                timeout=20,
            )
            if r.status_code != 200:
                return {"success": False, "message": f"Media getirme hatası: {r.text[:160]}", "processed_count": 0}
            media_list = r.json().get("data", [])
        except Exception as e:
            return {"success": False, "message": f"API istek hatası: {e}", "processed_count": 0}

        triggers = [
            "kilavuz", "klavuz", "link", "linki", "sartname", "sartlar", "basvuru",
            "detay", "detaylar", "pdf", "nereden", "nasil", "istiyorum", "bana da",
            "gonder", "gonderir", "takip ettim", "takipteyim",
        ]
        own_handles = {"kamupersonelrehberi", "kamupersonelrehberiniz", "kamupersoneli"}
        new_actions: List[Dict[str, Any]] = []

        for media in media_list:
            caption = media.get("caption", "")
            media_id = str(media.get("id") or "")
            shortcode = media.get("shortcode") or ""
            comments_data = media.get("comments", {}).get("data", [])
            if not comments_data:
                continue

            details = self.parse_post_job_details(media_id=media_id, shortcode=shortcode, caption=caption)
            portal_url_val = details["portal_url"]

            for c in comments_data:
                c_id = str(c.get("id") or "")
                username = (c.get("username") or "").strip()
                u_low = username.lower()
                text_val = (c.get("text") or "").strip()
                t_norm = text_val.lower().replace("i̇", "i").replace("ı", "i").replace("ş", "s").replace("ğ", "g").replace("ü", "u").replace("ö", "o").replace("ç", "c")

                if not c_id or c_id in processed_ids:
                    continue
                if not username or u_low in own_handles:
                    processed_ids.add(c_id)
                    continue

                post_user_key = f"{media_id}_{u_low}"
                existing_replies = c.get("replies", {}).get("data", [])
                if any((rep.get("username") or "").lower() in own_handles for rep in existing_replies):
                    processed_ids.add(c_id)
                    responded_post_users.add(post_user_key)
                    continue

                if not any(tr in t_norm for tr in triggers):
                    continue
                if post_user_key in responded_post_users:
                    processed_ids.add(c_id)
                    continue

                has_friend_tag = any(w.startswith("@") and "kamupersonelrehberi" not in w.lower() and len(w) > 2 for w in text_val.split())

                dm_ok = False
                dm_err = ""
                if fb_page_id:
                    dm_text = random.choice(DM_TEXT_VARIANTS).format(
                        username=username,
                        institution=details["institution"],
                        position=details["position"],
                        quota=details["quota"],
                        deadline=details["deadline"],
                        portal_url=portal_url_val,
                    )
                    try:
                        r_dm = requests.post(
                            f"https://graph.facebook.com/v19.0/{fb_page_id}/messages",
                            json={"recipient": {"comment_id": c_id}, "message": {"text": dm_text}},
                            params={"access_token": page_token},
                            timeout=15,
                        )
                        dm_ok = r_dm.status_code in (200, 201)
                        if not dm_ok:
                            dm_err = r_dm.text[:120]
                    except Exception as de:
                        dm_err = str(de)[:120]

                time.sleep(random.uniform(0.5, 1.1))

                pub_tpl = random.choice(PUBLIC_TAG_FRIEND_VARIANTS if has_friend_tag else PUBLIC_REPLY_VARIANTS)
                pub_msg = pub_tpl.format(username=username, institution=details["institution"], portal_url=portal_url_val)
                pub_ok = False
                try:
                    r_pub = requests.post(
                        f"https://graph.facebook.com/v19.0/{c_id}/replies",
                        data={"message": pub_msg, "access_token": token},
                        timeout=15,
                    )
                    pub_ok = r_pub.status_code in (200, 201)
                except Exception:
                    pass

                processed_ids.add(c_id)
                responded_post_users.add(post_user_key)
                entry = {
                    "timestamp": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
                    "username": username,
                    "comment_text": text_val[:140],
                    "comment_id": c_id,
                    "media_id": media_id,
                    "public_reply_status": "Başarılı" if pub_ok else "Hata",
                    "dm_status": "Gönderildi" if dm_ok else f"Hata ({dm_err})",
                    "portal_url": portal_url_val,
                }
                self.add_comment_log(entry)
                new_actions.append(entry)

        self._write_set("processed_ig_comments.json", processed_ids)
        self._write_set("processed_ig_post_users.json", responded_post_users)
        logger.info(f"💬 Instagram yorum taraması bitti: {len(new_actions)} yeni KILAVUZ/LİNK yorumu yanıtlandı.")
        return {"success": True, "processed_count": len(new_actions), "new_actions": new_actions}
