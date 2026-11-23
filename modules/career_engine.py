"""
Kamu Personel Rehberi — ÖSYM Kurallı Akıllı Eşleştirme, Kıl Payı & Strateji Motoru
=================================================================================
1. Serbest metin (bölüm, sertifika, ehliyet) -> ÖSYM Nitelik Kodları dönüşümü
2. 2 yıllık KPSS puan geçerliliği hesabı
3. ÖSYM üst öğrenim kısıtı uyumlu aktif ilan ve geçmiş atama eşleştirmesi
4. "Kıl Payı Kaçan Fırsatlar" tek-belge / dil eksiği dedektörü & ROI hesabı
5. Kişiselleştirilmiş 30 / 90 / 180 günlük atama stratejisi & yol haritası
6. Canlı ilan ihracı için gereksinim çıkarıcı (extract_job_requirements)
"""

import re
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from modules.career_knowledge_base import HISTORICAL_PLACEMENTS, OSYM_CODES

_CODE_BY_ID: Dict[str, Dict[str, Any]] = {c["code"]: c for c in OSYM_CODES}

GENERIC_EDU_CODE = {
    "ortaogretim": "2001",
    "onlisans": "3001",
    "lisans": "4001",
}

EDU_TO_SCORE_TYPE = {
    "ortaogretim": "P94",
    "onlisans": "P93",
    "lisans": "P3",
}

YDS_LEVEL_ORDER = {"": 0, "D": 1, "C": 2, "B": 3, "A": 4}

# Çoklu Sınav Genişleme Kayıt Defteri (KPSS B aktif; EKPSS/YDS/DUS genişletilebilir kancalar)
EXAM_TRACK_REGISTRY = {
    "KPSS_B": {
        "label": "KPSS B Grubu (P3 / P93 / P94)",
        "active": True,
        "validity_days": 730,
        "score_types": ["P3", "P93", "P94"],
    },
    "EKPSS": {
        "label": "Engelli Kamu Personeli Seçme Sınavı (EKPSS)",
        "active": False,
        "validity_days": 1460,
        "score_types": ["EKPSS_L", "EKPSS_OL", "EKPSS_O"],
    },
    "YDS_SPECIAL": {
        "label": "YDS / YÖKDİL Özel Uzmanlık & Bilişim",
        "active": True,
        "validity_days": 1825,
        "score_types": ["YDS", "YOKDIL"],
    },
    "DUS_TUS": {
        "label": "TUS / DUS Sağlık Uzmanlık Atamaları",
        "active": False,
        "validity_days": 730,
        "score_types": ["TUS", "DUS"],
    },
}


def normalize_tr(text: Any) -> str:
    """Türkçe karakterleri ASCII-dostu küçük harfe çevirir."""
    s = str(text or "")
    s = (
        s.replace("İ", "i")
        .replace("I", "i")
        .replace("ı", "i")
        .replace("Ğ", "g")
        .replace("ğ", "g")
        .replace("Ü", "u")
        .replace("ü", "u")
        .replace("Ş", "s")
        .replace("ş", "s")
        .replace("Ö", "o")
        .replace("ö", "o")
        .replace("Ç", "c")
        .replace("ç", "c")
    )
    return re.sub(r"\s+", " ", s.lower()).strip()


def yds_score_to_level(score: Any) -> str:
    try:
        val = float(score or 0)
    except Exception:
        return ""
    if val >= 90:
        return "A"
    if val >= 80:
        return "B"
    if val >= 70:
        return "C"
    if val >= 60:
        return "D"
    return ""


