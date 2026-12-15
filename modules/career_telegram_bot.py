"""
Kamu Personel Rehberi — Herkese Açık İnteraktif Telegram Atama & Bildirim Robotu (@Atamabildirim_bot)
==================================================================================================
Site üzerindeki Atama Robotu ile %100 aynı karar motorunu (modules.career_engine) ve canlı
website/data/jobs.json verisini kullanan çift yönlü Telegram uygulaması:

  1. Üyelik & Senkronizasyon (career_members + candidate_shortlist):
     - Telegram'da 1 dokunuşla Hızlı Kayıt Ol (tg_<chat_id>)
     - Sitedeki mevcut hesaba /start link_<davet_kodu>, davet kodu veya e-posta ile Giriş Yap
       (başka chat_id'ye bağlı web hesabını ele geçirmeye karşı koruma)
     - Çıkış Yap / Hesabı Ayır
  2. 6 Adımlı Etkileşimli Profil Sihirbazı:
     - Öğrenim düzeyi, ÖSYM bölüm kodu arama, KPSS/EKPSS/ALES/YDS puan & sınav dönemi,
       doğum yılı/cinsiyet/askerlik, şehir & alım türü, sertifikalar
  3. Canlı Kişisel İlan Tarama & Sepet Yönetimi:
     - 🎯 Uygun İlanlar (PDF-Doğrulanmış)
     - 🔍 İncelenmesi Gerekenler (PDF okunamayan veya kılavuz kontrolü gerektiren uyumlu ilanlar)
     - ⚡ Kıl Payı Fırsatlar + Koçluk
     - ⏳ Son 3 Gün Acil
     - ⭐ Favorilerim (Tercih Sepeti + Başvurdum takibi)
     - 🔎 İlan Ara (kurum / şehir / unvan + kişiye özel uygunluk rozeti)
  4. Günlük Bildirim Kontrol Merkezi & Anlık Özet Testi:
     - Telegram anlık uyarılar + PDF okunamayan/inceleme gereken günlük uyarı anahtarı
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import secrets
import signal
import sys
import time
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

from core.database import engine, get_system_setting, set_system_setting
from modules.career_engine import evaluate_profile_matches
from scripts.notify_career_matches import (
    CAREER_TELEGRAM_BOT_USERNAME,
    ROBOT_URL,
    _get_telegram_bot_token,
    _parse_json_obj,
    _safe_err,
    _safe_https_url,
    _today_tsi,
    build_member_profile,
    detect_member_alerts,
    format_telegram_digest_html,
    is_pdf_verified_match,
    load_static_datasets,
    resolve_notification_channels,
)

TSI_TZ = timezone(timedelta(hours=3))
SITE_BASE_URL = "https://kamupersonelrehberiniz.me"
LIVE_JOBS_URL = f"{SITE_BASE_URL}/data/jobs.json"
MAX_TELEGRAM_CHARS = 4050
PAGE_SIZE = 5
REMOTE_REFRESH_SECONDS = 900  # 15 dakika

BOT_COMMANDS: List[Dict[str, str]] = [
    {"command": "start", "description": "Ana menü, kayıt ol veya giriş yap"},
    {"command": "ilanlar", "description": "Profilime uygun PDF-doğrulanmış ilanlar"},
    {"command": "incele", "description": "PDF okunamayan / incelenmesi gereken ilanlar"},
    {"command": "kilpayi", "description": "Kıl payı kaçan fırsatlar ve koçluk"},
    {"command": "acil", "description": "Son 3 gün içinde kapanacak uygun ilanlar"},
    {"command": "ara", "description": "Kurum, şehir veya unvana göre ilan ara"},
    {"command": "sepet", "description": "Kaydettiğim favori ilanlar (Tercih Sepeti)"},
    {"command": "profil", "description": "Profilimi görüntüle ve düzenle"},
    {"command": "bildirim", "description": "Günlük bildirim ve PDF-inceleme ayarları"},
    {"command": "id", "description": "Telegram Chat ID numaramı göster"},
    {"command": "yardim", "description": "Kullanım kılavuzu ve komutlar"},
]

EDU_LABELS: Dict[str, str] = {
    "ilkogretim": "İlköğretim / Kura",
    "ortaogretim": "Ortaöğretim (Lise)",
    "onlisans": "Ön Lisans",
    "lisans": "Lisans",
}

DEFAULT_OSYM_BY_EDU: Dict[str, Tuple[str, str]] = {
    "ilkogretim": ("", "İlköğretim / Kura (İŞKUR)"),
    "ortaogretim": ("2001", "Herhangi Ortaöğretim (2001)"),
    "onlisans": ("3001", "Herhangi Ön Lisans (3001)"),
    "lisans": ("4001", "Herhangi Lisans (4001)"),
}

MILITARY_LABELS: Dict[str, str] = {
    "yapildi": "Yapıldı",
    "tecilli": "Tecilli",
    "muaf": "Muaf / Uygulanmaz",
}

GENDER_LABELS: Dict[str, str] = {
    "erkek": "Erkek",
    "kadin": "Kadın",
    "belirtilmedi": "Belirtilmedi",
}

POPULAR_CITIES = [
    "Türkiye Geneli",
    "Ankara",
    "İstanbul",
    "İzmir",
    "Bursa",
    "Antalya",
    "Adana",
    "Konya",
]

CERT_CHOICES: List[Tuple[str, str]] = [
    ("6225", "6225 Bilgisayar İşletmenliği"),
    ("6519", "6519 B Sınıfı Sürücü Belgesi"),
    ("6217", "6217 5188 Özel Güvenlik Kartı"),
    ("SRC", "SRC / Psikoteknik Belgesi"),
    ("PILOT", "SHGM Pilot Lisansı (CPL/ATPL)"),
]

EXAM_DATES: List[Tuple[str, str]] = [
    ("2026-09-06", "2026 KPSS (Güncel)"),
    ("2024-07-14", "2024 KPSS (2 Yıl Geçerli)"),
    ("2024-04-28", "2024 EKPSS (4 Yıl Geçerli)"),
]

MENU_BUTTON_MAP = {
    "🎯 Uygun İlanlar": "matches",
    "🔍 İncelenmesi Gerekenler": "review",
    "⚡ Kıl Payı Fırsatlar": "nearmiss",
    "⏳ Son 3 Gün Acil": "urgent",
    "⭐ Favorilerim (Sepet)": "shortlist",
    "🔎 İlan Ara": "search_prompt",
    "👤 Profilim & Düzenle": "profile",
    "🔔 Bildirimler & Hesap": "notifications",
}

GUEST_BUTTON_MAP = {
    "🆕 Hızlı Kayıt Ol": "guest_register",
    "🔑 Site Hesabımla Giriş Yap": "guest_login",
    "🔎 İlan Ara": "search_prompt",
    "ℹ️ Nasıl Çalışır?": "help",
}

# Oturum durumu: chat_id -> {"mode": str | None, "last_search": str, "dept_hits": list[dict]}
SESSION_STATE: Dict[str, Dict[str, Any]] = {}


def _get_session(chat_id: str) -> Dict[str, Any]:
    return SESSION_STATE.setdefault(str(chat_id), {"mode": None, "last_search": "", "dept_hits": []})


def _tr_fold(raw: Any) -> str:
    s = str(raw or "")
    s = s.replace("İ", "i").replace("I", "ı").replace("Ğ", "ğ").replace("Ü", "ü").replace("Ş", "ş").replace("Ö", "ö").replace("Ç", "ç")
    s = s.lower()
    for a, b in (("ı", "i"), ("ğ", "g"), ("ü", "u"), ("ş", "s"), ("ö", "o"), ("ç", "c")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


class JobDataCache:
    """website/data/*.json dosyalarını bellekte tutar, değişince veya 15 dakikada bir yeniler."""

    def __init__(self, remote_refresh_seconds: int = REMOTE_REFRESH_SECONDS) -> None:
        self.remote_refresh_seconds = remote_refresh_seconds
        self.jobs: List[Dict[str, Any]] = []
        self.jobs_by_id: Dict[str, Dict[str, Any]] = {}
        self.osym_codes: List[Dict[str, Any]] = []
        self.historical: List[Dict[str, Any]] = []
        self._jobs_mtime: float = 0.0
        self._last_remote_attempt: float = 0.0
        self._jobs_path = self._resolve_jobs_path()
        self.reload(force_local=True)

    @staticmethod
    def _resolve_jobs_path() -> Path:
        p1 = ROOT_DIR / "website" / "data" / "jobs.json"
        if p1.is_file():
            return p1
        return ROOT_DIR / "docs" / "data" / "jobs.json"

    def reload(self, force_local: bool = False) -> None:
        jobs, codes, hist = load_static_datasets()
        if force_local or len(jobs) >= len(self.jobs):
            self.jobs = jobs
            self.jobs_by_id = {str(j.get("id")): j for j in jobs if j.get("id") is not None}
            self.osym_codes = codes
            self.historical = hist
        if self._jobs_path.is_file():
            self._jobs_mtime = self._jobs_path.stat().st_mtime

    def ensure_fresh(self) -> None:
        now = time.monotonic()
        if self._jobs_path.is_file():
            mtime = self._jobs_path.stat().st_mtime
            if mtime > self._jobs_mtime:
                self.reload(force_local=True)
        if now - self._last_remote_attempt >= self.remote_refresh_seconds:
            self._last_remote_attempt = now
            try:
                resp = requests.get(LIVE_JOBS_URL, timeout=10)
                if resp.status_code == 200:
                    doc = resp.json()
                    remote_jobs = list((doc or {}).get("jobs") or []) if isinstance(doc, dict) else []
                    if remote_jobs:
                        self.jobs = remote_jobs
                        self.jobs_by_id = {str(j.get("id")): j for j in remote_jobs if j.get("id") is not None}
            except Exception:
                # Ağ erişimi yoksa veya geçici hata varsa yerel disk verisiyle devam et
                pass


# =============================================================================
# Telegram Bot API Yardımcıları
# =============================================================================

def _tg_call(bot_token: str, method: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 30) -> Dict[str, Any]:
    if not bot_token:
        return {"ok": False, "error": "missing_token"}
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{bot_token}/{method}",
            json=payload or {},
            timeout=timeout,
        )
        try:
            body = resp.json()
        except Exception:
            body = {}
        if resp.status_code == 200 and isinstance(body, dict) and body.get("ok"):
            return body
        return {
            "ok": False,
            "status_code": resp.status_code,
            "description": str((body or {}).get("description") or f"HTTP {resp.status_code}")[:200],
        }
    except Exception as ex:
        return {"ok": False, "error": _safe_err(ex, bot_token)}


def _build_main_reply_keyboard(logged_in: bool) -> Dict[str, Any]:
    if logged_in:
        rows = [
            [{"text": "🎯 Uygun İlanlar"}, {"text": "🔍 İncelenmesi Gerekenler"}],
            [{"text": "⚡ Kıl Payı Fırsatlar"}, {"text": "⏳ Son 3 Gün Acil"}],
            [{"text": "⭐ Favorilerim (Sepet)"}, {"text": "🔎 İlan Ara"}],
            [{"text": "👤 Profilim & Düzenle"}, {"text": "🔔 Bildirimler & Hesap"}],
        ]
    else:
        rows = [
            [{"text": "🆕 Hızlı Kayıt Ol"}, {"text": "🔑 Site Hesabımla Giriş Yap"}],
            [{"text": "🔎 İlan Ara"}, {"text": "ℹ️ Nasıl Çalışır?"}],
        ]
    return {"keyboard": rows, "resize_keyboard": True, "is_persistent": True}


def _send_msg(
    bot_token: str,
    chat_id: str,
    html_text: str,
    reply_markup: Optional[Dict[str, Any]] = None,
) -> bool:
    payload: Dict[str, Any] = {
        "chat_id": str(chat_id),
        "text": html_text[:MAX_TELEGRAM_CHARS],
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    res = _tg_call(bot_token, "sendMessage", payload, timeout=20)
    return bool(res.get("ok"))


def _edit_or_send(
    bot_token: str,
    chat_id: str,
    message_id: Optional[int],
    html_text: str,
    inline_keyboard: Optional[List[List[Dict[str, str]]]] = None,
) -> bool:
    markup = {"inline_keyboard": inline_keyboard} if inline_keyboard is not None else None
    if message_id:
        payload: Dict[str, Any] = {
            "chat_id": str(chat_id),
            "message_id": int(message_id),
            "text": html_text[:MAX_TELEGRAM_CHARS],
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if markup is not None:
            payload["reply_markup"] = markup
        res = _tg_call(bot_token, "editMessageText", payload, timeout=20)
        if res.get("ok"):
            return True
        desc = str(res.get("description") or "").lower()
        if "message is not modified" in desc:
            return True
    return _send_msg(bot_token, chat_id, html_text, reply_markup=markup)


def _answer_callback(bot_token: str, callback_id: str, text_toast: str = "", show_alert: bool = False) -> None:
    if not callback_id:
        return
    payload: Dict[str, Any] = {"callback_query_id": callback_id}
    if text_toast:
        payload["text"] = text_toast[:180]
        payload["show_alert"] = show_alert
    _tg_call(bot_token, "answerCallbackQuery", payload, timeout=10)


def setup_bot(bot_token: str) -> Dict[str, Any]:
    """Telegram üzerinde @Atamabildirim_bot komut menüsünü ve Türkçe açıklamalarını ayarlar."""
    me_res = _tg_call(bot_token, "getMe", {})
    if not me_res.get("ok"):
        raise RuntimeError(f"Telegram getMe başarısız: {me_res.get('description') or me_res.get('error')}")
    me = me_res.get("result") or {}
    username = str(me.get("username") or "").strip()
    bot_id = me.get("id")

    cmd_res = _tg_call(bot_token, "setMyCommands", {"commands": BOT_COMMANDS})
    short_desc = "Kamu Personel Rehberi — Kişisel Atama Robotu, PDF Analizi ve Günlük İlan Bildirim Botu."
    full_desc = (
        "Kamu Personel Rehberi resmi interaktif Atama & Bildirim Robotu.\n\n"
        "• Telegram içinden kayıt olup profilinizi (öğrenim, bölüm, KPSS/EKPSS/ALES/YDS, şehir, askerlik) kurabilirsiniz.\n"
        "• Profilinize uygun PDF-doğrulanmış kamu ilanlarını, PDF'i okunamayan/incelenmesi gereken fırsatları ve kıl payı kaçan kadroları anında listeler.\n"
        "• Günlük yeni ilan, inceleme uyarısı ve son 3 gün bildirimlerini otomatik iletir."
    )
    for lang in ("tr", ""):
        s_payload: Dict[str, Any] = {"short_description": short_desc}
        d_payload: Dict[str, Any] = {"description": full_desc}
        if lang:
            s_payload["language_code"] = lang
            d_payload["language_code"] = lang
        _tg_call(bot_token, "setMyShortDescription", s_payload)
        _tg_call(bot_token, "setMyDescription", d_payload)

    print(f"✅ Telegram Atama Robotu kuruldu: @{username} (id={bot_id}) | komut_sayisi={len(BOT_COMMANDS)} | setMyCommands={bool(cmd_res.get('ok'))}")
    return {"ok": True, "username": username, "id": bot_id, "commands_count": len(BOT_COMMANDS)}


# =============================================================================
# Veritabanı Hesap, Profil & Shortlist İşlemleri
# =============================================================================

def _default_profile_payload(full_name: str = "Telegram Adayı") -> Dict[str, Any]:
    return {
        "full_name": full_name,
        "education_level": "lisans",
        "graduation_status": "mezun",
        "department_text": "Herhangi Lisans (4001)",
        "dept_osym_codes": ["4001"],
        "kpss_scores": {"P3": None, "P93": None, "P94": None},
        "kpss_a_score": None,
        "kpss_exam_date": "2026-09-06",
        "yds_score": None,
        "ales_score": None,
        "ekpss_score": None,
        "ekpss_exam_date": "",
        "cert_osym_codes": [],
        "birth_year": 1998,
        "gender": "belirtilmedi",
        "military_status": "muaf",
        "disability_status": "",
        "preferred_cities": ["Türkiye Geneli"],
        "strict_city_only": False,
        "open_to_4b": True,
        "open_to_kpss_a": True,
        "open_to_iskur": True,
        "open_to_askeri": True,
        "open_to_academic": False,
        "onboarding_completed": False,
    }


def get_member_by_chat_id(chat_id: str) -> Optional[Dict[str, Any]]:
    cid = str(chat_id).strip()
    if not cid:
        return None
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT * FROM public.career_members "
                "WHERE telegram_chat_id = :cid AND COALESCE(is_blocked, false) = false "
                "ORDER BY CASE WHEN firebase_uid LIKE 'tg_%' THEN 1 ELSE 0 END, updated_at DESC "
                "LIMIT 1"
            ),
            {"cid": cid},
        ).mappings().first()
        return dict(row) if row else None


def _gen_referral_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "TG" + "".join(secrets.choice(alphabet) for _ in range(6))


def register_telegram_member(chat_id: str, full_name: str = "") -> Dict[str, Any]:
    """Telegram kullanıcısı için career_members kaydı oluşturur veya eski tg_<chat_id> kaydını yeniden etkinleştirir."""
    cid = str(chat_id).strip()
    tg_uid = f"tg_{cid}"
    clean_name = (full_name or "Telegram Adayı").strip()[:80]
    default_np = {
        "telegram_enabled": True,
        "telegram_chat_id": cid,
        "email_enabled": False,
        "email_address": "",
        "web_push_enabled": False,
        "alert_new_match": True,
        "alert_review_needed": True,
        "alert_deadline_3d": True,
        "alert_applied_expiry": True,
    }

    with engine.begin() as conn:
        existing = conn.execute(
            text("SELECT * FROM public.career_members WHERE firebase_uid = :uid LIMIT 1"),
            {"uid": tg_uid},
        ).mappings().first()

        if existing:
            if existing.get("is_blocked"):
                raise PermissionError("Hesabınız askıya alınmış görünüyor.")
            np = _parse_json_obj(existing.get("notification_preferences"), {})
            np.update({"telegram_enabled": True, "telegram_chat_id": cid})
            if "alert_review_needed" not in np:
                np["alert_review_needed"] = True
            pj = _parse_json_obj(existing.get("profile_json"), {})
            pj_nc = pj.get("notification_channels") if isinstance(pj.get("notification_channels"), dict) else {}
            pj["notification_channels"] = {**pj_nc, "telegram_enabled": True, "telegram_chat_id": cid, "alert_review_needed": np.get("alert_review_needed", True)}
            ref_code = str(existing.get("referral_code") or "").strip() or _gen_referral_code()

            conn.execute(
                text(
                    "UPDATE public.career_members "
                    "SET telegram_chat_id = :cid, "
                    "    full_name = CASE WHEN COALESCE(full_name, '') = '' THEN :fname ELSE full_name END, "
                    "    referral_code = :ref_code, "
                    "    notification_preferences = CAST(:np AS jsonb), "
                    "    profile_json = CAST(:pj AS jsonb), "
                    "    last_login_at = NOW(), updated_at = NOW() "
                    "WHERE firebase_uid = :uid"
                ),
                {
                    "cid": cid,
                    "fname": clean_name,
                    "ref_code": ref_code,
                    "np": json.dumps(np, ensure_ascii=False),
                    "pj": json.dumps(pj, ensure_ascii=False),
                    "uid": tg_uid,
                },
            )
        else:
            prof = _default_profile_payload(clean_name)
            prof["notification_channels"] = dict(default_np)
            ref_code = _gen_referral_code()
            conn.execute(
                text(
                    "INSERT INTO public.career_members ("
                    "  firebase_uid, email, full_name, auth_provider, email_verified, is_blocked, "
                    "  education_level, graduation_status, department_text, dept_osym_codes, "
                    "  kpss_scores, kpss_exam_date, cert_osym_codes, onboarding_completed, "
                    "  profile_json, plan_tier, ai_chat_quota, ai_chat_used, "
                    "  telegram_chat_id, notification_preferences, referral_code, "
                    "  last_login_at, created_at, updated_at"
                    ") VALUES ("
                    "  :uid, :email, :fname, 'telegram', false, false, "
                    "  :edu, 'mezun', :dept_text, CAST(:dept_codes AS jsonb), "
                    "  CAST(:kpss AS jsonb), :kpss_date, CAST('[]' AS jsonb), false, "
                    "  CAST(:pj AS jsonb), 'free', 15, 0, "
                    "  :cid, CAST(:np AS jsonb), :ref_code, "
                    "  NOW(), NOW(), NOW()"
                    ")"
                ),
                {
                    "uid": tg_uid,
                    "email": f"{tg_uid}@telegram.local",
                    "fname": clean_name,
                    "edu": prof["education_level"],
                    "dept_text": prof["department_text"],
                    "dept_codes": json.dumps(prof["dept_osym_codes"]),
                    "kpss": json.dumps(prof["kpss_scores"]),
                    "kpss_date": prof["kpss_exam_date"],
                    "pj": json.dumps(prof, ensure_ascii=False),
                    "cid": cid,
                    "np": json.dumps(default_np, ensure_ascii=False),
                    "ref_code": ref_code,
                },
            )
    member = get_member_by_chat_id(cid)
    assert member is not None
    return member


def login_by_code_or_email(chat_id: str, raw_query: str) -> Dict[str, Any]:
    """
    Mevcut site hesabını davet/bağlantı kodu (referral_code) veya e-posta ile Telegram'a bağlar.
    Güvenlik: E-posta eşleştiğinde hesap BAŞKA bir telegram_chat_id'ye bağlıysa ele geçirmeye izin vermez.
    """
    cid = str(chat_id).strip()
    q = str(raw_query or "").strip()
    if q.lower().startswith("link_"):
        q = q[5:].strip()
    if not q:
        return {"ok": False, "reason": "empty"}

    is_email = "@" in q
    if is_email and q.lower().endswith("@telegram.local"):
        return {"ok": False, "reason": "not_found"}
    with engine.begin() as conn:
        if is_email:
            row = conn.execute(
                text(
                    "SELECT * FROM public.career_members "
                    "WHERE LOWER(COALESCE(email, '')) = LOWER(:q) "
                    "AND LOWER(COALESCE(email, '')) NOT LIKE '%@telegram.local' "
                    "AND COALESCE(is_blocked, false) = false "
                    "ORDER BY updated_at DESC LIMIT 1"
                ),
                {"q": q},
            ).mappings().first()
            if not row:
                return {"ok": False, "reason": "not_found"}
            existing_cid = str(row.get("telegram_chat_id") or "").strip()
            if existing_cid and existing_cid != cid:
                return {"ok": False, "reason": "already_linked_other"}
        else:
            row = conn.execute(
                text(
                    "SELECT * FROM public.career_members "
                    "WHERE UPPER(COALESCE(referral_code, '')) = UPPER(:q) "
                    "AND COALESCE(is_blocked, false) = false "
                    "LIMIT 1"
                ),
                {"q": q},
            ).mappings().first()
            if not row:
                return {"ok": False, "reason": "not_found"}

        target_uid = str(row["firebase_uid"])
        # Aynı chat_id daha önce başka bir tg_ veya eski satıra bağlıysa çakışmayı önle
        conn.execute(
            text(
                "UPDATE public.career_members SET telegram_chat_id = NULL "
                "WHERE telegram_chat_id = :cid AND firebase_uid <> :uid"
            ),
            {"cid": cid, "uid": target_uid},
        )
        conn.execute(
            text(
                "UPDATE public.career_members "
                "SET telegram_chat_id = :cid, "
                "    notification_preferences = COALESCE(NULLIF(notification_preferences, 'null'::jsonb), '{}'::jsonb) "
                "        || jsonb_build_object('telegram_enabled', true, 'telegram_chat_id', :cid), "
                "    profile_json = jsonb_set("
                "        COALESCE(NULLIF(profile_json, 'null'::jsonb), '{}'::jsonb), "
                "        '{notification_channels}', "
                "        COALESCE(NULLIF(profile_json->'notification_channels', 'null'::jsonb), '{}'::jsonb) "
                "            || jsonb_build_object('telegram_enabled', true, 'telegram_chat_id', :cid), "
                "        true"
                "    ), "
                "    last_login_at = NOW(), updated_at = NOW() "
                "WHERE firebase_uid = :uid"
            ),
            {"cid": cid, "uid": target_uid},
        )

    member = get_member_by_chat_id(cid)
    return {"ok": True, "member": member}


def logout_telegram_member(chat_id: str) -> int:
    """Telegram oturumunu ve Chat ID bağlantısını ayırır (kayıt silinmez, tekrar giriş yapılabilir)."""
    cid = str(chat_id).strip()
    with engine.begin() as conn:
        res = conn.execute(
            text(
                "UPDATE public.career_members "
                "SET telegram_chat_id = NULL, "
                "    notification_preferences = COALESCE(NULLIF(notification_preferences, 'null'::jsonb), '{}'::jsonb) "
                "        || jsonb_build_object('telegram_enabled', false), "
                "    profile_json = jsonb_set("
                "        COALESCE(NULLIF(profile_json, 'null'::jsonb), '{}'::jsonb), "
                "        '{notification_channels}', "
                "        COALESCE(NULLIF(profile_json->'notification_channels', 'null'::jsonb), '{}'::jsonb) "
                "            || jsonb_build_object('telegram_enabled', false), "
                "        true"
                "    ), "
                "    updated_at = NOW() "
                "WHERE telegram_chat_id = :cid"
            ),
            {"cid": cid},
        )
        return int(res.rowcount or 0)


def save_member_profile(member_row: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """Profil değişikliklerini hem yapısal kolonlara hem profile_json içine tutarlı biçimde kaydeder."""
    uid = str(member_row["firebase_uid"])
    prof = build_member_profile(member_row)
    prof.update(updates)
    edu = str(prof.get("education_level") or "lisans")
    dept_codes = [str(c).strip() for c in (prof.get("dept_osym_codes") or []) if str(c).strip()]
    cert_codes = [str(c).strip() for c in (prof.get("cert_osym_codes") or []) if str(c).strip()]
    kpss_scores = prof.get("kpss_scores") if isinstance(prof.get("kpss_scores"), dict) else {}
    yds = prof.get("yds_score")

    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE public.career_members "
                "SET education_level = :edu, "
                "    graduation_status = :grad, "
                "    department_text = :dept_text, "
                "    dept_osym_codes = CAST(:dept_codes AS jsonb), "
                "    kpss_scores = CAST(:kpss AS jsonb), "
                "    kpss_exam_date = :kpss_date, "
                "    yds_score = :yds, "
                "    cert_osym_codes = CAST(:certs AS jsonb), "
                "    onboarding_completed = :onb, "
                "    profile_json = CAST(:pj AS jsonb), "
                "    updated_at = NOW() "
                "WHERE firebase_uid = :uid"
            ),
            {
                "edu": edu,
                "grad": str(prof.get("graduation_status") or "mezun"),
                "dept_text": str(prof.get("department_text") or "")[:200],
                "dept_codes": json.dumps(dept_codes),
                "kpss": json.dumps(kpss_scores),
                "kpss_date": str(prof.get("kpss_exam_date") or ""),
                "yds": yds,
                "certs": json.dumps(cert_codes),
                "onb": bool(prof.get("onboarding_completed", True)),
                "pj": json.dumps(prof, ensure_ascii=False),
                "uid": uid,
            },
        )
    refreshed = get_member_by_chat_id(str(member_row.get("telegram_chat_id") or ""))
    return refreshed or member_row


def update_member_notif_pref(member_row: Dict[str, Any], key: str, value: Any) -> Dict[str, Any]:
    uid = str(member_row["firebase_uid"])
    cid = str(member_row.get("telegram_chat_id") or "")
    np = _parse_json_obj(member_row.get("notification_preferences"), {})
    pj = _parse_json_obj(member_row.get("profile_json"), {})
    pj_nc = pj.get("notification_channels") if isinstance(pj.get("notification_channels"), dict) else {}

    np[key] = value
    pj_nc[key] = value
    pj["notification_channels"] = pj_nc

    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE public.career_members "
                "SET notification_preferences = CAST(:np AS jsonb), "
                "    profile_json = CAST(:pj AS jsonb), "
                "    updated_at = NOW() "
                "WHERE firebase_uid = :uid"
            ),
            {
                "np": json.dumps(np, ensure_ascii=False),
                "pj": json.dumps(pj, ensure_ascii=False),
                "uid": uid,
            },
        )
    return get_member_by_chat_id(cid) or member_row


def fetch_shortlist(uid: str) -> List[Dict[str, Any]]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT firebase_uid, job_id, job_title, institution, deadline_date, status, notes "
                "FROM public.candidate_shortlist "
                "WHERE firebase_uid = :uid "
                "ORDER BY updated_at DESC"
            ),
            {"uid": uid},
        ).mappings().all()
        return [dict(r) for r in rows]


def is_in_shortlist(uid: str, job_id: str) -> Optional[Dict[str, Any]]:
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM public.candidate_shortlist WHERE firebase_uid = :uid AND job_id = :jid LIMIT 1"),
            {"uid": uid, "jid": str(job_id)},
        ).mappings().first()
        return dict(row) if row else None


def toggle_shortlist_item(uid: str, job_obj: Dict[str, Any]) -> str:
    """Sepette varsa siler ('removed'), yoksa 'saved' olarak ekler ('added')."""
    jid = str(job_obj.get("id") or job_obj.get("job_id") or "").strip()
    if not jid:
        return "error"
    existing = is_in_shortlist(uid, jid)
    with engine.begin() as conn:
        if existing:
            conn.execute(
                text("DELETE FROM public.candidate_shortlist WHERE firebase_uid = :uid AND job_id = :jid"),
                {"uid": uid, "jid": jid},
            )
            return "removed"
        dl_raw = str(job_obj.get("application_end_date") or "")[:10]
        dl_date = dl_raw if re.match(r"^\d{4}-\d{2}-\d{2}$", dl_raw) else None
        conn.execute(
            text(
                "INSERT INTO public.candidate_shortlist ("
                "  firebase_uid, job_id, job_title, institution, deadline_date, status, notes, checklist_json, created_at, updated_at"
                ") VALUES ("
                "  :uid, :jid, :ttl, :inst, CAST(:dl AS date), 'saved', '', CAST('[]' AS jsonb), NOW(), NOW()"
                ") ON CONFLICT (firebase_uid, job_id) DO UPDATE SET updated_at = NOW()"
            ),
            {
                "uid": uid,
                "jid": jid,
                "ttl": str(job_obj.get("title") or job_obj.get("position") or "Kamu İlanı")[:240],
                "inst": str(job_obj.get("institution") or "Kamu Kurumu")[:200],
                "dl": dl_date,
            },
        )
        return "added"


def toggle_shortlist_applied(uid: str, job_id: str) -> str:
    existing = is_in_shortlist(uid, job_id)
    if not existing:
        return "missing"
    new_status = "saved" if existing.get("status") == "applied" else "applied"
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE public.candidate_shortlist SET status = :st, updated_at = NOW() WHERE firebase_uid = :uid AND job_id = :jid"),
            {"st": new_status, "uid": uid, "jid": str(job_id)},
        )
    return new_status


# =============================================================================
# Bölüm Arama & Puan Ayrıştırma Yardımcıları (Saf Fonksiyonlar)
# =============================================================================

def search_osym_departments(
    query: str,
    edu_level: str,
    osym_codes: List[Dict[str, Any]],
    limit: int = 8,
) -> List[Dict[str, str]]:
    """Kullanıcının yazdığı bölüm adına göre uygun öğrenim düzeyindeki ÖSYM nitelik kodlarını arar."""
    q_fold = _tr_fold(query)
    if not q_fold:
        return []
    q_words = [w for w in q_fold.split() if len(w) >= 2]
    prefix_map = {"lisans": "4", "onlisans": "3", "ortaogretim": "2"}
    wanted_prefix = prefix_map.get(edu_level, "")

    scored: List[Tuple[int, str, Dict[str, str]]] = []
    for item in osym_codes:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or "").strip()
        if not code or item.get("category") not in (None, "mezuniyet"):
            continue
        if wanted_prefix and code[0] != wanted_prefix:
            continue
        title = str(item.get("title") or "").strip()
        kws = " ".join(str(k) for k in (item.get("keywords") or []))
        hay = _tr_fold(f"{code} {title} {kws}")
        title_fold = _tr_fold(title)

        score = 0
        if q_fold == code:
            score += 120
        if q_fold in title_fold:
            score += 80
        elif q_fold in hay:
            score += 50
        for w in q_words:
            if w in title_fold:
                score += 20
            elif w in hay:
                score += 10
        if score > 0:
            scored.append((score, code, {"code": code, "title": title[:60]}))

    scored.sort(key=lambda x: (-x[0], x[1]))
    return [row[2] for row in scored[:limit]]


def parse_scores_input(raw_text: str, edu_level: str) -> Optional[Dict[str, Any]]:
    """
    '81.4', 'P3:81.4 YDS:65', 'EKPSS:78 ALES:75', 'kura', 'KPSS yok' gibi metinleri ayrıştırır.
    Geçersizse None döner.
    """
    txt = (raw_text or "").strip()
    if not txt:
        return None
    low = _tr_fold(txt)

    if any(k in low for k in ("kpss'siz", "kpsssiz", "kpss yok", "kura", "puan yok", "yok")):
        return {
            "is_kpss_free": True,
            "kpss_scores": {"P3": None, "P93": None, "P94": None},
            "kpss_a_score": None,
            "yds_score": None,
            "ales_score": None,
            "ekpss_score": None,
        }

    normalized = txt.replace(",", ".")
    res: Dict[str, Any] = {
        "is_kpss_free": False,
        "kpss_scores": {},
        "kpss_a_score": None,
        "yds_score": None,
        "ales_score": None,
        "ekpss_score": None,
    }

    tagged_matches = re.findall(r"\b(P3|P93|P94|KPSSA|KPSS-A|P35|P48|YDS|YOKDIL|ALES|EKPSS|KPSS)\s*[:=\s]?\s*(\d{1,3}(?:\.\d{1,3})?)", normalized, re.IGNORECASE)
    if tagged_matches:
        for tag, num_str in tagged_matches:
            val = float(num_str)
            if not (0 <= val <= 100):
                continue
            t = tag.upper().replace("-", "")
            if t == "P3":
                res["kpss_scores"]["P3"] = val
            elif t == "P93":
                res["kpss_scores"]["P93"] = val
            elif t == "P94":
                res["kpss_scores"]["P94"] = val
            elif t in ("KPSSA", "P35", "P48"):
                res["kpss_a_score"] = val
            elif t in ("YDS", "YOKDIL"):
                res["yds_score"] = val
            elif t == "ALES":
                res["ales_score"] = val
            elif t == "EKPSS":
                res["ekpss_score"] = val
            elif t == "KPSS":
                key = {"lisans": "P3", "onlisans": "P93", "ortaogretim": "P94"}.get(edu_level, "P3")
                res["kpss_scores"][key] = val
        return res

    m_plain = re.fullmatch(r"\s*(\d{1,3}(?:\.\d{1,4})?)\s*", normalized)
    if m_plain:
        val = float(m_plain.group(1))
        if 0 <= val <= 100:
            key = {"lisans": "P3", "onlisans": "P93", "ortaogretim": "P94"}.get(edu_level, "P3")
            res["kpss_scores"][key] = val
            return res

    return None


def _normalize_job_id(raw_id: Any) -> str:
    s = str(raw_id or "").strip()
    if s.startswith("job-"):
        s = s[4:]
    return s


def _split_evaluation_buckets(
    eval_res: Dict[str, Any],
    jobs_by_id: Dict[str, Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    """Karar motoru sonucunu Telegram sekmelerine (verified, review_needed, near_miss, urgent) ayırır."""
    active_all = list(eval_res.get("active_matches") or [])
    verify_all = list(eval_res.get("verify_guide_jobs") or [])
    near_all = list(eval_res.get("near_misses") or eval_res.get("near_miss_jobs") or [])

    verified: List[Dict[str, Any]] = []
    review_needed: List[Dict[str, Any]] = []
    seen_review: set[str] = set()

    for m in active_all:
        jid = _normalize_job_id(m.get("id") or m.get("job_id"))
        raw_j = jobs_by_id.get(jid)
        if is_pdf_verified_match(m, raw_j):
            verified.append(m)
        else:
            if jid and jid not in seen_review:
                seen_review.add(jid)
                review_needed.append(m)

    for m in verify_all:
        jid = _normalize_job_id(m.get("id") or m.get("job_id"))
        if jid and jid not in seen_review:
            seen_review.add(jid)
            review_needed.append(m)

    urgent: List[Dict[str, Any]] = []
    seen_urg: set[str] = set()
    for m in verified + review_needed:
        jid = _normalize_job_id(m.get("id") or m.get("job_id"))
        dl = m.get("days_to_end")
        if jid and dl is not None and 0 <= dl <= 3 and jid not in seen_urg:
            seen_urg.add(jid)
            urgent.append(m)
    urgent.sort(key=lambda x: (int(x.get("days_to_end") or 99), -(x.get("score") or 0)))

    return {
        "matches": verified,
        "review": review_needed,
        "nearmiss": near_all,
        "urgent": urgent,
    }


def _evaluate_for_member(member_row: Dict[str, Any], cache: JobDataCache) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, List[Dict[str, Any]]]]:
    profile = build_member_profile(member_row)
    eval_res = evaluate_profile_matches(
        profile,
        cache.jobs,
        historical_placements=cache.historical,
        osym_codes=cache.osym_codes,
        ref_date=_today_tsi(),
    )
    buckets = _split_evaluation_buckets(eval_res, cache.jobs_by_id)
    return profile, eval_res, buckets


def clamp_page(total_items: int, page: int, page_size: int = PAGE_SIZE) -> Tuple[int, int]:
    total_pages = max(1, (total_items + page_size - 1) // page_size)
    safe_page = max(0, min(int(page), total_pages - 1))
    return safe_page, total_pages


# =============================================================================
# HTML Mesaj & Kart Oluşturucuları
# =============================================================================

def _format_profile_summary_html(member_row: Dict[str, Any], profile: Dict[str, Any], buckets: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> str:
    edu = EDU_LABELS.get(str(profile.get("education_level") or "lisans"), "Lisans")
    dept = str(profile.get("department_text") or "Belirtilmedi")
    codes = ", ".join(profile.get("dept_osym_codes") or []) or "Genel"
    ks = profile.get("kpss_scores") if isinstance(profile.get("kpss_scores"), dict) else {}
    score_parts: List[str] = []
    for k in ("P3", "P93", "P94"):
        if ks.get(k) is not None:
            score_parts.append(f"{k}: {ks[k]}")
    if profile.get("kpss_a_score") is not None:
        score_parts.append(f"KPSS-A: {profile['kpss_a_score']}")
    if profile.get("ekpss_score") is not None:
        score_parts.append(f"EKPSS: {profile['ekpss_score']}")
    if profile.get("ales_score") is not None:
        score_parts.append(f"ALES: {profile['ales_score']}")
    if profile.get("yds_score") is not None:
        score_parts.append(f"YDS: {profile['yds_score']}")
    score_txt = " | ".join(score_parts) if score_parts else "KPSS'siz / Kura Modu"

    cities = ", ".join(profile.get("preferred_cities") or ["Türkiye Geneli"])
    mil = MILITARY_LABELS.get(str(profile.get("military_status") or "muaf"), "Belirtilmedi")
    gen = GENDER_LABELS.get(str(profile.get("gender") or "belirtilmedi"), "Belirtilmedi")
    certs = ", ".join(profile.get("cert_osym_codes") or []) or "Yok"
    ref_code = str(member_row.get("referral_code") or "-")
    uid = str(member_row.get("firebase_uid") or "")
    acct_type = "Telegram Üyesi" if uid.startswith("tg_") else "Web + Telegram Bağlı Hesap"

    lines = [
        "👤 <b>Atama Robotu Profilin</b>",
        f"• Hesap: <i>{html.escape(acct_type)}</i> (Kod: <code>{html.escape(ref_code)}</code>)",
        f"• Öğrenim: <b>{html.escape(edu)}</b>",
        f"• Bölüm / Kodlar: <b>{html.escape(dept)}</b> (<code>{html.escape(codes)}</code>)",
        f"• Puanlar: <b>{html.escape(score_txt)}</b>",
        f"• Doğum / Cinsiyet / Askerlik: {html.escape(str(profile.get('birth_year') or '-'))} • {html.escape(gen)} • {html.escape(mil)}",
        f"• Şehir Tercihi: <b>{html.escape(cities)}</b>",
        f"• Belgeler: <code>{html.escape(certs)}</code>",
    ]
    if buckets is not None:
        lines.extend([
            "",
            "📊 <b>Anlık Canlı Tarama Özeti:</b>",
            f"  🎯 PDF-Doğrulanmış Uygun: <b>{len(buckets['matches'])}</b>",
            f"  🔍 PDF İncelemesi Gereken: <b>{len(buckets['review'])}</b>",
            f"  ⚡ Kıl Payı Fırsat: <b>{len(buckets['nearmiss'])}</b>",
            f"  ⏳ Son 3 Gün Acil: <b>{len(buckets['urgent'])}</b>",
        ])
    return "\n".join(lines)


def format_list_page_html(
    list_type: str,
    items: List[Dict[str, Any]],
    page: int,
    extra_note: str = "",
) -> Tuple[str, List[List[Dict[str, str]]]]:
    headers = {
        "matches": ("🎯 PDF-Doğrulanmış Uygun İlanlar", "Profiline birebir uyan ve PDF kadro satırı doğrulanmış ilanlar:"),
        "review": ("🔍 PDF'i Okunamayan / İncelenmesi Gerekenler", "PDF/ek belgesi otomatik okunamadı ama ön şartların tutuyor. Başvuru öncesi resmi ilanı incele:"),
        "nearmiss": ("⚡ Kıl Payı Kaçan Fırsatlar", "Küçük bir eksik (sertifika/puan/dil) nedeniyle kaçan ilanlar:"),
        "urgent": ("⏳ Son 3 Gün İçinde Kapananlar", "Başvuru süresi bitmek üzere olan uyumlu ilanlar:"),
        "search": ("🔎 Arama Sonuçları", extra_note or "Canlı ilan veritabanındaki eşleşmeler:"),
    }
    title, subtitle = headers.get(list_type, ("📋 İlan Listesi", ""))
    safe_page, total_pages = clamp_page(len(items), page)

    if not items:
        empty_msg = (
            f"<b>{title}</b>\n\n"
            "Bu kategoride şu an açık ilan bulunamadı.\n"
            "• <b>👤 Profilim & Düzenle</b> üzerinden şehir veya alım kanallarını (4/B, İŞKUR, Akademik) genişletebilirsiniz."
        )
        return empty_msg, [[{"text": "👤 Profili Düzenle", "callback_data": "wiz:menu:0"}]]

    start = safe_page * PAGE_SIZE
    slice_items = items[start:start + PAGE_SIZE]
    lines = [
        f"<b>{title} ({len(items)})</b>",
        f"<i>{html.escape(subtitle)}</i>",
        "",
    ]

    num_buttons: List[Dict[str, str]] = []
    for idx, item in enumerate(slice_items, start=1):
        jid = _normalize_job_id(item.get("id") or item.get("job_id"))
        inst = html.escape(str(item.get("institution") or "Kamu Kurumu")[:75])
        ttl = html.escape(str(item.get("title") or item.get("position") or "İlan")[:85])
        city = html.escape(str(item.get("city") or "Türkiye Geneli")[:35])
        dl = item.get("days_to_end")
        end_str = html.escape(str(item.get("end_date_str") or item.get("application_end_date") or "-"))
        dl_badge = "🔴 Son Gün!" if dl == 0 else (f"🟠 {dl}g" if dl is not None and dl <= 3 else f"⏳ {end_str}")

        if list_type == "nearmiss":
            blocker = html.escape(str(item.get("primary_blocker") or (item.get("blockers") or ["Eksik şart"])[0])[:95])
            meta = f"📍 {city} | {dl_badge}\n   ⚠️ {blocker}"
        elif list_type == "review":
            meta = f"📍 {city} | {dl_badge} | 🔍 <i>Resmi kılavuzu incele</i>"
        elif list_type == "search":
            badge = str(item.get("_search_badge") or "✅ İlan")
            meta = f"{badge} | 📍 {city} | {dl_badge}"
        else:
            sc = int(item.get("score") or 0)
            meta = f"🎯 %{sc} Uyum | 📍 {city} | {dl_badge}"

        lines.append(f"<b>{idx}. {inst}</b> — {ttl}\n   {meta}")
        num_buttons.append({"text": f"{idx}️⃣ İncele", "callback_data": f"job:{list_type}:{safe_page}:{jid}"})

    lines.append(f"\n📄 <i>Sayfa {safe_page + 1} / {total_pages}</i>")

    keyboard: List[List[Dict[str, str]]] = []
    for i in range(0, len(num_buttons), 3):
        keyboard.append(num_buttons[i:i + 3])

    nav_row: List[Dict[str, str]] = []
    if safe_page > 0:
        nav_row.append({"text": "◀️ Önceki", "callback_data": f"lst:{list_type}:{safe_page - 1}"})
    nav_row.append({"text": f"{safe_page + 1}/{total_pages}", "callback_data": "noop"})
    if safe_page + 1 < total_pages:
        nav_row.append({"text": "Sonraki ▶️", "callback_data": f"lst:{list_type}:{safe_page + 1}"})
    if len(nav_row) > 1:
        keyboard.append(nav_row)

    return "\n".join(lines), keyboard


def format_job_detail_html(
    job_id: str,
    match_obj: Optional[Dict[str, Any]],
    raw_job: Optional[Dict[str, Any]],
    list_type: str,
    page: int,
    in_shortlist: bool,
) -> Tuple[str, List[List[Dict[str, str]]]]:
    src = match_obj or raw_job or {}
    raw = raw_job or match_obj or {}
    inst = html.escape(str(src.get("institution") or raw.get("institution") or "Kamu Kurumu"))
    ttl = html.escape(str(src.get("title") or raw.get("title") or "Personel Alım İlanı"))
    city = html.escape(str(src.get("city") or raw.get("city") or "Türkiye Geneli"))
    quota = html.escape(str(src.get("quota_display") or raw.get("quota_display") or raw.get("total_positions") or "-"))
    end_str = html.escape(str(src.get("end_date_str") or raw.get("end_date_str") or raw.get("application_end_date") or "-"))
    dl = src.get("days_to_end")
    dl_txt = "🔴 BUGÜN SON GÜN" if dl == 0 else (f"Son {dl} gün" if dl is not None and dl >= 0 else "")

    verified = is_pdf_verified_match(src, raw)
    bucket = str(src.get("bucket") or "")

    lines = [
        f"🏛️ <b>{inst}</b>",
        f"📌 <b>{ttl}</b>",
        "",
        f"📍 <b>Şehir:</b> {city}",
        f"👥 <b>Kontenjan:</b> {quota}",
        f"📅 <b>Son Başvuru:</b> {end_str}" + (f" ({dl_txt})" if dl_txt else ""),
    ]

    if match_obj:
        sc = int(match_obj.get("score") or 0)
        band = html.escape(str(match_obj.get("band") or ""))
        if bucket == "ELIGIBLE" and verified:
            lines.append(f"🎯 <b>Durum:</b> ✅ PDF-Doğrulanmış Uygun (%{sc} • {band})")
        elif not verified or bucket == "VERIFY_GUIDE":
            lines.append("🔍 <b>Durum:</b> PDF okunamadı / İncelenmesi Gereken İlan")
            lines.append("<i>Ön şartların profilinle uyuşuyor ancak PDF/ek kadro tablosu otomatik çözülemedi. Başvuru öncesi resmi ilandan bölüm ve özel şartları teyit et.</i>")
        elif bucket == "NEAR_MISS":
            lines.append(f"⚡ <b>Durum:</b> Kıl Payı Fırsat (%{sc})")
        elif bucket == "ELIMINATED":
            lines.append("❌ <b>Durum:</b> Elenen İlan")

        matched_pos = list(match_obj.get("matched_positions") or [])
        if matched_pos:
            lines.append("")
            lines.append(f"📋 <b>Sana Uygun Kadrolar ({len(matched_pos)}):</b>")
            for p in matched_pos[:4]:
                unvan = html.escape(str(p.get("unvan") or "Kadro")[:70])
                adet = p.get("adet") or "-"
                min_k = p.get("min_kpss")
                st = p.get("score_type") or ""
                kpss_info = f" • {st} ≥ {min_k}" if min_k else " • KPSS'siz"
                lines.append(f"  • <b>{unvan}</b> ({adet} adet{html.escape(kpss_info)})")

        reasons = list(match_obj.get("reasons") or [])
        if reasons and bucket == "ELIGIBLE":
            lines.append("")
            lines.append("💡 <b>Neden Uygun?</b>")
            for r in reasons[:3]:
                lines.append(f"  • {html.escape(str(r)[:140])}")

        blockers = list(match_obj.get("blockers") or [])
        if blockers:
            lines.append("")
            lines.append("⚠️ <b>Dikkat / Eksik Şartlar:</b>")
            for b in blockers[:3]:
                lines.append(f"  • {html.escape(str(b)[:140])}")

    pdf_sum = str(raw.get("pdf_summary") or src.get("pdf_summary") or "").strip()
    if pdf_sum:
        lines.append("")
        lines.append(f"📝 <b>Özet:</b> {html.escape(pdf_sum[:320])}")

    detail_path = str(src.get("detail_url") or raw.get("detail_url") or "").strip()
    site_url = f"{SITE_BASE_URL}{detail_path}" if detail_path.startswith("/") else _safe_https_url(detail_path)
    pdf_or_src = _safe_https_url(raw.get("pdf_url") or src.get("pdf_url") or raw.get("source_url") or src.get("source_url"))

    keyboard: List[List[Dict[str, str]]] = []
    link_row: List[Dict[str, str]] = []
    if site_url:
        link_row.append({"text": "🌐 İlan Detayı (Site)", "url": site_url})
    if pdf_or_src:
        link_row.append({"text": "📄 Resmi PDF / Kaynak", "url": pdf_or_src})
    if link_row:
        keyboard.append(link_row)

    sl_label = "🗑️ Sepetten Çıkar" if in_shortlist else "⭐ Sepete Ekle"
    keyboard.append([
        {"text": sl_label, "callback_data": f"sl_tog:{list_type}:{page}:{job_id}"},
        {"text": "◀️ Listeye Dön", "callback_data": f"lst:{list_type}:{page}"},
    ])
    return "\n".join(lines), keyboard


# =============================================================================
# 6 Adımlı Etkileşimli Sihirbaz & Bildirim Paneli Görünümleri
# =============================================================================

def _send_or_edit_wizard(
    bot_token: str,
    chat_id: str,
    message_id: Optional[int],
    step: int,
    member_row: Dict[str, Any],
    cache: JobDataCache,
) -> None:
    prof = build_member_profile(member_row)
    edu = str(prof.get("education_level") or "lisans")
    sess = _get_session(chat_id)

    if step == 1:
        sess["mode"] = None
        txt = (
            "🎓 <b>Adım 1/6 — Öğrenim Düzeyin</b>\n\n"
            f"Mevcut seçim: <b>{html.escape(EDU_LABELS.get(edu, edu))}</b>\n"
            "En son mezun olduğun (veya mezun olacağın) öğrenim düzeyini seç:"
        )
        kb = [
            [{"text": ("✅ " if edu == "ilkogretim" else "") + "İlköğretim / Kura", "callback_data": "wiz:edu:ilkogretim"}],
            [{"text": ("✅ " if edu == "ortaogretim" else "") + "Ortaöğretim (Lise)", "callback_data": "wiz:edu:ortaogretim"}],
            [{"text": ("✅ " if edu == "onlisans" else "") + "Ön Lisans (2 Yıllık)", "callback_data": "wiz:edu:onlisans"}],
            [{"text": ("✅ " if edu == "lisans" else "") + "Lisans (4+ Yıllık)", "callback_data": "wiz:edu:lisans"}],
            [{"text": "İleri: Bölüm Seç ➡️", "callback_data": "wiz:go:2"}],
        ]
        _edit_or_send(bot_token, chat_id, message_id, txt, kb)
        return

    if step == 2:
        sess["mode"] = "wiz_dept_input"
        codes = list(prof.get("dept_osym_codes") or [])
        txt = (
            "📚 <b>Adım 2/6 — Bölüm &amp; ÖSYM Nitelik Kodu</b>\n\n"
            f"Öğrenim: <b>{html.escape(EDU_LABELS.get(edu, edu))}</b>\n"
            f"Seçili Kodlar: <code>{html.escape(', '.join(codes) or 'Yok')}</code>\n\n"
            "✍️ <b>Bölüm adını yazıp gönder</b> (ör. <i>Hemşirelik</i>, <i>Bilgisayar</i>, <i>İşletme</i>, <i>Adalet</i>) "
            "veya aşağıdaki genel kod butonunu kullan:"
        )
        kb: List[List[Dict[str, str]]] = []
        for h in (sess.get("dept_hits") or [])[:6]:
            c = h["code"]
            mark = "✅ " if c in codes else "➕ "
            kb.append([{"text": f"{mark}{c} — {h['title'][:38]}", "callback_data": f"wiz:dept:{c}"}])
        def_code, def_label = DEFAULT_OSYM_BY_EDU.get(edu, ("4001", "Herhangi Lisans (4001)"))
        if def_code:
            mark = "✅ " if def_code in codes else "➕ "
            kb.append([{"text": f"{mark}{def_label}", "callback_data": f"wiz:dept:{def_code}"}])
        kb.append([
            {"text": "⬅️ Öğrenim", "callback_data": "wiz:go:1"},
            {"text": "Devam Et ➡️", "callback_data": "wiz:go:3"},
        ])
        _edit_or_send(bot_token, chat_id, message_id, txt, kb)
        return

    if step == 3:
        sess["mode"] = "wiz_score_input"
        ks = prof.get("kpss_scores") if isinstance(prof.get("kpss_scores"), dict) else {}
        sc_key = {"lisans": "P3", "onlisans": "P93", "ortaogretim": "P94"}.get(edu, "P3")
        cur_sc = ks.get(sc_key)
        ex_date = str(prof.get("kpss_exam_date") or "2026-09-06")
        txt = (
            "📊 <b>Adım 3/6 — KPSS / EKPSS / ALES / YDS Puanı</b>\n\n"
            f"Mevcut {sc_key}: <b>{cur_sc if cur_sc is not None else 'Girilmedi / KPSS-siz'}</b>\n"
            f"YDS: <b>{prof.get('yds_score') or '-'}</b> | ALES: <b>{prof.get('ales_score') or '-'}</b> | EKPSS: <b>{prof.get('ekpss_score') or '-'}</b>\n"
            f"Sınav Tarihi: <code>{html.escape(ex_date or '-')}</code>\n\n"
            "👇 Hızlı puan seçebilir veya sohbete doğrudan puanını yazabilirsin\n"
            "(ör. <code>81.4</code> veya <code>P3:81.4 YDS:65</code> veya <code>EKPSS:78</code>):"
        )
        kb = [
            [
                {"text": "KPSS'siz / Kura", "callback_data": "wiz:score:none"},
                {"text": "65", "callback_data": "wiz:score:65"},
                {"text": "70", "callback_data": "wiz:score:70"},
            ],
            [
                {"text": "75", "callback_data": "wiz:score:75"},
                {"text": "80", "callback_data": "wiz:score:80"},
                {"text": "85", "callback_data": "wiz:score:85"},
                {"text": "90", "callback_data": "wiz:score:90"},
            ],
            [
                {"text": ("✅ " if ex_date == "2026-09-06" else "") + "2026 KPSS", "callback_data": "wiz:kdate:2026-09-06"},
                {"text": ("✅ " if ex_date == "2024-07-14" else "") + "2024 KPSS", "callback_data": "wiz:kdate:2024-07-14"},
                {"text": ("✅ " if ex_date == "2024-04-28" else "") + "2024 EKPSS", "callback_data": "wiz:kdate:2024-04-28"},
            ],
            [
                {"text": "⬅️ Bölüm", "callback_data": "wiz:go:2"},
                {"text": "Devam Et ➡️", "callback_data": "wiz:go:4"},
            ],
        ]
        _edit_or_send(bot_token, chat_id, message_id, txt, kb)
        return

    if step == 4:
        sess["mode"] = "wiz_birth_input"
        mil = str(prof.get("military_status") or "muaf")
        gen = str(prof.get("gender") or "belirtilmedi")
        byear = prof.get("birth_year") or 1998
        txt = (
            "🪪 <b>Adım 4/6 — Doğum Yılı, Cinsiyet &amp; Askerlik</b>\n\n"
            f"Doğum Yılı: <b>{byear}</b> (Değiştirmek için sohbete yıl yaz, ör. <code>1999</code>)\n"
            f"Cinsiyet: <b>{GENDER_LABELS.get(gen, gen)}</b>\n"
            f"Askerlik: <b>{MILITARY_LABELS.get(mil, mil)}</b>"
        )
        kb = [
            [
                {"text": ("✅ " if gen == "erkek" else "") + "Erkek", "callback_data": "wiz:gen:erkek"},
                {"text": ("✅ " if gen == "kadin" else "") + "Kadın", "callback_data": "wiz:gen:kadin"},
            ],
            [
                {"text": ("✅ " if mil == "yapildi" else "") + "Askerlik Yapıldı", "callback_data": "wiz:mil:yapildi"},
                {"text": ("✅ " if mil == "tecilli" else "") + "Tecilli", "callback_data": "wiz:mil:tecilli"},
                {"text": ("✅ " if mil == "muaf" else "") + "Muaf", "callback_data": "wiz:mil:muaf"},
            ],
            [
                {"text": "⬅️ Puan", "callback_data": "wiz:go:3"},
                {"text": "Devam Et ➡️", "callback_data": "wiz:go:5"},
            ],
        ]
        _edit_or_send(bot_token, chat_id, message_id, txt, kb)
        return

    if step == 5:
        sess["mode"] = "wiz_city_input"
        cities = list(prof.get("preferred_cities") or ["Türkiye Geneli"])
        o4b = prof.get("open_to_4b", True)
        oisk = prof.get("open_to_iskur", True)
        oask = prof.get("open_to_askeri", True)
        oaca = prof.get("open_to_academic", False)
        txt = (
            "📍 <b>Adım 5/6 — Şehir &amp; Alım Türü Tercihi</b>\n\n"
            f"Seçili İller: <b>{html.escape(', '.join(cities))}</b>\n"
            "İstersen sohbete başka il adı yazabilirsin (ör. <i>Trabzon</i>, <i>Gaziantep</i>)."
        )
        kb: List[List[Dict[str, str]]] = []
        city_btns = [
            {"text": ("✅ " if c in cities else "") + c, "callback_data": f"wiz:city:{c}"}
            for c in POPULAR_CITIES
        ]
        for i in range(0, len(city_btns), 2):
            kb.append(city_btns[i:i + 2])
        kb.append([
            {"text": ("🟢 " if o4b else "⚪ ") + "4/B Sözleşmeli", "callback_data": "wiz:flag:open_to_4b"},
            {"text": ("🟢 " if oisk else "⚪ ") + "İŞKUR İşçi", "callback_data": "wiz:flag:open_to_iskur"},
        ])
        kb.append([
            {"text": ("🟢 " if oask else "⚪ ") + "Askeri/Emniyet", "callback_data": "wiz:flag:open_to_askeri"},
            {"text": ("🟢 " if oaca else "⚪ ") + "Akademik", "callback_data": "wiz:flag:open_to_academic"},
        ])
        kb.append([
            {"text": "⬅️ Kişisel", "callback_data": "wiz:go:4"},
            {"text": "Devam Et ➡️", "callback_data": "wiz:go:6"},
        ])
        _edit_or_send(bot_token, chat_id, message_id, txt, kb)
        return

    sess["mode"] = None
    certs = list(prof.get("cert_osym_codes") or [])
    dis = bool(prof.get("disability_status"))
    txt = (
        "📜 <b>Adım 6/6 — Özel Belgeler &amp; Sertifikalar</b>\n\n"
        f"Seçili Belgeler: <code>{html.escape(', '.join(certs) or 'Yok')}</code>\n"
        "Sahip olduğun belgeleri işaretle ve kaydet:"
    )
    kb = [
        [{"text": ("✅ " if code in certs else "➕ ") + lbl, "callback_data": f"wiz:cert:{code}"}]
        for code, lbl in CERT_CHOICES
    ]
    kb.append([{"text": ("✅ " if dis else "➕ ") + "Engelli Raporum / EKPSS Hakkım Var", "callback_data": "wiz:flag:disability"}])
    kb.append([
        {"text": "⬅️ Şehir", "callback_data": "wiz:go:5"},
        {"text": "✅ Kaydet & İlanları Tara", "callback_data": "wiz:finish:1"},
    ])
    _edit_or_send(bot_token, chat_id, message_id, txt, kb)


def _format_notifications_panel(member_row: Dict[str, Any]) -> Tuple[str, List[List[Dict[str, str]]]]:
    prof = build_member_profile(member_row)
    ch = resolve_notification_channels(member_row, prof)
    ref_code = str(member_row.get("referral_code") or "-")
    uid = str(member_row.get("firebase_uid") or "")
    cid = str(member_row.get("telegram_chat_id") or "")

    def badge(b: bool) -> str:
        return "🟢 Açık" if b else "⚪ Kapalı"

    txt = (
        "🔔 <b>Günlük Bildirim &amp; Hesap Kontrol Merkezi</b>\n\n"
        f"• Chat ID: <code>{html.escape(cid)}</code>\n"
        f"• Bağlantı / Davet Kodun: <code>{html.escape(ref_code)}</code>\n"
        f"• Hesap Tipi: <i>{'Telegram Üyesi' if uid.startswith('tg_') else 'Web + Telegram Bağlı'}</i>\n\n"
        "⚙️ <b>Otomatik Uyarı Tercihleri (Günde 2 Kez Tarama):</b>\n"
        f"  1. Telegram Anlık Bildirimler: <b>{badge(ch['telegram_enabled'])}</b>\n"
        f"  2. Yeni PDF-Doğrulanmış İlanlar: <b>{badge(ch['alert_new_match'])}</b>\n"
        f"  3. PDF Okunamayan / İncelenmesi Gerekenler: <b>{badge(ch['alert_review_needed'])}</b>\n"
        f"  4. Son 3 Gün Acil Uyarılar: <b>{badge(ch['alert_deadline_3d'])}</b>"
    )
    kb = [
        [{"text": f"Telegram Bildirimleri: {badge(ch['telegram_enabled'])}", "callback_data": "ntf:tog:telegram_enabled"}],
        [{"text": f"Yeni PDF İlanlar: {badge(ch['alert_new_match'])}", "callback_data": "ntf:tog:alert_new_match"}],
        [{"text": f"PDF İncelenmesi Gerekenler: {badge(ch['alert_review_needed'])}", "callback_data": "ntf:tog:alert_review_needed"}],
        [{"text": f"Son 3 Gün Acil Uyarı: {badge(ch['alert_deadline_3d'])}", "callback_data": "ntf:tog:alert_deadline_3d"}],
        [{"text": "🧪 Kişisel Günlük Özeti Şimdi Gönder", "callback_data": "ntf:test:1"}],
        [
            {"text": "🔑 Site Hesabına Bağlan", "callback_data": "auth:login_prompt"},
            {"text": "🚪 Çıkış Yap", "callback_data": "auth:logout"},
        ],
    ]
    return txt, kb


def _show_shortlist_view(bot_token: str, chat_id: str, message_id: Optional[int], member_row: Dict[str, Any], page: int) -> None:
    uid = str(member_row["firebase_uid"])
    items = fetch_shortlist(uid)
    safe_page, total_pages = clamp_page(len(items), page)
    if not items:
        _edit_or_send(
            bot_token,
            chat_id,
            message_id,
            "⭐ <b>Favorilerim (Tercih Sepeti)</b>\n\nHenüz sepetine eklediğin bir ilan yok. İlan detay kartından <b>⭐ Sepete Ekle</b> diyerek takip listene alabilirsin.",
            [[{"text": "🎯 Uygun İlanları Aç", "callback_data": "lst:matches:0"}]],
        )
        return

    slice_items = items[safe_page * PAGE_SIZE:(safe_page + 1) * PAGE_SIZE]
    st_map = {"saved": "📌 Takip", "applied": "✅ Başvuruldu", "interview": "🎤 Mülakat", "archived": "📦 Arşiv"}
    lines = [f"⭐ <b>Favorilerim / Tercih Sepetim ({len(items)})</b>", ""]
    kb: List[List[Dict[str, str]]] = []
    for i, it in enumerate(slice_items, start=1):
        jid = _normalize_job_id(it.get("job_id"))
        inst = html.escape(str(it.get("institution") or "Kurum")[:60])
        ttl = html.escape(str(it.get("job_title") or "İlan")[:75])
        st = st_map.get(str(it.get("status") or "saved"), "📌 Takip")
        dl = str(it.get("deadline_date") or "-")
        lines.append(f"<b>{i}. {inst}</b> — {ttl}\n   {st} | 📅 Son: {dl}")
        kb.append([
            {"text": f"{i}️⃣ İncele", "callback_data": f"job:shortlist:{safe_page}:{jid}"},
            {"text": "Başvurdum" if it.get("status") != "applied" else "Başvuruldu ✓", "callback_data": f"sl_app:{safe_page}:{jid}"},
        ])
    nav: List[Dict[str, str]] = []
    if safe_page > 0:
        nav.append({"text": "◀️ Önceki", "callback_data": f"lst:shortlist:{safe_page - 1}"})
    nav.append({"text": f"{safe_page + 1}/{total_pages}", "callback_data": "noop"})
    if safe_page + 1 < total_pages:
        nav.append({"text": "Sonraki ▶️", "callback_data": f"lst:shortlist:{safe_page + 1}"})
    if len(nav) > 1:
        kb.append(nav)
    _edit_or_send(bot_token, chat_id, message_id, "\n".join(lines), kb)


def _search_jobs_for_member(
    query: str,
    member_row: Optional[Dict[str, Any]],
    cache: JobDataCache,
) -> Tuple[List[Dict[str, Any]], str]:
    q_fold = _tr_fold(query)
    if not q_fold:
        return [], ""
    q_words = [w for w in q_fold.split() if len(w) >= 2] or [q_fold]

    eval_map: Dict[str, Dict[str, Any]] = {}
    if member_row:
        _, eval_res, _ = _evaluate_for_member(member_row, cache)
        for m in (
            list(eval_res.get("active_matches") or [])
            + list(eval_res.get("verify_guide_jobs") or [])
            + list(eval_res.get("near_misses") or [])
            + list(eval_res.get("eliminated_jobs") or [])
        ):
            jid = _normalize_job_id(m.get("id") or m.get("job_id"))
            if jid and jid not in eval_map:
                eval_map[jid] = m

    hits: List[Dict[str, Any]] = []
    for raw in cache.jobs:
        hay = _tr_fold(f"{raw.get('institution','')} {raw.get('title','')} {raw.get('city','')} {raw.get('category','')} {raw.get('pdf_summary','')}")
        if all(w in hay for w in q_words):
            jid = _normalize_job_id(raw.get("id"))
            m = eval_map.get(jid)
            item = dict(m or raw)
            if m:
                b = m.get("bucket")
                if b == "ELIGIBLE" and is_pdf_verified_match(m, raw):
                    item["_search_badge"] = f"✅ Uygun (%{int(m.get('score') or 0)})"
                elif b in ("VERIFY_GUIDE", "ELIGIBLE"):
                    item["_search_badge"] = "🔍 İncelenmeli"
                elif b == "NEAR_MISS":
                    item["_search_badge"] = "⚡ Kıl Payı"
                else:
                    item["_search_badge"] = "❌ Elenen"
            else:
                item["_search_badge"] = "🔍 PDF" if is_pdf_verified_match(raw, raw) else "📄 İlan"
            hits.append(item)
    return hits, f"“{query}” araması ({len(hits)} sonuç):"


def _send_guest_welcome(bot_token: str, chat_id: str, reason: str = "") -> None:
    intro = f"{reason}\n\n" if reason else ""
    txt = (
        intro
        + "🤖 <b>Kamu Personel Rehberi — Telegram Atama &amp; Bildirim Robotu</b>\n\n"
        "Profiline (öğrenim, bölüm/ÖSYM kodu, KPSS/EKPSS/ALES/YDS, şehir, askerlik) göre tüm açık kamu ilanlarını "
        "tarayıp <b>PDF-doğrulanmış</b> uygun kadroları ve <b>PDF'i okunamayan / inceleme gereken</b> fırsatları burada görebilir, günlük bildirim alabilirsin.\n\n"
        "Başlamak için bir seçenek seç:"
    )
    inline_kb = [
        [{"text": "🆕 Telegram'dan Hızlı Kayıt Ol", "callback_data": "auth:register"}],
        [{"text": "🔑 Site Hesabımla Giriş Yap (Kod / E-posta)", "callback_data": "auth:login_prompt"}],
    ]
    _send_msg(bot_token, chat_id, txt, reply_markup=_build_main_reply_keyboard(False))
    _send_msg(bot_token, chat_id, "👇 Hesap işlemini seç:", reply_markup={"inline_keyboard": inline_kb})


def _send_help(bot_token: str, chat_id: str, logged_in: bool) -> None:
    txt = (
        "ℹ️ <b>Atama Robotu Kullanım Kılavuzu</b>\n\n"
        "<b>Komutlar:</b>\n"
        "• /start — Ana menü ve hesap durumu\n"
        "• /ilanlar — Profiline uygun PDF-doğrulanmış ilanlar\n"
        "• /incele — PDF okunamayan, manuel inceleme gereken uyumlu ilanlar\n"
        "• /kilpayi — Küçük eksiklerle kaçan kıl payı fırsatlar\n"
        "• /acil — Son 3 gün içinde kapanan ilanlar\n"
        "• /ara <i>kelime</i> — Kurum/şehir/unvan arama (ör. <code>/ara ankara</code>)\n"
        "• /sepet — Favori / başvurulan ilanlar listesi\n"
        "• /profil — Profil özeti ve 6 adımlı düzenleme sihirbazı\n"
        "• /bildirim — Günlük bildirim anahtarları ve anlık test özeti\n"
        "• /id — Telegram Chat ID numaran\n\n"
        f"🌐 Web Atama Robotu: {ROBOT_URL}"
    )
    _send_msg(bot_token, chat_id, txt, reply_markup=_build_main_reply_keyboard(logged_in))


def _send_member_home(bot_token: str, chat_id: str, member_row: Dict[str, Any], cache: JobDataCache, prefix: str = "") -> None:
    prof, _, buckets = _evaluate_for_member(member_row, cache)
    summary_txt = _format_profile_summary_html(member_row, prof, buckets)
    full_txt = (f"{prefix}\n\n{summary_txt}" if prefix else summary_txt)
    _send_msg(bot_token, chat_id, full_txt, reply_markup=_build_main_reply_keyboard(True))


# =============================================================================
# Güncelleme (Message + CallbackQuery) Yönlendiricisi
# =============================================================================

def _dispatch_list(
    bot_token: str,
    chat_id: str,
    message_id: Optional[int],
    member_row: Optional[Dict[str, Any]],
    cache: JobDataCache,
    list_type: str,
    page: int,
) -> None:
    if list_type == "shortlist":
        if not member_row:
            _send_guest_welcome(bot_token, chat_id, "🔒 Tercih Sepetini görmek için kayıt ol veya giriş yap.")
            return
        _show_shortlist_view(bot_token, chat_id, message_id, member_row, page)
        return

    if list_type == "search":
        q = str(_get_session(chat_id).get("last_search") or "").strip()
        hits, note = _search_jobs_for_member(q, member_row, cache)
        txt, kb = format_list_page_html("search", hits, page, extra_note=note)
        _edit_or_send(bot_token, chat_id, message_id, txt, kb)
        return

    if not member_row:
        _send_guest_welcome(bot_token, chat_id, "🔒 Kişisel ilan analizi için önce ücretsiz kayıt ol veya site hesabınla giriş yap.")
        return

    _, _, buckets = _evaluate_for_member(member_row, cache)
    items = buckets.get(list_type, [])
    txt, kb = format_list_page_html(list_type, items, page)
    _edit_or_send(bot_token, chat_id, message_id, txt, kb)


def _handle_message(bot_token: str, msg: Dict[str, Any], cache: JobDataCache) -> None:
    chat = msg.get("chat") or {}
    if str(chat.get("type") or "") != "private":
        return
    raw_cid = chat.get("id")
    if raw_cid is None:
        return
    cid = str(raw_cid).strip()
    if not re.match(r"^-?\d+$", cid):
        return

    user_info = msg.get("from") or {}
    tg_full_name = " ".join(
        p for p in (str(user_info.get("first_name") or "").strip(), str(user_info.get("last_name") or "").strip()) if p
    ) or str(user_info.get("username") or "Telegram Adayı")

    text_msg = str(msg.get("text") or "").strip()
    if not text_msg:
        return

    sess = _get_session(cid)
    member = get_member_by_chat_id(cid)

    # 1. Deep-link /start link_<CODE> veya /start id
    link_m = re.match(r"^/start(?:@\w+)?\s+link_([A-Za-z0-9_-]{4,32})$", text_msg, re.IGNORECASE)
    if link_m:
        sess["mode"] = None
        res = login_by_code_or_email(cid, link_m.group(1))
        if res.get("ok") and res.get("member"):
            _send_member_home(
                bot_token,
                cid,
                res["member"],
                cache,
                prefix="✅ <b>Web Hesabın Başarıyla Bağlandı!</b> Sitedeki profilin ve sepetin Telegram ile senkronize edildi.",
            )
        else:
            _send_guest_welcome(
                bot_token,
                cid,
                f"⚠️ Bağlantı kodu eşleşmedi. Chat ID numaran: <code>{html.escape(cid)}</code>",
            )
        return

    if re.match(r"^/start(?:@\w+)?\s+id$", text_msg, re.IGNORECASE) or re.match(r"^/id(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
        _send_msg(
            bot_token,
            cid,
            f"🆔 Telegram Chat ID numaran:\n<code>{html.escape(cid)}</code>\n\n"
            "Site → Profil Ayarları → Bildirim Kanalları alanına yapıştırabilir veya doğrudan buradan /start ile kayıt olabilirsin.",
            reply_markup=_build_main_reply_keyboard(bool(member)),
        )
        return

    # 2. Sabit klavye butonları
    if text_msg in MENU_BUTTON_MAP or text_msg in GUEST_BUTTON_MAP:
        sess["mode"] = None
        act = MENU_BUTTON_MAP.get(text_msg) or GUEST_BUTTON_MAP.get(text_msg)
        if act == "guest_register":
            member = register_telegram_member(cid, tg_full_name)
            _send_msg(bot_token, cid, "✅ <b>Kayıt Oluşturuldu!</b> Şimdi 6 adımlı profilini kurup uygun ilanları listeleyelim:", reply_markup=_build_main_reply_keyboard(True))
            _send_or_edit_wizard(bot_token, cid, None, 1, member, cache)
            return
        if act == "guest_login":
            sess["mode"] = "login_input"
            _send_msg(
                bot_token,
                cid,
                "🔑 <b>Site Hesabıyla Giriş</b>\n\nSitedeki <b>Davet/Bağlantı Kodunu</b> (Profil Ayarlarında görünür) veya siteye kayıtlı <b>E-posta adresini</b> sohbete yazıp gönder:",
                reply_markup={"inline_keyboard": [[{"text": "❌ İptal", "callback_data": "auth:cancel"}]]},
            )
            return
        if act == "help":
            _send_help(bot_token, cid, bool(member))
            return
        if act == "search_prompt":
            sess["mode"] = "search_input"
            _send_msg(bot_token, cid, "🔎 <b>İlan Arama</b>\n\nAramak istediğin kurum, şehir veya unvanı yaz (ör. <i>Ankara</i>, <i>Hemşire</i>, <i>Adalet Bakanlığı</i>):")
            return
        if act == "profile":
            if not member:
                _send_guest_welcome(bot_token, cid)
                return
            prof, _, buckets = _evaluate_for_member(member, cache)
            _send_msg(
                bot_token,
                cid,
                _format_profile_summary_html(member, prof, buckets),
                reply_markup={"inline_keyboard": [[{"text": "✏️ Profili Adım Adım Düzenle", "callback_data": "wiz:go:1"}]]},
            )
            return
        if act == "notifications":
            if not member:
                _send_guest_welcome(bot_token, cid)
                return
            txt, kb = _format_notifications_panel(member)
            _send_msg(bot_token, cid, txt, reply_markup={"inline_keyboard": kb})
            return
        _dispatch_list(bot_token, cid, None, member, cache, act, 0)
        return

    # 3. Slash Komutları
    if text_msg.startswith("/"):
        sess["mode"] = None
        if re.match(r"^/start(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            if member:
                _send_member_home(bot_token, cid, member, cache)
            else:
                _send_guest_welcome(bot_token, cid)
            return
        if re.match(r"^/(?:yardim|help)(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            _send_help(bot_token, cid, bool(member))
            return
        if re.match(r"^/ilanlar(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            _dispatch_list(bot_token, cid, None, member, cache, "matches", 0)
            return
        if re.match(r"^/incele(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            _dispatch_list(bot_token, cid, None, member, cache, "review", 0)
            return
        if re.match(r"^/kilpayi(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            _dispatch_list(bot_token, cid, None, member, cache, "nearmiss", 0)
            return
        if re.match(r"^/acil(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            _dispatch_list(bot_token, cid, None, member, cache, "urgent", 0)
            return
        if re.match(r"^/sepet(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            _dispatch_list(bot_token, cid, None, member, cache, "shortlist", 0)
            return
        if re.match(r"^/profil(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            if not member:
                _send_guest_welcome(bot_token, cid)
                return
            prof, _, buckets = _evaluate_for_member(member, cache)
            _send_msg(
                bot_token,
                cid,
                _format_profile_summary_html(member, prof, buckets),
                reply_markup={"inline_keyboard": [[{"text": "✏️ Profili Düzenle", "callback_data": "wiz:go:1"}]]},
            )
            return
        if re.match(r"^/bildirim(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            if not member:
                _send_guest_welcome(bot_token, cid)
                return
            txt, kb = _format_notifications_panel(member)
            _send_msg(bot_token, cid, txt, reply_markup={"inline_keyboard": kb})
            return
        if re.match(r"^/durum(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            if not member:
                _send_guest_welcome(bot_token, cid)
                return
            txt, kb = _format_notifications_panel(member)
            _send_msg(bot_token, cid, txt, reply_markup={"inline_keyboard": kb})
            return
        if re.match(r"^/(?:dur|stop)(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            if member:
                member = update_member_notif_pref(member, "telegram_enabled", False)
                _send_msg(bot_token, cid, "⏸️ Telegram günlük bildirimleri duraklatıldı. İstediğin zaman <b>🔔 Bildirimler &amp; Hesap</b> menüsünden açabilirsin.")
            else:
                _send_msg(bot_token, cid, "ℹ️ Bu Chat ID ile aktif bir bildirim aboneliği bulunamadı.")
            return
        ara_m = re.match(r"^/ara(?:@\w+)?(?:\s+(.*))?$", text_msg, re.IGNORECASE)
        if ara_m:
            q = str(ara_m.group(1) or "").strip()
            if not q:
                sess["mode"] = "search_input"
                _send_msg(bot_token, cid, "🔎 Aramak istediğin kurum, şehir veya unvanı yaz:")
                return
            sess["last_search"] = q
            _dispatch_list(bot_token, cid, None, member, cache, "search", 0)
            return

    # 4. Etkileşimli Metin Giriş Modları
    mode = sess.get("mode")
    if mode == "login_input":
        sess["mode"] = None
        res = login_by_code_or_email(cid, text_msg)
        if res.get("ok") and res.get("member"):
            _send_member_home(
                bot_token,
                cid,
                res["member"],
                cache,
                prefix="✅ <b>Giriş Başarılı!</b> Hesabın Telegram'a bağlandı ve tüm profilin yüklendi.",
            )
        elif res.get("reason") == "already_linked_other":
            _send_msg(
                bot_token,
                cid,
                "🛡️ <b>Güvenlik Koruması:</b> Bu e-posta zaten başka bir Telegram hesabına bağlı görünüyor.\n"
                "Lütfen web sitesindeki <i>Profil Ayarları → Davet Kodun</i> değerini yazarak veya 'Otomatik Bağla' linkiyle giriş yap.",
            )
        else:
            _send_msg(bot_token, cid, "⚠️ Girdiğin kod veya e-posta ile eşleşen bir hesap bulunamadı. Tekrar deneyebilir veya <b>🆕 Hızlı Kayıt Ol</b> kullanabilirsin.")
        return

    if mode == "search_input":
        sess["mode"] = None
        sess["last_search"] = text_msg
        _dispatch_list(bot_token, cid, None, member, cache, "search", 0)
        return

    if mode == "wiz_dept_input" and member:
        prof = build_member_profile(member)
        edu = str(prof.get("education_level") or "lisans")
        hits = search_osym_departments(text_msg, edu, cache.osym_codes, limit=6)
        sess["dept_hits"] = hits
        if not hits:
            _send_msg(bot_token, cid, "⚠️ Eşleşen bölüm kodu bulunamadı; başka bir anahtar kelime (ör. <i>İşletme</i>, <i>Hemşire</i>) yazabilir veya <b>Devam Et</b> diyebilirsin.")
        _send_or_edit_wizard(bot_token, cid, None, 2, member, cache)
        return

    if mode == "wiz_score_input" and member:
        prof = build_member_profile(member)
        edu = str(prof.get("education_level") or "lisans")
        parsed = parse_scores_input(text_msg, edu)
        if parsed is None:
            _send_msg(bot_token, cid, "⚠️ Puan anlaşılamadı. Örnek format: <code>81.4</code> veya <code>P3:81.4 YDS:65</code> veya <code>kura</code>.")
            return
        ks = dict(prof.get("kpss_scores") or {})
        if parsed.get("is_kpss_free"):
            ks = {"P3": None, "P93": None, "P94": None}
        else:
            ks.update(parsed.get("kpss_scores") or {})
        updates: Dict[str, Any] = {"kpss_scores": ks}
        for fk in ("kpss_a_score", "yds_score", "ales_score", "ekpss_score"):
            if parsed.get(fk) is not None:
                updates[fk] = parsed[fk]
        member = save_member_profile(member, updates)
        _send_or_edit_wizard(bot_token, cid, None, 3, member, cache)
        return

    if mode == "wiz_birth_input" and member:
        m_yr = re.fullmatch(r"\s*(19\d\d|20[01]\d)\s*", text_msg)
        if not m_yr:
            _send_msg(bot_token, cid, "⚠️ Geçerli 4 haneli bir doğum yılı yazın (ör. <code>1998</code>).")
            return
        member = save_member_profile(member, {"birth_year": int(m_yr.group(1))})
        _send_or_edit_wizard(bot_token, cid, None, 4, member, cache)
        return

    if mode == "wiz_city_input" and member:
        city_name = text_msg.strip().title()[:40]
        prof = build_member_profile(member)
        cities = [c for c in (prof.get("preferred_cities") or []) if c != "Türkiye Geneli"]
        if city_name not in cities:
            cities.append(city_name)
        member = save_member_profile(member, {"preferred_cities": cities or ["Türkiye Geneli"], "strict_city_only": True})
        _send_or_edit_wizard(bot_token, cid, None, 5, member, cache)
        return

    # Varsayılan serbest metin: doğrudan arama yap
    sess["last_search"] = text_msg
    _dispatch_list(bot_token, cid, None, member, cache, "search", 0)


def _handle_callback(bot_token: str, cb: Dict[str, Any], cache: JobDataCache) -> None:
    cb_id = str(cb.get("id") or "")
    data = str(cb.get("data") or "").strip()
    msg = cb.get("message") or {}
    chat = msg.get("chat") or {}
    if str(chat.get("type") or "") != "private" or chat.get("id") is None:
        _answer_callback(bot_token, cb_id)
        return
    cid = str(chat["id"]).strip()
    message_id = msg.get("message_id")
    user_info = cb.get("from") or {}
    tg_name = " ".join(p for p in (str(user_info.get("first_name") or "").strip(), str(user_info.get("last_name") or "").strip()) if p) or "Telegram Adayı"

    if data == "noop":
        _answer_callback(bot_token, cb_id)
        return

    sess = _get_session(cid)
    member = get_member_by_chat_id(cid)

    if data == "auth:register":
        _answer_callback(bot_token, cb_id, "Hesap oluşturuluyor...")
        member = register_telegram_member(cid, tg_name)
        _send_msg(bot_token, cid, "✅ <b>Kayıt Oluşturuldu!</b> Şimdi profilini 6 kısa adımda ayarlayalım:", reply_markup=_build_main_reply_keyboard(True))
        _send_or_edit_wizard(bot_token, cid, None, 1, member, cache)
        return

    if data == "auth:login_prompt":
        _answer_callback(bot_token, cb_id)
        sess["mode"] = "login_input"
        _send_msg(
            bot_token,
            cid,
            "🔑 <b>Site Hesabıyla Giriş</b>\n\nSitedeki <b>Davet/Bağlantı Kodunu</b> veya kayıtlı <b>E-posta adresini</b> sohbete yazıp gönder:",
            reply_markup={"inline_keyboard": [[{"text": "❌ İptal", "callback_data": "auth:cancel"}]]},
        )
        return

    if data == "auth:cancel":
        sess["mode"] = None
        _answer_callback(bot_token, cb_id, "İptal edildi")
        return

    if data == "auth:logout":
        logout_telegram_member(cid)
        sess["mode"] = None
        _answer_callback(bot_token, cb_id, "Çıkış yapıldı")
        _send_guest_welcome(bot_token, cid, "🚪 <b>Oturum kapatıldı.</b> İstediğin zaman tekrar giriş yapabilirsin.")
        return

    if data.startswith("lst:"):
        parts = data.split(":", 2)
        ltype = parts[1] if len(parts) > 1 else "matches"
        page = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
        _answer_callback(bot_token, cb_id)
        _dispatch_list(bot_token, cid, message_id, member, cache, ltype, page)
        return

    if data.startswith("job:"):
        parts = data.split(":", 3)
        if len(parts) == 4:
            _, ltype, page_s, jid = parts
            page = int(page_s) if page_s.isdigit() else 0
            _answer_callback(bot_token, cb_id)
            raw_j = cache.jobs_by_id.get(jid)
            match_obj = None
            if member:
                _, eval_res, _ = _evaluate_for_member(member, cache)
                for m in (
                    list(eval_res.get("active_matches") or [])
                    + list(eval_res.get("verify_guide_jobs") or [])
                    + list(eval_res.get("near_misses") or [])
                    + list(eval_res.get("eliminated_jobs") or [])
                ):
                    if _normalize_job_id(m.get("id") or m.get("job_id")) == jid:
                        match_obj = m
                        break
            in_sl = bool(member and is_in_shortlist(str(member["firebase_uid"]), jid))
            txt, kb = format_job_detail_html(jid, match_obj, raw_j, ltype, page, in_sl)
            _edit_or_send(bot_token, cid, message_id, txt, kb)
            return

    if data.startswith("sl_tog:"):
        parts = data.split(":", 3)
        if not member:
            _answer_callback(bot_token, cb_id, "Önce kayıt olmalısın", show_alert=True)
            return
        if len(parts) == 4:
            _, ltype, page_s, jid = parts
            page = int(page_s) if page_s.isdigit() else 0
            raw_j = cache.jobs_by_id.get(jid) or {"id": jid, "title": f"İlan #{jid}", "institution": "Kamu Kurumu"}
            res_act = toggle_shortlist_item(str(member["firebase_uid"]), raw_j)
            toast = "⭐ Sepete eklendi!" if res_act == "added" else "🗑️ Sepetten çıkarıldı"
            _answer_callback(bot_token, cb_id, toast)
            in_sl = res_act == "added"
            _, eval_res, _ = _evaluate_for_member(member, cache)
            match_obj = next(
                (m for m in (list(eval_res.get("active_matches") or []) + list(eval_res.get("verify_guide_jobs") or []) + list(eval_res.get("near_misses") or []))
                 if _normalize_job_id(m.get("id") or m.get("job_id")) == jid),
                None,
            )
            txt, kb = format_job_detail_html(jid, match_obj, raw_j, ltype, page, in_sl)
            _edit_or_send(bot_token, cid, message_id, txt, kb)
            return

    if data.startswith("sl_app:"):
        parts = data.split(":", 2)
        if not member:
            _answer_callback(bot_token, cb_id)
            return
        if len(parts) == 3:
            page = int(parts[1]) if parts[1].isdigit() else 0
            jid = parts[2]
            new_st = toggle_shortlist_applied(str(member["firebase_uid"]), jid)
            _answer_callback(bot_token, cb_id, "✅ Başvuruldu olarak işaretlendi" if new_st == "applied" else "📌 Takibe alındı")
            _show_shortlist_view(bot_token, cid, message_id, member, page)
            return

    if data.startswith("ntf:"):
        if not member:
            _answer_callback(bot_token, cb_id, "Önce giriş yapın", show_alert=True)
            return
        parts = data.split(":", 2)
        act, param = (parts[1] if len(parts) > 1 else ""), (parts[2] if len(parts) > 2 else "")
        if act == "tog":
            prof = build_member_profile(member)
            ch = resolve_notification_channels(member, prof)
            new_val = not bool(ch.get(param, True))
            member = update_member_notif_pref(member, param, new_val)
            _answer_callback(bot_token, cb_id, "Güncellendi")
            txt, kb = _format_notifications_panel(member)
            _edit_or_send(bot_token, cid, message_id, txt, kb)
            return
        if act == "test":
            _answer_callback(bot_token, cb_id, "Kişisel özet hazırlanıyor...")
            prof = build_member_profile(member)
            ch = resolve_notification_channels(member, prof)
            ch["alert_new_match"] = True
            ch["alert_review_needed"] = True
            ch["alert_deadline_3d"] = True
            sl = fetch_shortlist(str(member["firebase_uid"]))
            alerts = detect_member_alerts(
                uid=str(member["firebase_uid"]),
                profile=prof,
                channels=ch,
                shortlist_items=sl,
                active_jobs=cache.jobs,
                jobs_by_id=cache.jobs_by_id,
                historical_placements=cache.historical,
                osym_codes=cache.osym_codes,
                state={"sent_keys": {}, "notified_ever": {}},
                today_tsi=_today_tsi(),
            )
            tot = (
                len(alerts.get("new_pdf_matches") or [])
                + len(alerts.get("review_needed_matches") or [])
                + len(alerts.get("deadline_urgent") or [])
                + len(alerts.get("applied_expired") or [])
            )
            if tot == 0:
                _send_msg(bot_token, cid, "ℹ️ Profiline göre günlük özet gönderilecek yeni veya inceleme gereken açık ilan şu an bulunamadı.")
            else:
                digest_html = format_telegram_digest_html(
                    full_name=str(prof.get("full_name") or member.get("full_name") or ""),
                    today_tsi=_today_tsi(),
                    alerts=alerts,
                )
                _send_msg(bot_token, cid, digest_html)
            return

    if data.startswith("wiz:"):
        if not member:
            member = register_telegram_member(cid, tg_name)
        parts = data.split(":", 2)
        act, param = (parts[1] if len(parts) > 1 else ""), (parts[2] if len(parts) > 2 else "")
        prof = build_member_profile(member)

        if act == "menu":
            _answer_callback(bot_token, cb_id)
            _send_or_edit_wizard(bot_token, cid, message_id, 1, member, cache)
            return
        if act == "go":
            _answer_callback(bot_token, cb_id)
            _send_or_edit_wizard(bot_token, cid, message_id, int(param or 1), member, cache)
            return
        if act == "edu":
            def_code, def_label = DEFAULT_OSYM_BY_EDU.get(param, ("4001", "Herhangi Lisans (4001)"))
            new_codes = [def_code] if def_code else []
            member = save_member_profile(member, {"education_level": param, "dept_osym_codes": new_codes, "department_text": def_label})
            sess["dept_hits"] = []
            _answer_callback(bot_token, cb_id, EDU_LABELS.get(param, param))
            _send_or_edit_wizard(bot_token, cid, message_id, 2, member, cache)
            return
        if act == "dept":
            codes = list(prof.get("dept_osym_codes") or [])
            if param in codes:
                codes = [c for c in codes if c != param]
            else:
                codes.append(param)
            member = save_member_profile(member, {"dept_osym_codes": codes, "department_text": ", ".join(codes) or prof.get("department_text")})
            _answer_callback(bot_token, cb_id, f"Kod {param} güncellendi")
            _send_or_edit_wizard(bot_token, cid, message_id, 2, member, cache)
            return
        if act == "score":
            edu = str(prof.get("education_level") or "lisans")
            sc_key = {"lisans": "P3", "onlisans": "P93", "ortaogretim": "P94"}.get(edu, "P3")
            if param == "none":
                ks = {"P3": None, "P93": None, "P94": None}
            else:
                ks = dict(prof.get("kpss_scores") or {})
                ks[sc_key] = float(param)
            member = save_member_profile(member, {"kpss_scores": ks})
            _answer_callback(bot_token, cb_id, "Puan kaydedildi")
            _send_or_edit_wizard(bot_token, cid, message_id, 4, member, cache)
            return
        if act == "kdate":
            updates: Dict[str, Any] = {"kpss_exam_date": param}
            if "2024-04" in param or "2026-04" in param:
                updates["ekpss_exam_date"] = param
                updates["disability_status"] = "var"
            member = save_member_profile(member, updates)
            _answer_callback(bot_token, cb_id, "Sınav dönemi kaydedildi")
            _send_or_edit_wizard(bot_token, cid, message_id, 3, member, cache)
            return
        if act == "gen":
            member = save_member_profile(member, {"gender": param})
            _answer_callback(bot_token, cb_id, GENDER_LABELS.get(param, param))
            _send_or_edit_wizard(bot_token, cid, message_id, 4, member, cache)
            return
        if act == "mil":
            member = save_member_profile(member, {"military_status": param})
            _answer_callback(bot_token, cb_id, MILITARY_LABELS.get(param, param))
            _send_or_edit_wizard(bot_token, cid, message_id, 4, member, cache)
            return
        if act == "city":
            cities = list(prof.get("preferred_cities") or ["Türkiye Geneli"])
            if param == "Türkiye Geneli":
                cities = ["Türkiye Geneli"]
                strict = False
            else:
                cities = [c for c in cities if c != "Türkiye Geneli"]
                if param in cities:
                    cities.remove(param)
                else:
                    cities.append(param)
                if not cities:
                    cities = ["Türkiye Geneli"]
                strict = cities != ["Türkiye Geneli"]
            member = save_member_profile(member, {"preferred_cities": cities, "strict_city_only": strict})
            _answer_callback(bot_token, cb_id, "Şehir güncellendi")
            _send_or_edit_wizard(bot_token, cid, message_id, 5, member, cache)
            return
        if act == "flag":
            if param == "disability":
                new_d = "" if prof.get("disability_status") else "var"
                member = save_member_profile(member, {"disability_status": new_d})
                _answer_callback(bot_token, cb_id, "EKPSS / Engelli durumu güncellendi")
                _send_or_edit_wizard(bot_token, cid, message_id, 6, member, cache)
            else:
                cur_val = bool(prof.get(param, True))
                member = save_member_profile(member, {param: not cur_val})
                _answer_callback(bot_token, cb_id, "Alım türü güncellendi")
                _send_or_edit_wizard(bot_token, cid, message_id, 5, member, cache)
            return
        if act == "cert":
            certs = list(prof.get("cert_osym_codes") or [])
            if param in certs:
                certs.remove(param)
            else:
                certs.append(param)
            member = save_member_profile(member, {"cert_osym_codes": certs})
            _answer_callback(bot_token, cb_id, "Belge güncellendi")
            _send_or_edit_wizard(bot_token, cid, message_id, 6, member, cache)
            return
        if act == "finish":
            sess["mode"] = None
            member = save_member_profile(member, {"onboarding_completed": True})
            _answer_callback(bot_token, cb_id, "✅ Profil kaydedildi!")
            _send_member_home(
                bot_token,
                cid,
                member,
                cache,
                prefix="✅ <b>Profilin Kaydedildi ve Tüm Canlı İlanlar Tarandı!</b>",
            )
            return

    _answer_callback(bot_token, cb_id)


# =============================================================================
# Polling Döngüsü (--once & --daemon)
# =============================================================================

def process_updates_once(bot_token: str, cache: JobDataCache, poll_timeout: int = 0) -> Tuple[int, bool]:
    """
    Tek tur getUpdates çekip güncellemeleri işler.
    Döner: (islenen_guncelleme_sayisi, conflict_409_mi)
    """
    cache.ensure_fresh()
    try:
        last_id = int((get_system_setting("CAREER_TELEGRAM_LAST_UPDATE_ID") or "0").strip() or "0")
    except Exception:
        last_id = 0

    upd_res = _tg_call(
        bot_token,
        "getUpdates",
        {
            "offset": last_id + 1,
            "timeout": poll_timeout,
            "limit": 100,
            "allowed_updates": ["message", "callback_query"],
        },
        timeout=poll_timeout + 15,
    )
    if not upd_res.get("ok"):
        if upd_res.get("status_code") == 409:
            print("⚠️ Telegram getUpdates 409 Conflict (aktif webhook veya başka bir bot oturumu açık).")
            return 0, True
        print(f"⚠️ Telegram getUpdates uyarısı: {upd_res.get('description') or upd_res.get('error')}")
        return 0, False

    updates = upd_res.get("result") or []
    max_id = last_id
    processed = 0
    for upd in updates:
        if not isinstance(upd, dict):
            continue
        uid_num = int(upd.get("update_id") or 0)
        if uid_num > max_id:
            max_id = uid_num
        try:
            if "callback_query" in upd and isinstance(upd["callback_query"], dict):
                _handle_callback(bot_token, upd["callback_query"], cache)
                processed += 1
            elif "message" in upd and isinstance(upd["message"], dict):
                _handle_message(bot_token, upd["message"], cache)
                processed += 1
        except Exception as ex:
            print(f"⚠️ Güncelleme işleme hatası (update={uid_num}): {_safe_err(ex, bot_token)}")

    if max_id > last_id:
        set_system_setting(
            "CAREER_TELEGRAM_LAST_UPDATE_ID",
            str(max_id),
            description="Atamabildirim_bot son işlenen update_id",
        )
    return processed, False


def run_daemon(bot_token: str) -> int:
    stop_flag = False

    def _on_sig(_sig: int, _frame: Any) -> None:
        nonlocal stop_flag
        stop_flag = True

    signal.signal(signal.SIGINT, _on_sig)
    signal.signal(signal.SIGTERM, _on_sig)

    cache = JobDataCache()
    me = _tg_call(bot_token, "getMe", {})
    uname = (me.get("result") or {}).get("username") or CAREER_TELEGRAM_BOT_USERNAME
    print(f"🤖 @{uname} canlı polling başlatıldı | açık_ilan={len(cache.jobs)} | osym_kodu={len(cache.osym_codes)}", flush=True)

    while not stop_flag:
        try:
            cnt, conflict = process_updates_once(bot_token, cache, poll_timeout=25)
            if conflict:
                print("❌ HTTP 409 çakışması nedeniyle daemon durduruluyor.", flush=True)
                return 1
            if cnt > 0:
                print(f"⚡ {cnt} Telegram etkileşimi işlendi ({datetime.now(TSI_TZ).strftime('%H:%M:%S')} TSİ)", flush=True)
        except Exception as ex:
            print(f"⚠️ Daemon döngü uyarısı: {_safe_err(ex, bot_token)}", flush=True)
            time.sleep(5)
    print("🛑 Telegram Atama Robotu daemon kapatıldı.", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi — Etkileşimli Telegram Atama & Bildirim Robotu")
    parser.add_argument("--setup", action="store_true", help="Bot komut menüsünü ve Türkçe açıklamalarını Telegram API'ye kaydeder.")
    parser.add_argument("--once", action="store_true", help="Bekleyen güncellemeleri tek sefer işleyip çıkar.")
    parser.add_argument("--daemon", action="store_true", help="Long-polling ile 7/24 canlı bot servisi başlatır.")
    args = parser.parse_args()

    bot_token = _get_telegram_bot_token()
    if not bot_token:
        print("❌ CAREER_TELEGRAM_BOT_TOKEN veya TELEGRAM_BOT_TOKEN bulunamadı.")
        return 1

    if args.setup:
        setup_bot(bot_token)
        return 0
    if args.once:
        cache = JobDataCache()
        cnt, conflict = process_updates_once(bot_token, cache, poll_timeout=0)
        print(f"✅ Tek sefer tarama tamamlandı: islenen={cnt}, conflict={conflict}")
        return 1 if conflict else 0
    if args.daemon:
        return run_daemon(bot_token)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
