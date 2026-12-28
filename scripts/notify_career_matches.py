"""
Kamu Personel Rehberi — Otonom Kariyer Robotu Üye Bildirim Motoru (v1.0)
========================================================================
Aktif (engellenmemiş) career_members üyelerini ve candidate_shortlist
kayıtlarını canlı website/data/jobs.json ilanlarıyla değerlendirir ve
onaylı (opted-in) üyelere 3 gerçek bildirim türünü Telegram HTML olarak iletir:

  1. Yeni PDF-Doğrulanmış Uyumlu İlanlar (last_seen_job_ids içinde olmayan)
  2. Son 3 Gün / Son Gün Acil Uyarılar (uyumlu ilanlar + tercih sepeti / başvurulanlar)
  3. Süresi Dolan Başvurular (applied durumundaki ilanın application_end_date < bugün)

Tekrarlanan gönderimleri önlemek için data/career_alerts_sent.json üzerinde
(uid, job_id, alert_type, date) anahtarıyla deterministik tekilleştirme yapar.
Gizli anahtar/token/parola KESİNLİKLE loglanmaz veya ekrana yazdırılmaz.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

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
from modules.career_knowledge_base import HISTORICAL_PLACEMENTS, OSYM_CODES

TSI_TZ = timezone(timedelta(hours=3))
ROBOT_URL = "https://kamupersonelrehberiniz.me/kariyer-robotu/"
CAREER_TELEGRAM_BOT_USERNAME = "Atamabildirim_bot"
DEFAULT_STATE_FILE = ROOT_DIR / "data" / "career_alerts_sent.json"
MAX_TELEGRAM_CHARS = 4050
STATE_RETENTION_DAYS = 60
EVENT_RETENTION_DAYS = 120


def _today_tsi(override_str: Optional[str] = None) -> date:
    if override_str:
        parsed = _parse_iso_date(override_str)
        if parsed is not None:
            return parsed
    return datetime.now(TSI_TZ).date()


def _parse_iso_date(val: Any) -> Optional[date]:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def _safe_err(ex: Exception, secret: str = "") -> str:
    msg = str(ex)
    if secret:
        msg = msg.replace(secret, "***")
    msg = re.sub(r"bot[0-9]+:[A-Za-z0-9_-]+", "bot***", msg)
    msg = re.sub(r"postgresql://[^\s]+", "postgresql://***", msg)
    return msg[:240]


def _mask_uid(uid: str) -> str:
    s = str(uid or "").strip()
    if len(s) <= 8:
        return s[:2] + "***" if s else "unknown"
    return f"{s[:4]}...{s[-4:]}"


def _safe_https_url(raw_url: Any) -> str:
    if not isinstance(raw_url, str):
        return ""
    u = raw_url.strip()
    if not u or any(ch in u for ch in (' ', '"', "'", '<', '>', '`', '\n', '\r')):
        return ""
    if u.lower().startswith("https://") or u.lower().startswith("http://"):
        return u
    return ""


def resolve_official_doc_url(pdf_url: Any, source_url: Any = "") -> str:
    """Göreceli 'documents/...' yerel PDF yollarını tam kamupersonelrehberiniz.me HTTPS bağlantısına çevirir."""
    if isinstance(pdf_url, str):
        pu = pdf_url.strip()
        if pu and ".." not in pu and re.match(r"^/?documents/[A-Za-z0-9._/-]+$", pu, re.I):
            return f"https://kamupersonelrehberiniz.me/{pu.lstrip('/')}"
    safe_pdf = _safe_https_url(pdf_url)
    if safe_pdf:
        return safe_pdf
    return _safe_https_url(source_url)


def build_site_job_url(job_id: Any, detail_url: Any = "", utm_medium: str = "digest") -> str:
    """Kullanıcıyı trafiği web sitemize çekecek en doğru ilan sayfasına yönlendirir."""
    jid = re.sub(r"^job-", "", str(job_id or "").strip())
    du = str(detail_url or "").strip()
    utm = f"utm_source=telegram_bot&utm_medium={utm_medium}"
    if du.startswith("/"):
        sep = "&" if "?" in du else "?"
        return f"https://kamupersonelrehberiniz.me{du}{sep}{utm}"
    safe_du = _safe_https_url(du)
    if safe_du.startswith("https://kamupersonelrehberiniz.me"):
        sep = "&" if "?" in safe_du else "?"
        return f"{safe_du}{sep}{utm}"
    if jid:
        return f"https://kamupersonelrehberiniz.me/?ilan={jid}&{utm}"
    return f"https://kamupersonelrehberiniz.me/?{utm}"


def _parse_json_obj(val: Any, default: Any) -> Any:
    if val is None:
        return default
    if isinstance(val, (dict, list)):
        return val
    if isinstance(val, str):
        try:
            parsed = json.loads(val)
            return parsed if isinstance(parsed, type(default)) else default
        except Exception:
            return default
    return default


def _to_float_or_none(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    if isinstance(val, Decimal):
        return float(val)
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def load_static_datasets() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """website/data/*.json dosyalarını okur; eksikse docs/data veya yerleşik bilgi tabanına düşer."""
    def _read_first(candidates: List[Path]) -> Optional[Dict[str, Any]]:
        for path in candidates:
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        return None

    jobs_doc = _read_first([
        ROOT_DIR / "website" / "data" / "jobs.json",
        ROOT_DIR / "docs" / "data" / "jobs.json",
    ])
    jobs: List[Dict[str, Any]] = [
        j for j in list((jobs_doc or {}).get("jobs") or [])
        if not j.get("is_cancellation") and not j.get("is_non_recruitment")
    ]

    codes_doc = _read_first([
        ROOT_DIR / "website" / "data" / "osym_codes.json",
        ROOT_DIR / "docs" / "data" / "osym_codes.json",
    ])
    osym_codes: List[Dict[str, Any]] = list((codes_doc or {}).get("codes") or OSYM_CODES)

    hist_doc = _read_first([
        ROOT_DIR / "website" / "data" / "historical_placements.json",
        ROOT_DIR / "docs" / "data" / "historical_placements.json",
    ])
    historical: List[Dict[str, Any]] = list((hist_doc or {}).get("placements") or HISTORICAL_PLACEMENTS)

    return jobs, osym_codes, historical


def load_alert_state(state_path: Path) -> Dict[str, Any]:
    default_state: Dict[str, Any] = {
        "version": 1,
        "updated_at": None,
        "sent_keys": {},
        "notified_ever": {},
    }
    if not state_path.is_file():
        return default_state
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return default_state
        sent_keys = data.get("sent_keys")
        notified_ever = data.get("notified_ever")
        return {
            "version": int(data.get("version") or 1),
            "updated_at": data.get("updated_at"),
            "sent_keys": dict(sent_keys) if isinstance(sent_keys, dict) else {},
            "notified_ever": dict(notified_ever) if isinstance(notified_ever, dict) else {},
        }
    except Exception:
        return default_state


def prune_alert_state(state: Dict[str, Any], today_tsi: date) -> None:
    cutoff_daily = (today_tsi - timedelta(days=STATE_RETENTION_DAYS)).isoformat()
    cutoff_event = (today_tsi - timedelta(days=EVENT_RETENTION_DAYS)).isoformat()

    sent_keys = state.get("sent_keys") or {}
    state["sent_keys"] = {
        k: v for k, v in sent_keys.items()
        if str(k).rsplit("|", 1)[-1] >= cutoff_daily
    }

    notified_ever = state.get("notified_ever") or {}
    state["notified_ever"] = {
        k: v for k, v in notified_ever.items()
        if str(v or "")[:10] >= cutoff_event
    }


def save_alert_state(state_path: Path, state: Dict[str, Any], today_tsi: date) -> None:
    prune_alert_state(state, today_tsi)
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = state_path.with_suffix(state_path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp_path, state_path)


def make_daily_dedupe_key(uid: str, job_id: str, alert_type: str, today_iso: str) -> str:
    return f"{uid}|{job_id}|{alert_type}|{today_iso}"


def make_event_dedupe_key(uid: str, job_id: str, alert_type: str) -> str:
    return f"{uid}|{job_id}|{alert_type}"


def is_already_sent(
    state: Dict[str, Any],
    uid: str,
    job_id: str,
    alert_type: str,
    today_iso: str,
) -> bool:
    daily_key = make_daily_dedupe_key(uid, job_id, alert_type, today_iso)
    if daily_key in (state.get("sent_keys") or {}):
        return True
    event_key = make_event_dedupe_key(uid, job_id, alert_type)
    # new_pdf_match, deadline_3d, deadline_last_day ve applied_expired aynı olay için tekrar gönderilmez
    if event_key in (state.get("notified_ever") or {}):
        return True
    return False


def mark_alerts_sent(
    state: Dict[str, Any],
    uid: str,
    alerts: List[Dict[str, Any]],
    today_iso: str,
) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    sent_keys = state.setdefault("sent_keys", {})
    notified_ever = state.setdefault("notified_ever", {})
    for a in alerts:
        jid = str(a["job_id"])
        atype = str(a["alert_type"])
        sent_keys[make_daily_dedupe_key(uid, jid, atype, today_iso)] = now_iso
        notified_ever[make_event_dedupe_key(uid, jid, atype)] = today_iso


def get_effective_tier(member_row: Dict[str, Any], now_utc: Optional[datetime] = None) -> str:
    tier = str(member_row.get("plan_tier") or "free").strip().lower()
    if tier not in ("free", "pro", "vip"):
        return "free"
    if tier == "free":
        return "free"
    exp = member_row.get("plan_expires_at")
    if exp is not None:
        now = now_utc or datetime.now(timezone.utc)
        if isinstance(exp, str):
            try:
                exp = datetime.fromisoformat(exp.replace("Z", "+00:00"))
            except ValueError:
                exp = None
        if isinstance(exp, datetime):
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp < now:
                return "free"
    return tier


def build_member_profile(member_row: Dict[str, Any]) -> Dict[str, Any]:
    raw_pj = _parse_json_obj(member_row.get("profile_json"), {})
    profile: Dict[str, Any] = {}
    nested_pj = raw_pj.get("profile_json") if isinstance(raw_pj, dict) else None
    if isinstance(nested_pj, dict):
        profile.update(nested_pj)
    if isinstance(raw_pj, dict):
        for k, v in raw_pj.items():
            if k != "profile_json" and v is not None:
                profile[k] = v

    # Yapısal kolonlarla eksik alanları tamamla
    if not profile.get("education_level") and member_row.get("education_level"):
        profile["education_level"] = member_row["education_level"]
    if not profile.get("graduation_status") and member_row.get("graduation_status"):
        profile["graduation_status"] = member_row["graduation_status"]
    if not profile.get("department_text") and member_row.get("department_text"):
        profile["department_text"] = member_row["department_text"]
    if not profile.get("dept_osym_codes"):
        profile["dept_osym_codes"] = _parse_json_obj(member_row.get("dept_osym_codes"), [])
    if not profile.get("kpss_scores"):
        profile["kpss_scores"] = _parse_json_obj(member_row.get("kpss_scores"), {})
    if not profile.get("kpss_exam_date") and member_row.get("kpss_exam_date"):
        profile["kpss_exam_date"] = member_row["kpss_exam_date"]
    if profile.get("yds_score") is None and member_row.get("yds_score") is not None:
        profile["yds_score"] = _to_float_or_none(member_row.get("yds_score"))
    elif profile.get("yds_score") is not None:
        profile["yds_score"] = _to_float_or_none(profile.get("yds_score"))
    if not profile.get("cert_osym_codes"):
        profile["cert_osym_codes"] = _parse_json_obj(member_row.get("cert_osym_codes"), [])
    if not profile.get("exam_profiles"):
        profile["exam_profiles"] = _parse_json_obj(member_row.get("exam_profiles"), {})
    if not profile.get("full_name") and member_row.get("full_name"):
        profile["full_name"] = member_row["full_name"]
    if "onboarding_completed" not in profile:
        profile["onboarding_completed"] = bool(member_row.get("onboarding_completed"))
    return profile


def resolve_notification_channels(member_row: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    nc = profile.get("notification_channels")
    if not isinstance(nc, dict):
        nc = {}
    np = _parse_json_obj(member_row.get("notification_preferences"), {})

    chat_id = str(nc.get("telegram_chat_id") or member_row.get("telegram_chat_id") or "").strip()
    if "telegram_enabled" in nc:
        telegram_enabled = bool(nc["telegram_enabled"])
    elif "telegram_enabled" in np:
        telegram_enabled = bool(np["telegram_enabled"])
    else:
        telegram_enabled = bool(chat_id)

    email_enabled = bool(nc.get("email_enabled", np.get("email_enabled", False)))
    email_address = str(nc.get("email_address") or np.get("email_address") or member_row.get("email") or "").strip()
    web_push_enabled = bool(nc.get("web_push_enabled", np.get("web_push_enabled", False)))

    alert_new_match = bool(
        nc.get("alert_new_match", np.get("alert_new_match", np.get("instant_high_match", True)))
    )
    alert_review_needed = bool(
        nc.get("alert_review_needed", np.get("alert_review_needed", True))
    )
    alert_deadline_3d = bool(nc.get("alert_deadline_3d", np.get("alert_deadline_3d", True)))
    alert_applied_expiry = bool(nc.get("alert_applied_expiry", np.get("alert_applied_expiry", True)))

    return {
        "email_enabled": email_enabled,
        "email_address": email_address,
        "telegram_enabled": telegram_enabled,
        "telegram_chat_id": chat_id,
        "web_push_enabled": web_push_enabled,
        "alert_new_match": alert_new_match,
        "alert_review_needed": alert_review_needed,
        "alert_deadline_3d": alert_deadline_3d,
        "alert_applied_expiry": alert_applied_expiry,
    }


def is_pdf_verified_match(match: Dict[str, Any], raw_job: Optional[Dict[str, Any]] = None) -> bool:
    """Sıkı v4.0 Sıfır-Yanılgı kuralı: yalnızca yapısal PDF/belge ayrıştırması doğrulanmış ilanlar."""
    job = raw_job or {}
    req_v2 = job.get("req_v2") if isinstance(job.get("req_v2"), dict) else {}
    verified = bool(match.get("pdf_verified") or job.get("pdf_verified") or req_v2.get("pdf_verified"))
    if not verified:
        return False
    positions = match.get("all_positions") or req_v2.get("positions") or []
    return len(positions) > 0


def detect_member_alerts(
    *,
    uid: str,
    profile: Dict[str, Any],
    channels: Dict[str, Any],
    shortlist_items: List[Dict[str, Any]],
    active_jobs: List[Dict[str, Any]],
    jobs_by_id: Dict[str, Dict[str, Any]],
    historical_placements: List[Dict[str, Any]],
    osym_codes: List[Dict[str, Any]],
    state: Dict[str, Any],
    today_tsi: date,
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Üye için 3 bildirim kategorisindeki yeni/henüz gönderilmemiş uyarıları tespit eder.
    """
    today_iso = today_tsi.isoformat()
    seen_ids: Set[str] = {str(x) for x in (profile.get("last_seen_job_ids") or []) if x is not None}

    eval_res = evaluate_profile_matches(
        profile,
        active_jobs,
        historical_placements=historical_placements,
        osym_codes=osym_codes,
        ref_date=today_tsi,
    )
    active_matches: List[Dict[str, Any]] = list(eval_res.get("active_matches") or [])
    verify_guide_jobs: List[Dict[str, Any]] = list(eval_res.get("verify_guide_jobs") or [])

    new_pdf_alerts: List[Dict[str, Any]] = []
    review_needed_alerts: List[Dict[str, Any]] = []
    review_seen_jids: Set[str] = set()
    urgent_by_job: Dict[str, Dict[str, Any]] = {}
    applied_expired_alerts: List[Dict[str, Any]] = []

    def _full_detail_url(m_obj: Dict[str, Any], r_job: Optional[Dict[str, Any]]) -> str:
        raw_du = str(m_obj.get("detail_url") or (r_job or {}).get("detail_url") or "").strip()
        if raw_du.startswith("/"):
            return f"https://kamupersonelrehberiniz.me{raw_du}"
        return _safe_https_url(raw_du)

    # 1. Yeni PDF-Doğrulanmış Uyumlu İlanlar
    if channels.get("alert_new_match", True):
        for m in active_matches:
            jid = str(m.get("id") or m.get("job_id") or "").strip()
            if not jid or jid in seen_ids:
                continue
            days_to_end = m.get("days_to_end")
            if days_to_end is not None and days_to_end < 0:
                continue
            raw_job = jobs_by_id.get(jid)
            if not is_pdf_verified_match(m, raw_job):
                continue
            if is_already_sent(state, uid, jid, "new_pdf_match", today_iso):
                continue
            matched_rows_brief: List[Dict[str, str]] = []
            for p_row in list(m.get("matched_positions") or [])[:2]:
                r_unvan = str(p_row.get("unvan") or "Kadro")[:55]
                r_st = str(p_row.get("score_type") or "").upper().strip()
                r_kst = [str(x).upper().strip() for x in (p_row.get("kpss_score_types") or []) if str(x).strip()]
                r_min = p_row.get("min_kpss")
                if r_kst and (r_st == "KPSS_A" or len(r_kst) > 1 or (r_st and r_kst[0] != r_st)):
                    st_disp = f"KPSS A ({'/'.join(r_kst[:4])})" if r_st == "KPSS_A" else "/".join(r_kst[:4])
                elif r_st == "KPSS_SIZ":
                    st_disp = "KPSS'siz"
                elif r_st == "OZEL":
                    st_disp = "Özel Sınav"
                else:
                    st_disp = r_st or "KPSS"
                score_lbl = f"{st_disp} ≥ {r_min}" if (r_min is not None and r_st != "KPSS_SIZ") else st_disp
                r_codes = list(p_row.get("matched_codes") or []) or list(p_row.get("osym_codes") or [])
                codes_lbl = f"Kod: {','.join(str(c) for c in r_codes[:3])}" if r_codes else ("Genel" if p_row.get("accepts_any_department") else "")
                matched_rows_brief.append({"unvan": r_unvan, "score_label": score_lbl, "codes_label": codes_lbl})
            new_pdf_alerts.append({
                "alert_type": "new_pdf_match",
                "job_id": jid,
                "institution": str(m.get("institution") or (raw_job or {}).get("institution") or "Kamu Kurumu"),
                "title": str(m.get("title") or m.get("position") or (raw_job or {}).get("title") or "Personel Alım İlanı"),
                "city": str(m.get("city") or "Türkiye Geneli"),
                "score": int(m.get("score") or 0),
                "band": str(m.get("band") or ""),
                "verification_level": str(m.get("verification_level") or ""),
                "manual_verify_items": [str(x)[:140] for x in (m.get("manual_verify_items") or [])[:2]],
                "matched_rows": matched_rows_brief,
                "end_date_str": str(m.get("end_date_str") or m.get("application_end_date") or ""),
                "days_left": days_to_end,
                "source_url": resolve_official_doc_url(
                    m.get("pdf_url") or (raw_job or {}).get("pdf_url"),
                    m.get("source_url") or (raw_job or {}).get("source_url"),
                ),
                "detail_url": _full_detail_url(m, raw_job),
                "site_url": build_site_job_url(jid, m.get("detail_url") or (raw_job or {}).get("detail_url") or "", utm_medium="digest"),
            })

    # 1B. PDF'i Okunamayan / Manuel İnceleme Gereken Uyumlu İlanlar
    if channels.get("alert_review_needed", True):
        for m in active_matches + verify_guide_jobs:
            jid = str(m.get("id") or m.get("job_id") or "").strip()
            if not jid or jid in seen_ids or jid in review_seen_jids:
                continue
            days_to_end = m.get("days_to_end")
            if days_to_end is not None and days_to_end < 0:
                continue
            raw_job = jobs_by_id.get(jid)
            if is_pdf_verified_match(m, raw_job):
                continue
            review_seen_jids.add(jid)
            if is_already_sent(state, uid, jid, "new_review_needed", today_iso):
                continue
            review_needed_alerts.append({
                "alert_type": "new_review_needed",
                "job_id": jid,
                "institution": str(m.get("institution") or (raw_job or {}).get("institution") or "Kamu Kurumu"),
                "title": str(m.get("title") or m.get("position") or (raw_job or {}).get("title") or "Personel Alım İlanı"),
                "city": str(m.get("city") or "Türkiye Geneli"),
                "score": int(m.get("score") or 0),
                "end_date_str": str(m.get("end_date_str") or m.get("application_end_date") or ""),
                "days_left": days_to_end,
                "source_url": resolve_official_doc_url(
                    m.get("pdf_url") or (raw_job or {}).get("pdf_url"),
                    m.get("source_url") or (raw_job or {}).get("source_url"),
                ),
                "detail_url": _full_detail_url(m, raw_job),
                "site_url": build_site_job_url(jid, m.get("detail_url") or (raw_job or {}).get("detail_url") or "", utm_medium="digest"),
                "review_reason": "PDF metni okunamadı veya ek kılavuz içeriyor — profilinle uyumlu görünüyor, resmi ilanı incele",
            })

    # 2A. Son 3 Gün / Son Gün Acil Uyarılar — Uyumlu İlanlardan
    if channels.get("alert_deadline_3d", True):
        for m in active_matches:
            jid = str(m.get("id") or m.get("job_id") or "").strip()
            if not jid:
                continue
            days_left = m.get("days_to_end")
            if days_left is None or days_left < 0 or days_left > 3:
                continue
            atype = "deadline_last_day" if days_left == 0 else "deadline_3d"
            if is_already_sent(state, uid, jid, atype, today_iso):
                continue
            raw_job = jobs_by_id.get(jid) or {}
            urgent_by_job[jid] = {
                "alert_type": atype,
                "job_id": jid,
                "institution": str(m.get("institution") or raw_job.get("institution") or "Kamu Kurumu"),
                "title": str(m.get("title") or m.get("position") or raw_job.get("title") or "İlan"),
                "city": str(m.get("city") or raw_job.get("city") or "Türkiye Geneli"),
                "days_left": int(days_left),
                "end_date_str": str(m.get("end_date_str") or m.get("application_end_date") or ""),
                "source_url": _safe_https_url(m.get("source_url") or raw_job.get("source_url")),
                "site_url": build_site_job_url(jid, m.get("detail_url") or raw_job.get("detail_url") or "", utm_medium="digest"),
                "origin": "match",
                "shortlist_status": "",
            }

    # 2B & 3. Shortlist kayıtlarından Son 3 Gün / Son Gün + Süresi Dolan Başvurular
    for item in shortlist_items:
        jid = str(item.get("job_id") or "").strip()
        if not jid:
            continue
        status = str(item.get("status") or "saved").strip().lower()
        if status == "archived":
            continue

        raw_job = jobs_by_id.get(jid) or {}
        end_date = (
            _parse_iso_date(raw_job.get("application_end_date"))
            or _parse_iso_date(item.get("deadline_date"))
        )
        if end_date is None:
            continue

        days_left = (end_date - today_tsi).days
        institution = str(item.get("institution") or raw_job.get("institution") or "Kamu Kurumu")
        title = str(item.get("job_title") or raw_job.get("title") or "Kayıtlı İlan")
        city = str(raw_job.get("city") or "Türkiye Geneli")
        end_date_str = str(raw_job.get("end_date_str") or end_date.isoformat())
        source_url = _safe_https_url(raw_job.get("source_url"))

        # 2B. Son 3 Gün / Son Gün Acil Uyarı (saved / applied / interview)
        if channels.get("alert_deadline_3d", True) and 0 <= days_left <= 3:
            atype = "deadline_last_day" if days_left == 0 else "deadline_3d"
            if jid in urgent_by_job:
                urgent_by_job[jid]["origin"] = "match+shortlist"
                urgent_by_job[jid]["shortlist_status"] = status
            elif not is_already_sent(state, uid, jid, atype, today_iso):
                urgent_by_job[jid] = {
                    "alert_type": atype,
                    "job_id": jid,
                    "institution": institution,
                    "title": title,
                    "city": city,
                    "days_left": int(days_left),
                    "end_date_str": end_date_str,
                    "source_url": source_url,
                    "site_url": build_site_job_url(jid, raw_job.get("detail_url") or "", utm_medium="digest"),
                    "origin": "shortlist",
                    "shortlist_status": status,
                }

        # 3. Süresi Dolan Başvurular (applied + application_end_date < today)
        if channels.get("alert_applied_expiry", True) and status == "applied" and end_date < today_tsi:
            if not is_already_sent(state, uid, jid, "applied_expired", today_iso):
                applied_expired_alerts.append({
                    "alert_type": "applied_expired",
                    "job_id": jid,
                    "institution": institution,
                    "title": title,
                    "city": city,
                    "end_date": end_date.isoformat(),
                    "end_date_str": end_date_str,
                    "source_url": source_url,
                    "status_message": "Başvuru süresi tamamlandı — mülakat/sonuç duyurusu takip ediliyor",
                })

    urgent_alerts = sorted(
        urgent_by_job.values(),
        key=lambda x: (x["days_left"], 0 if "shortlist" in x["origin"] else 1, x["job_id"]),
    )
    new_pdf_alerts.sort(key=lambda x: (-x["score"], x["job_id"]))
    review_needed_alerts.sort(key=lambda x: (-x["score"], x["job_id"]))
    applied_expired_alerts.sort(key=lambda x: (x["end_date"], x["job_id"]), reverse=True)

    return {
        "new_pdf_matches": new_pdf_alerts,
        "review_needed_matches": review_needed_alerts,
        "deadline_urgent": urgent_alerts,
        "applied_expired": applied_expired_alerts,
    }


def _shortlist_badge_tr(status: str) -> str:
    return {
        "saved": "Tercih Sepetinde",
        "applied": "Başvuruldu",
        "interview": "Mülakat Aşamasında",
    }.get(status, "")


def format_telegram_digest_html(
    *,
    full_name: str,
    today_tsi: date,
    alerts: Dict[str, List[Dict[str, Any]]],
) -> str:
    """3 bildirim türünü tek bir okunaklı, güvenli Türkçe Telegram HTML mesajında toplar."""
    new_matches = alerts.get("new_pdf_matches") or []
    review_needed = alerts.get("review_needed_matches") or []
    urgents = alerts.get("deadline_urgent") or []
    expired = alerts.get("applied_expired") or []

    greeting_name = html.escape(full_name.strip().split()[0]) if full_name and full_name.strip() else "Aday"
    date_label = today_tsi.strftime("%d.%m.%Y")

    lines: List[str] = [
        "🔔 <b>Kamu Kariyer Robotu — Kişisel Fırsat Radarı</b>",
        f"👤 Merhaba <b>{greeting_name}</b> • 📅 <i>{date_label} (TSİ)</i>",
        "",
    ]

    if urgents:
        lines.append(f"⏰ <b>Son 3 Gün / Son Gün Acil Uyarılar ({len(urgents)})</b>")
        for item in urgents[:6]:
            days_left = item["days_left"]
            if days_left == 0:
                urgency_tag = "🔴 <b>BUGÜN SON GÜN!</b>"
            elif days_left == 1:
                urgency_tag = "🟠 <b>YARIN SON GÜN!</b>"
            else:
                urgency_tag = f"🟡 <b>Son {days_left} Gün</b>"
            inst = html.escape(item["institution"][:90])
            ttl = html.escape(item["title"][:110])
            sl_badge = _shortlist_badge_tr(item.get("shortlist_status") or "")
            sl_txt = f" <i>({html.escape(sl_badge)})</i>" if sl_badge else ""
            s_url = item.get("site_url") or build_site_job_url(item["job_id"], item.get("detail_url") or "", utm_medium="digest")
            link_txt = f' | <a href="{html.escape(s_url)}">İlanı Sitede İncele</a>'
            lines.append(f"• {urgency_tag} <b>{inst}</b> — {ttl}{sl_txt}")
            lines.append(f"  📍 {html.escape(item['city'])} | 📅 Son: {html.escape(item['end_date_str'])}{link_txt}")
        if len(urgents) > 6:
            lines.append(f"  <i>... ve {len(urgents) - 6} acil ilan daha.</i>")
        lines.append("")

    if new_matches:
        lines.append(f"🆕 <b>Yeni PDF-Doğrulanmış Uyumlu İlanlar ({len(new_matches)})</b>")
        for item in new_matches[:6]:
            inst = html.escape(item["institution"][:90])
            ttl = html.escape(item["title"][:110])
            raw_end = str(item.get("end_date_str") or "").strip()
            end_seg = f" | ⏳ Son: {html.escape(raw_end)}" if (raw_end and "kılavuz" not in raw_end.lower()) else " | 📅 Kılavuzda"
            s_url = item.get("site_url") or build_site_job_url(item["job_id"], item.get("detail_url") or "", utm_medium="digest")
            pdf_sec = f' · <a href="{html.escape(item["source_url"])}">📄 Resmi PDF</a>' if item.get("source_url") else ""
            link_txt = f' | <a href="{html.escape(s_url)}">İlanı Sitede İncele</a>{pdf_sec}'
            v_lvl = str(item.get("verification_level") or "")
            v_badge = "✓ Tam PDF" if v_lvl == "PDF_FULL" else ("◐ PDF • Kontrol" if v_lvl == "PDF_PARTIAL" else "")
            v_seg = f" | {v_badge}" if v_badge else ""
            lines.append(f"• <b>{inst}</b> — {ttl}")
            lines.append(
                f"  📍 {html.escape(item['city'])} | 🎯 Uyum: <b>%{item['score']}</b>{v_seg}{end_seg}{link_txt}"
            )
            for mr in list(item.get("matched_rows") or [])[:2]:
                mr_meta = mr.get("score_label") or ""
                if mr.get("codes_label"):
                    mr_meta = f"{mr_meta} • {mr['codes_label']}" if mr_meta else mr["codes_label"]
                lines.append(f"  📋 {html.escape(str(mr.get('unvan') or 'Kadro'))} <i>({html.escape(mr_meta)})</i>")
            mv_list = list(item.get("manual_verify_items") or [])
            if mv_list:
                lines.append(f"  🔎 <i>Kontrol: {html.escape(str(mv_list[0])[:140])}</i>")
        if len(new_matches) > 6:
            lines.append(f"  <i>... ve {len(new_matches) - 6} yeni PDF-doğrulanmış ilan daha.</i>")
        lines.append("")

    if review_needed:
        lines.append(f"🔍 <b>PDF'i Okunamayan / İncelenmesi Gereken İlanlar ({len(review_needed)})</b>")
        lines.append("<i>Bu ilanların PDF/ek belgesi otomatik okunamadı ancak profilinle uyumlu görünüyor; başvuru öncesi incele:</i>")
        for item in review_needed[:5]:
            inst = html.escape(item["institution"][:90])
            ttl = html.escape(item["title"][:110])
            raw_end = str(item.get("end_date_str") or "").strip()
            end_seg = f" | ⏳ Son: {html.escape(raw_end)}" if (raw_end and "kılavuz" not in raw_end.lower()) else " | 📅 Kılavuzda"
            s_url = item.get("site_url") or build_site_job_url(item["job_id"], item.get("detail_url") or "", utm_medium="digest")
            pdf_sec = f' · <a href="{html.escape(item["source_url"])}">Resmi PDF</a>' if item.get("source_url") else ""
            link_txt = f' | <a href="{html.escape(s_url)}">İlanı Sitede İncele</a>{pdf_sec}'
            lines.append(f"• <b>{inst}</b> — {ttl}")
            lines.append(f"  📍 {html.escape(item['city'])}{end_seg}{link_txt}")
        if len(review_needed) > 5:
            lines.append(f"  <i>... ve incelenmesi gereken {len(review_needed) - 5} ilan daha (/incele yazın).</i>")
        lines.append("")

    if expired:
        lines.append(f"📋 <b>Süresi Dolan Başvurular ({len(expired)})</b>")
        for item in expired[:5]:
            inst = html.escape(item["institution"][:90])
            ttl = html.escape(item["title"][:110])
            lines.append(f"• ✅ <b>{inst}</b> — {ttl}")
            lines.append("  <i>Başvuru süresi tamamlandı — mülakat/sonuç duyurusu takip ediliyor.</i>")
        if len(expired) > 5:
            lines.append(f"  <i>... ve {len(expired) - 5} tamamlanan başvuru daha.</i>")
        lines.append("")

    footer = '👉 <a href="https://kamupersonelrehberiniz.me/?utm_source=telegram_digest">Tüm Kamu İlanlarını Sitede Gör</a>'
    body = "\n".join(lines).strip()
    if len(body) + len(footer) + 2 > MAX_TELEGRAM_CHARS:
        allowed_len = MAX_TELEGRAM_CHARS - len(footer) - 40
        body = body[:allowed_len].rsplit("\n", 1)[0] + "\n<i>... tüm detaylar panelde.</i>"
    return f"{body}\n\n{footer}"


def _get_telegram_bot_token() -> str:
    for candidate in (
        os.getenv("CAREER_TELEGRAM_BOT_TOKEN"),
        get_system_setting("CAREER_TELEGRAM_BOT_TOKEN"),
        os.getenv("TELEGRAM_BOT_TOKEN"),
        get_system_setting("TELEGRAM_BOT_TOKEN"),
    ):
        val = (candidate or "").strip()
        if val:
            return val
    return ""


def _get_email_provider_config() -> Dict[str, str]:
    resend_key = (os.getenv("RESEND_API_KEY") or get_system_setting("RESEND_API_KEY") or "").strip()
    if resend_key:
        return {
            "provider": "resend",
            "api_key": resend_key,
            "from_addr": (os.getenv("EMAIL_FROM") or os.getenv("SMTP_FROM") or "Kamu Personel Rehberi <bildirim@kamupersonelrehberiniz.me>").strip(),
        }
    smtp_host = (os.getenv("SMTP_HOST") or get_system_setting("SMTP_HOST") or "").strip()
    smtp_user = (os.getenv("SMTP_USER") or get_system_setting("SMTP_USER") or "").strip()
    smtp_pass = (os.getenv("SMTP_PASS") or get_system_setting("SMTP_PASS") or "").strip()
    if smtp_host and smtp_user and smtp_pass:
        return {
            "provider": "smtp",
            "host": smtp_host,
            "port": (os.getenv("SMTP_PORT") or "587").strip(),
            "user": smtp_user,
            "pass": smtp_pass,
            "from_addr": (os.getenv("SMTP_FROM") or smtp_user).strip(),
        }
    return {"provider": ""}


def send_email_digest_html(to_email: str, subject: str, body_html: str, cfg: Dict[str, str]) -> bool:
    if not to_email or "@" not in to_email or not cfg.get("provider"):
        return False
    email_doc = (
        '<div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;color:#111827;line-height:1.6;">'
        + body_html.replace("\n", "<br>")
        + '<hr style="border:none;border-top:1px solid #e5e7eb;margin:18px 0;">'
        + '<p style="font-size:12px;color:#6b7280;">Bu bildirim Kamu Personel Rehberi Atama Robotu tercihlerinize göre gönderilmiştir. '
        + f'Tercihlerinizi <a href="{ROBOT_URL}">Profil Ayarları</a> bölümünden istediğiniz zaman kapatabilirsiniz.</p></div>'
    )
    if cfg["provider"] == "resend":
        try:
            resp = requests.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {cfg['api_key']}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": cfg["from_addr"],
                    "to": [to_email],
                    "subject": subject,
                    "html": email_doc,
                },
                timeout=20,
            )
            return 200 <= resp.status_code < 300
        except Exception as ex:
            print(f"⚠️ Resend e-posta gönderim hatası: {_safe_err(ex, cfg.get('api_key', ''))}")
            return False
    if cfg["provider"] == "smtp":
        try:
            import smtplib
            from email.mime.text import MIMEText

            msg = MIMEText(email_doc, "html", "utf-8")
            msg["Subject"] = subject
            msg["From"] = cfg["from_addr"]
            msg["To"] = to_email
            port = int(cfg.get("port") or 587)
            with smtplib.SMTP(cfg["host"], port, timeout=20) as srv:
                srv.starttls()
                srv.login(cfg["user"], cfg["pass"])
                srv.sendmail(cfg["from_addr"], [to_email], msg.as_string())
            return True
        except Exception as ex:
            print(f"⚠️ SMTP e-posta gönderim hatası: {_safe_err(ex, cfg.get('pass', ''))}")
            return False
    return False


def send_telegram_html(chat_id: str, text_html: str, bot_token: str) -> bool:
    if not bot_token or not chat_id:
        return False
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": text_html[:4090],
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
        "reply_markup": json.dumps(
            {"inline_keyboard": [[{"text": "🚀 Kariyer Robotu Panelini Aç", "url": ROBOT_URL}]]},
            ensure_ascii=False,
        ),
    }
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            data=payload,
            timeout=20,
        )
        if resp.status_code == 200:
            body = resp.json()
            return bool(body.get("ok"))
        print(f"⚠️ Telegram HTTP {resp.status_code} yanıtı alındı.")
        return False
    except Exception as ex:
        print(f"⚠️ Telegram gönderim hatası: {_safe_err(ex, bot_token)}")
        return False


def _tg_api_post(bot_token: str, method: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 20) -> Dict[str, Any]:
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
            "description": str((body or {}).get("description") or f"HTTP {resp.status_code}")[:180],
        }
    except Exception as ex:
        return {"ok": False, "error": _safe_err(ex, bot_token)}


def setup_career_telegram_bot(bot_token: str) -> Dict[str, Any]:
    """
    @Atamabildirim_bot kimliğini doğrular ve Telegram komutları ile Türkçe açıklamasını ayarlar.
    """
    me_res = _tg_api_post(bot_token, "getMe", {})
    if not me_res.get("ok"):
        raise RuntimeError(f"Telegram getMe başarısız: {me_res.get('description') or me_res.get('error')}")
    me = me_res.get("result") or {}
    username = str(me.get("username") or "").strip()
    bot_id = me.get("id")

    commands = [
        {"command": "start", "description": "Botu başlat ve Atama Robotu hesabını bağla"},
        {"command": "id", "description": "Telegram Chat ID numaranı öğren"},
        {"command": "durum", "description": "Bağlantı ve bildirim durumunu kontrol et"},
        {"command": "dur", "description": "Otomatik atama bildirimlerini durdur"},
    ]
    cmd_res = _tg_api_post(bot_token, "setMyCommands", {"commands": commands})

    short_desc = "Kamu Personel Rehberi Atama Robotu — KPSS & 4/B kişisel ilan ve son gün bildirim botu."
    full_desc = (
        "Kamu Personel Rehberi Atama Robotu resmi bildirim botudur.\n\n"
        "• Profilinize (KPSS, ÖSYM nitelik kodu, şehir, askerlik) uygun PDF-doğrulanmış yeni kamu ilanlarını anında bildirir.\n"
        "• Tercih sepetinizdeki ilanlar için son 3 gün / son gün ve başvuru bitiş uyarıları gönderir.\n\n"
        f"Bağlantı için Atama Robotu Profil Ayarlarını açın veya /id yazın:\n{ROBOT_URL}"
    )
    for lang in ("tr", ""):
        s_payload: Dict[str, Any] = {"short_description": short_desc}
        d_payload: Dict[str, Any] = {"description": full_desc}
        if lang:
            s_payload["language_code"] = lang
            d_payload["language_code"] = lang
        _tg_api_post(bot_token, "setMyShortDescription", s_payload)
        _tg_api_post(bot_token, "setMyDescription", d_payload)

    print(f"✅ Telegram bot doğrulandı: @{username} (id={bot_id}) | setMyCommands={bool(cmd_res.get('ok'))}")
    return {
        "ok": True,
        "username": username,
        "id": bot_id,
        "commands_ok": bool(cmd_res.get("ok")),
    }


def _link_telegram_by_ref_code(ref_code: str, chat_id: str) -> Optional[Dict[str, str]]:
    with engine.begin() as conn:
        row = conn.execute(
            text(
                "SELECT firebase_uid, COALESCE(full_name, '') AS full_name, "
                "notification_preferences, profile_json "
                "FROM public.career_members "
                "WHERE UPPER(COALESCE(referral_code, '')) = UPPER(:code) "
                "AND COALESCE(is_blocked, false) = false "
                "LIMIT 1"
            ),
            {"code": ref_code},
        ).mappings().first()
        if not row:
            return None
        uid = str(row["firebase_uid"])
        np = _parse_json_obj(row.get("notification_preferences"), {})
        np.update({"telegram_enabled": True, "telegram_chat_id": chat_id})
        pj = _parse_json_obj(row.get("profile_json"), {})
        pj_nc = pj.get("notification_channels") if isinstance(pj.get("notification_channels"), dict) else {}
        pj["notification_channels"] = {**pj_nc, "telegram_enabled": True, "telegram_chat_id": chat_id}
        conn.execute(
            text(
                "UPDATE public.career_members "
                "SET telegram_chat_id = :cid, "
                "    notification_preferences = CAST(:np AS jsonb), "
                "    profile_json = CAST(:pj AS jsonb), "
                "    updated_at = NOW() "
                "WHERE firebase_uid = :uid"
            ),
            {
                "cid": chat_id,
                "np": json.dumps(np, ensure_ascii=False),
                "pj": json.dumps(pj, ensure_ascii=False),
                "uid": uid,
            },
        )
        return {"firebase_uid": uid, "full_name": str(row.get("full_name") or "")}


def _get_member_by_chat_id(chat_id: str) -> Optional[Dict[str, Any]]:
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT firebase_uid, COALESCE(full_name, '') AS full_name, "
                "notification_preferences, profile_json "
                "FROM public.career_members "
                "WHERE telegram_chat_id = :cid "
                "AND COALESCE(is_blocked, false) = false "
                "LIMIT 1"
            ),
            {"cid": chat_id},
        ).mappings().first()
        return dict(row) if row else None


def _pause_telegram_by_chat_id(chat_id: str) -> int:
    with engine.begin() as conn:
        rows = conn.execute(
            text(
                "SELECT firebase_uid, notification_preferences, profile_json "
                "FROM public.career_members WHERE telegram_chat_id = :cid"
            ),
            {"cid": chat_id},
        ).mappings().all()
        for row in rows:
            np = _parse_json_obj(row.get("notification_preferences"), {})
            np["telegram_enabled"] = False
            pj = _parse_json_obj(row.get("profile_json"), {})
            pj_nc = pj.get("notification_channels") if isinstance(pj.get("notification_channels"), dict) else {}
            pj["notification_channels"] = {**pj_nc, "telegram_enabled": False}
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
                    "uid": str(row["firebase_uid"]),
                },
            )
        return len(rows)


def sync_telegram_bot_links(bot_token: str, dry_run: bool = False) -> Dict[str, int]:
    """
    @Atamabildirim_bot için gelen özel mesajları (getUpdates) işler:
      - /start link_<CODE> : referral_code ile career_members kaydına Chat ID bağlar
      - /start veya /id   : kullanıcının Chat ID numarasını döner
      - /durum            : bağlı hesap ve bildirim durumunu döner
      - /dur veya /stop   : Telegram bildirimlerini duraklatır
    Webhook aktifse (HTTP 409) hata fırlatmadan uyarır ve atlar.
    """
    summary = {"updates": 0, "linked": 0, "replied": 0, "paused": 0, "webhook_conflict": 0}
    if not bot_token:
        return summary

    try:
        last_id = int((get_system_setting("CAREER_TELEGRAM_LAST_UPDATE_ID") or "0").strip() or "0")
    except Exception:
        last_id = 0

    upd_res = _tg_api_post(
        bot_token,
        "getUpdates",
        {
            "offset": last_id + 1,
            "timeout": 0,
            "limit": 100,
            "allowed_updates": ["message"],
        },
        timeout=20,
    )
    if not upd_res.get("ok"):
        if upd_res.get("status_code") == 409:
            summary["webhook_conflict"] = 1
            print("ℹ️ Telegram getUpdates atlandı (aktif webhook algılandı, HTTP 409).")
        else:
            print(f"⚠️ Telegram getUpdates uyarısı: {upd_res.get('description') or upd_res.get('error')}")
        return summary

    updates = upd_res.get("result") or []
    summary["updates"] = len(updates)
    max_update_id = last_id

    for upd in updates:
        if not isinstance(upd, dict):
            continue
        uid_num = int(upd.get("update_id") or 0)
        if uid_num > max_update_id:
            max_update_id = uid_num

        msg = upd.get("message") or {}
        if not isinstance(msg, dict):
            continue
        chat = msg.get("chat") or {}
        if str(chat.get("type") or "") != "private":
            continue
        raw_cid = chat.get("id")
        if raw_cid is None:
            continue
        cid = str(raw_cid).strip()
        if not re.match(r"^-?\d+$", cid):
            continue

        text_msg = str(msg.get("text") or "").strip()
        if not text_msg:
            continue

        link_m = re.match(r"^/start(?:@\w+)?\s+link_([A-Za-z0-9_-]{4,32})$", text_msg, re.IGNORECASE)
        if link_m:
            ref_code = link_m.group(1)
            if not dry_run:
                linked = _link_telegram_by_ref_code(ref_code, cid)
                if linked:
                    summary["linked"] += 1
                    name_disp = html.escape(linked["full_name"] or "Aday")
                    reply = (
                        f"✅ <b>Hesap Bağlandı ({name_disp})</b>\n\n"
                        f"Telegram Chat ID (<code>{html.escape(cid)}</code>) Atama Robotu profilinize bağlandı ve anlık bildirimler açıldı.\n\n"
                        "• Yeni PDF-doğrulanmış uyumlu ilanlar ve son 3 gün uyarıları buradan iletilecek.\n"
                        "• Bildirimleri istediğiniz zaman /dur yazarak duraklatabilirsiniz."
                    )
                else:
                    reply = (
                        "⚠️ <b>Davet / Bağlantı Kodu Eşleşmedi</b>\n\n"
                        f"Chat ID numaranız: <code>{html.escape(cid)}</code>\n\n"
                        "Üye girişinizden emin olduktan sonra Atama Robotu → Profil Ayarları ekranına bu Chat ID'yi yapıştırabilir veya 'Otomatik Bağla' bağlantısına yeniden tıklayabilirsiniz."
                    )
                if send_telegram_html(cid, reply, bot_token):
                    summary["replied"] += 1
            continue

        if re.match(r"^/(?:start|id)(?:@\w+)?(?:\s+.*)?$", text_msg, re.IGNORECASE):
            if not dry_run:
                reply = (
                    "🤖 <b>Kamu Personel Rehberi — Atama Bildirim Botu</b>\n\n"
                    f"Telegram Chat ID numaranız:\n<code>{html.escape(cid)}</code>\n\n"
                    "<b>Nasıl Bağlanır?</b>\n"
                    "1. Atama Robotu'nda <i>Profil Ayarları → Bildirim Kanalları</i> alanına bu kodu yapıştırın (veya giriş yaptıktan sonra <b>Otomatik Bağla</b> butonuna tıklayın).\n"
                    "2. Durumu görmek için /durum, bildirimleri durdurmak için /dur yazabilirsiniz."
                )
                if send_telegram_html(cid, reply, bot_token):
                    summary["replied"] += 1
            continue

        if re.match(r"^/durum(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            if not dry_run:
                m_row = _get_member_by_chat_id(cid)
                if m_row:
                    np_obj = _parse_json_obj(m_row.get("notification_preferences"), {})
                    pj_obj = _parse_json_obj(m_row.get("profile_json"), {})
                    pj_nc = pj_obj.get("notification_channels") if isinstance(pj_obj.get("notification_channels"), dict) else {}
                    enabled_flag = pj_nc.get("telegram_enabled", np_obj.get("telegram_enabled", True))
                    durum_txt = "🟢 Aktif" if enabled_flag else "⏸️ Duraklatıldı"
                    name_disp = html.escape(str(m_row.get("full_name") or "Üye"))
                    reply = (
                        f"📋 <b>Atama Robotu Bildirim Durumu</b>\n\n"
                        f"• Üye: <b>{name_disp}</b>\n"
                        f"• Chat ID: <code>{html.escape(cid)}</code>\n"
                        f"• Durum: {durum_txt}\n\n"
                        "Bildirimleri durdurmak için /dur yazabilirsiniz."
                    )
                else:
                    reply = (
                        "ℹ️ <b>Henüz Bağlı Hesap Bulunamadı</b>\n\n"
                        f"Chat ID numaranız: <code>{html.escape(cid)}</code>\n"
                        "Atama Robotu Profil Ayarlarından hesabınızı bağlayabilirsiniz."
                    )
                if send_telegram_html(cid, reply, bot_token):
                    summary["replied"] += 1
            continue

        if re.match(r"^/(?:dur|stop)(?:@\w+)?(?:\s|$)", text_msg, re.IGNORECASE):
            if not dry_run:
                affected = _pause_telegram_by_chat_id(cid)
                summary["paused"] += affected
                reply = (
                    "⏸️ <b>Telegram Atama Bildirimleri Duraklatıldı</b>\n\n"
                    + (
                        "Profiliniz için Telegram anlık uyarıları kapatıldı. Profil Ayarlarından istediğiniz zaman tekrar açabilirsiniz."
                        if affected > 0
                        else "Bu Chat ID ile eşleşen aktif bir bildirim kaydı bulunamadı."
                    )
                )
                if send_telegram_html(cid, reply, bot_token):
                    summary["replied"] += 1

    if not dry_run and max_update_id > last_id:
        set_system_setting(
            "CAREER_TELEGRAM_LAST_UPDATE_ID",
            str(max_update_id),
            description="Atamabildirim_bot son işlenen update_id",
        )

    print(
        f"🤖 Telegram link sync | updates={summary['updates']} | linked={summary['linked']} | "
        f"paused={summary['paused']} | replied={summary['replied']}"
    )
    return summary


def fetch_db_context(limit: int = 0) -> Tuple[bool, List[Dict[str, Any]], Dict[str, List[Dict[str, Any]]]]:
    """
    PostgreSQL'den career_robot.paywall_enabled bayrağını, aktif engellenmemiş
    career_members üyelerini ve candidate_shortlist kayıtlarını okur.
    """
    paywall_enabled = False
    members: List[Dict[str, Any]] = []
    shortlist_by_uid: Dict[str, List[Dict[str, Any]]] = {}

    with engine.connect() as conn:
        try:
            flag_val = conn.execute(
                text("SELECT value FROM public.site_feature_flags WHERE key = 'career_robot'")
            ).scalar()
            flag_obj = _parse_json_obj(flag_val, {})
            if isinstance(flag_obj, dict):
                paywall_enabled = bool(flag_obj.get("paywall_enabled"))
        except Exception:
            paywall_enabled = False

        sql = (
            "SELECT firebase_uid, email, full_name, is_blocked, "
            "education_level, graduation_status, department_text, "
            "dept_osym_codes, kpss_scores, kpss_exam_date, yds_score, "
            "cert_osym_codes, onboarding_completed, profile_json, "
            "plan_tier, plan_expires_at, telegram_chat_id, "
            "notification_preferences, exam_profiles "
            "FROM public.career_members "
            "WHERE COALESCE(is_blocked, false) = false "
            "ORDER BY updated_at DESC"
        )
        params: Dict[str, Any] = {}
        if limit and limit > 0:
            sql += " LIMIT :lim"
            params["lim"] = int(limit)

        rows = conn.execute(text(sql), params).mappings().all()
        members = [dict(r) for r in rows]

        uids = [str(m["firebase_uid"]) for m in members if m.get("firebase_uid")]
        if uids:
            try:
                sl_rows = conn.execute(
                    text(
                        "SELECT firebase_uid, job_id, job_title, institution, "
                        "deadline_date, status, notes, checklist_json "
                        "FROM public.candidate_shortlist "
                        "WHERE firebase_uid = ANY(:uids) "
                        "ORDER BY updated_at DESC"
                    ),
                    {"uids": uids},
                ).mappings().all()
                for sr in sl_rows:
                    u = str(sr["firebase_uid"])
                    shortlist_by_uid.setdefault(u, []).append(dict(sr))
            except Exception as sl_ex:
                print(f"⚠️ candidate_shortlist okuma uyarısı (boş kabul edildi): {_safe_err(sl_ex)}")

    return paywall_enabled, members, shortlist_by_uid


def run_notification_cycle(
    *,
    dry_run: bool = False,
    limit: int = 0,
    ref_date_str: Optional[str] = None,
    state_file: Path = DEFAULT_STATE_FILE,
) -> Dict[str, Any]:
    today_tsi = _today_tsi(ref_date_str)
    today_iso = today_tsi.isoformat()

    active_jobs, osym_codes, historical = load_static_datasets()
    jobs_by_id: Dict[str, Dict[str, Any]] = {
        str(j.get("id")): j for j in active_jobs if j.get("id") is not None
    }

    state = load_alert_state(state_file)
    bot_token = "" if dry_run else _get_telegram_bot_token()
    if bot_token and not dry_run:
        sync_telegram_bot_links(bot_token, dry_run=False)

    paywall_enabled, members, shortlist_by_uid = fetch_db_context(limit=limit)

    bot_token_configured = bool(bot_token)
    email_cfg = {"provider": ""} if dry_run else _get_email_provider_config()
    email_provider_configured = bool(email_cfg.get("provider"))

    stats: Dict[str, Any] = {
        "date_tsi": today_iso,
        "dry_run": dry_run,
        "paywall_enabled": paywall_enabled,
        "active_jobs_loaded": len(active_jobs),
        "members_scanned": len(members),
        "members_opted_in_telegram": 0,
        "members_opted_in_email": 0,
        "members_with_alerts": 0,
        "total_new_pdf_matches": 0,
        "total_review_needed": 0,
        "total_deadline_urgent": 0,
        "total_applied_expired": 0,
        "telegram_sent": 0,
        "email_sent": 0,
        "email_provider": email_cfg.get("provider") or "unconfigured",
        "telegram_skipped_entitlement": 0,
        "telegram_skipped_not_opted_in": 0,
        "telegram_failed": 0,
    }

    print(
        f"🚀 Kariyer Bildirim Motoru | tarih={today_iso} (TSİ) | dry_run={dry_run} | "
        f"ilan={len(active_jobs)} | aktif_uye={len(members)} | paywall={paywall_enabled} | email={stats['email_provider']}"
    )

    state_dirty = False
    for member in members:
        uid = str(member.get("firebase_uid") or "").strip()
        if not uid:
            continue

        profile = build_member_profile(member)
        channels = resolve_notification_channels(member, profile)
        shortlist = shortlist_by_uid.get(uid) or []
        tier = get_effective_tier(member)

        is_tg_opted = bool(channels["telegram_enabled"] and channels["telegram_chat_id"])
        is_email_opted = bool(channels["email_enabled"] and channels["email_address"] and "@" in channels["email_address"])
        if is_tg_opted:
            stats["members_opted_in_telegram"] += 1
        if is_email_opted:
            stats["members_opted_in_email"] += 1

        has_any_channel = is_tg_opted or (is_email_opted and email_provider_configured)

        # Opt-in olmayan kullanıcıları canlı modda boşuna değerlendirme; dry-run'da teşhis için değerlendir
        if not dry_run and not has_any_channel:
            stats["telegram_skipped_not_opted_in"] += 1
            continue

        if paywall_enabled and tier == "free":
            stats["telegram_skipped_entitlement"] += 1
            if not dry_run:
                continue

        alerts = detect_member_alerts(
            uid=uid,
            profile=profile,
            channels=channels,
            shortlist_items=shortlist,
            active_jobs=active_jobs,
            jobs_by_id=jobs_by_id,
            historical_placements=historical,
            osym_codes=osym_codes,
            state=state,
            today_tsi=today_tsi,
        )

        n_new = len(alerts["new_pdf_matches"])
        n_rev = len(alerts.get("review_needed_matches") or [])
        n_urg = len(alerts["deadline_urgent"])
        n_exp = len(alerts["applied_expired"])
        total_for_user = n_new + n_rev + n_urg + n_exp

        if total_for_user == 0:
            continue

        stats["members_with_alerts"] += 1
        stats["total_new_pdf_matches"] += n_new
        stats["total_review_needed"] += n_rev
        stats["total_deadline_urgent"] += n_urg
        stats["total_applied_expired"] += n_exp

        all_user_alerts = (
            alerts["new_pdf_matches"]
            + (alerts.get("review_needed_matches") or [])
            + alerts["deadline_urgent"]
            + alerts["applied_expired"]
        )
        msg_html = format_telegram_digest_html(
            full_name=str(profile.get("full_name") or member.get("full_name") or ""),
            today_tsi=today_tsi,
            alerts=alerts,
        )

        if dry_run:
            tg_state = "opted_in" if is_tg_opted else "not_opted_in"
            em_state = "opted_in" if is_email_opted else "off"
            print(
                f"  [DRY-RUN] uid={_mask_uid(uid)} tier={tier} tg={tg_state} email={em_state} shortlist={len(shortlist)} -> "
                f"new_pdf={n_new}, review_needed={n_rev}, urgent_3d={n_urg}, applied_expired={n_exp} (html_len={len(msg_html)})"
            )
            continue

        delivered_any = False
        if is_tg_opted:
            if not bot_token_configured:
                print("⚠️ TELEGRAM_BOT_TOKEN yapılandırılmamış; canlı Telegram gönderimi atlandı.")
                stats["telegram_failed"] += 1
            else:
                ok_tg = send_telegram_html(channels["telegram_chat_id"], msg_html, bot_token)
                if ok_tg:
                    delivered_any = True
                    stats["telegram_sent"] += 1
                    print(
                        f"  ✅ Telegram gönderildi uid={_mask_uid(uid)} -> new_pdf={n_new}, review_needed={n_rev}, urgent_3d={n_urg}, applied_expired={n_exp}"
                    )
                else:
                    stats["telegram_failed"] += 1
                    print(f"  ⚠️ Telegram gönderilemedi uid={_mask_uid(uid)}")

        if is_email_opted and email_provider_configured:
            subj = f"Kamu Atama Robotu Uyarısı ({today_tsi.strftime('%d.%m.%Y')}): {total_for_user} Güncelleme"
            if send_email_digest_html(channels["email_address"], subj, msg_html, email_cfg):
                delivered_any = True
                stats["email_sent"] += 1
                print(f"  ✅ E-posta gönderildi uid={_mask_uid(uid)} ({email_cfg['provider']})")

        if delivered_any:
            mark_alerts_sent(state, uid, all_user_alerts, today_iso)
            state_dirty = True

    if not dry_run and state_dirty:
        save_alert_state(state_file, state, today_tsi)
        print(f"💾 Tekilleştirme durumu güncellendi: {state_file}")

    print(
        f"✅ Özet | taranan_uye={stats['members_scanned']} | uyarili_uye={stats['members_with_alerts']} | "
        f"yeni_pdf={stats['total_new_pdf_matches']} | inceleme_gereken={stats['total_review_needed']} | "
        f"acil_3g={stats['total_deadline_urgent']} | suresi_dolan_basvuru={stats['total_applied_expired']} | "
        f"telegram_gonderilen={stats['telegram_sent']} | email_gonderilen={stats['email_sent']}"
    )
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Kamu Personel Rehberi — Otonom Kariyer Robotu Üye Bildirim Motoru"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Gerçek Telegram bildirimi göndermez ve tekilleştirme durum dosyasını değiştirmez.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="İşlenecek maksimum aktif üye sayısı (0 = tümü).",
    )
    parser.add_argument(
        "--date",
        dest="ref_date",
        type=str,
        default=None,
        help="Opsiyonel referans tarih (YYYY-MM-DD, varsayılan bugün TSİ).",
    )
    parser.add_argument(
        "--state-file",
        type=str,
        default=str(DEFAULT_STATE_FILE),
        help="Tekilleştirme JSON dosyası yolu.",
    )
    parser.add_argument(
        "--setup-bot",
        action="store_true",
        help="@Atamabildirim_bot komutlarını ve Türkçe açıklamasını Telegram API üzerinden tanımlar.",
    )
    parser.add_argument(
        "--sync-links",
        action="store_true",
        help="Gelen /start link_<code> ve /id mesajlarını işleyip çıkar.",
    )
    args = parser.parse_args()

    try:
        if args.setup_bot:
            bot_token = _get_telegram_bot_token()
            if not bot_token:
                print("❌ CAREER_TELEGRAM_BOT_TOKEN veya TELEGRAM_BOT_TOKEN bulunamadı.")
                return 1
            setup_career_telegram_bot(bot_token)
            return 0
        if args.sync_links:
            bot_token = _get_telegram_bot_token()
            if not bot_token:
                print("❌ CAREER_TELEGRAM_BOT_TOKEN veya TELEGRAM_BOT_TOKEN bulunamadı.")
                return 1
            sync_telegram_bot_links(bot_token, dry_run=bool(args.dry_run))
            return 0
        run_notification_cycle(
            dry_run=bool(args.dry_run),
            limit=max(0, int(args.limit or 0)),
            ref_date_str=args.ref_date,
            state_file=Path(args.state_file),
        )
        return 0
    except Exception as ex:
        print(f"❌ Kariyer bildirim motoru hatası: {_safe_err(ex)}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