def _effective_education(profile: Dict[str, Any]) -> Tuple[str, Optional[str]]:
    """
    ÖSYM kuralı:
    - Mezun aday yalnız mezun olduğu düzeyden başvurabilir (üst öğrenim alt öğrenime başvuramaz).
    - Öğrenci (henüz mezun olmamış) aday, bir alt tamamlanmış mezuniyet düzeyinden başvurabilir.
    """
    edu = (profile.get("education_level") or "lisans").lower()
    grad_status = (profile.get("graduation_status") or "mezun").lower()
    if grad_status == "ogrenci":
        if edu == "lisans":
            return "onlisans", "Lisans öğrencisi olduğunuz için henüz lisans kadrolarına başvuramazsınız; eşleştirme bir alt tamamlanan öğrenim düzeyi (Ortaöğretim / Ön Lisans) üzerinden yapıldı."
        if edu == "onlisans":
            return "ortaogretim", "Ön lisans öğrencisi olduğunuz için henüz ön lisans kadrolarına başvuramazsınız; eşleştirme tamamlanan lise düzeyi (Ortaöğretim / P94) üzerinden yapıldı."
    return edu, None


def map_text_to_osym_codes(
    raw_text: str,
    education_level: Optional[str] = None,
    category: str = "mezuniyet",
) -> List[str]:
    """Serbest metni ilgili kategorideki ÖSYM nitelik kodlarıyla otomatik eşleştirir."""
    q = normalize_tr(raw_text)
    matched: List[str] = []

    if category == "mezuniyet" and education_level in GENERIC_EDU_CODE:
        matched.append(GENERIC_EDU_CODE[education_level])

    if not q:
        return matched

    for raw_code in re.findall(r"\b(\d{4})\b", q):
        if raw_code in _CODE_BY_ID:
            cobj = _CODE_BY_ID[raw_code]
            if category == "all" or cobj["category"] == category:
                if raw_code not in matched:
                    matched.append(raw_code)

    for item in OSYM_CODES:
        if category != "all" and item["category"] != category:
            continue
        if category == "mezuniyet" and education_level and item["education_level"] not in ("tum", education_level):
            continue
        for kw in item.get("keywords", []):
            nkw = normalize_tr(kw)
            if len(nkw) < 2:
                continue
            if len(nkw) <= 3:
                if re.search(rf"(?:^|\b|\s){re.escape(nkw)}(?:$|\b|\s)", q):
                    if item["code"] not in matched:
                        matched.append(item["code"])
                    break
            elif nkw in q:
                if item["code"] not in matched:
                    matched.append(item["code"])
                break

    if "6551" in matched and "6519" not in matched:
        matched.append("6519")

    return matched


def evaluate_kpss_validity(exam_date_str: Optional[str], ref_date: Optional[date] = None) -> Dict[str, Any]:
    """KPSS puanının 2 yıllık geçerlilik durumunu hesaplar."""
    if not exam_date_str:
        return {
            "status": "none",
            "is_valid": False,
            "days_left": None,
            "expires_on": None,
            "label": "KPSS Sınav Tarihi Girilmedi",
        }
    try:
        parsed = datetime.strptime(str(exam_date_str).strip()[:10], "%Y-%m-%d").date()
    except Exception:
        return {
            "status": "none",
            "is_valid": False,
            "days_left": None,
            "expires_on": None,
            "label": "Geçersiz Tarih Formatı",
        }

    today = ref_date or date.today()
    expires = parsed + timedelta(days=730)
    days_left = (expires - today).days
    if days_left < 0:
        return {
            "status": "expired",
            "is_valid": False,
            "days_left": days_left,
            "expires_on": expires.isoformat(),
            "label": f"Süresi Dolmuş ({abs(days_left)} gün önce bitti)",
        }
    if days_left <= 90:
        return {
            "status": "expiring_soon",
            "is_valid": True,
            "days_left": days_left,
            "expires_on": expires.isoformat(),
            "label": f"Yakında Doluyor ({days_left} gün kaldı — {expires.strftime('%d.%m.%Y')})",
        }
    return {
        "status": "valid",
        "is_valid": True,
        "days_left": days_left,
        "expires_on": expires.isoformat(),
        "label": f"Geçerli ({days_left} gün kaldı — {expires.strftime('%d.%m.%Y')} son)",
    }


def extract_job_requirements(job: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mevcut jobs.json kayıtlarından ÖSYM kurallı eşleştirme için yapısal
    gereksinimleri çıkarır (mevcut alanlara dokunmaz).
    """
    text = normalize_tr(
        f"{job.get('title', '')} {job.get('position', '')} {job.get('institution', '')} "
        f"{job.get('education_level', '')} {job.get('kpss_requirement', '')} {job.get('category', '')}"
    )

    is_kpss_free = any(
        k in text for k in ["kpss sartsiz", "kpss'siz", "kpss aranmaz", "kura", "iskur", "surekli isci", "daimi isci"]
    )
    min_kpss = None
    m_kpss = re.search(r"en az\s*(\d{2,3})|kpss[^\d]{0,14}(\d{2})", text)
    if m_kpss:
        val = int(m_kpss.group(1) or m_kpss.group(2))
        if 50 <= val <= 95:
            min_kpss = float(val)
    elif not is_kpss_free:
        if any(k in text for k in ["zabita", "itfaiye", "destek personeli", "guvenlik"]):
            min_kpss = 60.0
        elif any(k in text for k in ["4/b", "sozlesmeli", "zabit katibi", "infaz ve koruma"]):
            min_kpss = 70.0
        elif any(k in text for k in ["uzman yardimci", "mufettis"]):
            min_kpss = 75.0

    edus: List[str] = []
    if any(k in text for k in ["lisans", "muhendis", "mimar", "avukat", "hekim", "uzman", "ogretim", "mufettis"]):
        edus.append("lisans")
    if any(k in text for k in ["onlisans", "on lisans", "tekniker", "paramedik"]):
        edus.append("onlisans")
    if any(k in text for k in ["ortaogretim", "lise", "teknisyen", "ilkokul", "ortaokul", "isci", "sofor", "temizlik", "ascilik", "asci"]):
        edus.append("ortaogretim")
    if not edus:
        edus = ["lisans", "onlisans", "ortaogretim"] if is_kpss_free else ["lisans", "onlisans"]

    if is_kpss_free:
        score_type = "KPSS_SIZ"
    elif "p94" in text:
        score_type = "P94"
    elif "p93" in text:
        score_type = "P93"
    elif "p3" in text:
        score_type = "P3"
    else:
        score_type = EDU_TO_SCORE_TYPE.get(edus[0], "P3")

    cert_codes = map_text_to_osym_codes(text, category="sertifika")
    if any(k in text for k in ["vhki", "veri hazirlama", "bilgisayar isletmeni"]) and "6225" not in cert_codes:
        cert_codes.append("6225")
    if "sofor" in text and "6519" not in cert_codes:
        cert_codes.append("6519")
    if any(k in text for k in ["koruma ve guvenlik", "ozel guvenlik", "guvenlik gorevlisi"]) and "6217" not in cert_codes:
        cert_codes.append("6217")
    if "zabit katib" in text and "6506" not in cert_codes:
        cert_codes.append("6506")
    if "itfaiye" in text and "6551" not in cert_codes:
        cert_codes.append("6551")

    dept_codes: List[str] = []
    for lvl in edus:
        for dc in map_text_to_osym_codes(text, education_level=lvl, category="mezuniyet"):
            if dc not in dept_codes and dc not in ("2001", "3001", "4001"):
                dept_codes.append(dc)

    max_age = None
    if any(k in text for k in ["zabita", "itfaiye", "infaz ve koruma", "ikm"]):
        max_age = 30
    elif any(k in text for k in ["uzman yardimci", "mufettis"]):
        max_age = 35

    return {
        "inferred_education": edus,
        "inferred_score_type": score_type,
        "inferred_min_kpss": min_kpss,
        "inferred_dept_codes": dept_codes,
        "inferred_cert_codes": cert_codes,
        "inferred_max_age": max_age,
        "inferred_is_kpss_free": is_kpss_free,
        "inferred_is_4b": ("4/b" in text or "sozlesmeli" in text),
    }


def _compute_age(birth_year: Any, explicit_age: Any = None) -> Optional[int]:
    if explicit_age not in (None, "", 0):
        try:
            a = int(explicit_age)
            if 17 <= a <= 65:
                return a
        except Exception:
            pass
    if birth_year:
        try:
            by = int(birth_year)
            if 1950 <= by <= date.today().year - 16:
                return date.today().year - by
        except Exception:
            pass
    return None


def _evaluate_record(
    *,
    rec_edu_list: List[str],
    rec_score_type: str,
    rec_min_score: Optional[float],
    rec_dept_codes: List[str],
    rec_cert_codes: List[str],
    rec_min_yds: Optional[str],
    rec_max_age: Optional[int],
    rec_city: str,
    is_kpss_free: bool,
    profile_edu: str,
    user_score: Optional[float],
    kpss_valid: bool,
    user_dept_codes: set,
    user_cert_codes: set,
    user_yds_level: str,
    user_age: Optional[int],
    pref_cities_norm: List[str],
) -> Dict[str, Any]:
    """Tek bir ilan veya geçmiş kadroyu aday profiline karşı ÖSYM kurallarıyla değerlendirir."""
    reasons: List[str] = []
    blockers: List[str] = []
    missing_certs: List[str] = []
    missing_dil: Optional[str] = None

    if profile_edu not in rec_edu_list:
        if not (is_kpss_free and profile_edu in ("onlisans", "lisans") and "ortaogretim" in rec_edu_list):
            return {"eligible": False, "near_miss": False, "score": 0, "probability": "Uygun Değil", "reasons": [], "missing_certs": [], "blockers": ["Öğrenim düzeyi uyumsuz"]}

    generic_code = GENERIC_EDU_CODE.get(profile_edu)
    specific_req_depts = [c for c in rec_dept_codes if c not in ("2001", "3001", "4001")]
    has_generic = any(c in ("2001", "3001", "4001") for c in rec_dept_codes) or not rec_dept_codes

    dept_match = False
    if specific_req_depts:
        common = [c for c in specific_req_depts if c in user_dept_codes]
        if common:
            dept_match = True
            reasons.append(f"Bölümünüz {','.join(common)} nitelik koduyla birebir uyuşuyor")
        elif has_generic and generic_code in user_dept_codes:
            dept_match = True
            reasons.append(f"Genel mezuniyet ({generic_code}) ile başvuru hakkı mevcut")
        else:
            return {"eligible": False, "near_miss": False, "score": 0, "probability": "Uygun Değil", "reasons": [], "missing_certs": [], "blockers": ["Bölüm nitelik kodu uyuşmuyor"]}
    else:
        dept_match = True
        if generic_code:
            reasons.append(f"Tüm {profile_edu} mezunları ({generic_code}) kapsamında uygun")

    if rec_max_age and user_age and user_age > rec_max_age:
        return {"eligible": False, "near_miss": False, "score": 0, "probability": "Uygun Değil", "reasons": [], "missing_certs": [], "blockers": [f"{rec_max_age} yaş sınırı aşılmış"]}

    score_delta: Optional[float] = None
    if is_kpss_free or rec_score_type == "KPSS_SIZ":
        reasons.append("KPSS puanı gerektirmez (KPSS'siz / Kura / Doğrudan)")
    else:
        if user_score is not None and not kpss_valid:
            blockers.append("KPSS puanınızın 2 yıllık geçerlilik süresi dolmuş")
        if rec_min_score is not None and rec_min_score > 0:
            if user_score is None or not kpss_valid:
                return {"eligible": False, "near_miss": False, "score": 0, "probability": "Uygun Değil", "reasons": [], "missing_certs": [], "blockers": ["Geçerli KPSS puanı gerekiyor"]}
            score_delta = round(user_score - rec_min_score, 2)
            if score_delta < -3.5:
                return {"eligible": False, "near_miss": False, "score": 0, "probability": "Uygun Değil", "reasons": [], "missing_certs": [], "blockers": [f"Puan tabanın {abs(score_delta):.2f} puan altında"]}
            if score_delta >= 2.0:
                reasons.append(f"KPSS puanınız barajın/tabanın +{score_delta:.2f} puan üzerinde")
            elif score_delta >= 0:
                reasons.append(f"KPSS puanınız sınırın üzerinde (+{score_delta:.2f})")
            else:
                reasons.append(f"KPSS puanınız tabana çok yakın ({score_delta:.2f} puan fark)")
        elif user_score is not None and kpss_valid:
            reasons.append(f"Geçerli {rec_score_type}: {user_score:.2f} puan mevcut")

    for cc in rec_cert_codes:
        if cc not in user_cert_codes:
            missing_certs.append(cc)

    if rec_min_yds:
        if YDS_LEVEL_ORDER.get(user_yds_level, 0) < YDS_LEVEL_ORDER.get(rec_min_yds, 0):
            missing_dil = rec_min_yds

    score = 58
    if specific_req_depts and any(c in user_dept_codes for c in specific_req_depts):
        score += 14
    if is_kpss_free or rec_score_type == "KPSS_SIZ":
        score = 72
    elif score_delta is not None:
        if score_delta >= 4.0:
            score += 24
        elif score_delta >= 1.5:
            score += 16
        elif score_delta >= 0:
            score += 8
        elif score_delta >= -1.5:
            score -= 10
        else:
            score -= 22
    elif user_score is not None and kpss_valid:
        if user_score >= 82:
            score += 22
        elif user_score >= 72:
            score += 12
        elif user_score < 62:
            score -= 12

    city_norm = normalize_tr(rec_city)
    city_matched = bool(pref_cities_norm) and any(pc in city_norm for pc in pref_cities_norm)
    if city_matched:
        score += 8
        reasons.append(f"Tercih ettiğiniz şehir/bölge ({rec_city}) ile uyumlu")
    elif "turkiye geneli" in city_norm and pref_cities_norm:
        score += 3

    score = max(15, min(98, score))

    total_missing = len(missing_certs) + (1 if missing_dil else 0)
    if total_missing == 0 and not blockers:
        prob = "Yüksek" if score >= 75 else ("Orta" if score >= 52 else "Düşük")
        return {
            "eligible": True,
            "near_miss": False,
            "score": score,
            "score_delta": score_delta,
            "probability": prob,
            "reasons": reasons,
            "missing_certs": [],
            "missing_dil": None,
            "city_matched": city_matched,
            "blockers": [],
        }

    if total_missing <= 2 and (score_delta is None or score_delta >= -0.5) and dept_match:
        return {
            "eligible": False,
            "near_miss": True,
            "score": max(60, score),
            "score_delta": score_delta,
            "probability": "Kıl Payı",
            "reasons": reasons,
            "missing_certs": missing_certs,
            "missing_dil": missing_dil,
            "city_matched": city_matched,
            "blockers": blockers,
        }

    return {
        "eligible": False,
        "near_miss": False,
        "score": 0,
        "score_delta": score_delta,
        "probability": "Uygun Değil",
        "reasons": [],
        "missing_certs": missing_certs,
        "missing_dil": missing_dil,
        "city_matched": city_matched,
        "blockers": blockers,
    }


def evaluate_profile_matches(
    profile: Dict[str, Any],
    active_jobs: List[Dict[str, Any]],
    historical_placements: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Aday profilini aktif ilanlar + geçmiş atamalarla karşılaştırıp
    olasılık skorlu eşleşmeleri, kıl payı fırsatları ve stratejik yol haritasını döner.
    """
    hist_list = historical_placements if historical_placements is not None else HISTORICAL_PLACEMENTS
    eff_edu, edu_note = _effective_education(profile)
    expected_score_type = EDU_TO_SCORE_TYPE.get(eff_edu, "P3")

    kpss_scores = profile.get("kpss_scores") or {}
    raw_score = kpss_scores.get(expected_score_type)
    try:
        user_score = float(raw_score) if raw_score not in (None, "", 0) else None
    except Exception:
        user_score = None

    validity = evaluate_kpss_validity(profile.get("kpss_exam_date"))
    kpss_valid = bool(validity["is_valid"]) or (user_score is not None and not profile.get("kpss_exam_date"))

    dept_codes = set(profile.get("dept_osym_codes") or [])
    if not dept_codes and profile.get("department_text"):
        dept_codes = set(map_text_to_osym_codes(profile["department_text"], eff_edu, "mezuniyet"))
    if GENERIC_EDU_CODE.get(eff_edu):
        dept_codes.add(GENERIC_EDU_CODE[eff_edu])

    cert_codes = set(profile.get("cert_osym_codes") or [])
    if profile.get("certificates_text"):
        cert_codes.update(map_text_to_osym_codes(profile["certificates_text"], category="sertifika"))
    if "6551" in cert_codes:
        cert_codes.add("6519")

    user_yds_level = yds_score_to_level(profile.get("yds_score"))
    user_age = _compute_age(profile.get("birth_year"), profile.get("age"))
    pref_cities_norm = [normalize_tr(c) for c in (profile.get("preferred_cities") or []) if c]

    active_matches: List[Dict[str, Any]] = []
    near_misses: List[Dict[str, Any]] = []
    hist_matches: List[Dict[str, Any]] = []

    seen_ids = set(profile.get("last_seen_job_ids") or [])

    for job in active_jobs:
        if job.get("is_cancellation") or job.get("status") == "SÜRESİ DOLDU":
            continue
        req = {
            "inferred_education": job.get("inferred_education"),
            "inferred_score_type": job.get("inferred_score_type"),
            "inferred_min_kpss": job.get("inferred_min_kpss"),
            "inferred_dept_codes": job.get("inferred_dept_codes"),
            "inferred_cert_codes": job.get("inferred_cert_codes"),
            "inferred_max_age": job.get("inferred_max_age"),
            "inferred_is_kpss_free": job.get("inferred_is_kpss_free"),
        }
        if not req["inferred_education"]:
            req = extract_job_requirements(job)

        res = _evaluate_record(
            rec_edu_list=req["inferred_education"],
            rec_score_type=req["inferred_score_type"],
            rec_min_score=req["inferred_min_kpss"],
            rec_dept_codes=req["inferred_dept_codes"],
            rec_cert_codes=req["inferred_cert_codes"],
            rec_min_yds=None,
            rec_max_age=req["inferred_max_age"],
            rec_city=job.get("city") or "Türkiye Geneli",
            is_kpss_free=bool(req["inferred_is_kpss_free"]),
            profile_edu=eff_edu,
            user_score=user_score,
            kpss_valid=kpss_valid,
            user_dept_codes=dept_codes,
            user_cert_codes=cert_codes,
            user_yds_level=user_yds_level,
            user_age=user_age,
            pref_cities_norm=pref_cities_norm,
        )
        if res["eligible"]:
            active_matches.append({
                "source_kind": "active_job",
                "id": job.get("id"),
                "institution": job.get("institution"),
                "title": job.get("title"),
                "city": job.get("city"),
                "quota_display": job.get("quota_display"),
                "end_date_str": job.get("end_date_str"),
                "source_url": job.get("source_url"),
                "is_kpss_free": bool(req["inferred_is_kpss_free"]),
                "is_new": bool(seen_ids) and job.get("id") not in seen_ids and res["probability"] == "Yüksek",
                **res,
            })
        elif res["near_miss"]:
            near_misses.append({
                "source_kind": "active_job",
                "id": f"job-{job.get('id')}",
                "institution": job.get("institution"),
                "title": job.get("title"),
                "city": job.get("city"),
                "quota_display": job.get("quota_display"),
                "period": "Güncel Aktif İlan",
                "source_url": job.get("source_url"),
                **res,
            })

    for hp in hist_list:
        res = _evaluate_record(
            rec_edu_list=[hp["education_level"]],
            rec_score_type=hp["score_type"],
            rec_min_score=hp["min_score"],
            rec_dept_codes=hp.get("required_dept_codes") or [],
            rec_cert_codes=hp.get("required_cert_codes") or [],
            rec_min_yds=hp.get("min_yds_level"),
            rec_max_age=hp.get("max_age"),
            rec_city=hp.get("city") or "Türkiye Geneli",
            is_kpss_free=(hp.get("score_type") == "KPSS_SIZ"),
            profile_edu=eff_edu,
            user_score=user_score,
            kpss_valid=kpss_valid,
            user_dept_codes=dept_codes,
            user_cert_codes=cert_codes,
            user_yds_level=user_yds_level,
            user_age=user_age,
            pref_cities_norm=pref_cities_norm,
        )
        if res["eligible"]:
            hist_matches.append({"source_kind": "historical", **hp, **res})
        elif res["near_miss"]:
            near_misses.append({"source_kind": "historical", **hp, **res})

    active_matches.sort(key=lambda x: (-x["score"], str(x.get("title", ""))))
    hist_matches.sort(key=lambda x: (-x["score"], -(x.get("score_delta") or 0)))
    near_misses.sort(key=lambda x: (len(x["missing_certs"]) + (1 if x.get("missing_dil") else 0), -x["score"]))

    cert_counter = Counter()
    for nm in near_misses:
        for cc in nm.get("missing_certs", []):
            cert_counter[cc] += 1
    cert_impact = [
        {
            "code": cc,
            "title": _CODE_BY_ID.get(cc, {}).get("title", cc),
            "unlocked_count": cnt,
            "weeks": _CODE_BY_ID.get(cc, {}).get("acquire_time_weeks", 4),
            "source": _CODE_BY_ID.get(cc, {}).get("acquire_source", "Yetkili Kurum"),
        }
        for cc, cnt in cert_counter.most_common(5)
    ]

    roadmap = build_career_roadmap(
        profile=profile,
        eff_edu=eff_edu,
        edu_note=edu_note,
        score_type=expected_score_type,
        user_score=user_score,
        validity=validity,
        active_matches=active_matches,
        hist_matches=hist_matches,
        near_misses=near_misses,
        cert_impact=cert_impact,
    )

    return {
        "effective_education": eff_edu,
        "education_note": edu_note,
        "score_type": expected_score_type,
        "user_score": user_score,
        "validity": validity,
        "dept_osym_codes": sorted(dept_codes),
        "cert_osym_codes": sorted(cert_codes),
        "active_matches": active_matches,
        "new_high_matches": [m for m in active_matches if m.get("is_new")],
        "historical_matches": hist_matches,
        "near_misses": near_misses,
        "cert_impact_summary": cert_impact,
        "roadmap": roadmap,
    }


def build_career_roadmap(
    *,
    profile: Dict[str, Any],
    eff_edu: str,
    edu_note: Optional[str],
    score_type: str,
    user_score: Optional[float],
    validity: Dict[str, Any],
    active_matches: List[Dict[str, Any]],
    hist_matches: List[Dict[str, Any]],
    near_misses: List[Dict[str, Any]],
    cert_impact: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Adayın puan segmenti ve eksik belgelerine göre somut 30/90/180 gün yol haritası üretir."""
    immediate: List[str] = []
    medium: List[str] = []
    long_term: List[str] = []

    if edu_note:
        immediate.append(edu_note)

    if user_score is None or not validity.get("is_valid"):
        tier = "KPSS Puanı Yok / Süresi Dolmuş (KPSS'siz & Hazırlık Modu)"
        immediate.append(
            "Öncelikle İŞKUR Sürekli İşçi / Noter Kurası (Sağlık Bakanlığı, OGM, MEB) ve belediye şirketlerinin KPSS'siz ilanlarına başvurun."
        )
        medium.append(
            "Bir sonraki KPSS dönemi için (özellikle çift yıllarda Genel Bütçe alımları yoğunlaşır) haftalık deneme takvimine başlayın."
        )
    elif user_score >= 83:
        tier = f"Yüksek Puan Segmenti ({score_type}: {user_score:.2f} — Doğrudan Merkezi & Uzmanlık)"
        immediate.append(
            "ÖSYM 2026/2 ve 2027/1 merkezi atamalarında branş ve genel kadroları (4001/3001/2001) ilk sıraya yazın; aktif 4/B ilanı başvurularını paralel yürütün."
        )
        if any(x.get("code") == "6225" for x in cert_impact):
            immediate.append("Merkezi VHKİ ve Bilgisayar İşletmeni kadrolarını açmak için 6225 Bilgisayar Sertifikası edinin (mevcut puanınızla doğrudan yerleşebilirsiniz).")
        medium.append("YDS puanınızı 70+ (C düzeyi) bandına taşıyarak KİT, uzman yardımcılığı ve sözleşmeli bilişim kadrolarındaki maaş/kadro havuzunu genişletin.")
    elif user_score >= 70:
        tier = f"Sınırda / Rekabetçi Segment ({score_type}: {user_score:.2f} — Açıktan 4/B & Belgeli Avantaj)"
        immediate.append(
            "Merkezi atama tabanları 82+ seyrettiği için puanınızı asıl değerlendireceğiniz Adalet Bakanlığı (İKM/Zabıt Katibi), KYK, Sağlık/Üniversite 4/B alımlarına odaklanın."
        )
        medium.append("Mülakatsız üniversite 4/B ilanlarında ek belge şartlı (6225, 6217, 6519) kadrolarda taban puanlar 68–76 bandına düştüğü için belge portföyünüzü güçlendirin.")
    else:
        tier = f"Destek & Açıktan / Kura Segmenti ({score_type}: {user_score:.2f})"
        immediate.append(
            "Merkezi atama yerine taban puanı düşük seyreden 4/B Destek Personeli, Güvenlik (6217 ÖGG), Şoför/İtfaiye (6519/6551+SRC) ve KPSS'siz İŞKUR kura ilanlarına yoğunlaşın."
        )
        medium.append("Bir yandan mevcut ek belgelerle alımlara katılırken diğer yandan sıradaki KPSS sınavıyla puanı 78+ bandına taşımayı hedefleyin.")

    for ci in cert_impact[:2]:
        immediate.append(
            f"Kıl Payı Fırsat Önceliği: {ci['code']} ({ci['title']}) belgesini (~{ci['weeks']} hafta, {ci['source']}) alarak doğrudan +{ci['unlocked_count']} yeni kadro/fırsatı erişilebilir kılın."
        )

    if validity.get("status") == "expiring_soon":
        immediate.append(
            f"Acil Zamanlama Uyarısı: KPSS puanınızın geçerliliği {validity['days_left']} gün içinde doluyor ({validity['expires_on']}). Açılan tüm mülakatsız 4/B ve merkezi tercihlere gecikmeden başvurun."
        )

    high_active = sum(1 for m in active_matches if m["probability"] == "Yüksek")
    long_term.append(
        f"Şu an {len(active_matches)} güncel ilana ({high_active} Yüksek olasılık) ve {len(hist_matches)} geçmiş kadro referansına uygunsunuz; Kariyer Kapısı ve SGK/Belediye portallarını haftalık tarayın."
    )

    fallback_recommendations: List[Dict[str, str]] = []
    if len(active_matches) < 5 or user_score is None or user_score < 70:
        fallback_recommendations.extend([
            {
                "channel": "İŞKUR Sürekli İşçi & Noter Kurası",
                "title": "KPSS Şartsız Sağlık Bakanlığı / OGM / MEB Kuraları",
                "desc": "KPSS puanından bağımsız olarak ikamet ve belge/kura şartıyla yılda 35.000+ kadro açılır.",
            },
            {
                "channel": "4/B Sözleşmeli Destek & Güvenlik",
                "title": "Üniversite ve KYK 4/B İlanları",
                "desc": "6225 (Bilgisayar), 6217 (ÖGG) ve 6519/6555 (Ehliyet+SRC) belgeleriyle taban puanlar 60–72 bandına iner.",
            },
            {
                "channel": "Hızlı Belge Kazanım Planı",
                "title": "6225 Bilgisayar Sertifikası veya 6217 ÖGG Kimliği",
                "desc": "4–5 haftada alabileceğiniz resmi belgelerle puanınız sınırda olsa bile özel nitelikli alımlarda avantaj elde edin.",
            },
        ])

    return {
        "tier_title": tier,
        "steps_30d": immediate,
        "steps_90d": medium or ["Sektörel ÖSYM nitelik kodlarınıza uygun 4/B kurum ilanlarını düzenli takip edin."],
        "steps_180d": long_term,
        "target_channels": ["ÖSYM Merkezi Tercih", "Kariyer Kapısı (4/B)", "Üniversite 4/B İlanları", "İŞKUR Kamu / Noter Kurası"],
        "fallback_recommendations": fallback_recommendations,
        "exam_tracks": EXAM_TRACK_REGISTRY,
    }
