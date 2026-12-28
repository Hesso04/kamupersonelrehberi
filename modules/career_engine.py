"""
Kamu Personel Rehberi — ÖSYM Kurallı Akıllı Eşleştirme, Kıl Payı & Strateji Motoru (v2.0)
=========================================================================================
Zero-drift Python motoru (website/assets/js/career_engine.js ile %100 birebir parite):
1. Kurum vs Rol metni ayrıştırmalı yapısal gereksinim çıkarıcı (extract_job_requirements_v2)
2. Birleşik KPSS geçerlilik durumu (VALID / EXPIRING_SOON / ASSUMED_VALID_NO_DATE / EXPIRED / MISSING)
3. ÖSYM öğrenci & üst öğrenim kısıtı (has_prior_onlisans destekli)
4. 8 Sert Kapı (G1–G8) + 3 durumlu checks[] (PASS / WARN / FAIL) + primary_blocker & blocker_category
5. Ayrı VERIFY_GUIDE havuzu (düşük güvenli Resmi Gazete başlıkları), NEAR_MISS (G1–G7 pass, 1–2 belge/dil eksiği)
6. Monotonik toplamsal 0–100 skorlama + score_breakdown + simulate_what_if()
"""

import math
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from modules.career_knowledge_base import (
    ADLI_YARGI_DEPT_CODES,
    BILISIM_375_DEPT_CODES,
    CERT_6225_EXEMPT_DEPT_CODES,
    CERT_IMPLICATION_DAG,
    COACHING_ACTION_GUIDES,
    HISTORICAL_PLACEMENTS,
    IDARI_YARGI_DEPT_CODES,
    KAYMAKAM_DEPT_CODES,
    KIT_INSTITUTION_KEYWORDS,
    OSYM_CODES,
    ROLE_MARKET_CUTOFF_OFFSETS,
    SCORING_WEIGHTS_V2,
    TURKISH_CITIES_81,
    VAKIF_UNIVERSITY_KEYWORDS,
)

VERSION = "4.2"

_CODE_BY_ID: Dict[str, Dict[str, Any]] = {c["code"]: c for c in OSYM_CODES}
_CERT_6225_EXEMPT_SET: Set[str] = set(CERT_6225_EXEMPT_DEPT_CODES)

GENERIC_EDU_CODE: Dict[str, str] = {
    "ortaogretim": "2001",
    "onlisans": "3001",
    "lisans": "4001",
}

EDU_TO_SCORE_TYPE: Dict[str, str] = {
    "ilkogretim": "KPSS_SIZ",
    "ortaogretim": "P94",
    "onlisans": "P93",
    "lisans": "P3",
}

SCORE_TYPE_TO_EDU: Dict[str, str] = {
    "P94": "ortaogretim",
    "P93": "onlisans",
    "P3": "lisans",
}

EDU_LABELS: Dict[str, str] = {
    "ilkogretim": "İlköğretim",
    "ortaogretim": "Ortaöğretim (Lise)",
    "onlisans": "Ön Lisans",
    "lisans": "Lisans",
    "yukseklisans": "Yüksek Lisans",
    "doktora": "Doktora",
    "karma": "Çoklu Düzey",
    "any": "Tüm Düzeyler",
}

CERT_SHORT_LABELS: Dict[str, str] = {
    "6225": "Bilgisayar Sertifikası (6225)",
    "6519": "B Sınıfı Ehliyet (6519)",
    "6551": "C Sınıfı Ehliyet (6551)",
    "6552": "D Sınıfı Ehliyet (6552)",
    "6555": "SRC Belgesi (6555)",
    "6556": "Psikoteknik Belgesi (6556)",
    "6217": "Silahsız ÖGG Kimliği (6217)",
    "6218": "Silahlı ÖGG Kimliği (6218)",
    "6506": "Klavye Yeterliliği (6506)",
    "6229": "Hijyen Belgesi (6229)",
    "6341": "MYK Mesleki Yeterlilik (6341)",
    "6514": "G Sınıfı Operatör Belgesi (6514)",
    "6325": "İlk Yardım Belgesi (6325)",
    "7100": "YDS 50+ (E Düzeyi)",
    "7101": "YDS 60+ (D Düzeyi)",
    "7103": "YDS 70+ (C Düzeyi)",
    "7107": "YDS 80+ (B Düzeyi)",
    "7109": "YDS 90+ (A Düzeyi)",
}

_GENERIC_DEPT_STOPWORDS: Set[str] = {
    "yonetimi", "yonetim", "teknolojisi", "teknolojileri", "teknoloji",
    "bilimleri", "bilimi", "hizmetleri", "hizmeti", "muhendisligi", "muhendisi",
    "isletmeciligi", "isletmesi", "programi", "bolumu", "fakultesi", "egitimi",
    "ogretmenligi", "sanatlari", "tasarimi", "uzmanligi", "alani", "mezunu",
    "onlisans", "lisans", "ortaogretim", "meslek", "yuksekokulu", "myo", "ve", "ile",
}

_LANG_DEPT_CODES: Set[str] = {"3163", "4155", "4135", "4137"}

_ROW_ELIM_PRIORITY: Dict[str, int] = {
    "certs": 1,
    "yds": 2,
    "experience": 3,
    "kpss_score": 4,
    "kpss_year": 5,
    "kpss_expired": 6,
    "height_weight": 7,
    "age": 8,
    "gender": 9,
    "military": 10,
    "residence": 11,
    "department": 12,
    "education": 13,
}

YDS_LEVEL_ORDER: Dict[str, int] = {"": 0, "E": 1, "D": 2, "C": 3, "B": 4, "A": 5}
YDS_LEVEL_TO_CODE: Dict[str, str] = {"E": "7100", "D": "7101", "C": "7103", "B": "7107", "A": "7109"}
YDS_CODE_TO_SCORE: Dict[str, int] = {"7100": 50, "7101": 60, "7103": 70, "7107": 80, "7109": 90}

CITY_NORM_SET: Set[str] = {c["norm"] for c in TURKISH_CITIES_81}

CITY_ALIASES: Dict[str, str] = {
    "afyon": "afyonkarahisar",
    "maras": "kahramanmaras",
    "urfa": "sanliurfa",
    "antep": "gaziantep",
    "icel": "mersin",
    "izmit": "kocaeli",
    "adapazari": "sakarya",
    "antakya": "hatay",
    "selcuk universitesi": "konya",
    "necmettin erbakan": "konya",
    "ataturk universitesi": "erzurum",
    "akdeniz universitesi": "antalya",
    "ege universitesi": "izmir",
    "dokuz eylul": "izmir",
    "katip celebi": "izmir",
    "cukurova universitesi": "adana",
    "uludag universitesi": "bursa",
    "erciyes universitesi": "kayseri",
    "firat universitesi": "elazig",
    "inonu universitesi": "malatya",
    "harran universitesi": "sanliurfa",
    "dicle universitesi": "diyarbakir",
    "ondokuz mayis": "samsun",
    "karadeniz teknik": "trabzon",
    "pamukkale universitesi": "denizli",
    "trakya universitesi": "edirne",
    "anadolu universitesi": "eskisehir",
    "osmangazi universitesi": "eskisehir",
    "hacettepe": "ankara",
    "orta dogu teknik": "ankara",
    "odtu": "ankara",
    "gazi universitesi": "ankara",
    "yildirim beyazit": "ankara",
    "tobb ekonomi": "ankara",
    "baskent universitesi": "ankara",
    "bilkent": "ankara",
    "bogazici": "istanbul",
    "marmara universitesi": "istanbul",
    "yildiz teknik": "istanbul",
    "mimar sinan": "istanbul",
    "cerrahpasa": "istanbul",
    "halic universitesi": "istanbul",
    "bandirma onyedi eylul": "balikesir",
    "suleyman demirel": "isparta",
    "dumlupinar": "kutahya",
    "namik kemal": "tekirdag",
    "yuzuncu yil": "van",
    "mustafa kemal": "hatay",
    "celal bayar": "manisa",
    "adnan menderes": "aydin",
    "gaziosmanpasa universitesi": "tokat",
    "bozok universitesi": "yozgat",
    "yuksek ihtisas": "ankara",
    "yuksekogretim kalite": "ankara",
    "yokak": "ankara",
    "istinye universitesi": "istanbul",
    "biruni universitesi": "istanbul",
    "ibn haldun": "istanbul",
    "topkapi universitesi": "istanbul",
    "zeytinburnu": "istanbul",
    "karabaglar": "izmir",
    "bergama": "izmir",
    "karatay": "konya",
    "alanya": "antalya",
    "akseki": "antalya",
    "gundogmus": "antalya",
    "kapadokya universitesi": "nevsehir",
    "safranbolu": "karabuk",
    "gerede": "bolu",
    "mudurnu": "bolu",
    "bozkoy": "nigde",
    "mucur": "kirsehir",
    "ula": "mugla",
    "tanoba": "tokat",
    "ipekyolu kalkinma": "gaziantep",
    "dicle kalkinma": "mardin",
    "zafer kalkinma": "kutahya",
    "kuzey anadolu kalkinma": "kastamonu",
    "hitit universitesi": "corum",
    "ahi evran": "kirsehir",
    "mehmet akif ersoy": "burdur",
    "abant izzet baysal": "bolu",
    "bulent ecevit": "zonguldak",
    "recep tayyip erdogan universitesi": "rize",
    "kafkas universitesi": "kars",
    "menderes": "aydin",
    "akhisar": "manisa",
    "karabaglar": "izmir",
    "gaziosmanpasa": "istanbul",
    "bergama": "izmir",
    "karatay": "konya",
    "eyyubiye": "sanliurfa",
    "akseki": "antalya",
    "ula": "mugla",
    "mudurnu": "bolu",
    "munzur": "tunceli",
    "tarsus": "mersin",
    "gebze teknik": "kocaeli",
    "abdullah gul": "kayseri",
    "turk alman": "istanbul",
    "turk-alman": "istanbul",
    "biruni": "istanbul",
    "beykoz": "istanbul",
    "atlas universitesi": "istanbul",
    "galata universitesi": "istanbul",
    "hasan kalyoncu": "gaziantep",
    "seyh edebali": "bilecik",
    "gerede": "bolu",
    "mucur": "kirsehir",
    "asarcik": "samsun",
    "ozburun": "afyonkarahisar",
    "bozkoy": "nigde",
}

# Çoklu Sınav Genişleme Kayıt Defteri
EXAM_TRACK_REGISTRY: Dict[str, Dict[str, Any]] = {
    "KPSS_B": {
        "label": "KPSS B Grubu (P3 / P93 / P94)",
        "active": True,
        "validity_days": 730,
        "score_types": ["P3", "P93", "P94"],
    },
    "KPSS_A": {
        "label": "KPSS A Grubu Kariyer Meslekler",
        "active": True,
        "validity_days": 730,
        "score_types": ["P3", "KPSS_A"],
    },
    "EKPSS": {
        "label": "Engelli Kamu Personeli Seçme Sınavı (EKPSS)",
        "active": True,
        "validity_days": 1460,
        "score_types": ["EKPSS"],
    },
    "YDS_SPECIAL": {
        "label": "YDS / YÖKDİL Özel Uzmanlık & Bilişim (375 KHK)",
        "active": True,
        "validity_days": 1825,
        "score_types": ["YDS", "YOKDIL"],
    },
    "AKADEMIK_YOK": {
        "label": "YÖK Akademik (ALES / YDS) & TUS / DUS",
        "active": True,
        "validity_days": 1825,
        "score_types": ["ALES_YOK", "TUS_DUS"],
    },
}

_OPAQUE_FILLER_TOKENS: Set[str] = {
    "nden", "ndan", "den", "dan", "ten", "tan",
    "rektorlugunden", "rektorlugu", "baskanligindan", "baskanligi",
    "genel", "mudurlugunden", "mudurlugu", "bakanligindan", "bakanligi",
    "komutanligindan", "komutanligi", "belediye", "belediyesi", "belediyesinden",
    "ilani", "ilan", "duyurusu", "duyuru", "ajansindan", "ajansi",
    "kurumundan", "kurumu", "valiliginden", "valiligi", "kaymakamligindan",
    "daire", "sube", "bolge", "il", "ili", "ilce", "t", "c", "tc",
    "ve", "ile", "icin", "de", "da",
}


def _js_round(val: float) -> int:
    """JS Math.round() ile birebir aynı yuvarlama (half towards +infinity)."""
    return int(math.floor(val + 0.5))


def _round2(val: float) -> float:
    """JS Math.round(x * 100) / 100 ile birebir aynı 2 ondalık yuvarlama."""
    return math.floor(val * 100.0 + 0.5) / 100.0


def normalize_tr(text: Any) -> str:
    """Türkçe karakterleri ve şapkalı ünlüleri ASCII-dostu küçük harfe çevirir (NFC/NFD güvenli)."""
    s = str(text or "")
    s = (
        s.replace("\u0307", "")
        .replace("İ", "i")
        .replace("I", "i")
        .replace("ı", "i")
        .replace("Â", "a")
        .replace("â", "a")
        .replace("Î", "i")
        .replace("î", "i")
        .replace("Û", "u")
        .replace("û", "u")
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


def _today_tsi(ref_date: Optional[Any] = None) -> date:
    """TSİ (UTC+3) bugünün tarihini döner; ref_date verilmişse onu parse eder."""
    if isinstance(ref_date, datetime):
        return ref_date.date()
    if isinstance(ref_date, date):
        return ref_date
    if isinstance(ref_date, str) and ref_date.strip():
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", ref_date.strip())
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                pass
    return (datetime.now(timezone.utc) + timedelta(hours=3)).date()


def _parse_iso_date(val: Any) -> Optional[date]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(val).strip())
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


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
    if val >= 50:
        return "E"
    return ""


def expand_cert_implications(cert_codes: Set[str]) -> Set[str]:
    """Sertifika içerme DAG'ını genişletir (6218->6217, 6551->6519, 6552->6519)."""
    out = set(cert_codes)
    changed = True
    while changed:
        changed = False
        for c in list(out):
            for implied in CERT_IMPLICATION_DAG.get(c, []):
                if implied not in out:
                    out.add(implied)
                    changed = True
    return out


def _effective_education(profile: Dict[str, Any]) -> Tuple[str, Optional[str]]:
    """
    ÖSYM öğrenci & üst öğrenim kuralı (v2.0):
    - Mezun aday yalnız mezun olduğu düzeyden başvurabilir.
    - Lisans öğrencisi: önceden önlisans mezuniyeti varsa (has_prior_onlisans=True) -> önlisans (P93),
      yoksa -> ortaöğretim (P94).
    - Önlisans öğrencisi -> ortaöğretim (P94).
    - Ortaöğretim öğrencisi -> ilköğretim (KPSS'siz).
    """
    edu = (profile.get("education_level") or "lisans").lower()
    grad_status = (profile.get("graduation_status") or "mezun").lower()
    has_prior_onlisans = bool(profile.get("has_prior_onlisans"))

    if grad_status == "ogrenci":
        if edu == "lisans":
            if has_prior_onlisans:
                return (
                    "onlisans",
                    "Lisans öğrencisi olduğunuz ve önceden tamamlanmış ön lisans diplomanız bulunduğu için eşleştirme Ön Lisans (P93) düzeyi üzerinden yapıldı.",
                )
            return (
                "ortaogretim",
                "Lisans öğrencisi olduğunuz için henüz lisans kadrolarına başvuramazsınız; tamamlanan lise diplomanız gereği eşleştirme Ortaöğretim (P94) düzeyi üzerinden yapıldı.",
            )
        if edu == "onlisans":
            return (
                "ortaogretim",
                "Ön lisans öğrencisi olduğunuz için henüz ön lisans kadrolarına başvuramazsınız; eşleştirme tamamlanan lise düzeyi (Ortaöğretim / P94) üzerinden yapıldı.",
            )
        if edu == "ortaogretim":
            return (
                "ilkogretim",
                "Ortaöğretim (lise) öğrencisi olduğunuz için henüz KPSS B kadrolarına başvuramazsınız; eşleştirme İlköğretim / KPSS'siz kura düzeyi üzerinden yapıldı.",
            )
    return edu, None


def _keyword_hit(q: str, nkw: str) -> bool:
    """Kısa/uzun anahtar kelime eşleştirmesi (kelime sınırı kontrollü)."""
    if len(nkw) < 2:
        return False
    if len(nkw) <= 4 or " " not in nkw or len(nkw.rsplit(" ", 1)[-1]) == 1:
        return bool(re.search(r"(?:^|[^a-z0-9])" + re.escape(nkw) + r"(?:$|[^a-z0-9])", q))
    return nkw in q


def map_text_to_osym_codes(
    raw_text: str,
    education_level: Optional[str] = None,
    category: str = "mezuniyet",
    osym_codes: Optional[List[Dict[str, Any]]] = None,
) -> List[str]:
    """Serbest metni ilgili kategorideki ÖSYM nitelik kodlarıyla otomatik eşleştirir."""
    codes_list = osym_codes if osym_codes is not None else OSYM_CODES
    code_by_id = {c["code"]: c for c in codes_list}

    q = normalize_tr(raw_text)
    matched: List[str] = []

    if category == "mezuniyet" and education_level in GENERIC_EDU_CODE:
        matched.append(GENERIC_EDU_CODE[education_level])

    if not q:
        return matched

    for raw_code in re.findall(r"\b(\d{4})\b", q):
        if raw_code in code_by_id:
            cobj = code_by_id[raw_code]
            if category == "all" or cobj["category"] == category:
                if category == "mezuniyet" and education_level and cobj["education_level"] not in ("tum", education_level):
                    continue
                if raw_code not in matched:
                    matched.append(raw_code)

    for item in codes_list:
        if category != "all" and item["category"] != category:
            continue
        if category == "mezuniyet" and education_level and item["education_level"] not in ("tum", education_level):
            continue

        # Hariç tutma kalıpları (örn. 'a2 ehliyet' -> 6519 olmaz, 'kimya muhendisligi' -> 4559 olmaz)
        excludes = item.get("exclude_keywords") or []
        q_clean = q
        for ex in excludes:
            nex = normalize_tr(ex)
            if nex and nex in q_clean:
                q_clean = q_clean.replace(nex, " ")

        for kw in item.get("keywords", []):
            nkw = normalize_tr(kw)
            if _keyword_hit(q_clean, nkw):
                if item["code"] not in matched:
                    matched.append(item["code"])
                break

    if category in ("sertifika", "all"):
        expanded = expand_cert_implications(set(matched))
        for c in sorted(expanded):
            if c not in matched:
                matched.append(c)

    return matched


def evaluate_kpss_validity(
    exam_date_str: Optional[str], ref_date: Optional[Any] = None, max_days: int = 730
) -> Dict[str, Any]:
    """KPSS (2 yıl=730g) veya EKPSS (4 yıl=1461g) puanının geçerlilik durumunu hesaplar."""
    if not exam_date_str:
        return {
            "status": "none",
            "is_valid": False,
            "days_left": None,
            "expires_on": None,
            "label": "KPSS Sınav Tarihi Girilmedi",
        }
    parsed = _parse_iso_date(exam_date_str)
    if not parsed:
        return {
            "status": "none",
            "is_valid": False,
            "days_left": None,
            "expires_on": None,
            "label": "Geçersiz Tarih Formatı",
        }

    today = _today_tsi(ref_date)
    expires = parsed + timedelta(days=int(max_days or 730))
    days_left = (expires - today).days
    exp_iso = expires.isoformat()
    exp_tr = f"{expires.day:02d}.{expires.month:02d}.{expires.year}"

    if days_left < 0:
        return {
            "status": "expired",
            "is_valid": False,
            "days_left": days_left,
            "expires_on": exp_iso,
            "label": f"Süresi Dolmuş ({abs(days_left)} gün önce bitti)",
        }
    if days_left <= 90:
        return {
            "status": "expiring_soon",
            "is_valid": True,
            "days_left": days_left,
            "expires_on": exp_iso,
            "label": f"Yakında Doluyor ({days_left} gün kaldı — {exp_tr})",
        }
    return {
        "status": "valid",
        "is_valid": True,
        "days_left": days_left,
        "expires_on": exp_iso,
        "label": f"Geçerli ({days_left} gün kaldı — {exp_tr} son)",
    }


def compute_kpss_status(
    profile: Dict[str, Any],
    eff_edu: str,
    ref_date: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Hem Gate G5 hem de Yol Haritası tarafından okunan TEK birleşik KPSS durum nesnesi:
    code in {VALID, EXPIRING_SOON, ASSUMED_VALID_NO_DATE, EXPIRED, MISSING}
    """
    expected_score_type = EDU_TO_SCORE_TYPE.get(eff_edu, "P3")
    kpss_scores = profile.get("kpss_scores") or {}
    raw_score = kpss_scores.get(expected_score_type)
    user_score: Optional[float] = None
    if raw_score not in (None, "", 0, "0"):
        try:
            v = float(raw_score)
            if v > 0:
                user_score = _round2(v)
        except Exception:
            user_score = None

    exam_date = (profile.get("kpss_exam_date") or "").strip() or None
    val = evaluate_kpss_validity(exam_date, ref_date=ref_date)
    ref_iso = _today_tsi(ref_date).isoformat()

    if user_score is None:
        return {
            "code": "MISSING",
            "is_usable": False,
            "is_valid": False,
            "status": "none",
            "score_type": expected_score_type,
            "user_score": None,
            "exam_date": exam_date,
            "days_left": val["days_left"],
            "expires_on": val["expires_on"],
            "ref_date": ref_iso,
            "label": "KPSS Puanı Girilmedi",
            "warning": None,
        }

    if not exam_date or val["status"] == "none":
        return {
            "code": "ASSUMED_VALID_NO_DATE",
            "is_usable": True,
            "is_valid": True,
            "status": "assumed_valid",
            "score_type": expected_score_type,
            "user_score": user_score,
            "exam_date": None,
            "days_left": None,
            "expires_on": None,
            "ref_date": ref_iso,
            "label": f"{expected_score_type}: {user_score:.2f} (Sınav tarihi girilmedi — geçerli varsayıldı)",
            "warning": "KPSS sınav tarihi girilmediği için puanınız geçerli varsayıldı; kesin 2 yıl kontrolü için sınav tarihini girin.",
        }

    if val["status"] == "expired":
        return {
            "code": "EXPIRED",
            "is_usable": False,
            "is_valid": False,
            "status": "expired",
            "score_type": expected_score_type,
            "user_score": user_score,
            "exam_date": exam_date,
            "days_left": val["days_left"],
            "expires_on": val["expires_on"],
            "ref_date": ref_iso,
            "label": val["label"],
            "warning": "KPSS puanınızın 2 yıllık yasal geçerlilik süresi dolmuştur.",
        }

    if val["status"] == "expiring_soon":
        return {
            "code": "EXPIRING_SOON",
            "is_usable": True,
            "is_valid": True,
            "status": "expiring_soon",
            "score_type": expected_score_type,
            "user_score": user_score,
            "exam_date": exam_date,
            "days_left": val["days_left"],
            "expires_on": val["expires_on"],
            "ref_date": ref_iso,
            "label": val["label"],
            "warning": f"KPSS puanınızın geçerliliği {val['days_left']} gün içinde doluyor.",
        }

    return {
        "code": "VALID",
        "is_usable": True,
        "is_valid": True,
        "status": "valid",
        "score_type": expected_score_type,
        "user_score": user_score,
        "exam_date": exam_date,
        "days_left": val["days_left"],
        "expires_on": val["expires_on"],
        "ref_date": ref_iso,
        "label": val["label"],
        "warning": None,
    }


def _compute_ekpss_status(profile: Dict[str, Any], ref_date: Optional[Any] = None) -> Optional[Dict[str, Any]]:
    raw_s = profile.get("ekpss_score")
    if raw_s in (None, "", 0, "0"):
        raw_s = (profile.get("kpss_scores") or {}).get("EKPSS")
    u_score: Optional[float] = None
    if raw_s not in (None, "", 0, "0"):
        try:
            v = float(str(raw_s).replace(",", ".").strip())
            if v > 0:
                u_score = _round2(v)
        except Exception:
            u_score = None
    if u_score is None:
        return None
    ex_date = (profile.get("ekpss_exam_date") or "").strip() or None
    val = evaluate_kpss_validity(ex_date, ref_date=ref_date, max_days=1461)
    if not ex_date or val["status"] == "none":
        code = "ASSUMED_VALID_NO_DATE"
    elif val["status"] == "expired":
        code = "EXPIRED"
    elif val["status"] == "expiring_soon":
        code = "EXPIRING_SOON"
    else:
        code = "VALID"
    return {
        "code": code,
        "user_score": u_score,
        "score_type": "EKPSS",
        "days_left": val["days_left"],
        "expires_on": val["expires_on"],
        "label": val["label"],
    }


def _get_kpss_a_score(profile: Dict[str, Any]) -> Optional[float]:
    raw_a = profile.get("kpss_a_score")
    if raw_a in (None, "", 0, "0"):
        raw_a = (profile.get("kpss_scores") or {}).get("KPSS_A")
    v = _parse_optional_float(raw_a)
    return _round2(v) if (v is not None and v > 0) else None


def _has_pilot_license(profile: Dict[str, Any]) -> bool:
    cert_txt = normalize_tr(profile.get("certificates_text") or "")
    codes_txt = " ".join(str(x).lower() for x in (profile.get("cert_osym_codes") or []))
    blob = f"{cert_txt} {codes_txt}"
    return any(k in blob for k in ("pilot", "cpl", "atpl", "ppl", "shgm", "ucus lisans", "ucak pilot", "helikopter pilot"))


_ORG_NAME_NOISE_PATTERNS: List[str] = [
    r"\badalet bakanlig[ia](?:ndan)?\b",
    r"\bsaglik bakanlig[ia](?:ndan)?\b",
    r"\bhazine ve maliye bakanlig[ia](?:ndan)?\b",
    r"\btarim ve orman bakanlig[ia](?:ndan)?\b",
    r"\bicisleri bakanlig[ia](?:ndan)?\b",
    r"\benerji ve tabii kaynaklar bakanlig[ia](?:ndan)?\b",
    r"\bcevre[,\s]+sehircilik ve iklim degisikligi bakanlig[ia](?:ndan)?\b",
    r"\bulastirma ve altyapi bakanlig[ia](?:ndan)?\b",
    r"\bkultur ve turizm bakanlig[ia](?:ndan)?\b",
    r"\bmilli egitim bakanlig[ia](?:ndan)?\b",
    r"\bmilli savunma bakanlig[ia](?:ndan)?\b",
    r"\baile ve sosyal hizmetler bakanlig[ia](?:ndan)?\b",
    r"\bgenclik ve spor bakanlig[ia](?:ndan)?\b",
    r"\bticaret bakanlig[ia](?:ndan)?\b",
    r"\bsanayi ve teknoloji bakanlig[ia](?:ndan)?\b",
    r"\bcalisma ve sosyal guvenlik bakanlig[ia](?:ndan)?\b",
    r"\bdisisleri bakanlig[ia](?:ndan)?\b",
    r"\bsaglik bilimleri universites[ia](?:nden)?\b",
    r"\btobb ekonomi ve teknoloji universites[ia](?:nden)?\b",
    r"\bturkiye komur isletmeleri(?: kurumu)?(?: genel mudurlug[u]?nden?)?\b",
    r"\badli tip kurumu(?: baskanlig[ia](?:ndan)?)?\b",
    r"\bsahil guvenlik komutanlig[ia](?:ndan)?\b",
    r"\bjandarma(?: ve sahil guvenlik akademisi| genel komutanlig[ia](?:ndan)?)?\b",
    r"\bdevlet hava meydanlari isletmes[ia](?:nden)?\b",
    r"\beti maden isletmeleri(?: genel mudurlug[u]?nden?)?\b",
    r"\btarim isletmeleri(?: genel mudurlug[u]?nden?)?\b",
    r"\bmakine ve kimya endustris[ia]\b",
    r"\bor?man genel mudurlug[u]?(?:nden)?\b",
    r"\bkarayollari genel mudurlug[u]?(?:nden)?\b",
    r"\bvakiflar genel mudurlug[u]?(?:nden)?\b",
    r"\bceza infaz kurumlari(?:\s+ile\s+tutukevleri)?(?:\s+isyurtlari)?(?:\s+kurumu)?(?:\s+baskanlig[ia](?:ndan)?)?\b",
    r"\bkamu hastaneleri genel mudurlug[u]?(?:nden)?\b",
    r"\bstrateji gelistirme baskanlig[ia](?:ndan)?\b",
    r"\btabiat varliklarini koruma genel mudurlug[u]?(?:nden)?\b",
    r"\bortaogretim genel mudurlug[u]?(?:nden)?\b",
    r"\byuksekogretim genel mudurlug[u]?(?:nden)?\b",
    r"\bmesleki ve teknik egitim genel mudurlug[u]?(?:nden)?\b",
]


def _scrub_org_noise_for_dept(text_norm: str) -> str:
    """Bölüm/sertifika çıkarımı öncesinde metin içine sızan bakanlık/kurum adlarını temizler."""
    out = text_norm
    for pat in _ORG_NAME_NOISE_PATTERNS:
        out = re.sub(pat, " ", out)
    return re.sub(r"\s+", " ", out).strip()


def _strip_institution_prefix(text_norm: str, inst_norm: str) -> str:
    """Başlık/pozisyon metninden kurum adı önekini temizler; böylece kurum adı bölüm kodu sızdırmaz."""
    if not text_norm:
        return ""
    t = text_norm
    if inst_norm and len(inst_norm) >= 4:
        # Kurum adının 't.c.' öneksiz ve son eki düşürülmüş versiyonları
        inst_clean = re.sub(r"^t\.?\s*c\.?\s+", "", inst_norm).strip()
        inst_base = re.sub(
            r"\s*(?:rektorlugu|baskanligi|genel mudurlugu|bakanligi|komutanligi|belediyesi|belediye baskanligi|mudurlugu|kurumu)$",
            "",
            inst_clean,
        ).strip()
        for cand in [inst_norm, inst_clean, inst_base]:
            if cand and len(cand) >= 4 and t.startswith(cand):
                rem = t[len(cand):].strip()
                # Kurumdan gelen ekleri (-ndan, -nden, rektorlugunden vb.) kırp
                rem = re.sub(
                    r"^(?:rektorlugunden|rektorlugu|baskanligindan|baskanligi|genel mudurlugunden|genel mudurlugu|"
                    r"bakanligindan|bakanligi|komutanligindan|komutanligi|belediyesinden|belediye baskanligindan|"
                    r"mudurlugunden|ajansindan|kurumundan|nden|ndan|ten|tan|den|dan)?[\s\-:,/]*",
                    "",
                    rem,
                ).strip()
                t = rem
                break
        # Başlıkta 'KURUM - ROL' veya 'KURUM — ROL' ayracı varsa
        if inst_clean and t.startswith(inst_clean):
            t = t[len(inst_clean):].strip(" -:,/")
    return t


def extract_cities_from_texts(city_field: str, inst_text: str, title_text: str) -> Tuple[List[str], bool]:
    """81 il kanonik tokenlarını (city + institution + title) çıkarır ve is_nationwide belirler."""
    combined = normalize_tr(f"{city_field or ''} {inst_text or ''} {title_text or ''}")
    nw_core = normalize_tr(f"{inst_text or ''} {title_text or ''}")
    is_nationwide = any(
        k in nw_core
        for k in ["turkiye geneli", "81 il", "tasra teskilati", "tum iller", "anadolu illeri"]
    )
    found: List[str] = []

    # 1. Alias ve üniversite eşleşmeleri
    for alias, canonical in CITY_ALIASES.items():
        if alias == "gaziosmanpasa" and "gaziosmanpasa universitesi" in combined:
            continue
        if _keyword_hit(combined, alias) and canonical not in found:
            found.append(canonical)

    # 2. 81 il doğrudan eşleşmesi (kelime sınırı + Türkçe ek duyarlı)
    for city_obj in TURKISH_CITIES_81:
        cn = city_obj["norm"]
        if cn in found:
            continue
        # 'ordu' askeri bağlamda yanlış eşleşmesin; yalnızca 'ordu ili', 'ordu belediye', 'ordu universite' veya city_field içinde kabul et
        if cn == "ordu":
            c_norm = normalize_tr(city_field or "")
            if _keyword_hit(c_norm, "ordu") or any(
                k in combined for k in ["ordu ili", "ordu buyuksehir", "ordu belediye", "ordu universitesi", "ordu valiligi"]
            ):
                found.append("ordu")
            continue
        if re.search(r"(?:^|[^a-z0-9])" + re.escape(cn) + r"(?:$|[^a-z0-9]|ili\b|il\b|buyuksehir\b|belediye|universite|valilig)", combined):
            found.append(cn)

    if not found:
        is_nationwide = True
    return sorted(found), is_nationwide


def _detect_institution_sector(inst_norm: str) -> str:
    """Devlet kurumu mu yoksa Vakıf Üniversitesi mi olduğunu ayırır."""
    if not inst_norm:
        return "devlet"
    if "vakiflar genel mudurlugu" in inst_norm or "vakifbank" in inst_norm:
        return "devlet"
    for kw in VAKIF_UNIVERSITY_KEYWORDS:
        if kw in inst_norm:
            return "vakif_universitesi"
    if "vakif" in inst_norm and "universite" in inst_norm:
        return "vakif_universitesi"
    return "devlet"


def _is_kit_institution(inst_norm: str) -> bool:
    """Kurumun 399 sayılı KHK kapsamındaki KİT olup olmadığını tespit eder."""
    if not inst_norm:
        return False
    return any(_keyword_hit(inst_norm, kw) for kw in KIT_INSTITUTION_KEYWORDS)


def _resolve_employment_regime(track: str, is_4b: bool, inst_norm: str) -> str:
    """İstihdam rejimini (4A_MEMUR / 4B_SOZLESMELI / KIT_399 / 4D_ISCI / 375_BILISIM vb.) belirler."""
    if track == "ISKUR_4D_KURA":
        return "4D_ISCI"
    if track == "BILISIM_375":
        return "375_BILISIM"
    if track == "KPSS_A_KARIYER":
        return "KPSS_A"
    if track == "OZEL_SINAV":
        return "OZEL_SINAV"
    if track == "ASKERI_EMNIYET":
        return "ASKERI"
    if track == "AKADEMIK_YOK":
        return "AKADEMIK"
    if track in ("KPSS_B_MERKEZI", "KPSS_B_4B") and _is_kit_institution(inst_norm):
        return "KIT_399"
    if is_4b or track == "KPSS_B_4B":
        return "4B_SOZLESMELI"
    return "4A_MEMUR"


def _resolve_application_channel(
    track: str,
    is_tus_dus: bool,
    source_name_norm: str,
    source_url_norm: str,
    inst_norm: str,
    role_text: str,
) -> str:
    """Resmi başvuru kanalını (kariyer_kapisi / osym_ais / iskur / kurum_web) çıkarır."""
    if "osym" in source_name_norm or "osym" in source_url_norm or track == "OZEL_SINAV" or is_tus_dus:
        return "osym_ais"
    if "iskur" in source_name_norm or "iskur" in source_url_norm or track == "ISKUR_4D_KURA":
        return "iskur"
    src_combo = f"{source_name_norm} {source_url_norm} {role_text}"
    if any(k in src_combo for k in ["kariyer kapisi", "cbiko", "isealimkariyerkapisi"]):
        return "kariyer_kapisi"
    if (
        track == "KPSS_B_4B"
        and any(k in inst_norm for k in ["bakanlig", "baskanlig", "genel mudurlug", "kurumu"])
        and "universite" not in inst_norm
        and "belediye" not in inst_norm
    ):
        return "kariyer_kapisi"
    return "kurum_web"


def _extract_special_conditions(track: str, role_text: str, has_interview: bool) -> List[str]:
    """İlan metninden ikamet, boy/kilo, tecrübe ve mülakat gibi özel şart etiketlerini çıkarır."""
    conds: List[str] = []
    if any(k in role_text for k in ["ikamet", "il sinirlari", "adnks"]):
        conds.append("ikamet")
    if (
        ("boy" in role_text and "kilo" in role_text)
        or "vki" in role_text
        or "vucut kitle" in role_text
        or any(k in role_text for k in ["zabita", "itfaiye", "infaz ve koruma", "ikm"])
    ):
        conds.append("boy_kilo")
    if track == "BILISIM_375" or any(
        k in role_text for k in ["yil tecrube", "yil mesleki", "yil deneyim", "is tecrubesi", "mesleki tecrube"]
    ):
        conds.append("tecrube")
    if has_interview:
        conds.append("mulakat")
    return conds


def _resolve_market_role_key(track: str, role_text: str, has_specific_depts: bool) -> Optional[str]:
    """ROLE_MARKET_CUTOFF_OFFSETS anahtarını (piyasa taban puan modeli) belirler."""
    if track == "BILISIM_375":
        return "BILISIM_375"
    if track == "KPSS_A_KARIYER":
        return "KPSS_A_KARIYER"
    if track not in ("KPSS_B_MERKEZI", "KPSS_B_4B"):
        return None
    if "zabita" in role_text:
        return "BELEDIYE_ZABITA"
    if "itfaiye" in role_text:
        return "BELEDIYE_ITFAIYE"
    if any(k in role_text for k in ["zabit katib", "infaz ve koruma", "ikm", "mubasir"]):
        return "KPSS_B_4B_ADALET"
    if any(k in role_text for k in ["hemsire", "ebe", "paramedik", "saglik", "diyetisyen", "fizyoterapist", "radyoloji", "anestezi", "tibbi sekreter"]):
        return "KPSS_B_4B_SAGLIK"
    if any(k in role_text for k in ["koruma ve guvenlik", "ozel guvenlik", "guvenlik gorevlisi"]):
        return "KPSS_B_4B_GUVENLIK"
    if any(k in role_text for k in ["destek personeli", "temizlik", "sofor", "hizmetli", "asci", "kaloriferci"]):
        return "KPSS_B_4B_DESTEK"
    if any(k in role_text for k in ["buro personeli", "buro", "vhki", "memur", "bilgisayar isletmeni", "yurt yonetim"]):
        if track == "KPSS_B_4B":
            return "KPSS_B_4B_BURO"
        return "KPSS_B_MERKEZI_BRANS" if has_specific_depts else "KPSS_B_MERKEZI_GENEL"
    if has_specific_depts or any(
        k in role_text for k in ["muhendis", "mimar", "avukat", "tekniker", "teknisyen", "veteriner", "psikolog", "sosyal calismaci", "kutuphaneci", "istatistikci"]
    ):
        return "KPSS_B_MERKEZI_BRANS"
    return "KPSS_B_4B_BURO" if track == "KPSS_B_4B" else "KPSS_B_MERKEZI_GENEL"


def _compute_market_position(
    is_active_job: bool,
    confidence: str,
    track: str,
    is_kura_mode: bool,
    rec_min_score: Optional[float],
    market_role_key: Optional[str],
    user_score: Optional[float],
) -> Tuple[Optional[float], str]:
    """Tahmini piyasa taban puanını (estimated_cutoff) ve rekabet bandını (market_band) hesaplar."""
    if is_active_job and confidence == "low":
        return None, "Kılavuzda"
    if is_kura_mode:
        return None, "Kura / Şans"
    if track in ("KPSS_A_KARIYER", "OZEL_SINAV"):
        return None, "Özel Sınav"
    if track in ("KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375"):
        est: Optional[float] = None
        if not is_active_job:
            if rec_min_score is not None and float(rec_min_score) > 0:
                est = _round2(float(rec_min_score))
        else:
            role_cfg = ROLE_MARKET_CUTOFF_OFFSETS.get(market_role_key or "")
            if rec_min_score is not None and float(rec_min_score) > 0:
                offset = float(role_cfg["offset_above_baraj"]) if role_cfg else 8.0
                est = _round2(min(92.0, float(rec_min_score) + offset))
            elif role_cfg:
                est = _round2(float(role_cfg["typical_min"]))
        if est is not None and user_score is not None:
            diff = _round2(float(user_score) - est)
            if diff >= 2.5:
                return est, "Güvenli"
            if diff >= -1.0:
                return est, "Hedef"
            if diff >= -3.5:
                return est, "Sürpriz"
            return est, "Riskli"
        return est, "Kılavuzda"
    if track in ("AKADEMIK_YOK", "ASKERI_EMNIYET", "EKPSS"):
        return None, "Özel Sınav"
    return None, "Kılavuzda"


def _is_opaque_role_text(role_core: str, qual_snippet: str) -> bool:
    """Resmi Gazete 'X Başkanlığından' gibi rol bilgisi içermeyen başlıkları tespit eder."""
    combined = normalize_tr(f"{role_core} {qual_snippet}")
    tokens = [tok for tok in re.findall(r"[a-z0-9]+", combined) if tok not in _OPAQUE_FILLER_TOKENS and not tok.isdigit()]
    if not tokens:
        return True
    # Sadece tek bir anlamsız ek/parça kaldıysa (örn. 'yikob', 'strateji', 'gelistirme' gibi alt birim adı)
    meaningful_role_markers = [
        "personel", "memur", "isci", "sozlesmeli", "4/b", "4b", "uzman", "mufettis", "denetci",
        "muhendis", "mimar", "avukat", "hemsire", "ebe", "tabip", "doktor", "diyetisyen", "psikolog",
        "fizyoterapist", "tekniker", "teknisyen", "zabita", "itfaiye", "sofor", "guvenlik", "destek",
        "buro", "katib", "katip", "infaz", "ikm", "hizmetli", "temizlik", "asci",
        "ogretim uye", "ogretim eleman", "ogretim gorev", "arastirma gorev",
        "docent", "profesor", "bilisim", "programci", "yazilim", "subay", "astsubay", "erbas", "polis",
        "bekci", "pilot", "kutuphaneci", "veteriner", "istatistikci", "kaymakam", "hakim", "savci",
        "kpss", "ekpss", "tus", "dus", "kura", "temin", "sinav", "tercih", "yerlestirme",
        "kadro", "pozisyon", "stajyer", "asistan", "hukuk", "maliye", "icra", "mubasir", "yurt",
    ]
    if not any(m in combined for m in meaningful_role_markers):
        return True
    return False


def extract_job_requirements_v2(
    job: Dict[str, Any],
    osym_codes: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    İlan kaydından kurum adını ve rol metnini KESİN olarak ayırarak v2.0 yapısal
    gereksinimlerini (req_v2) + geriye uyumlu inferred_* alanlarını çıkarır.
    """
    codes_list = osym_codes if osym_codes is not None else OSYM_CODES

    inst_norm = normalize_tr(job.get("institution") or "")
    title_norm = normalize_tr(job.get("title") or "")
    pos_norm = normalize_tr(job.get("position") or "")
    edu_field = normalize_tr(job.get("education_level") or "")
    kpss_field = normalize_tr(job.get("kpss_requirement") or "")
    qual_snippet = normalize_tr(job.get("qual_snippet") or job.get("ai_summary") or "")
    source_url_norm = normalize_tr(job.get("source_url") or "")
    source_name_norm = normalize_tr(job.get("source_name") or "")

    # 'Resmi Kılavuzda Belirtilmiştir' gibi yer tutucuları temizle
    if "kilavuzda" in edu_field or "belirtilmistir" in edu_field:
        edu_field = ""
    if "ilanda belirtilmistir" in kpss_field or "kilavuzda" in kpss_field:
        kpss_field = ""

    title_role = _strip_institution_prefix(title_norm, inst_norm)
    pos_role = _strip_institution_prefix(pos_norm, inst_norm)
    if pos_role in ("kamu personeli", "personel", "none"):
        pos_role = ""

    # Kurum adı ASLA dept_codes çıkarımına girmez — yalnızca role_text kullanılır!
    role_core = normalize_tr(f"{pos_role} {title_role}")
    role_text = normalize_tr(f"{role_core} {edu_field} {kpss_field} {qual_snippet}")
    role_dept_text = _scrub_org_noise_for_dept(role_text)
    title_and_role = normalize_tr(f"{title_role} {pos_role} {qual_snippet}")

    inst_sector = _detect_institution_sector(inst_norm)
    cities, is_nationwide = extract_cities_from_texts(
        job.get("city") or "", job.get("institution") or "", job.get("title") or ""
    )

    is_cancellation = bool(job.get("is_cancellation")) or any(
        k in title_norm for k in ["iptal", "duzeltme ilani", "duzeltme)", "(duzeltme"]
    )

    # 1. NON_RECRUITMENT tespiti
    non_rec_markers = [
        "sinav sonuc", "nihai sonuc", "yerlestirme sonuc", "mulakat sonuc",
        "sozlu sinav duyurusu", "yazili sinav duyurusu", "sinavina iliskin duyuru",
        "kazananlar listesi", "aday listesi", "evrak teslim", "ihale ilani",
        "satis ilani", "kiraya verme", "gorevde yukselme", "unvan degisikligi",
        "kurumlar arasi naklen", "naklen atama", "yurt disina gonderilecek",
        "yetistirilmek amaciyla",
    ]
    is_non_recruitment = is_cancellation or any(m in title_norm or m in role_core for m in non_rec_markers)

    # 2. TUS / DUS & AKADEMIK_YOK & EKPSS & ASKERI & BILISIM & KPSS_A & ISKUR & 4B & MERKEZI
    is_tus_dus = bool(
        re.search(r"(?:^|[^a-z])(tus|dus|ydus|eus)(?:$|[^a-z])", title_norm)
        or "tipta uzmanlik" in title_norm
        or "dis hekimliginde uzmanlik" in title_norm
    )

    is_ekpss = any(
        k in role_text or k in title_norm
        for k in ["ekpss", "engelli kamu personeli", "engelli personel", "engelli isci", "engelli memur"]
    )

    explicit_academic = (
        any(
            k in role_text or k in title_norm
            for k in [
                "ogretim uyesi", "ogretim elemani", "ogretim gorevlisi", "arastirma gorevlisi",
                "ogr. gor.", "ars. gor.", "dr. ogr. uyesi", "doktor ogretim uyesi",
                "docent", "profesor", "akademik personel", "ogretim uye",
            ]
        )
        or is_tus_dus
        or (
            any(
                u in source_url_norm
                for u in ["akademik-personel-alimlari", "ogretim-uyesi-alimi", "ogretim-elemani-alimi"]
            )
            and not any(k in role_text for k in ["4/b", "sozlesmeli personel", "sozlesmeli egitim", "isci", "bilisim"])
        )
    )

    explicit_askeri = any(
        k in role_text or k in title_norm
        for k in [
            "uzman erbas", "sozlesmeli er", "subay", "astsubay", "pomem", "pmyo", "paem",
            "bekci", "carsi ve mahalle bekci", "askeri ogrenci", "sozlesmeli pilot", "pilot (ucak)",
            "pilot (helikopter)", "uzman jandarma", "jandarma temin",
        ]
    ) or (
        any(k in inst_norm for k in ["jandarma", "sahil guvenlik", "emniyet genel", "milli savunma"])
        and any(k in role_core for k in ["temin", "erbas", "subay", "astsubay", "pilot", "polis"])
    )

    explicit_bilisim_375 = any(
        k in role_text or k in title_norm
        for k in ["sozlesmeli bilisim", "bilisim personeli", "buyuk olcekli bilgi islem"]
    ) or ("375 sayili" in role_text and "bilisim" in role_text)

    explicit_ozel_sinav = any(
        k in role_text or k in title_norm
        for k in [
            "kaymakam aday", "kaymakamlik", "hakim ve savci", "hakim aday", "savci aday",
            "idari yargi hakim", "adli yargi hakim", "idari yargi savci", "adli yargi savci",
        ]
    ) or any(
        k in title_norm or k in role_core
        for k in ["idari yargi", "adli yargi"]
    )

    explicit_kpss_a = (not explicit_ozel_sinav) and any(
        k in role_text or k in title_norm
        for k in [
            "uzman yardimci", "mufettis yardimci", "mufettis", "denetci yardimci", "denetmen yardimci",
            "kontrolor", "gelir uzman yardimci", "vergi mufettis", "sayistay", "tuba uzmani", "alan uzmani",
            "kariyer meslek", "a grubu", "kpss p48", "kpss p4 ", "kpss p35",
        ]
    )

    explicit_iskur_4d = any(
        k in role_text or k in title_norm
        for k in [
            "surekli isci", "daimi isci", "gecici isci", "4/d", "noter kurasi", "kura ile",
            "kpss sartsiz", "kpss'siz", "kpss aranmaz", "beden iscisi", "eski hukumlu",
            "tmy", "temizlik iscisi", "orman iscisi", "isgucu uyum", "isci alim", "isci alacak",
        ]
    )

    explicit_4b = any(
        k in role_text or k in title_norm
        for k in [
            "4/b", "4-b", "sozlesmeli personel", "sozlesmeli saglik", "sozlesmeli buro",
            "sozlesmeli destek", "sozlesmeli koruma", "sozlesmeli muhendis", "sozlesmeli avukat",
            "sozlesmeli tekniker", "sozlesmeli teknisyen", "sozlesmeli programci",
            "zabit katib", "infaz ve koruma", "yurt yonetim", "destek personeli", "buro personeli",
        ]
    )

    opaque = (
        (not is_non_recruitment)
        and (not explicit_academic)
        and (not explicit_askeri)
        and (not explicit_bilisim_375)
        and (not explicit_ozel_sinav)
        and (not explicit_kpss_a)
        and (not explicit_iskur_4d)
        and (not explicit_4b)
        and (not is_ekpss)
        and _is_opaque_role_text(_scrub_org_noise_for_dept(role_core), qual_snippet)
    )

    # Track ataması (kesin öncelik sırası)
    if is_non_recruitment:
        track = "NON_RECRUITMENT"
    elif is_ekpss:
        track = "EKPSS"
    elif explicit_academic:
        track = "AKADEMIK_YOK"
    elif explicit_askeri:
        track = "ASKERI_EMNIYET"
    elif explicit_bilisim_375:
        track = "BILISIM_375"
    elif explicit_ozel_sinav:
        track = "OZEL_SINAV"
    elif explicit_kpss_a:
        track = "KPSS_A_KARIYER"
    elif explicit_iskur_4d:
        track = "ISKUR_4D_KURA"
    elif explicit_4b:
        track = "KPSS_B_4B"
    else:
        track = "KPSS_B_MERKEZI"

    # 3. KPSS muafiyet & baraj puanı çıkarımı
    is_kpss_free = track in ("ISKUR_4D_KURA", "AKADEMIK_YOK") or (
        track != "OZEL_SINAV"
        and any(k in role_text for k in ["kpss sartsiz", "kpss'siz", "kpss aranmaz", "kura ile", "noter kurasi"])
    )
    if track == "ASKERI_EMNIYET" and any(k in role_text or k in title_norm for k in ["uzman erbas", "sozlesmeli er"]):
        is_kpss_free = True

    min_baraj: Optional[float] = None
    kpss_baraj_text = re.sub(r"p\d{1,3}\b", " ", role_text)
    kpss_baraj_text = re.sub(r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b", " ", kpss_baraj_text)
    kpss_baraj_text = re.sub(r"\b(?:19|20)\d{2}\b", " ", kpss_baraj_text)
    parsed_baraj: Optional[float] = None
    if track != "OZEL_SINAV" and not is_kpss_free:
        for m_kpss in re.finditer(
            r"(?:en az\s*(\d{2,3})\s*(?:puan|kpss)?|kpss[^\d]{0,16}(\d{2})\s*(?:puan|ve uzeri|taban))",
            kpss_baraj_text,
        ):
            val_i = int(m_kpss.group(1) or m_kpss.group(2))
            if 50 <= val_i <= 95:
                parsed_baraj = float(val_i)
                break
    if track == "OZEL_SINAV":
        min_baraj = None
    elif parsed_baraj is not None:
        min_baraj = parsed_baraj
    elif not is_kpss_free and not opaque:
        if any(k in role_text for k in ["zabita", "itfaiye"]):
            min_baraj = 60.0
        elif any(k in role_text for k in ["zabit katib", "infaz ve koruma", "ikm", "mubasir"]):
            min_baraj = 70.0
        elif track == "BILISIM_375":
            min_baraj = 70.0
        elif track == "KPSS_A_KARIYER":
            min_baraj = 70.0

    # 4. Öğrenim düzeyi (education_allowed) — kurum adı kirliliği temizlenmiş role_dept_text üzerinden!
    role_dept_no_onlisans = role_dept_text.replace("onlisans", " ").replace("on lisans", " ")
    edus: List[str] = []
    if track in ("AKADEMIK_YOK", "KPSS_A_KARIYER", "OZEL_SINAV", "BILISIM_375"):
        edus = ["lisans"]
    elif track == "ASKERI_EMNIYET":
        if any(k in title_and_role for k in ["uzman erbas", "sozlesmeli er"]):
            edus = ["ortaogretim", "onlisans", "lisans"]
        elif "astsubay" in title_and_role:
            edus = ["onlisans", "lisans"]
        else:
            edus = ["lisans"]
    elif track == "ISKUR_4D_KURA":
        if "lisans" in role_dept_no_onlisans and "ortaogretim" not in role_dept_text and "ilkogretim" not in role_dept_text:
            edus = ["lisans"]
        elif ("onlisans" in role_dept_text or "on lisans" in role_dept_text) and "ortaogretim" not in role_dept_text:
            edus = ["onlisans"]
        else:
            edus = ["ilkogretim", "ortaogretim", "onlisans", "lisans"]
    else:
        has_flex_role = any(
            k in role_dept_text
            for k in ["zabita", "itfaiye", "koruma ve guvenlik", "guvenlik gorevlisi", "sofor"]
        )
        has_only_lise = any(
            k in role_dept_text
            for k in ["sadece lise", "sadece ortaogretim", "yalnizca lise", "yalnizca ortaogretim"]
        )
        has_explicit_edu_word = any(
            k in role_dept_text
            for k in ["lisans", "onlisans", "on lisans", "ortaogretim", "lise", "2001", "3001", "4001"]
        )
        if has_flex_role and not has_only_lise and not has_explicit_edu_word:
            edus = ["ortaogretim", "onlisans", "lisans"]
        else:
            if "lisans" in role_dept_no_onlisans or any(
                k in role_dept_text
                for k in [
                    "muhendis", "mimar", "avukat", "tabip", "hekim", "eczaci", "diyetisyen",
                    "psikolog", "fizyoterapist", "veteriner", "istatistikci", "kutuphaneci",
                    "sosyal calismaci", "uzman", "mufettis", "denetci", "denetmen",
                ]
            ):
                edus.append("lisans")
            if any(
                k in role_dept_text
                for k in [
                    "onlisans", "on lisans", "tekniker", "paramedik", "tibbi sekreter",
                    "radyoloji", "anestezi", "diyaliz", "odyometri", "optisyen",
                ]
            ):
                edus.append("onlisans")
            if any(
                k in role_dept_text
                for k in [
                    "ortaogretim", "lise", "teknisyen", "hizmetli", "temizlik", "ascilik",
                    "asci", "destek personeli", "infaz ve koruma", "zabit katib",
                    "mubasir", "kaloriferci",
                ]
            ):
                edus.append("ortaogretim")
            if not edus:
                if track == "KPSS_B_4B" or opaque:
                    edus = ["lisans", "onlisans", "ortaogretim"]
                else:
                    edus = ["lisans", "onlisans"]

    # 5. score_by_edu
    score_by_edu: Dict[str, Dict[str, Any]] = {}
    for lvl in edus:
        if track == "OZEL_SINAV":
            score_by_edu[lvl] = {"score_type": "OZEL_SINAV", "min_baraj": None}
        elif track == "KPSS_A_KARIYER":
            score_by_edu[lvl] = {"score_type": "KPSS_A", "min_baraj": min_baraj or 70.0}
        elif is_kpss_free:
            st = "TUS_DUS" if is_tus_dus else ("ALES_YOK" if track == "AKADEMIK_YOK" else "KPSS_SIZ")
            score_by_edu[lvl] = {"score_type": st, "min_baraj": None}
        elif track == "EKPSS":
            score_by_edu[lvl] = {"score_type": "EKPSS", "min_baraj": min_baraj}
        else:
            score_by_edu[lvl] = {"score_type": EDU_TO_SCORE_TYPE.get(lvl, "P3"), "min_baraj": min_baraj}

    # 6. dept_by_edu (YALNIZCA role_text üzerinden — kurum adı ASLA sızmaz!)
    dept_by_edu: Dict[str, List[str]] = {}
    all_specific_depts: List[str] = []
    for lvl in edus:
        if lvl == "ilkogretim":
            dept_by_edu[lvl] = []
            continue
        if is_tus_dus and lvl == "lisans":
            tus_codes: List[str] = []
            if "dus" in title_norm or "dis hekim" in title_norm:
                tus_codes.append("4717")
            if "tus" in title_norm or "tip" in title_norm or not tus_codes:
                if "4729" not in tus_codes:
                    tus_codes.append("4729")
            dept_by_edu[lvl] = tus_codes
            for c in tus_codes:
                if c not in all_specific_depts:
                    all_specific_depts.append(c)
            continue

        if opaque:
            dept_by_edu[lvl] = []
            continue

        raw_depts = map_text_to_osym_codes(role_dept_text, education_level=lvl, category="mezuniyet", osym_codes=codes_list)
        specific = [c for c in raw_depts if c not in ("2001", "3001", "4001")]

        # Kanuni zorunlu bölüm havuzları (375 KHK Bilişim, Kaymakamlık, Hakim/Savcı)
        if lvl == "lisans" and not specific:
            if track == "BILISIM_375":
                specific = list(BILISIM_375_DEPT_CODES)
            elif track == "OZEL_SINAV":
                if "kaymakam" in role_text or "kaymakam" in title_norm:
                    specific = list(KAYMAKAM_DEPT_CODES)
                elif "idari yargi" in role_text or "idari yargi" in title_norm:
                    specific = list(IDARI_YARGI_DEPT_CODES)
                else:
                    specific = list(ADLI_YARGI_DEPT_CODES)

        dept_by_edu[lvl] = specific
        for c in specific:
            if c not in all_specific_depts:
                all_specific_depts.append(c)

    # 7. Sertifikalar (certs_required) — yalnızca role_text üzerinden
    raw_cert_codes: List[str] = []
    if not opaque and track != "AKADEMIK_YOK":
        raw_cert_codes = map_text_to_osym_codes(role_dept_text, category="sertifika", osym_codes=codes_list)
        if any(k in role_text for k in ["vhki", "veri hazirlama", "bilgisayar isletmeni"]) and "6225" not in raw_cert_codes:
            raw_cert_codes.append("6225")
        if "otobus sofor" in role_text and "6552" not in raw_cert_codes:
            raw_cert_codes.append("6552")
        elif "sofor" in role_text and "6519" not in raw_cert_codes and "6551" not in raw_cert_codes and "6552" not in raw_cert_codes:
            raw_cert_codes.append("6519")
        if any(k in role_text for k in ["koruma ve guvenlik", "ozel guvenlik", "guvenlik gorevlisi"]):
            if "silahli" in role_text and "silahsiz" not in role_text:
                if "6218" not in raw_cert_codes:
                    raw_cert_codes.append("6218")
            elif "6217" not in raw_cert_codes and "6218" not in raw_cert_codes:
                raw_cert_codes.append("6217")
        if "zabit katib" in role_text and "6506" not in raw_cert_codes:
            raw_cert_codes.append("6506")
        if "itfaiye" in role_text and "6551" not in raw_cert_codes:
            raw_cert_codes.append("6551")

        # Gereksiz üst-kapsanan sertifikaları temizle (örn. hem 6551 hem 6519 aynı anda istenmesin, 6551 zaten 6519'u içerir)
        if "6218" in raw_cert_codes and "6217" in raw_cert_codes:
            raw_cert_codes = [c for c in raw_cert_codes if c != "6217"]
        if ("6551" in raw_cert_codes or "6552" in raw_cert_codes) and "6519" in raw_cert_codes:
            raw_cert_codes = [c for c in raw_cert_codes if c != "6519"]

    certs_required: List[Dict[str, Any]] = []
    for cc in raw_cert_codes:
        if cc == "6225":
            certs_required.append({
                "code": "6225",
                "optional_by_transcript": True,
                "exempt_dept_codes": list(CERT_6225_EXEMPT_DEPT_CODES),
            })
        else:
            certs_required.append({
                "code": cc,
                "optional_by_transcript": False,
                "exempt_dept_codes": [],
            })

    # 8. YDS çıkarımı
    yds_min_level: Optional[str] = None
    yds_min_score: Optional[int] = None
    if not opaque:
        m_yds_num = re.search(
            r"(?:(?:yds|yokdil|e-yds)[^\d]{0,12}(\d{2})|(?:yds|yokdil|e-yds)[^.]{0,160}(?:en az|asgari)\s*(\d{2})\s*(?:puan|ve uzeri)?)",
            role_text,
        )
        if m_yds_num:
            yv = int(m_yds_num.group(1) or m_yds_num.group(2))
            lvl_y = yds_score_to_level(yv)
            if lvl_y:
                yds_min_level = lvl_y
                yds_min_score = yv
        if yds_min_level is None and any(k in role_text for k in ["yds", "yokdil", "e-yds", "yabanci dil"]):
            m_yds_lvl = re.search(r"(?:en az|asgari)\s*\(?([abcde])\)?\s*duzey", role_text)
            if m_yds_lvl:
                lvl_y = m_yds_lvl.group(1).upper()
                yds_min_level = lvl_y
                yds_min_score = YDS_CODE_TO_SCORE.get(YDS_LEVEL_TO_CODE.get(lvl_y, ""), None)
        if yds_min_level is None:
            dil_codes = map_text_to_osym_codes(role_text, category="dil", osym_codes=codes_list)
            for dc, lvl_y, sc_y in [("7109", "A", 90), ("7107", "B", 80), ("7103", "C", 70), ("7101", "D", 60), ("7100", "E", 50)]:
                if dc in dil_codes:
                    yds_min_level = lvl_y
                    yds_min_score = sc_y
                    break
    yds_obj = {
        "required": yds_min_level is not None,
        "min_level": yds_min_level,
        "min_score": yds_min_score,
    }

    # 9. Yaş kuralı
    max_age: Optional[int] = None
    min_age: Optional[int] = None
    if not opaque:
        m_age = re.search(r"\b(25|27|28|30|32|35|40|45)\s*yas", role_text)
        if m_age:
            max_age = int(m_age.group(1))
        elif any(k in role_text for k in ["zabita", "itfaiye", "infaz ve koruma", "ikm"]):
            max_age = 30
        elif any(k in title_and_role for k in ["uzman erbas", "sozlesmeli er"]):
            max_age = 27
        elif track in ("KPSS_A_KARIYER", "OZEL_SINAV"):
            max_age = 35
    age_rule = {"max_age": max_age, "min_age": min_age, "basis": "jan1"}

    # 10. Cinsiyet
    gender: Optional[str] = None
    if any(k in title_and_role for k in ["uzman erbas", "sozlesmeli er"]):
        gender = "erkek"
    elif not opaque:
        has_m = any(k in role_text for k in ["sadece erkek", "erkek aday", "1101"])
        has_f = any(k in role_text for k in ["sadece kadin", "kadin aday", "1103"])
        if has_m and not has_f:
            gender = "erkek"
        elif has_f and not has_m:
            gender = "kadin"

    # 11. 4/B ve mülakat bayrakları
    is_4b = track == "KPSS_B_4B" or ("4/b" in role_text) or ("4-b" in role_text)
    has_interview = (
        track in ("KPSS_A_KARIYER", "OZEL_SINAV", "ASKERI_EMNIYET", "BILISIM_375")
        or any(k in role_text for k in ["sozlu sinav", "mulakat", "uygulamali sinav", "zabita", "itfaiye", "infaz ve koruma", "ikm", "zabit katib"])
    )

    # 12. Güven düzeyi (high / medium / low)
    if opaque:
        confidence = "low"
    elif (
        all_specific_depts
        or certs_required
        or min_baraj is not None
        or yds_obj["required"]
        or track in ("AKADEMIK_YOK", "ASKERI_EMNIYET", "EKPSS", "KPSS_A_KARIYER", "OZEL_SINAV", "BILISIM_375", "NON_RECRUITMENT")
        or any(k in role_core for k in ["zabita", "itfaiye", "zabit katib", "infaz ve koruma", "muhendis", "avukat", "hemsire", "tekniker", "teknisyen", "sofor", "temizlik", "guvenlik", "buro", "destek", "vhki"])
    ):
        confidence = "high"
    else:
        confidence = "medium"

    is_pilot = any(k in title_and_role for k in ["sozlesmeli pilot", "pilot (ucak)", "pilot (helikopter)"])
    requires_military_completed = any(
        k in role_text
        for k in [
            "askerligini yapmis veya muaf",
            "askerlik hizmetini yapmis veya muaf",
            "fiilen askerlik hizmetini tamamlamis",
            "askerligini fiilen yapmis",
            "askerligini tamamlamis olmak",
        ]
    )
    employment_regime = _resolve_employment_regime(track, is_4b, inst_norm)
    application_channel = _resolve_application_channel(
        track, is_tus_dus, source_name_norm, source_url_norm, inst_norm, role_text
    )
    special_conditions = _extract_special_conditions(track, role_text, has_interview)
    market_role_key = _resolve_market_role_key(track, role_text, bool(all_specific_depts))

    req_v2 = {
        "track": track,
        "institution_sector": inst_sector,
        "confidence": confidence,
        "is_non_recruitment": is_non_recruitment,
        "is_tus_dus": is_tus_dus,
        "is_pilot": is_pilot,
        "requires_military_completed": requires_military_completed,
        "employment_regime": employment_regime,
        "application_channel": application_channel,
        "special_conditions": special_conditions,
        "market_role_key": market_role_key,
        "education_allowed": edus,
        "score_by_edu": score_by_edu,
        "dept_by_edu": dept_by_edu,
        "certs_required": certs_required,
        "yds": yds_obj,
        "age_rule": age_rule,
        "gender": gender,
        "is_4b": is_4b,
        "has_interview": has_interview,
        "cities": cities,
        "is_nationwide": is_nationwide,
    }

    primary_score_type = score_by_edu[edus[0]]["score_type"] if edus else "P3"

    return {
        "req_v2": req_v2,
        # Geriye uyumlu inferred_* alanları
        "inferred_education": edus,
        "inferred_score_type": primary_score_type,
        "inferred_min_kpss": min_baraj,
        "inferred_dept_codes": all_specific_depts,
        "inferred_cert_codes": [c["code"] for c in certs_required],
        "inferred_max_age": max_age,
        "inferred_is_kpss_free": is_kpss_free,
        "inferred_is_4b": is_4b,
    }


def extract_job_requirements(job: Dict[str, Any]) -> Dict[str, Any]:
    """Geriye uyumlu sarmalayıcı -> extract_job_requirements_v2."""
    return extract_job_requirements_v2(job)


def _compute_age(birth_year: Any, explicit_age: Any = None, ref_date: Optional[Any] = None) -> Optional[int]:
    today = _today_tsi(ref_date)
    if explicit_age not in (None, "", 0, "0"):
        try:
            a = int(explicit_age)
            if 17 <= a <= 65:
                return a
        except Exception:
            pass
    if birth_year:
        try:
            by = int(birth_year)
            if 1950 <= by <= today.year - 16:
                return today.year - by
        except Exception:
            pass
    return None


def _compute_date_urgency(job: Dict[str, Any], today_tsi: date) -> Dict[str, Any]:
    start_d = _parse_iso_date(job.get("application_start_date"))
    end_d = _parse_iso_date(job.get("application_end_date"))
    is_upcoming = bool(start_d and start_d > today_tsi)
    days_to_end = (end_d - today_tsi).days if end_d else None
    days_to_start = (start_d - today_tsi).days if (start_d and is_upcoming) else (0 if start_d else None)
    is_expired = bool((end_d and end_d < today_tsi) or job.get("status") == "SÜRESİ DOLDU")

    if is_upcoming:
        urgency_bucket = "upcoming"
    elif days_to_end is not None and 0 <= days_to_end <= 3:
        urgency_bucket = "critical_3d"
    elif days_to_end is not None and 4 <= days_to_end <= 7:
        urgency_bucket = "week_7d"
    else:
        urgency_bucket = "normal"

    return {
        "application_start_date": start_d.isoformat() if start_d else "",
        "application_end_date": end_d.isoformat() if end_d else "",
        "is_upcoming": is_upcoming,
        "is_expired": is_expired,
        "days_to_end": days_to_end,
        "days_to_start": days_to_start,
        "urgency_bucket": urgency_bucket,
    }


def _parse_optional_float(val: Any) -> Optional[float]:
    if val in (None, "", 0, "0"):
        return None
    try:
        fv = float(val)
        return fv if fv > 0 else None
    except Exception:
        return None


def _parse_optional_nonneg_float(val: Any) -> Optional[float]:
    """0 / '0' değerini 0.0 olarak koruyan güvenli float ayrıştırıcı (deneyim yılı için)."""
    if val is None or isinstance(val, bool):
        return None
    s = str(val).strip().replace(",", ".")
    if not s:
        return None
    try:
        fv = float(s)
        return fv if (fv >= 0 and fv < 1e9) else None
    except Exception:
        return None


def _parse_optional_int_range(val: Any, min_v: int, max_v: int) -> Optional[int]:
    if val is None or isinstance(val, bool):
        return None
    s = str(val).strip().replace(",", ".")
    if not s:
        return None
    try:
        iv = int(_js_round(float(s)))
        return iv if min_v <= iv <= max_v else None
    except Exception:
        return None


def _parse_birth_date_iso(val: Any) -> Optional[str]:
    if val is None or val == "":
        return None
    s = str(val).strip()
    m = re.match(r"^((?:19|20)\d{2})-(\d{2})-(\d{2})", s)
    if not m:
        return None
    try:
        d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if 1950 <= d.year <= 2012:
            return d.isoformat()
    except ValueError:
        return None
    return None


def _compute_exact_age_on_date(birth_date_iso: str, ref_iso: str) -> Optional[int]:
    bd = _parse_iso_date(birth_date_iso)
    rd = _parse_iso_date(ref_iso)
    if not bd or not rd:
        return None
    age = rd.year - bd.year - (1 if (rd.month, rd.day) < (bd.month, bd.day) else 0)
    return age if 15 <= age <= 80 else None


def _extract_user_kpss_year(profile: Dict[str, Any]) -> Optional[int]:
    raw_d = str(profile.get("kpss_exam_date") or "").strip()
    m = re.match(r"^(20\d{2})", raw_d)
    if m:
        yr = int(m.group(1))
        if 2018 <= yr <= 2030:
            return yr
    raw_yr = _parse_optional_int_range(profile.get("kpss_exam_year"), 2018, 2030)
    return raw_yr


def _normalize_city_name(raw: Any) -> Optional[str]:
    s = normalize_tr(raw)
    if not s or "turkiye" in s or "belirtil" in s:
        return None
    mapped = CITY_ALIASES.get(s, s)
    return mapped if mapped else None


def _eval_personal_conditions(
    *,
    label_prefix: str,
    min_birth_date: Optional[str],
    max_birth_date: Optional[str],
    max_age: Optional[int],
    age_basis: Optional[str],
    height_min_male_cm: Optional[int],
    height_min_female_cm: Optional[int],
    weight_tolerance_kg: Optional[int],
    min_experience_years: Optional[float],
    kpss_years: List[int],
    requires_military_completed: bool,
    residence_city: Optional[str],
    check_kpss_year: bool,
    profile: Dict[str, Any],
    user_age: Optional[int],
    user_gender: str,
    ref_date_iso: str,
    exam_date_iso: Optional[str],
    row_gender: Optional[str] = None,
) -> Tuple[List[Tuple[str, str]], List[str], List[Tuple[str, str, str]]]:
    """
    v4.2 kişisel şart değerlendirici.
    Dönüş: (hard_fails[(cat, msg)], warnings[msg], warn_checks[(gate, label, msg)])
    """
    fails: List[Tuple[str, str]] = []
    warns: List[str] = []
    warn_checks: List[Tuple[str, str, str]] = []

    def _add_warn(gate: str, label: str, msg: str) -> None:
        if msg not in warns:
            warns.append(msg)
            warn_checks.append((gate, label, msg))

    user_birth_iso = _parse_birth_date_iso(profile.get("birth_date"))
    user_birth_year = _parse_optional_int_range(profile.get("birth_year"), 1950, 2012)
    if user_birth_iso and not user_birth_year:
        user_birth_year = int(user_birth_iso[:4])
    user_height = _parse_optional_int_range(profile.get("height_cm"), 130, 230)
    user_weight = _parse_optional_nonneg_float(profile.get("weight_kg"))
    if user_weight is not None and not (30.0 <= user_weight <= 250.0):
        user_weight = None
    user_exp = _parse_optional_nonneg_float(profile.get("experience_years"))
    if user_exp is not None and user_exp > 50.0:
        user_exp = None
    user_kpss_year = _extract_user_kpss_year(profile)
    user_res_city = _normalize_city_name(profile.get("residence_city"))
    user_mil = normalize_tr(profile.get("military_status") or "")

    # A. Doğum tarihi kesme noktası & yaş (tam doğum tarihi öncelikli)
    if min_birth_date:
        min_yr = int(min_birth_date[:4])
        if user_birth_iso:
            if user_birth_iso < min_birth_date:
                fails.append(("age", f"{label_prefix} {min_birth_date} ve sonrası doğum şartı arıyor (profiliniz: {user_birth_iso})"))
        elif user_birth_year is not None:
            if user_birth_year < min_yr:
                fails.append(("age", f"{label_prefix} {min_birth_date} ve sonrası doğum şartı arıyor (doğum yılınız: {user_birth_year})"))
            elif user_birth_year == min_yr and min_birth_date[5:] != "01-01":
                _add_warn("G6", "Doğum Tarihi Şartı", f"{min_birth_date} ve sonrası doğum şartı var; tam doğum tarihinizi profilinize ekleyin")
        else:
            _add_warn("G6", "Doğum Tarihi Şartı", f"{min_birth_date} ve sonrası doğum şartı var; profilinizde doğum tarihi girilmedi")

    if max_birth_date:
        max_yr = int(max_birth_date[:4])
        if user_birth_iso:
            if user_birth_iso > max_birth_date:
                fails.append(("age", f"{label_prefix} en geç {max_birth_date} doğumlulara açıktır (profiliniz: {user_birth_iso})"))
        elif user_birth_year is not None:
            if user_birth_year > max_yr:
                fails.append(("age", f"{label_prefix} en geç {max_birth_date} doğumlulara açıktır (doğum yılınız: {user_birth_year})"))
            elif user_birth_year == max_yr and max_birth_date[5:] != "12-31":
                _add_warn("G6", "Doğum Tarihi Şartı", f"En geç {max_birth_date} doğum şartı var; tam doğum tarihinizi profilinize ekleyin")

    if max_age:
        eff_age: Optional[int] = user_age
        basis_ref_iso = ref_date_iso
        if age_basis == "jan1":
            basis_ref_iso = f"{ref_date_iso[:4]}-01-01"
        elif age_basis == "exam_date" and exam_date_iso:
            basis_ref_iso = exam_date_iso
        if user_birth_iso:
            exact_a = _compute_exact_age_on_date(user_birth_iso, basis_ref_iso)
            if exact_a is not None:
                eff_age = exact_a
        if eff_age is not None:
            if eff_age > max_age:
                fails.append(("age", f"{label_prefix} için {max_age} yaş sınırı aşılmış (yaşınız: {eff_age})"))
        else:
            _add_warn("G6", "Yaş Şartı", f"{max_age} yaş sınırı bulunuyor; profilinizde doğum tarihi/yılı girilmedi")

    # B. Boy / Kilo toleransı
    req_h: Optional[int] = None
    h_desc = ""
    if user_gender == "erkek" and height_min_male_cm:
        req_h = height_min_male_cm
        h_desc = f"erkeklerde en az {req_h} cm"
    elif user_gender == "kadin" and height_min_female_cm:
        req_h = height_min_female_cm
        h_desc = f"kadınlarda en az {req_h} cm"
    elif row_gender == "erkek" and height_min_male_cm:
        req_h = height_min_male_cm
        h_desc = f"en az {req_h} cm"
    elif row_gender == "kadin" and height_min_female_cm:
        req_h = height_min_female_cm
        h_desc = f"en az {req_h} cm"
    elif height_min_male_cm or height_min_female_cm:
        parts_h: List[str] = []
        if height_min_male_cm:
            parts_h.append(f"E≥{height_min_male_cm} cm")
        if height_min_female_cm:
            parts_h.append(f"K≥{height_min_female_cm} cm")
        h_desc = " / ".join(parts_h)

    if req_h or height_min_male_cm or height_min_female_cm:
        if req_h and user_height is not None:
            if user_height < req_h:
                fails.append(("height_weight", f"{label_prefix} için boy şartı sağlanmıyor ({h_desc}, profiliniz: {user_height} cm)"))
        elif user_height is None:
            _add_warn("G6", "Boy & Kilo Şartı", f"Boy şartı ({h_desc}) bulunuyor; profilinizde boy bilgisi girilmedi")
        elif not req_h:
            _add_warn("G6", "Boy & Kilo Şartı", f"Boy şartı ({h_desc}) cinsiyete bağlıdır; profilinizde cinsiyet belirtilmedi")

    if weight_tolerance_kg:
        if user_height is not None and user_weight is not None:
            ideal = user_height - 100
            diff = abs(user_weight - ideal)
            if diff > weight_tolerance_kg:
                w_disp = int(user_weight) if float(user_weight).is_integer() else round(user_weight, 1)
                fails.append((
                    "height_weight",
                    f"{label_prefix} boy-kilo şartı (±{weight_tolerance_kg} kg) aşılmış ({user_height} cm için ideal {ideal} kg, sizin: {w_disp} kg)",
                ))
        elif user_height is not None or user_weight is not None or height_min_male_cm or height_min_female_cm:
            _add_warn("G6", "Boy & Kilo Şartı", f"Kilo toleransı (±{weight_tolerance_kg} kg) bulunuyor; profilinize boy/kilo ekleyin")

    # C. Mesleki tecrübe yılı
    if min_experience_years is not None and min_experience_years > 0:
        exp_lbl = int(min_experience_years) if float(min_experience_years).is_integer() else min_experience_years
        if user_exp is not None:
            if user_exp < min_experience_years:
                u_exp_lbl = int(user_exp) if float(user_exp).is_integer() else user_exp
                fails.append(("experience", f"{label_prefix} en az {exp_lbl} yıl mesleki tecrübe istiyor (profiliniz: {u_exp_lbl} yıl)"))
        else:
            _add_warn("G8", "Mesleki Tecrübe", f"En az {exp_lbl} yıl mesleki tecrübe şartı var; profilinizde deneyim yılı girilmedi")

    # D. KPSS sınav yılı (örn. sadece 2026)
    if check_kpss_year and kpss_years:
        yrs_txt = "/".join(str(y) for y in kpss_years)
        if user_kpss_year is not None:
            if user_kpss_year not in kpss_years:
                fails.append(("kpss_year", f"{label_prefix} {yrs_txt} KPSS puanı istiyor (profilinizdeki KPSS yılı: {user_kpss_year})"))
        else:
            _add_warn("G5", "KPSS Sınav Yılı", f"İlan {yrs_txt} KPSS sınav yılı istiyor; KPSS sınav tarihinizi profilinize ekleyin")

    # E. Sıkı askerlik şartı (yalnızca terhis / muaf; tecilli elenir!)
    if requires_military_completed and user_gender == "erkek":
        if user_mil == "tecilli":
            fails.append(("military", f"{label_prefix} fiilen askerlik tamamlamış veya muaf olma şartı arıyor (profiliniz: tecilli)"))
        elif not user_mil:
            _add_warn("G6", "Askerlik Şartı", "İlanda terhis veya muaf şartı var; askerlik durumunuzu profilinizde teyit edin")

    # F. Açık il sınırlı ADNKS ikamet şartı
    if residence_city:
        norm_target = _normalize_city_name(residence_city) or normalize_tr(residence_city)
        city_names = {str(c["norm"]): str(c["name"]) for c in TURKISH_CITIES_81 if c.get("norm") and c.get("name")}
        city_disp = city_names.get(norm_target, norm_target.capitalize())
        if user_res_city:
            if user_res_city != norm_target:
                u_city_disp = city_names.get(user_res_city, user_res_city.capitalize())
                fails.append(("residence", f"{label_prefix} {city_disp} ilinde ikamet şartı arıyor (profiliniz: {u_city_disp})"))
        else:
            _add_warn("G2", "İkamet Şartı", f"{city_disp} il sınırları içinde ikamet şartı var; ikamet ilinizi profilinize ekleyin")

    return fails, warns, warn_checks


def _clean_dept_phrase(raw: Any) -> str:
    """Bölüm metnini karşılaştırma için normalize eder ve son ek gürültüsünü temizler."""
    s = normalize_tr(raw)
    if not s:
        return ""
    for _ in range(2):
        nxt = re.sub(
            r"\s+(?:bolumu|bolumleri|programi|programlari|fakultesi|fakulteleri|mezunu|mezunlari|myo|onlisans|on lisans|lisans|alani)$",
            "",
            s,
        ).strip()
        if nxt == s:
            break
        s = nxt
    return re.sub(r"\s+", " ", s).strip()


def _parse_user_dept_phrases(department_text: Any) -> List[str]:
    """Adayın serbest metin bölüm alanını temiz normalize öbeklere ayırır."""
    raw = str(department_text or "").strip()
    if not raw:
        return []
    out: List[str] = []
    for part in re.split(r"[,;/|]+", raw):
        cleaned = _clean_dept_phrase(part)
        if len(cleaned) >= 3 and cleaned not in out:
            out.append(cleaned)
        no_paren = _clean_dept_phrase(re.sub(r"\([^)]*\)", " ", part))
        if len(no_paren) >= 3 and no_paren not in out:
            out.append(no_paren)
    return out


def _guide_weeks(
    code: str,
    code_by_id: Dict[str, Dict[str, Any]],
    action_guides: Dict[str, Any],
) -> int:
    g = action_guides.get(code)
    if isinstance(g, dict) and g.get("weeks"):
        return int(g["weeks"])
    info = code_by_id.get(code) or {}
    if info.get("acquire_time_weeks"):
        return int(info["acquire_time_weeks"])
    return 12 if str(code).startswith("71") else 4


def _match_row_department(
    row: Dict[str, Any],
    eff_edu: str,
    user_dept_codes: Set[str],
    user_dept_phrases: List[str],
    codes_list: List[Dict[str, Any]],
    req_v2_dept_for_edu: List[str],
) -> Dict[str, Any]:
    """
    Tek bir PDF kadro satırının bölüm şartını sıfır-yanlış-pozitif kuralıyla değerlendirir.
    """
    row_any = bool(row.get("accepts_any_department"))
    row_codes = [str(c).strip() for c in (row.get("osym_codes") or []) if str(c).strip()]
    row_depts = [str(d).strip() for d in (row.get("departments") or []) if str(d).strip()]
    generic_code = GENERIC_EDU_CODE.get(eff_edu)
    specific_row_codes = [c for c in row_codes if c not in ("2001", "3001", "4001")]
    has_wildcard_code = bool(generic_code and generic_code in row_codes)
    has_wildcard_phrase = any(
        any(w in normalize_tr(d) for w in ("herhangi bir", "tum onlisans", "tum lisans", "tum ortaogretim"))
        for d in row_depts
    )

    if row_any or has_wildcard_phrase or (has_wildcard_code and not row_depts):
        return {
            "matched": True,
            "specific": False,
            "matched_codes": [],
            "detail": f"Genel mezuniyet ({generic_code or eff_edu}) kapsamında açık",
        }

    if not specific_row_codes and not row_depts:
        fallback_spec = [c for c in (req_v2_dept_for_edu or []) if c not in ("2001", "3001", "4001")]
        if fallback_spec:
            specific_row_codes = fallback_spec
        else:
            unvan_norm = normalize_tr(row.get("unvan") or "")
            generic_titles = (
                "memur", "buro personeli", "destek personeli", "temizlik",
                "hizmetli", "sofor", "koruma ve guvenlik", "zabita", "itfaiye",
            )
            if any(gt in unvan_norm for gt in generic_titles):
                return {
                    "matched": True,
                    "specific": False,
                    "matched_codes": [],
                    "detail": "Genel unvan kapsamında açık (kılavuzdan bölüm şartı teyit edilmelidir)",
                }
            return {
                "matched": False,
                "specific": False,
                "matched_codes": [],
                "detail": "Bu kadronun bölüm şartı PDF tablosunda açık listelenmemiş (ilan kılavuzunu kontrol edin)",
            }

    user_specific_codes = {c for c in user_dept_codes if c not in ("2001", "3001", "4001")}

    # 1. ÖSYM kodu kesişimi
    if specific_row_codes:
        common = [c for c in specific_row_codes if c in user_specific_codes]
        if common:
            return {
                "matched": True,
                "specific": True,
                "matched_codes": common,
                "detail": f"Bölümünüz {','.join(common)} nitelik koduyla birebir uyuşuyor",
            }

    # 2. Dikkatli normalize bölüm adı eşleşmesi (yalnızca tam eşleşme veya çok kelimeli sınır eşleşmesi)
    if row_depts and (user_dept_phrases or user_specific_codes):
        for rd_raw in row_depts:
            rd_full_norm = normalize_tr(rd_raw)
            if not rd_full_norm or "belirtilen" in rd_full_norm:
                continue
            rd_codes = {
                c
                for c in map_text_to_osym_codes(rd_raw, eff_edu, "mezuniyet", codes_list)
                if c not in ("2001", "3001", "4001")
            }
            # Satır metni doğrudan adayın ÖSYM koduyla eşleşiyorsa (örn. row.osym_codes eksik kaldıysa)
            if rd_codes and user_specific_codes:
                inter = sorted(rd_codes.intersection(user_specific_codes))
                if inter:
                    return {
                        "matched": True,
                        "specific": True,
                        "matched_codes": inter,
                        "detail": f"Bölümünüz {rd_raw} ({','.join(inter)}) şartıyla uyuşuyor",
                    }

            # Ayrık ÖSYM kodları varsa metin alt-dizisi eşleşmesine ASLA izin verme (örn. Kimya vs Kimya Müh.)
            disjoint_codes = bool(rd_codes and user_specific_codes and not rd_codes.intersection(user_specific_codes))
            if disjoint_codes:
                continue

            rd_variants: List[str] = []
            v1 = _clean_dept_phrase(rd_raw)
            if len(v1) >= 3:
                rd_variants.append(v1)
            v2 = _clean_dept_phrase(re.sub(r"\([^)]*\)", " ", rd_raw))
            if len(v2) >= 3 and v2 not in rd_variants:
                rd_variants.append(v2)

            for up in user_dept_phrases:
                for rdv in rd_variants:
                    if up == rdv:
                        return {
                            "matched": True,
                            "specific": True,
                            "matched_codes": [],
                            "detail": f"Bölümünüz '{rd_raw}' şartıyla birebir uyuşuyor",
                        }
                    shorter, longer = (up, rdv) if len(up) <= len(rdv) else (rdv, up)
                    if (
                        len(shorter) >= 6
                        and " " in shorter
                        and shorter not in _GENERIC_DEPT_STOPWORDS
                        and re.search(r"(?:^|[^a-z0-9])" + re.escape(shorter) + r"(?:$|[^a-z0-9])", longer)
                    ):
                        return {
                            "matched": True,
                            "specific": True,
                            "matched_codes": [],
                            "detail": f"Bölümünüz '{rd_raw}' şartıyla uyuşuyor",
                        }

    if row_depts:
        req_lbl = ", ".join(row_depts[:7]) + (" vb." if len(row_depts) > 7 else "")
    else:
        req_lbl = ", ".join(specific_row_codes[:6])
    return {
        "matched": False,
        "specific": False,
        "matched_codes": [],
        "detail": f"Bölüm şartı uyuşmuyor (aranan: {req_lbl})",
    }


def _compute_score_and_band(
    *,
    is_active_job: bool,
    track: str,
    confidence: str,
    is_kura_mode: bool,
    is_pilot: bool,
    has_interview: bool,
    specific_dept_matched: bool,
    score_delta: Optional[float],
    user_score: Optional[float],
    city_matched: bool,
    is_nationwide: bool,
    has_certs: bool,
    gap_count: int,
    quota_val: int,
) -> Tuple[int, Dict[str, Any], str, str]:
    """Monotonik toplamsal potansiyel skor (0-100) + bant hesaplaması (v2/v4 ortak)."""
    w = SCORING_WEIGHTS_V2
    base_pts = w["base_kura"] if is_kura_mode else w["base_kpss"]
    dept_pts = w["dept_specific_bonus"] if specific_dept_matched else w["dept_generic_bonus"]

    kpss_pts = 0
    if track == "OZEL_SINAV":
        kpss_pts = 8
    elif is_kura_mode:
        kpss_pts = w["kura_bonus"]
    elif score_delta is not None:
        if is_active_job:
            kpss_pts = min(28, _js_round(10.0 + score_delta * 1.2))
        else:
            if score_delta >= 0:
                kpss_pts = min(28, _js_round(10.0 + score_delta * 1.5))
            elif score_delta >= -1.5:
                kpss_pts = 2
            else:
                kpss_pts = -6
    else:
        if user_score is not None:
            kpss_pts = max(-8, min(26, _js_round((user_score - 60.0) * 0.9)))

    city_pts = w["city_exact_bonus"] if city_matched else (w["city_nationwide_bonus"] if is_nationwide else 0)
    cert_pts = w["cert_ready_bonus"] if (has_certs and gap_count == 0) else (w["cert_none_bonus"] if not has_certs else 0)
    quota_pts = w["quota_high_bonus"] if quota_val >= 50 else (w["quota_mid_bonus"] if quota_val >= 10 else 0)
    interview_adj = w["interview_friction"] if (is_active_job and has_interview and track in ("KPSS_B_4B", "KPSS_B_MERKEZI")) else 0
    conf_adj = w["medium_confidence_penalty"] if (is_active_job and confidence == "medium") else 0

    raw_score = base_pts + dept_pts + kpss_pts + city_pts + cert_pts + quota_pts + interview_adj + conf_adj
    track_cap = w["max_eligible_score"]
    if track == "OZEL_SINAV":
        track_cap = w["special_exam_score_cap"]
    elif track == "KPSS_A_KARIYER":
        track_cap = w["kpss_a_score_cap"]
    elif track == "BILISIM_375":
        track_cap = w["bilisim_375_score_cap"]
    elif is_pilot:
        track_cap = 60

    potential_score = max(
        w["min_eligible_score"],
        min(track_cap, raw_score),
    )

    score_breakdown = {
        "base": base_pts,
        "dept_bonus": dept_pts,
        "kpss_bonus": kpss_pts,
        "city_bonus": city_pts,
        "cert_bonus": cert_pts,
        "quota_bonus": quota_pts,
        "interview_adj": interview_adj,
        "confidence_adj": conf_adj,
        "track_cap": track_cap if track_cap < w["max_eligible_score"] else None,
    }

    if is_kura_mode:
        band = "Kura / Şans Bazlı"
        prob = "Kura / Şans"
    elif track == "OZEL_SINAV":
        band = "Özel Yarışma Sınavı"
        prob = "Özel Sınav"
    elif track == "KPSS_A_KARIYER":
        band = "KPSS A / Özel Sınav"
        prob = "KPSS A"
    elif potential_score >= w["high_band_threshold"]:
        band = "Yüksek Uyum"
        prob = "Yüksek"
    elif potential_score >= w["medium_band_threshold"]:
        band = "Orta Uyum"
        prob = "Orta"
    else:
        band = "Düşük Uyum"
        prob = "Düşük"

    return potential_score, score_breakdown, band, prob


def _evaluate_position_rows(
    *,
    req_v2: Dict[str, Any],
    positions: List[Dict[str, Any]],
    base_checks: List[Dict[str, str]],
    base_blockers: List[str],
    base_blocker_cat: Optional[str],
    job_hard_failed: bool,
    rec_city_display: str,
    profile: Dict[str, Any],
    eff_edu: str,
    acad_level: str,
    kpss_status: Dict[str, Any],
    user_dept_codes: Set[str],
    user_dept_phrases: List[str],
    user_cert_codes: Set[str],
    user_yds_num: Optional[float],
    user_age: Optional[int],
    user_gender: str,
    city_matched: bool,
    quota_val: int,
    job_is_kpss_free: bool,
    codes_list: List[Dict[str, Any]],
    code_by_id: Dict[str, Dict[str, Any]],
    action_guides: Dict[str, Any],
    job_date_verified: Optional[bool] = None,
    job_exam_date_iso: Optional[str] = None,
) -> Dict[str, Any]:
    """v4.0 PDF kadro satırı (req_v2.positions[]) değerlendiricisi ve agregatörü."""
    track = req_v2.get("track") or "KPSS_B_MERKEZI"
    confidence = req_v2.get("confidence") or "high"
    edu_allowed = req_v2.get("education_allowed") or ["ortaogretim", "onlisans", "lisans"]
    dept_by_edu = req_v2.get("dept_by_edu") or {}
    yds_req = req_v2.get("yds") or {"required": False, "min_level": None, "min_score": None}
    age_rule = req_v2.get("age_rule") or {"max_age": None, "min_age": None}
    req_gender = req_v2.get("gender")
    is_4b = bool(req_v2.get("is_4b"))
    is_nationwide = bool(req_v2.get("is_nationwide"))
    pdf_verified = True if req_v2.get("pdf_verified") is None else bool(req_v2.get("pdf_verified"))
    pdf_summary = str(req_v2.get("pdf_summary") or "")

    employment_regime = req_v2.get("employment_regime") or _resolve_employment_regime(track, is_4b, "")
    application_channel = req_v2.get("application_channel") or (
        "iskur" if track == "ISKUR_4D_KURA" else ("osym_ais" if track == "OZEL_SINAV" else "kurum_web")
    )
    special_conditions = list(req_v2.get("special_conditions") or [])
    market_role_key = req_v2.get("market_role_key")

    has_6225_exemption = bool(profile.get("has_6225_transcript_exemption")) or bool(
        user_dept_codes.intersection(_CERT_6225_EXEMPT_SET)
    )

    # Birden fazla karma satır farklı KPSS B puan türlerine sahipse (örn. P94 + P93), satır düzeyini score_type'tan ayırt et
    karma_b_sts = {
        str(r.get("score_type") or "").upper().strip()
        for r in positions
        if normalize_tr(r.get("education_level") or "") in ("karma", "any", "")
        and str(r.get("score_type") or "").upper().strip() in ("P3", "P93", "P94")
    }
    has_multi_karma_sts = len(karma_b_sts) >= 2
    any_row_has_max_age = any(_parse_optional_float(r.get("max_age")) is not None for r in positions)
    any_row_has_yds = any(_parse_optional_float(r.get("yds_min_score")) is not None for r in positions)

    all_positions: List[Dict[str, Any]] = []
    matched_positions: List[Dict[str, Any]] = []
    near_miss_positions: List[Dict[str, Any]] = []
    rejected_positions: List[Dict[str, Any]] = []
    eval_pairs: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []

    for idx, row in enumerate(positions):
        sira = row.get("sira") if row.get("sira") is not None else (idx + 1)
        unvan = str(row.get("unvan") or "")
        adet = int(row.get("adet") or 0)
        row_edu_raw = str(row.get("education_level") or "")
        row_edu = normalize_tr(row_edu_raw)
        row_st = str(row.get("score_type") or "").upper().strip()
        row_min_kpss = _parse_optional_float(row.get("min_kpss"))
        row_certs_raw = [str(c).strip() for c in (row.get("cert_codes") or []) if str(c).strip()]
        row_certs_eff = list(row_certs_raw)
        if "6218" in row_certs_eff and "6217" in row_certs_eff:
            row_certs_eff = [c for c in row_certs_eff if c != "6217"]
        if ("6551" in row_certs_eff or "6552" in row_certs_eff) and "6519" in row_certs_eff:
            row_certs_eff = [c for c in row_certs_eff if c != "6519"]

        row_yds_min = _parse_optional_float(row.get("yds_min_score"))
        if row_yds_min is None and len(positions) == 1 and yds_req.get("required") and not any_row_has_yds:
            row_yds_min = _parse_optional_float(yds_req.get("min_score"))

        row_max_age_f = _parse_optional_float(row.get("max_age"))
        row_max_age = int(row_max_age_f) if row_max_age_f is not None else (
            int(age_rule["max_age"]) if (len(positions) == 1 and age_rule.get("max_age") and not any_row_has_max_age) else None
        )
        row_gender_raw = normalize_tr(row.get("gender") or "")
        row_gender = row_gender_raw if row_gender_raw in ("erkek", "kadin") else (
            req_gender if req_gender in ("erkek", "kadin") else None
        )

        # Eksik sertifikaları her satır için hesapla (UI şeffaflığı)
        row_missing_certs: List[str] = []
        used_6225_exemption = False
        for cc in row_certs_eff:
            if cc in user_cert_codes:
                continue
            if cc == "6225" and has_6225_exemption:
                used_6225_exemption = True
                continue
            if cc not in row_missing_certs:
                row_missing_certs.append(cc)

        row_min_bd = _parse_birth_date_iso(row.get("min_birth_date"))
        row_max_bd = _parse_birth_date_iso(row.get("max_birth_date"))
        row_age_basis = str(row.get("age_basis") or "").strip() or None
        row_h_male = _parse_optional_int_range(row.get("height_min_male_cm"), 150, 210)
        row_h_female = _parse_optional_int_range(row.get("height_min_female_cm"), 140, 200)
        row_w_tol = _parse_optional_int_range(row.get("weight_tolerance_kg"), 5, 25)
        row_min_exp = _parse_optional_nonneg_float(row.get("min_experience_years"))
        if row_min_exp is not None and not (1.0 <= row_min_exp <= 20.0):
            row_min_exp = None
        row_kpss_years = sorted({
            int(y) for y in (row.get("kpss_years") or [])
            if isinstance(y, (int, float)) and 2022 <= int(y) <= 2027
        })
        row_mil_strict = bool(row.get("requires_military_completed"))
        row_res_city = _normalize_city_name(row.get("residence_city")) if row.get("residence_city") else None
        row_shift_w = bool(row.get("shift_work"))
        row_kpss_types = [str(x).upper().strip() for x in (row.get("kpss_score_types") or []) if str(x).strip()]

        if job_hard_failed:
            pub_row = {
                "sira": sira,
                "unvan": unvan,
                "adet": adet,
                "education_level": row_edu_raw,
                "accepts_any_department": bool(row.get("accepts_any_department")),
                "departments": list(row.get("departments") or []),
                "osym_codes": list(row.get("osym_codes") or []),
                "matched_codes": [],
                "score_type": row.get("score_type"),
                "kpss_score_types": row_kpss_types,
                "min_kpss": row.get("min_kpss"),
                "cert_codes": list(row.get("cert_codes") or []),
                "cert_notes": list(row.get("cert_notes") or []),
                "yds_min_score": row.get("yds_min_score"),
                "max_age": row.get("max_age"),
                "min_birth_date": row_min_bd,
                "max_birth_date": row_max_bd,
                "age_basis": row_age_basis,
                "height_min_male_cm": row_h_male,
                "height_min_female_cm": row_h_female,
                "weight_tolerance_kg": row_w_tol,
                "min_experience_years": int(row_min_exp) if (row_min_exp is not None and float(row_min_exp).is_integer()) else row_min_exp,
                "kpss_years": row_kpss_years,
                "requires_military_completed": row_mil_strict,
                "residence_city": row_res_city,
                "shift_work": row_shift_w,
                "gender": row.get("gender"),
                "special_notes": list(row.get("special_notes") or []),
                "row_status": "eliminated",
                "blocker_category": base_blocker_cat,
                "missing_certs": row_missing_certs,
                "row_warnings": [],
                "reason": base_blockers[0] if base_blockers else "İlan genel şartları sağlanmıyor",
            }
            all_positions.append(pub_row)
            rejected_positions.append(pub_row)
            continue

        hard_fails: List[Tuple[str, str]] = []

        # 1. Öğrenim düzeyi
        edu_ok = False
        if row_edu in ("ilkogretim", "ortaogretim", "onlisans", "lisans"):
            edu_ok = eff_edu == row_edu
            if not edu_ok and track == "ISKUR_4D_KURA":
                if row_edu == "ilkogretim" or (row_edu == "ortaogretim" and eff_edu in ("onlisans", "lisans")):
                    edu_ok = True
        elif row_edu == "yukseklisans":
            edu_ok = (eff_edu == "lisans") and (acad_level in ("yl", "yuksek lisans", "yuksek_lisans", "doktora", "docent", "profesor"))
        elif row_edu == "doktora":
            edu_ok = (eff_edu == "lisans") and (acad_level in ("doktora", "docent", "profesor"))
        else:
            if row_st in SCORE_TYPE_TO_EDU:
                edu_ok = eff_edu == SCORE_TYPE_TO_EDU[row_st]
            else:
                gen_c = GENERIC_EDU_CODE.get(eff_edu)
                row_code_set = {str(c).strip() for c in (row.get("osym_codes") or [])}
                if eff_edu in edu_allowed:
                    edu_ok = True
                elif gen_c and gen_c in row_code_set:
                    edu_ok = True
                elif eff_edu == "ilkogretim" and track == "ISKUR_4D_KURA":
                    edu_ok = True

        if not edu_ok:
            if row_edu in ("karma", "any", "") and row_st in SCORE_TYPE_TO_EDU:
                req_edu_lbl = f"{EDU_LABELS.get(SCORE_TYPE_TO_EDU[row_st], row_st)} ({row_st})"
            else:
                req_edu_lbl = EDU_LABELS.get(row_edu, row_edu_raw or "Belirtilmemiş")
            usr_edu_lbl = EDU_LABELS.get(eff_edu, eff_edu)
            hard_fails.append(
                ("education", f"Sıra {sira} ({unvan}) öğrenim düzeyi uyumsuz (gerekli: {req_edu_lbl}, sizin: {usr_edu_lbl})")
            )

        # 2. Bölüm eşleşmesi
        dept_res = _match_row_department(
            row=row,
            eff_edu=eff_edu,
            user_dept_codes=user_dept_codes,
            user_dept_phrases=user_dept_phrases,
            codes_list=codes_list,
            req_v2_dept_for_edu=dept_by_edu.get(eff_edu) or [],
        )
        if edu_ok and not dept_res["matched"]:
            req_edu_lbl = EDU_LABELS.get(row_edu, row_edu_raw or eff_edu)
            hard_fails.append(
                ("department", f"Sıra {sira} ({unvan} — {req_edu_lbl}): {dept_res['detail']}")
            )

        # 3. KPSS / EKPSS / KPSS-A puanı & puan türü
        row_is_kpss_free = (track == "ISKUR_4D_KURA") or (row_st in ("KPSS_SIZ", "ALES", "ALES_YOK", "TUS_DUS"))
        row_is_ozel_no_kpss = (track == "OZEL_SINAV") or (row_st == "OZEL" and row_min_kpss is None)
        row_score_delta: Optional[float] = None
        is_kpss_a_row = False
        kpss_a_num: Optional[float] = None
        if not row_is_kpss_free and not row_is_ozel_no_kpss:
            is_ekpss_row = (track == "EKPSS") or (row_st == "EKPSS")
            is_kpss_a_row = (track == "KPSS_A_KARIYER") or (row_st == "KPSS_A")
            ekpss_st = _compute_ekpss_status(profile, ref_date=kpss_status.get("ref_date")) if is_ekpss_row else None
            kpss_a_num = _get_kpss_a_score(profile) if is_kpss_a_row else None

            if ekpss_st is not None:
                u_score = ekpss_st["user_score"]
                k_code = ekpss_st["code"]
                if k_code == "EXPIRED":
                    hard_fails.append(("kpss_expired", "EKPSS puanınızın 4 yıllık geçerlilik süresi dolmuştur"))
                elif row_min_kpss is not None:
                    row_score_delta = _round2(u_score - row_min_kpss)
                    if u_score < row_min_kpss:
                        hard_fails.append(
                            ("kpss_score", f"Sıra {sira} ({unvan}) için EKPSS puanınız ({u_score:.2f}) taban ({row_min_kpss:.0f}) altında")
                        )
            elif is_kpss_a_row and kpss_a_num is not None:
                u_score = kpss_a_num
                if kpss_status.get("code") == "EXPIRED":
                    hard_fails.append(("kpss_expired", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur"))
                elif row_min_kpss is not None:
                    row_score_delta = _round2(u_score - row_min_kpss)
                    if u_score < row_min_kpss:
                        hard_fails.append(
                            ("kpss_score", f"Sıra {sira} ({unvan}) için KPSS A alan puanınız ({u_score:.2f}) barajın ({row_min_kpss:.0f}) altında")
                        )
            else:
                u_score = kpss_status.get("user_score")
                k_code = kpss_status.get("code")
                if k_code == "EXPIRED":
                    hard_fails.append(("kpss_expired", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur"))
                elif k_code == "MISSING" or u_score is None:
                    st_lbl = row_st if row_st in ("P3", "P93", "P94", "KPSS_A", "EKPSS") else EDU_TO_SCORE_TYPE.get(eff_edu, "P3")
                    hard_fails.append(("kpss_score", f"Sıra {sira} ({unvan}) için geçerli {st_lbl} KPSS puanı girilmemiş"))
                elif row_st in ("P3", "P93", "P94") and row_st != kpss_status.get("score_type"):
                    hard_fails.append(("kpss_score", f"Sıra {sira} ({unvan}) {row_st} puanı istiyor; profiliniz {kpss_status.get('score_type')}"))
                elif row_min_kpss is not None:
                    row_score_delta = _round2(u_score - row_min_kpss)
                    if u_score < row_min_kpss:
                        hard_fails.append(
                            ("kpss_score", f"Sıra {sira} ({unvan}) için KPSS puanınız ({u_score:.2f}) yasal barajın ({row_min_kpss:.0f}) altında")
                        )

        # 4. v4.2 Kişisel Şartlar (doğum kesimi, yaş, boy/kilo, deneyim, KPSS yılı, sıkı askerlik, ikamet)
        ref_date_iso = _today_tsi(kpss_status.get("ref_date")).isoformat()
        check_ky = (not row_is_kpss_free) and (not row_is_ozel_no_kpss) and (track != "EKPSS") and (row_st != "EKPSS")
        pc_fails, pc_warns, pc_warn_checks = _eval_personal_conditions(
            label_prefix=f"Sıra {sira} ({unvan})",
            min_birth_date=row_min_bd,
            max_birth_date=row_max_bd,
            max_age=row_max_age,
            age_basis=row_age_basis,
            height_min_male_cm=row_h_male,
            height_min_female_cm=row_h_female,
            weight_tolerance_kg=row_w_tol,
            min_experience_years=row_min_exp,
            kpss_years=row_kpss_years,
            requires_military_completed=row_mil_strict,
            residence_city=row_res_city,
            check_kpss_year=check_ky,
            profile=profile,
            user_age=user_age,
            user_gender=user_gender,
            ref_date_iso=ref_date_iso,
            exam_date_iso=job_exam_date_iso,
            row_gender=row_gender,
        )
        hard_fails.extend(pc_fails)
        row_warnings: List[str] = list(pc_warns)

        k_lbl = "/".join(row_kpss_types[:6]) if row_kpss_types else "KPSS A"
        if is_kpss_a_row:
            if kpss_a_num is None:
                w_kpss_a = f"İlan KPSS A ({k_lbl}) puan türü + kurum sınavı ister; profilinizde P3 ön referans alındı — kendi {k_lbl} puanınızı teyit edin."
                if w_kpss_a not in row_warnings:
                    row_warnings.append(w_kpss_a)
            elif row_kpss_types:
                w_kpss_a = f"KPSS A alan puanınız barajı geçiyor; geçerli puan türünün {k_lbl} olduğunu ÖSYM belgenizden teyit edin."
                if w_kpss_a not in row_warnings:
                    row_warnings.append(w_kpss_a)
        elif row_is_ozel_no_kpss and track != "ISKUR_4D_KURA":
            w_ozel = "İlan özel kurum/yarışma sınavı şartı içerir; puan ve sınav koşullarını resmî kılavuzdan doğrulayın."
            if w_ozel not in row_warnings:
                row_warnings.append(w_ozel)

        row_gender_warn: Optional[str] = None
        if row_gender in ("erkek", "kadin"):
            g_lbl = "Erkek" if row_gender == "erkek" else "Kadın"
            if user_gender in ("erkek", "kadin") and user_gender != row_gender:
                hard_fails.append(("gender", f"Sıra {sira} ({unvan}) yalnızca {g_lbl} adaylara açıktır"))
            elif user_gender not in ("erkek", "kadin"):
                row_gender_warn = f"Sıra {sira} kadrosunda {g_lbl} şartı bulunuyor; profilinizde cinsiyet belirtilmedi"
                if row_gender_warn not in row_warnings:
                    row_warnings.append(row_gender_warn)

        # 5. YDS kontrolü (girilmiş ve 10+ puan fark varsa elenir; girilmemiş veya <=10 farksa near_miss)
        row_missing_dil: Optional[str] = None
        if row_yds_min is not None and row_yds_min > 0:
            req_yds_lvl = yds_score_to_level(row_yds_min) or "E"
            if user_yds_num is not None and user_yds_num >= row_yds_min:
                pass
            elif user_yds_num is not None and (row_yds_min - user_yds_num) > 10.0:
                hard_fails.append(
                    ("yds", f"Sıra {sira} ({unvan}) için YDS puanınız ({user_yds_num:.0f}) barajın ({row_yds_min:.0f}) 10+ puan altında")
                )
            else:
                row_missing_dil = req_yds_lvl

        row_gap_count = len(row_missing_certs) + (1 if row_missing_dil else 0)
        if hard_fails:
            row_status = "eliminated"
            row_blocker_cat, row_reason = hard_fails[0]
        elif row_gap_count == 0:
            row_status = "eligible"
            row_blocker_cat = None
            row_reason = f"Sıra {sira} ({unvan}) — tüm kadro şartları karşılanıyor"
        elif 1 <= row_gap_count <= 2:
            row_status = "near_miss"
            row_blocker_cat = "certs" if row_missing_certs else "yds"
            gap_parts: List[str] = []
            if row_missing_certs:
                gap_parts.append(f"Eksik belge: {', '.join(row_missing_certs)}")
            if row_missing_dil:
                gap_parts.append(f"Eksik dil: YDS {row_missing_dil} düzeyi")
            row_reason = f"Sıra {sira} ({unvan}) — " + " / ".join(gap_parts)
        else:
            row_status = "eliminated"
            row_blocker_cat = "certs" if row_missing_certs else "yds"
            row_reason = f"Sıra {sira} ({unvan}) — 3+ eksik belge/dil şartı ({', '.join(row_missing_certs)})"

        pub_row = {
            "sira": sira,
            "unvan": unvan,
            "adet": adet,
            "education_level": row_edu_raw,
            "accepts_any_department": bool(row.get("accepts_any_department")),
            "departments": list(row.get("departments") or []),
            "osym_codes": list(row.get("osym_codes") or []),
            "matched_codes": list(dept_res["matched_codes"]),
            "score_type": row.get("score_type"),
            "kpss_score_types": row_kpss_types,
            "min_kpss": row.get("min_kpss"),
            "cert_codes": list(row.get("cert_codes") or []),
            "cert_notes": list(row.get("cert_notes") or []),
            "yds_min_score": row.get("yds_min_score"),
            "max_age": row.get("max_age"),
            "min_birth_date": row_min_bd,
            "max_birth_date": row_max_bd,
            "age_basis": row_age_basis,
            "height_min_male_cm": row_h_male,
            "height_min_female_cm": row_h_female,
            "weight_tolerance_kg": row_w_tol,
            "min_experience_years": int(row_min_exp) if (row_min_exp is not None and float(row_min_exp).is_integer()) else row_min_exp,
            "kpss_years": row_kpss_years,
            "requires_military_completed": row_mil_strict,
            "residence_city": row_res_city,
            "shift_work": row_shift_w,
            "gender": row.get("gender"),
            "special_notes": list(row.get("special_notes") or []),
            "row_status": row_status,
            "blocker_category": row_blocker_cat,
            "missing_certs": row_missing_certs,
            "row_warnings": row_warnings,
            "reason": row_reason,
        }
        meta_row = {
            "edu_ok": edu_ok,
            "dept_matched": dept_res["matched"],
            "specific_dept_matched": dept_res["specific"],
            "dept_detail": dept_res["detail"],
            "score_delta": row_score_delta,
            "row_min_kpss": row_min_kpss,
            "row_st": row_st,
            "kpss_score_types": row_kpss_types,
            "is_kpss_a_row": is_kpss_a_row,
            "kpss_a_used_p3_ref": bool(is_kpss_a_row and kpss_a_num is None),
            "row_is_kpss_free": row_is_kpss_free,
            "row_is_ozel_no_kpss": row_is_ozel_no_kpss,
            "row_certs_eff": row_certs_eff,
            "missing_dil": row_missing_dil,
            "used_6225_exemption": used_6225_exemption,
            "gender_warn": row_gender_warn,
            "pc_warn_checks": pc_warn_checks,
            "row_warnings": row_warnings,
            "gap_count": row_gap_count,
        }

        all_positions.append(pub_row)
        eval_pairs.append((pub_row, meta_row))
        if row_status == "eligible":
            matched_positions.append(pub_row)
        elif row_status == "near_miss":
            near_miss_positions.append(pub_row)
        else:
            rejected_positions.append(pub_row)

    def _build_verify_meta(row_warns: List[str]) -> Tuple[List[str], str]:
        mv_items: List[str] = list(row_warns or [])
        if job_date_verified is False:
            d_note = "Başvuru tarihleri resmî PDF'den doğrulanamadı; kılavuzdan son günü teyit edin."
            if d_note not in mv_items:
                mv_items.append(d_note)
        if pdf_verified and len(all_positions) > 0:
            if len(mv_items) == 0 and job_date_verified is not False:
                return mv_items, "PDF_FULL"
            return mv_items, "PDF_PARTIAL"
        return mv_items, "GUIDE_REQUIRED"

    # İlan düzeyinde G1 / G2 / şehir / G7 engeli varsa -> doğrudan ELIMINATED
    if job_hard_failed:
        is_kura_job = (track == "ISKUR_4D_KURA") or (track != "OZEL_SINAV" and job_is_kpss_free)
        if market_role_key is None and track in ("KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375", "KPSS_A_KARIYER"):
            market_role_key = _resolve_market_role_key(track, "", False)
        est_cut, mkt_band = _compute_market_position(
            is_active_job=True,
            confidence=confidence,
            track=track,
            is_kura_mode=is_kura_job,
            rec_min_score=None,
            market_role_key=market_role_key,
            user_score=kpss_status.get("user_score"),
        )
        _, v_lvl_fail = _build_verify_meta([])
        return {
            "bucket": "ELIMINATED",
            "eligible": False,
            "near_miss": False,
            "needs_guide_verification": False,
            "score": 0,
            "potential_score": 0,
            "score_delta": None,
            "score_breakdown": {},
            "band": "Uygun Değil",
            "probability": "Uygun Değil",
            "estimated_cutoff": est_cut,
            "market_band": mkt_band,
            "employment_regime": employment_regime,
            "application_channel": application_channel,
            "special_conditions": special_conditions,
            "checks": list(base_checks),
            "reasons": [],
            "blockers": list(base_blockers),
            "primary_blocker": base_blockers[0] if base_blockers else None,
            "blocker_category": base_blocker_cat,
            "missing_certs": [],
            "missing_dil": None,
            "city_matched": city_matched,
            "pdf_verified": pdf_verified,
            "pdf_summary": pdf_summary,
            "verification_level": v_lvl_fail,
            "manual_verify_items": [],
            "matched_positions": [],
            "near_miss_positions": [],
            "rejected_positions": rejected_positions,
            "all_positions": all_positions,
        }

    k_code = kpss_status.get("code")
    u_score = kpss_status.get("user_score")

    def _build_pass_checks_for_row(pub: Dict[str, Any], meta: Dict[str, Any], is_near_miss_row: bool) -> List[Dict[str, str]]:
        c_list = list(base_checks)
        c_list.append({
            "gate": "G3",
            "label": "Öğrenim Düzeyi",
            "state": "PASS",
            "detail": f"Öğrenim düzeyiniz ({EDU_LABELS.get(eff_edu, eff_edu)}) Sıra {pub['sira']} ({pub['unvan']}) kadrosuyla uyumlu",
        })
        c_list.append({"gate": "G4", "label": "Bölüm Kodu", "state": "PASS", "detail": meta["dept_detail"]})
        if track == "OZEL_SINAV" or meta["row_is_ozel_no_kpss"]:
            c_list.append({
                "gate": "G5",
                "label": "Özel Yarışma Sınavı",
                "state": "WARN",
                "detail": "KPSS B puanı yerine ÖSYM / kurum özel yarışma sınavı puanı ile alım yapılır",
            })
        elif meta["row_is_kpss_free"]:
            c_list.append({"gate": "G5", "label": "KPSS Şartı", "state": "PASS", "detail": "KPSS B puanı gerektirmez (Kura / Doğrudan / Özel Sınav)"})
        elif track == "KPSS_A_KARIYER" or meta["row_st"] == "KPSS_A":
            meta_kst = meta.get("kpss_score_types") or []
            k_lbl_chk = "/".join(meta_kst[:6]) if meta_kst else "KPSS A"
            c_list.append({
                "gate": "G5",
                "label": "KPSS A Puan Türü",
                "state": "WARN",
                "detail": f"İlan {k_lbl_chk} puan türü + kurum sınavı ister; P3 puanınız ({u_score:.2f}) ön referans alınmıştır" if u_score is not None else f"İlan {k_lbl_chk} puan türü + kurum sınavı ister",
            })
        elif meta["score_delta"] is not None:
            if k_code in ("EXPIRING_SOON", "ASSUMED_VALID_NO_DATE"):
                c_list.append({"gate": "G5", "label": "KPSS Barajı", "state": "WARN", "detail": f"Barajı geçiyorsunuz (+{meta['score_delta']:.2f}); {kpss_status['label']}"})
            else:
                c_list.append({"gate": "G5", "label": "KPSS Barajı", "state": "PASS", "detail": f"KPSS puanınız Sıra {pub['sira']} barajının +{meta['score_delta']:.2f} puan üzerinde"})
        else:
            st_lbl = kpss_status.get("score_type") or EDU_TO_SCORE_TYPE.get(eff_edu, "P3")
            if k_code == "ASSUMED_VALID_NO_DATE" and u_score is not None:
                c_list.append({"gate": "G5", "label": "KPSS Puanı", "state": "WARN", "detail": f"Geçerli varsayılan {st_lbl}: {u_score:.2f} (sınav tarihi eksik)"})
            elif k_code == "EXPIRING_SOON" and u_score is not None:
                c_list.append({"gate": "G5", "label": "KPSS Puanı", "state": "WARN", "detail": f"Süresi yakında dolacak {st_lbl}: {u_score:.2f}"})
            elif u_score is not None:
                c_list.append({"gate": "G5", "label": "KPSS Puanı", "state": "PASS", "detail": f"Geçerli {st_lbl}: {u_score:.2f} puan mevcut"})
            else:
                c_list.append({"gate": "G5", "label": "KPSS Şartı", "state": "PASS", "detail": "KPSS baraj şartı uyumlu"})

        if meta["gender_warn"]:
            c_list.append({"gate": "G6", "label": "Cinsiyet Şartı", "state": "WARN", "detail": meta["gender_warn"]})
        else:
            c_list.append({"gate": "G6", "label": "Yaş & Cinsiyet", "state": "PASS", "detail": "Yaş ve cinsiyet şartlarıyla uyumlu"})
        c_list.append({"gate": "G7", "label": "4/B Durumu", "state": "PASS", "detail": "4/B sözleşmeli fesih engeli bulunmuyor"})

        if is_near_miss_row:
            c_list.append({"gate": "G8", "label": "Belge & Yabancı Dil", "state": "FAIL", "detail": pub["reason"]})
        else:
            c_list.append({"gate": "G8", "label": "Belge & Yabancı Dil", "state": "PASS", "detail": "İstenen sertifika ve yabancı dil şartları eksiksiz"})

        for wg, wl, wd in (meta.get("pc_warn_checks") or []):
            c_list.append({"gate": wg, "label": wl, "state": "WARN", "detail": wd})
        return c_list

    # --- DURUM 1: En az 1 uygun satır -> ELIGIBLE ---
    eligible_pairs = [(p, m) for p, m in eval_pairs if p["row_status"] == "eligible"]
    if eligible_pairs:
        eligible_pairs.sort(
            key=lambda pm: (
                0 if pm[1]["specific_dept_matched"] else 1,
                -(pm[1]["score_delta"] if pm[1]["score_delta"] is not None else -999.0),
                -pm[0]["adet"],
                int(pm[0]["sira"] or 9999),
            )
        )
        best_pub, best_meta = eligible_pairs[0]
        matched_headcount = sum(p["adet"] for p, _ in eligible_pairs)
        eff_quota = matched_headcount if matched_headcount > 0 else quota_val
        is_kura_mode = (track == "ISKUR_4D_KURA") or (track != "OZEL_SINAV" and (best_meta["row_is_kpss_free"] or job_is_kpss_free))

        if market_role_key is None and track in ("KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375", "KPSS_A_KARIYER"):
            market_role_key = _resolve_market_role_key(track, "", best_meta["specific_dept_matched"])

        est_cut, mkt_band = _compute_market_position(
            is_active_job=True,
            confidence=confidence,
            track=track,
            is_kura_mode=is_kura_mode,
            rec_min_score=best_meta["row_min_kpss"],
            market_role_key=market_role_key,
            user_score=u_score,
        )
        pot_score, breakdown, band, prob = _compute_score_and_band(
            is_active_job=True,
            track=track,
            confidence=confidence,
            is_kura_mode=is_kura_mode,
            is_pilot=bool(req_v2.get("is_pilot")),
            has_interview=bool(req_v2.get("has_interview")),
            specific_dept_matched=best_meta["specific_dept_matched"],
            score_delta=best_meta["score_delta"],
            user_score=u_score,
            city_matched=city_matched,
            is_nationwide=is_nationwide,
            has_certs=bool(best_meta["row_certs_eff"]),
            gap_count=0,
            quota_val=eff_quota,
        )

        reasons: List[str] = [
            f"Doğrulanmış PDF tablosunda {len(eligible_pairs)} kadro satırına uygunsunuz (toplam {matched_headcount} kontenjan — Sıra {best_pub['sira']}: {best_pub['unvan']}).",
            best_meta["dept_detail"],
        ]
        if best_meta["score_delta"] is not None:
            reasons.append(f"KPSS puanınız Sıra {best_pub['sira']} yasal barajının +{best_meta['score_delta']:.2f} puan üzerinde")
        if best_meta["used_6225_exemption"]:
            reasons.append("6225 Bilgisayar şartı bilişim bölümü / transkript muafiyeti ile karşılandı")
        if city_matched:
            reasons.append(f"Tercih ettiğiniz şehir ({rec_city_display}) ile uyumlu")

        mv_elig, v_lvl_elig = _build_verify_meta(best_meta.get("row_warnings") or [])
        return {
            "bucket": "ELIGIBLE",
            "eligible": True,
            "near_miss": False,
            "needs_guide_verification": False,
            "score": pot_score,
            "potential_score": pot_score,
            "score_delta": best_meta["score_delta"],
            "score_breakdown": breakdown,
            "band": band,
            "probability": prob,
            "estimated_cutoff": est_cut,
            "market_band": mkt_band,
            "employment_regime": employment_regime,
            "application_channel": application_channel,
            "special_conditions": special_conditions,
            "checks": _build_pass_checks_for_row(best_pub, best_meta, False),
            "reasons": reasons,
            "blockers": [],
            "primary_blocker": None,
            "blocker_category": None,
            "missing_certs": [],
            "missing_dil": None,
            "city_matched": city_matched,
            "pdf_verified": pdf_verified,
            "pdf_summary": pdf_summary,
            "verification_level": v_lvl_elig,
            "manual_verify_items": mv_elig,
            "matched_positions": matched_positions,
            "near_miss_positions": near_miss_positions,
            "rejected_positions": rejected_positions,
            "all_positions": all_positions,
        }

    # --- DURUM 2: En az 1 kıl payı satır -> NEAR_MISS ---
    nm_pairs = [(p, m) for p, m in eval_pairs if p["row_status"] == "near_miss"]
    if nm_pairs:
        def _nm_sort_key(pm: Tuple[Dict[str, Any], Dict[str, Any]]) -> Tuple[Any, ...]:
            p, m = pm
            req_cs = list(p["missing_certs"])
            if m["missing_dil"]:
                req_cs.append(YDS_LEVEL_TO_CODE.get(m["missing_dil"], "7101"))
            max_w = max([_guide_weeks(c, code_by_id, action_guides) for c in req_cs]) if req_cs else 4
            return (
                m["gap_count"],
                max_w,
                0 if m["specific_dept_matched"] else 1,
                -(m["score_delta"] if m["score_delta"] is not None else -999.0),
                -p["adet"],
                int(p["sira"] or 9999),
            )

        nm_pairs.sort(key=_nm_sort_key)
        best_pub, best_meta = nm_pairs[0]
        eff_quota = sum(p["adet"] for p, _ in nm_pairs) or quota_val
        is_kura_mode = (track == "ISKUR_4D_KURA") or (track != "OZEL_SINAV" and (best_meta["row_is_kpss_free"] or job_is_kpss_free))

        if market_role_key is None and track in ("KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375", "KPSS_A_KARIYER"):
            market_role_key = _resolve_market_role_key(track, "", best_meta["specific_dept_matched"])

        est_cut, mkt_band = _compute_market_position(
            is_active_job=True,
            confidence=confidence,
            track=track,
            is_kura_mode=is_kura_mode,
            rec_min_score=best_meta["row_min_kpss"],
            market_role_key=market_role_key,
            user_score=u_score,
        )
        pot_score, breakdown, _, _ = _compute_score_and_band(
            is_active_job=True,
            track=track,
            confidence=confidence,
            is_kura_mode=is_kura_mode,
            is_pilot=bool(req_v2.get("is_pilot")),
            has_interview=bool(req_v2.get("has_interview")),
            specific_dept_matched=best_meta["specific_dept_matched"],
            score_delta=best_meta["score_delta"],
            user_score=u_score,
            city_matched=city_matched,
            is_nationwide=is_nationwide,
            has_certs=bool(best_meta["row_certs_eff"]),
            gap_count=best_meta["gap_count"],
            quota_val=eff_quota,
        )
        raw_nm_score = max(10, pot_score - SCORING_WEIGHTS_V2["near_miss_gap_penalty"] * best_meta["gap_count"])
        nm_score = max(5, min(pot_score - 1, raw_nm_score))

        nm_reasons: List[str] = [
            f"Doğrulanmış PDF tablosunda Sıra {best_pub['sira']} ({best_pub['unvan']}, {best_pub['adet']} kadro) için ana şartları sağlıyorsunuz; yalnızca eksik belge/dil tamamlanmalı.",
            best_meta["dept_detail"],
        ]
        if city_matched:
            nm_reasons.append(f"Tercih ettiğiniz şehir ({rec_city_display}) ile uyumlu")

        nm_missing_certs = list(best_pub["missing_certs"])
        nm_missing_dil = best_meta["missing_dil"]
        nm_bcat = "certs" if nm_missing_certs else "yds"
        mv_nm, v_lvl_nm = _build_verify_meta(best_meta.get("row_warnings") or [])

        return {
            "bucket": "NEAR_MISS",
            "eligible": False,
            "near_miss": True,
            "needs_guide_verification": False,
            "score": nm_score,
            "potential_score": pot_score,
            "score_delta": best_meta["score_delta"],
            "score_breakdown": breakdown,
            "band": "Kıl Payı",
            "probability": "Kıl Payı",
            "estimated_cutoff": est_cut,
            "market_band": mkt_band,
            "employment_regime": employment_regime,
            "application_channel": application_channel,
            "special_conditions": special_conditions,
            "checks": _build_pass_checks_for_row(best_pub, best_meta, True),
            "reasons": nm_reasons,
            "blockers": [best_pub["reason"]],
            "primary_blocker": best_pub["reason"],
            "blocker_category": nm_bcat,
            "missing_certs": nm_missing_certs,
            "missing_dil": nm_missing_dil,
            "city_matched": city_matched,
            "pdf_verified": pdf_verified,
            "pdf_summary": pdf_summary,
            "verification_level": v_lvl_nm,
            "manual_verify_items": mv_nm,
            "matched_positions": matched_positions,
            "near_miss_positions": near_miss_positions,
            "rejected_positions": rejected_positions,
            "all_positions": all_positions,
        }

    # --- DURUM 3: Tüm satırlar elendi -> ELIMINATED ---
    # KRİTİK UX KURALI: Önce adayın eff_edu düzeyine uyan satırlardan eleme sebebini seç!
    same_edu_pairs = [(p, m) for p, m in eval_pairs if m["edu_ok"]]
    elim_checks = list(base_checks)
    if same_edu_pairs:
        same_edu_pairs.sort(
            key=lambda pm: (
                _ROW_ELIM_PRIORITY.get(pm[0]["blocker_category"] or "department", 99),
                -pm[0]["adet"],
                int(pm[0]["sira"] or 9999),
            )
        )
        prim_pub, prim_meta = same_edu_pairs[0]
        blocker_cat = prim_pub["blocker_category"] or "department"
        primary_reason = prim_pub["reason"]
        prim_delta = prim_meta["score_delta"]
        prim_min_kpss = prim_meta["row_min_kpss"]
        prim_missing_certs = list(prim_pub["missing_certs"])
        prim_missing_dil = prim_meta["missing_dil"]

        elim_checks.append({
            "gate": "G3",
            "label": "Öğrenim Düzeyi",
            "state": "PASS",
            "detail": f"Öğrenim düzeyiniz ({EDU_LABELS.get(eff_edu, eff_edu)}) Sıra {prim_pub['sira']} ({prim_pub['unvan']}) kadrosuyla uyumlu",
        })
        gate_map = {
            "department": ("G4", "Bölüm Kodu"),
            "kpss_score": ("G5", "KPSS Barajı"),
            "kpss_year": ("G5", "KPSS Sınav Yılı"),
            "kpss_expired": ("G5", "KPSS Geçerliliği"),
            "age": ("G6", "Yaş Şartı"),
            "height_weight": ("G6", "Boy & Kilo Şartı"),
            "military": ("G6", "Askerlik Şartı"),
            "gender": ("G6", "Cinsiyet Şartı"),
            "residence": ("G2", "İkamet Şartı"),
            "certs": ("G8", "Belge & Yabancı Dil"),
            "experience": ("G8", "Mesleki Tecrübe"),
            "yds": ("G8", "Yabancı Dil (YDS)"),
        }
        g_code, g_lbl = gate_map.get(blocker_cat, ("G4", "Kadro Şartı"))
        elim_checks.append({"gate": g_code, "label": g_lbl, "state": "FAIL", "detail": primary_reason})
    else:
        avail_edus: List[str] = []
        for p, _ in eval_pairs:
            p_edu = normalize_tr(p.get("education_level") or "")
            p_st = str(p.get("score_type") or "").upper().strip()
            if p_edu in ("karma", "any", "") and p_st in SCORE_TYPE_TO_EDU:
                lbl = f"{EDU_LABELS.get(SCORE_TYPE_TO_EDU[p_st], p_st)} ({p_st})"
            else:
                lbl = EDU_LABELS.get(p_edu, str(p.get("education_level") or ""))
            if lbl and lbl not in avail_edus:
                avail_edus.append(lbl)
        blocker_cat = "education"
        primary_reason = f"Öğrenim düzeyi uyumsuz (PDF kadroları: {', '.join(avail_edus)}, sizin: {EDU_LABELS.get(eff_edu, eff_edu)})"
        prim_delta = None
        prim_min_kpss = None
        prim_missing_certs = []
        prim_missing_dil = None
        elim_checks.append({"gate": "G3", "label": "Öğrenim Düzeyi", "state": "FAIL", "detail": primary_reason})

    is_kura_job = (track == "ISKUR_4D_KURA") or (track != "OZEL_SINAV" and job_is_kpss_free)
    if market_role_key is None and track in ("KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375", "KPSS_A_KARIYER"):
        market_role_key = _resolve_market_role_key(track, "", False)
    est_cut, mkt_band = _compute_market_position(
        is_active_job=True,
        confidence=confidence,
        track=track,
        is_kura_mode=is_kura_job,
        rec_min_score=prim_min_kpss,
        market_role_key=market_role_key,
        user_score=u_score,
    )
    _, v_lvl_elim = _build_verify_meta([])

    return {
        "bucket": "ELIMINATED",
        "eligible": False,
        "near_miss": False,
        "needs_guide_verification": False,
        "score": 0,
        "potential_score": 0,
        "score_delta": prim_delta,
        "score_breakdown": {},
        "band": "Uygun Değil",
        "probability": "Uygun Değil",
        "estimated_cutoff": est_cut,
        "market_band": mkt_band,
        "employment_regime": employment_regime,
        "application_channel": application_channel,
        "special_conditions": special_conditions,
        "checks": elim_checks,
        "reasons": [],
        "blockers": [primary_reason],
        "primary_blocker": primary_reason,
        "blocker_category": blocker_cat,
        "missing_certs": prim_missing_certs,
        "missing_dil": prim_missing_dil,
        "city_matched": city_matched,
        "pdf_verified": pdf_verified,
        "pdf_summary": pdf_summary,
        "verification_level": v_lvl_elim,
        "manual_verify_items": [],
        "matched_positions": matched_positions,
        "near_miss_positions": near_miss_positions,
        "rejected_positions": rejected_positions,
        "all_positions": all_positions,
    }


def _evaluate_record_v2(
    *,
    is_active_job: bool,
    req_v2: Dict[str, Any],
    is_cancellation: bool,
    is_expired: bool,
    is_upcoming: bool,
    rec_city_display: str,
    profile: Dict[str, Any],
    eff_edu: str,
    kpss_status: Dict[str, Any],
    user_dept_codes: Set[str],
    user_cert_codes: Set[str],
    user_yds_level: str,
    user_age: Optional[int],
    user_gender: str,
    pref_cities_norm: List[str],
    wants_all_cities: bool,
    quota_val: int = 0,
    osym_codes: Optional[List[Dict[str, Any]]] = None,
    code_by_id: Optional[Dict[str, Dict[str, Any]]] = None,
    action_guides: Optional[Dict[str, Any]] = None,
    user_dept_phrases: Optional[List[str]] = None,
    user_yds_num: Optional[float] = None,
    job_is_kpss_free: bool = False,
    job_date_verified: Optional[bool] = None,
    job_exam_date_iso: Optional[str] = None,
) -> Dict[str, Any]:
    """Tek bir aktif ilan veya geçmiş yerleştirmeyi G1–G8 (ve v4.0 PDF kadro satırları) ile değerlendirir."""
    codes_list = osym_codes if osym_codes is not None else OSYM_CODES
    c_by_id = code_by_id if code_by_id is not None else _CODE_BY_ID
    guides_map = action_guides if action_guides is not None else COACHING_ACTION_GUIDES
    dept_phrases = user_dept_phrases if user_dept_phrases is not None else _parse_user_dept_phrases(profile.get("department_text"))
    yds_num = user_yds_num if user_yds_num is not None else _parse_optional_float(profile.get("yds_score"))

    checks: List[Dict[str, str]] = []
    reasons: List[str] = []
    blockers: List[str] = []
    first_blocker_category: Optional[str] = None

    def add_fail(gate: str, label: str, detail: str, category: str) -> None:
        nonlocal first_blocker_category
        checks.append({"gate": gate, "label": label, "state": "FAIL", "detail": detail})
        blockers.append(detail)
        if first_blocker_category is None:
            first_blocker_category = category

    def add_pass(gate: str, label: str, detail: str) -> None:
        checks.append({"gate": gate, "label": label, "state": "PASS", "detail": detail})

    def add_warn(gate: str, label: str, detail: str) -> None:
        checks.append({"gate": gate, "label": label, "state": "WARN", "detail": detail})

    track = req_v2.get("track") or "KPSS_B_MERKEZI"
    confidence = req_v2.get("confidence") or "high"
    is_non_rec = bool(req_v2.get("is_non_recruitment")) or track == "NON_RECRUITMENT"
    is_tus_dus = bool(req_v2.get("is_tus_dus"))
    edu_allowed = req_v2.get("education_allowed") or ["lisans"]
    score_by_edu = req_v2.get("score_by_edu") or {}
    dept_by_edu = req_v2.get("dept_by_edu") or {}
    certs_required = req_v2.get("certs_required") or []
    yds_req = req_v2.get("yds") or {"required": False, "min_level": None, "min_score": None}
    age_rule = req_v2.get("age_rule") or {"max_age": None, "min_age": None}
    req_gender = req_v2.get("gender")
    is_4b = bool(req_v2.get("is_4b"))
    rec_cities = req_v2.get("cities") or []
    is_nationwide = bool(req_v2.get("is_nationwide"))
    pdf_verified = bool(req_v2.get("pdf_verified"))
    pdf_summary = str(req_v2.get("pdf_summary") or "")
    positions = req_v2.get("positions") or []

    # --- G1: İlan Durumu / Süre / İptal ---
    if is_active_job:
        if is_cancellation:
            add_fail("G1", "İlan Durumu", "İlan iptal veya düzeltme duyurusudur", "status")
        elif is_non_rec:
            add_fail("G1", "İlan Durumu", "Yeni personel alım ilanı değil (sınav/sonuç/duyuru)", "status")
        elif is_expired:
            add_fail("G1", "Başvuru Süresi", "Başvuru süresi dolmuştur", "status")
        elif is_upcoming:
            add_warn("G1", "Başvuru Süresi", "Başvurular yakında başlayacaktır")
        else:
            add_pass("G1", "Başvuru Süresi", "İlan güncel ve başvuruya açıktır")
    else:
        add_pass("G1", "Referans Kayıt", "Geçmiş dönem ÖSYM/kurum atama referansı")

    # --- G2: Kulvar / Sınav Rejimi ---
    acad_level = normalize_tr(profile.get("academic_level") or "")
    has_acad_profile = acad_level in ("yl", "yuksek lisans", "yuksek_lisans", "doktora", "docent", "profesor")
    dis_raw = profile.get("disability_status")
    has_disability = bool(dis_raw) and normalize_tr(dis_raw) not in ("", "yok", "none", "false", "0", "hayir")

    if track == "AKADEMIK_YOK":
        if is_tus_dus:
            if "4729" in user_dept_codes or "4717" in user_dept_codes:
                add_pass("G2", "Sınav Kulvarı", "TUS/DUS uzmanlık kulvarı tıp/diş mezuniyetinizle uyumlu")
            else:
                add_fail("G2", "Sınav Kulvarı", "TUS/DUS ilanı yalnızca Tıp veya Diş Hekimliği mezunlarına açıktır", "track")
        elif profile.get("open_to_academic") is False:
            add_fail("G2", "Sınav Kulvarı", "Profil ayarlarınızda akademik kadro ilanları kapalı", "track")
        else:
            if has_acad_profile:
                ales_num = _parse_optional_float(profile.get("ales_score"))
                if ales_num is not None and ales_num < 70:
                    add_warn("G2", "ALES Puanı", f"ALES puanınız ({ales_num:.1f}) çoğu akademik ilan barajının (70) altında")
                else:
                    add_pass("G2", "Sınav Kulvarı", "YÖK akademik kadro profilinizle uyumlu")
            else:
                add_fail("G2", "Sınav Kulvarı", "Akademik kadro (YÖK/ALES) — lisansüstü/akademik profil gerektirir", "track")
    elif track == "EKPSS":
        if has_disability:
            add_pass("G2", "Sınav Kulvarı", "EKPSS engelli personel kulvarı profilinizle uyumlu")
        else:
            add_fail("G2", "Sınav Kulvarı", "EKPSS kadrosu — yalnızca engelli personel adaylarına açıktır", "track")
    elif track == "ASKERI_EMNIYET":
        if profile.get("open_to_askeri") is False:
            add_fail("G2", "Sınav Kulvarı", "Profil ayarlarınızda askeri/emniyet temin ilanları kapalı", "track")
        elif req_v2.get("is_pilot"):
            if _has_pilot_license(profile):
                add_pass("G2", "Sınav Kulvarı", "Sözleşmeli Pilot uçuş lisansı profilinizde belirtilmiştir")
            else:
                add_fail("G2", "Sınav Kulvarı", "Sözleşmeli Pilot ilanı — geçerli SHGM uçuş/pilot lisansı (CPL/ATPL) gerektirir", "special_license")
        else:
            add_pass("G2", "Sınav Kulvarı", "Askeri / Emniyet personel temin kulvarı")
    elif track == "ISKUR_4D_KURA":
        if profile.get("open_to_iskur") is False:
            add_fail("G2", "Sınav Kulvarı", "Profil ayarlarınızda İŞKUR / KPSS'siz kura alımları kapalı", "track")
        else:
            add_pass("G2", "Sınav Kulvarı", "İŞKUR 4/D Sürekli İşçi / Kura kulvarı")
    elif track == "KPSS_B_4B":
        if profile.get("open_to_4b") is False:
            add_fail("G2", "Sınav Kulvarı", "Profil ayarlarınızda 4/B sözleşmeli personel ilanları kapalı", "track")
        else:
            add_pass("G2", "Sınav Kulvarı", "657/4-B Sözleşmeli Personel kulvarı")
    elif track == "KPSS_A_KARIYER":
        if profile.get("open_to_kpss_a") is False:
            add_fail("G2", "Sınav Kulvarı", "Ayarlarınızda KPSS A & Özel Yarışma Sınavı ilanları kapalı", "track")
        else:
            add_warn("G2", "Sınav Kulvarı", "KPSS A Grubu kariyer meslek (P4/P14/P48 vb. + Kurum Yazılı/Sözlü Sınavı)")
    elif track == "OZEL_SINAV":
        if profile.get("open_to_kpss_a") is False:
            add_fail("G2", "Sınav Kulvarı", "Ayarlarınızda KPSS A & Özel Yarışma Sınavı ilanları kapalı", "track")
        else:
            add_warn("G2", "Sınav Kulvarı", "ÖSYM Özel Yarışma Sınavı (Kaymakamlık / Yargı — KPSS B ile atama yapılmaz)")
    elif track == "BILISIM_375":
        add_warn("G2", "Sınav Kulvarı", "375 KHK Sözleşmeli Bilişim (%70 KPSS P3 + %30 YDS ve 3–5 yıl mesleki tecrübe aranır)")
    elif track == "NON_RECRUITMENT":
        add_fail("G2", "Sınav Kulvarı", "Alım kulvarı dışında duyuru", "track")
    else:
        add_pass("G2", "Sınav Kulvarı", f"{track} kulvarı profilinizle uyumlu")

    # Şehir eşleşmesi (G2 esnek şehir katılığı + skor bonusu için erken hesap)
    city_matched = False
    if pref_cities_norm and not wants_all_cities:
        city_matched = any(pc in rec_cities for pc in pref_cities_norm)
        if not city_matched:
            rec_city_norm = normalize_tr(rec_city_display)
            city_matched = any(pc in rec_city_norm for pc in pref_cities_norm)

    if is_active_job and profile.get("strict_city_only") is True and pref_cities_norm and not wants_all_cities:
        if not is_nationwide and not city_matched:
            add_fail("G2", "Şehir Tercihi", f"Yalnızca seçili iller filtresi aktif (ilan ili: {rec_city_display})", "city")

    if (
        is_active_job
        and (not positions)
        and req_v2.get("requires_military_completed")
        and user_gender == "erkek"
        and normalize_tr(profile.get("military_status") or "") == "tecilli"
    ):
        add_fail("G6", "Askerlik Şartı", "İlan fiilen askerlik hizmetini tamamlamış veya muaf olma şartı arıyor (profiliniz: tecilli)", "military")

    # v4.0 PDF Kadro Satırı (req_v2.positions[]) Değerlendiricisi
    if is_active_job and positions:
        emp_4b_pos = normalize_tr(profile.get("employment_4b_status") or "")
        if is_4b and emp_4b_pos == "resigned_lt_1y":
            add_fail(
                "G7",
                "4/B Bekleme Süresi",
                "657/4-B sözleşmesini 1 yıldan kısa süre önce fesheden adaylar yeni 4/B kadrolarına başvuramaz",
                "ban_4b",
            )
        job_hard_failed = any(c["state"] == "FAIL" for c in checks)
        return _evaluate_position_rows(
            req_v2=req_v2,
            positions=positions,
            base_checks=checks,
            base_blockers=blockers,
            base_blocker_cat=first_blocker_category,
            job_hard_failed=job_hard_failed,
            rec_city_display=rec_city_display,
            profile=profile,
            eff_edu=eff_edu,
            acad_level=acad_level,
            kpss_status=kpss_status,
            user_dept_codes=user_dept_codes,
            user_dept_phrases=dept_phrases,
            user_cert_codes=user_cert_codes,
            user_yds_num=yds_num,
            user_age=user_age,
            user_gender=user_gender,
            city_matched=city_matched,
            quota_val=quota_val,
            job_is_kpss_free=job_is_kpss_free,
            codes_list=codes_list,
            code_by_id=c_by_id,
            action_guides=guides_map,
            job_date_verified=job_date_verified,
            job_exam_date_iso=job_exam_date_iso,
        )

    # --- G3: Öğrenim Düzeyi ---
    is_kpss_free = track == "ISKUR_4D_KURA" or all(
        ((score_by_edu.get(e) or {}).get("score_type") in ("KPSS_SIZ", "ALES_YOK", "TUS_DUS"))
        or bool((score_by_edu.get(e) or {}).get("is_kpss_free"))
        for e in edu_allowed
    )
    edu_ok = eff_edu in edu_allowed
    if not edu_ok and is_kpss_free and track == "ISKUR_4D_KURA":
        if "ilkogretim" in edu_allowed or ("ortaogretim" in edu_allowed and eff_edu in ("onlisans", "lisans")):
            edu_ok = True

    if edu_ok:
        add_pass("G3", "Öğrenim Düzeyi", f"Tamamlanan öğrenim düzeyiniz ({eff_edu}) ilan şartıyla uyumlu")
    else:
        add_fail("G3", "Öğrenim Düzeyi", f"Öğrenim düzeyi uyumsuz (gerekli: {', '.join(edu_allowed)}, sizin: {eff_edu})", "education")

    # --- G4: Bölüm / Nitelik Kodu (eğitim düzeyine göre) ---
    generic_code = GENERIC_EDU_CODE.get(eff_edu)
    rec_depts = dept_by_edu.get(eff_edu)
    if rec_depts is None:
        # İŞKUR kura kaydında üst öğrenimle başvuruluyorsa ortaöğretim/genel kabul
        rec_depts = [] if is_kpss_free else (dept_by_edu.get(edu_allowed[0], []) if edu_allowed else [])

    specific_depts = [c for c in rec_depts if c not in ("2001", "3001", "4001")]
    has_generic = (not rec_depts) or any(c in ("2001", "3001", "4001") for c in rec_depts)

    specific_dept_matched = False
    if specific_depts:
        common = [c for c in specific_depts if c in user_dept_codes]
        if common:
            specific_dept_matched = True
            add_pass("G4", "Bölüm Kodu", f"Bölümünüz {','.join(common)} nitelik koduyla birebir uyuşuyor")
            reasons.append(f"Bölümünüz {','.join(common)} nitelik koduyla birebir uyuşuyor")
        elif has_generic and (not generic_code or generic_code in user_dept_codes):
            add_pass("G4", "Bölüm Kodu", f"Genel mezuniyet ({generic_code or eff_edu}) kapsamında başvuru hakkı mevcut")
            reasons.append(f"Genel mezuniyet ({generic_code or eff_edu}) ile başvuru hakkı mevcut")
        else:
            add_fail("G4", "Bölüm Kodu", f"Bölüm nitelik kodu uyuşmuyor (aranan: {','.join(specific_depts[:4])})", "department")
    else:
        add_pass("G4", "Bölüm Kodu", f"Genel mezuniyet ({generic_code or eff_edu}) kapsamında açık")
        if generic_code:
            reasons.append(f"Tüm {eff_edu} mezunları ({generic_code}) kapsamında uygun")

    # --- G5: KPSS Durumu, Puan Türü & Yasal Baraj / Geçmiş Taban ---
    edu_score_cfg = score_by_edu.get(eff_edu) or (score_by_edu.get(edu_allowed[0]) if edu_allowed else {}) or {}
    rec_score_type = edu_score_cfg.get("score_type") or ("KPSS_SIZ" if is_kpss_free else EDU_TO_SCORE_TYPE.get(eff_edu, "P3"))
    rec_min_score = edu_score_cfg.get("min_baraj")
    if rec_min_score is None:
        rec_min_score = edu_score_cfg.get("min_score")
    score_delta: Optional[float] = None

    if track == "OZEL_SINAV" or rec_score_type == "OZEL_SINAV":
        add_warn("G5", "Özel Yarışma Sınavı", "KPSS B puanı yerine ÖSYM / kurum özel yarışma sınavı puanı ile alım yapılır")
        reasons.append("Özel yarışma sınavı (KPSS B puanı yerine kendi sınavı geçerlidir)")
    elif is_kpss_free or rec_score_type in ("KPSS_SIZ", "ALES_YOK", "TUS_DUS"):
        add_pass("G5", "KPSS Şartı", "KPSS B puanı gerektirmez (Kura / Doğrudan / Özel Sınav)")
        reasons.append("KPSS puanı gerektirmez (KPSS'siz / Kura / Doğrudan)")
    else:
        is_ekpss_track = (track == "EKPSS") or (rec_score_type == "EKPSS")
        is_kpss_a_track = track == "KPSS_A_KARIYER" or rec_score_type == "KPSS_A"
        ekpss_st = _compute_ekpss_status(profile, ref_date=kpss_status.get("ref_date")) if is_ekpss_track else None
        kpss_a_num = _get_kpss_a_score(profile) if is_kpss_a_track else None

        if ekpss_st is not None:
            u_score = ekpss_st["user_score"]
            if ekpss_st["code"] == "EXPIRED":
                add_fail("G5", "EKPSS Geçerliliği", "EKPSS puanınızın 4 yıllık geçerlilik süresi dolmuştur", "kpss_expired")
            elif rec_min_score is not None and rec_min_score > 0:
                score_delta = _round2(u_score - float(rec_min_score))
                if u_score < float(rec_min_score):
                    add_fail("G5", "EKPSS Barajı", f"EKPSS puanınız ({u_score:.2f}) tabanın ({float(rec_min_score):.0f}) altında", "kpss_score")
                else:
                    add_pass("G5", "EKPSS Puanı", f"EKPSS puanınız tabanın +{score_delta:.2f} puan üzerinde")
                    reasons.append(f"EKPSS puanı tabanın +{score_delta:.2f} puan üzerinde")
            else:
                add_pass("G5", "EKPSS Puanı", f"Geçerli EKPSS (4 yıl): {u_score:.2f} puan mevcut")
                reasons.append(f"Geçerli EKPSS (4 yıl): {u_score:.2f} puan mevcut")
        elif is_kpss_a_track and kpss_a_num is not None:
            u_score = kpss_a_num
            if kpss_status.get("code") == "EXPIRED":
                add_fail("G5", "KPSS Geçerliliği", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur", "kpss_expired")
            elif rec_min_score is not None and rec_min_score > 0:
                score_delta = _round2(u_score - float(rec_min_score))
                if u_score < float(rec_min_score):
                    add_fail("G5", "KPSS A Barajı", f"KPSS A alan puanınız ({u_score:.2f}) yasal barajın ({float(rec_min_score):.0f}) altında", "kpss_score")
                else:
                    add_pass("G5", "KPSS A Alan Puanı", f"KPSS A alan puanınız barajın +{score_delta:.2f} puan üzerinde")
                    reasons.append(f"KPSS A alan puanı barajın +{score_delta:.2f} puan üzerinde")
            else:
                add_pass("G5", "KPSS A Alan Puanı", f"Geçerli KPSS A alan puanı: {u_score:.2f}")
                reasons.append(f"Geçerli KPSS A alan puanı: {u_score:.2f}")
        else:
            u_score = kpss_status.get("user_score")
            k_code = kpss_status.get("code")
            if k_code == "EXPIRED":
                add_fail("G5", "KPSS Geçerliliği", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur", "kpss_expired")
            elif k_code == "MISSING" or u_score is None:
                add_fail("G5", "KPSS Puanı", f"Geçerli {rec_score_type} KPSS puanı girilmemiş", "kpss_score")
            elif rec_score_type in ("P3", "P93", "P94") and rec_score_type != kpss_status.get("score_type"):
                add_fail("G5", "KPSS Puan Türü", f"İlan {rec_score_type} puanı istiyor; profiliniz {kpss_status.get('score_type')}", "kpss_score")
            else:
                if rec_min_score is not None and rec_min_score > 0:
                    score_delta = _round2(u_score - float(rec_min_score))
                    if is_active_job:
                        # Aktif ilanlarda yasal baraj KESİNDİR — baraj altı ASLA geçemez!
                        if u_score < float(rec_min_score):
                            add_fail(
                                "G5",
                                "KPSS Barajı",
                                f"KPSS puanınız ({u_score:.2f}) yasal barajın ({float(rec_min_score):.0f}) altında",
                                "kpss_score",
                            )
                        elif is_kpss_a_track:
                            add_warn(
                                "G5",
                                "KPSS A Puan Türü",
                                f"İlan KPSS A (P4/P14/P48 vb.) + kurum sınavı ister; P3 puanınız ({u_score:.2f}) ön referans alınmıştır",
                            )
                            reasons.append(f"KPSS A kariyer sınavı (P3 ön referans: +{score_delta:.2f})")
                        elif k_code in ("EXPIRING_SOON", "ASSUMED_VALID_NO_DATE"):
                            add_warn("G5", "KPSS Barajı", f"Barajı geçiyorsunuz (+{score_delta:.2f}); {kpss_status['label']}")
                            reasons.append(f"KPSS puanınız yasal barajın +{score_delta:.2f} puan üzerinde")
                        else:
                            add_pass("G5", "KPSS Barajı", f"KPSS puanınız yasal barajın +{score_delta:.2f} puan üzerinde")
                            reasons.append(f"KPSS puanınız yasal barajın +{score_delta:.2f} puan üzerinde")
                    else:
                        # Geçmiş ÖSYM yerleştirmelerinde -3.5 puanlık istatistiksel WARN bandı
                        if score_delta < SCORING_WEIGHTS_V2["historical_warn_floor"]:
                            add_fail(
                                "G5",
                                "Geçmiş Taban Puan",
                                f"Puanınız geçmiş tabanın ({float(rec_min_score):.2f}) {abs(score_delta):.2f} puan altında",
                                "kpss_score",
                            )
                        elif score_delta < 0:
                            add_warn("G5", "Geçmiş Taban Puan", f"Puanınız geçmiş tabana çok yakın ({score_delta:.2f} puan fark)")
                            reasons.append(f"KPSS puanınız geçmiş tabana çok yakın ({score_delta:.2f} puan fark)")
                        else:
                            add_pass("G5", "Geçmiş Taban Puan", f"KPSS puanınız geçmiş tabanın +{score_delta:.2f} puan üzerinde")
                            reasons.append(f"KPSS puanınız geçmiş tabanın +{score_delta:.2f} puan üzerinde")
                else:
                    if is_kpss_a_track:
                        add_warn("G5", "KPSS A Puan Türü", f"İlan KPSS A puan türü + kurum sınavı ister; P3 puanınız ({u_score:.2f}) ön referans alınmıştır")
                    elif k_code == "ASSUMED_VALID_NO_DATE":
                        add_warn("G5", "KPSS Puanı", f"Geçerli varsayılan {rec_score_type}: {u_score:.2f} (sınav tarihi eksik)")
                    elif k_code == "EXPIRING_SOON":
                        add_warn("G5", "KPSS Puanı", f"Süresi yakında dolacak {rec_score_type}: {u_score:.2f}")
                    else:
                        add_pass("G5", "KPSS Puanı", f"Geçerli {rec_score_type}: {u_score:.2f} puan mevcut")
                    reasons.append(f"Geçerli {rec_score_type}: {u_score:.2f} puan mevcut")

    # --- G6: Yaş & Cinsiyet ---
    max_age = age_rule.get("max_age")
    min_age = age_rule.get("min_age")
    g6_failed = False
    if max_age and user_age is not None and user_age > max_age:
        add_fail("G6", "Yaş Şartı", f"{max_age} yaş sınırı aşılmış (yaşınız: {user_age})", "age")
        g6_failed = True
    elif min_age and user_age is not None and user_age < min_age:
        add_fail("G6", "Yaş Şartı", f"En az {min_age} yaş şartı sağlanmıyor (yaşınız: {user_age})", "age")
        g6_failed = True

    if req_gender in ("erkek", "kadin"):
        if user_gender in ("erkek", "kadin") and user_gender != req_gender:
            req_g_lbl = "Erkek" if req_gender == "erkek" else "Kadın"
            add_fail("G6", "Cinsiyet Şartı", f"İlan yalnızca {req_g_lbl} adaylara açıktır", "gender")
            g6_failed = True
        elif user_gender not in ("erkek", "kadin"):
            req_g_lbl = "Erkek" if req_gender == "erkek" else "Kadın"
            add_warn("G6", "Cinsiyet Şartı", f"İlanda {req_g_lbl} şartı bulunuyor; profilinizde cinsiyet belirtilmedi")

    if not g6_failed and not any(c["gate"] == "G6" for c in checks):
        add_pass("G6", "Yaş & Cinsiyet", "Yaş ve cinsiyet şartlarıyla uyumlu")

    # --- G7: 4/B 1 Yıllık İstifa Yasağı ---
    emp_4b = normalize_tr(profile.get("employment_4b_status") or "")
    if is_4b and emp_4b == "resigned_lt_1y":
        add_fail(
            "G7",
            "4/B Bekleme Süresi",
            "657/4-B sözleşmesini 1 yıldan kısa süre önce fesheden adaylar yeni 4/B kadrolarına başvuramaz",
            "ban_4b",
        )
    else:
        add_pass("G7", "4/B Durumu", "4/B sözleşmeli fesih engeli bulunmuyor")

    # v4.2 Fallback kişisel şartlar (positions[] yoksa req_v2.personal_conditions / kpss_years)
    fb_warnings: List[str] = []
    if is_active_job:
        pc_fb = req_v2.get("personal_conditions") if isinstance(req_v2.get("personal_conditions"), dict) else {}
        fb_ky = sorted({
            int(y) for y in (pc_fb.get("kpss_years") or req_v2.get("kpss_years") or [])
            if isinstance(y, (int, float)) and 2022 <= int(y) <= 2027
        })
        if pc_fb or fb_ky:
            fb_ref_iso = _today_tsi(kpss_status.get("ref_date")).isoformat()
            fb_check_ky = (not is_kpss_free) and (track != "OZEL_SINAV") and (track != "EKPSS") and (rec_score_type not in ("KPSS_SIZ", "ALES_YOK", "TUS_DUS", "EKPSS"))
            fb_exp_raw = _parse_optional_nonneg_float(pc_fb.get("min_experience_years"))
            if fb_exp_raw is not None and not (1.0 <= fb_exp_raw <= 20.0):
                fb_exp_raw = None
            fb_fails, fb_warns, fb_wchecks = _eval_personal_conditions(
                label_prefix="İlan",
                min_birth_date=_parse_birth_date_iso(pc_fb.get("min_birth_date")),
                max_birth_date=_parse_birth_date_iso(pc_fb.get("max_birth_date")),
                max_age=None if max_age else _parse_optional_int_range(pc_fb.get("max_age"), 18, 65),
                age_basis=str(pc_fb.get("age_basis") or "").strip() or None,
                height_min_male_cm=_parse_optional_int_range(pc_fb.get("height_min_male_cm"), 150, 210),
                height_min_female_cm=_parse_optional_int_range(pc_fb.get("height_min_female_cm"), 140, 200),
                weight_tolerance_kg=_parse_optional_int_range(pc_fb.get("weight_tolerance_kg"), 5, 25),
                min_experience_years=fb_exp_raw,
                kpss_years=fb_ky,
                requires_military_completed=False,
                residence_city=_normalize_city_name(pc_fb.get("residence_city")) if pc_fb.get("residence_city") else None,
                check_kpss_year=fb_check_ky,
                profile=profile,
                user_age=user_age,
                user_gender=user_gender,
                ref_date_iso=fb_ref_iso,
                exam_date_iso=job_exam_date_iso,
                row_gender=req_gender if req_gender in ("erkek", "kadin") else None,
            )
            fb_gate_map = {
                "age": ("G6", "Yaş Şartı"),
                "height_weight": ("G6", "Boy & Kilo Şartı"),
                "military": ("G6", "Askerlik Şartı"),
                "residence": ("G2", "İkamet Şartı"),
                "kpss_year": ("G5", "KPSS Sınav Yılı"),
                "experience": ("G8", "Mesleki Tecrübe"),
            }
            for f_cat, f_msg in fb_fails:
                fg, fl = fb_gate_map.get(f_cat, ("G6", "Kişisel Şart"))
                add_fail(fg, fl, f_msg, f_cat)
            fb_warnings.extend(fb_warns)
            for wg, wl, wd in fb_wchecks:
                add_warn(wg, wl, wd)
        if job_date_verified is False:
            d_note_fb = "Başvuru tarihleri resmî PDF'den doğrulanamadı; kılavuzdan son günü teyit edin."
            if d_note_fb not in fb_warnings:
                fb_warnings.append(d_note_fb)

    # G1–G7 arasında herhangi bir FAIL varsa doğrudan ELIMINATED (ASLA NEAR_MISS olamaz!)
    hard_g1_g7_failed = any(c["state"] == "FAIL" for c in checks)

    # --- G8: Kazanılabilir Sertifikalar (6xxx) & YDS (71xx) ---
    missing_certs: List[str] = []
    missing_dil: Optional[str] = None
    has_6225_exemption = bool(profile.get("has_6225_transcript_exemption")) or bool(
        user_dept_codes.intersection(_CERT_6225_EXEMPT_SET)
    )

    for cert_item in certs_required:
        cc = cert_item["code"] if isinstance(cert_item, dict) else str(cert_item)
        if cc in user_cert_codes:
            continue
        if cc == "6225" and has_6225_exemption:
            reasons.append("6225 Bilgisayar şartı bilişim bölümü / transkript muafiyeti ile karşılandı")
            continue
        if cc not in missing_certs:
            missing_certs.append(cc)

    req_yds_level = yds_req.get("min_level") if yds_req.get("required") else None
    if req_yds_level:
        if YDS_LEVEL_ORDER.get(user_yds_level, 0) < YDS_LEVEL_ORDER.get(req_yds_level, 0):
            missing_dil = req_yds_level

    gap_count = len(missing_certs) + (1 if missing_dil else 0)
    if gap_count == 0:
        add_pass("G8", "Belge & Yabancı Dil", "İstenen sertifika ve yabancı dil şartları eksiksiz")
    else:
        gap_parts: List[str] = []
        if missing_certs:
            gap_parts.append(f"Eksik belge: {', '.join(missing_certs)}")
        if missing_dil:
            gap_parts.append(f"Eksik dil: YDS {missing_dil} düzeyi")
        add_fail(
            "G8",
            "Belge & Yabancı Dil",
            " / ".join(gap_parts),
            "certs" if missing_certs else "yds",
        )

    if city_matched:
        reasons.append(f"Tercih ettiğiniz şehir ({rec_city_display}) ile uyumlu")

    # v3.0 Rejim, Kanal, Özel Şartlar & Piyasa Taban Puan Konumu
    is_kura_mode = (track == "ISKUR_4D_KURA") or (track != "OZEL_SINAV" and (is_kpss_free or rec_score_type == "KPSS_SIZ"))
    employment_regime = req_v2.get("employment_regime") or _resolve_employment_regime(track, is_4b, "")
    application_channel = req_v2.get("application_channel") or ("iskur" if track == "ISKUR_4D_KURA" else ("osym_ais" if track == "OZEL_SINAV" else "kurum_web"))
    special_conditions = list(req_v2.get("special_conditions") or [])
    market_role_key = req_v2.get("market_role_key")
    if market_role_key is None and track in ("KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375", "KPSS_A_KARIYER"):
        market_role_key = _resolve_market_role_key(track, "", bool(specific_depts))

    estimated_cutoff, market_band = _compute_market_position(
        is_active_job=is_active_job,
        confidence=confidence,
        track=track,
        is_kura_mode=is_kura_mode,
        rec_min_score=rec_min_score,
        market_role_key=market_role_key,
        user_score=kpss_status.get("user_score"),
    )

    empty_pos_meta = {
        "pdf_verified": pdf_verified,
        "pdf_summary": pdf_summary,
        "verification_level": "GUIDE_REQUIRED",
        "manual_verify_items": fb_warnings,
        "matched_positions": [],
        "near_miss_positions": [],
        "rejected_positions": [],
        "all_positions": [],
    }

    # 1. G1–G7'den herhangi biri başarısızsa -> ELIMINATED
    if hard_g1_g7_failed:
        return {
            "bucket": "ELIMINATED",
            "eligible": False,
            "near_miss": False,
            "needs_guide_verification": False,
            "score": 0,
            "potential_score": 0,
            "score_delta": score_delta,
            "score_breakdown": {},
            "band": "Uygun Değil",
            "probability": "Uygun Değil",
            "estimated_cutoff": estimated_cutoff,
            "market_band": market_band,
            "employment_regime": employment_regime,
            "application_channel": application_channel,
            "special_conditions": special_conditions,
            "checks": checks,
            "reasons": [],
            "blockers": blockers,
            "primary_blocker": blockers[0] if blockers else None,
            "blocker_category": first_blocker_category,
            "missing_certs": missing_certs,
            "missing_dil": missing_dil,
            "city_matched": city_matched,
            **{**empty_pos_meta, "manual_verify_items": []},
        }

    # 2. Altın Sıfır-Halüsinasyon Dürüstlük Kapısı + Opak Resmi Gazete -> VERIFY_GUIDE (max 55 skor)
    has_explicit_wildcard = any(c in ("2001", "3001", "4001") for c in (rec_depts or []))
    needs_unverified_guide = (
        is_active_job
        and (not pdf_verified)
        and (len(positions) == 0)
        and (track in ("KPSS_B_MERKEZI", "KPSS_B_4B"))
        and (not specific_depts)
        and (not has_explicit_wildcard)
    )
    if is_active_job and (confidence == "low" or needs_unverified_guide):
        vg_score = SCORING_WEIGHTS_V2["verify_guide_base"]
        c_bonus = 8 if city_matched else (4 if is_nationwide else 0)
        vg_score = min(SCORING_WEIGHTS_V2["verify_guide_cap"], vg_score + c_bonus)
        vg_note = (
            "Resmî PDF nitelik tablosu henüz ayrıştırılamadı; bölüm ve özel şartlar için ilan kılavuzunu incelemeniz gerekir."
            if needs_unverified_guide
            else "İlan başlığında kadro/bölüm ayrıntısı yer almıyor; resmi PDF kılavuz incelenmelidir"
        )
        add_warn("G4", "Kılavuz Doğrulaması", vg_note)
        return {
            "bucket": "VERIFY_GUIDE",
            "eligible": False,
            "near_miss": False,
            "needs_guide_verification": True,
            "score": vg_score,
            "potential_score": vg_score,
            "score_delta": score_delta,
            "score_breakdown": {
                "base": SCORING_WEIGHTS_V2["verify_guide_base"],
                "city_bonus": c_bonus,
                "cap": SCORING_WEIGHTS_V2["verify_guide_cap"],
            },
            "band": "Kılavuz İncelenmeli",
            "probability": "Kılavuz İncelenmeli",
            "estimated_cutoff": None,
            "market_band": "Kılavuzda",
            "employment_regime": employment_regime,
            "application_channel": application_channel,
            "special_conditions": special_conditions,
            "checks": checks,
            "reasons": [
                vg_note
                if needs_unverified_guide
                else "Resmi kurum duyurusu — kadro ve nitelik kodları için resmi kılavuz PDF incelenmelidir"
            ],
            "blockers": [],
            "primary_blocker": None,
            "blocker_category": None,
            "missing_certs": missing_certs,
            "missing_dil": missing_dil,
            "city_matched": city_matched,
            **empty_pos_meta,
        }

    # 3. Monotonik Toplamsal Potansiyel Skor (0–100) + Kulvar Tavanları
    w = SCORING_WEIGHTS_V2
    potential_score, score_breakdown, band, prob = _compute_score_and_band(
        is_active_job=is_active_job,
        track=track,
        confidence=confidence,
        is_kura_mode=is_kura_mode,
        is_pilot=bool(req_v2.get("is_pilot")),
        has_interview=bool(req_v2.get("has_interview")),
        specific_dept_matched=specific_dept_matched,
        score_delta=score_delta,
        user_score=kpss_status.get("user_score"),
        city_matched=city_matched,
        is_nationwide=is_nationwide,
        has_certs=bool(certs_required),
        gap_count=gap_count,
        quota_val=quota_val,
    )

    # 4. G8 tamamsa -> ELIGIBLE
    if gap_count == 0:
        return {
            "bucket": "ELIGIBLE",
            "eligible": True,
            "near_miss": False,
            "needs_guide_verification": False,
            "score": potential_score,
            "potential_score": potential_score,
            "score_delta": score_delta,
            "score_breakdown": score_breakdown,
            "band": band,
            "probability": prob,
            "estimated_cutoff": estimated_cutoff,
            "market_band": market_band,
            "employment_regime": employment_regime,
            "application_channel": application_channel,
            "special_conditions": special_conditions,
            "checks": checks,
            "reasons": reasons,
            "blockers": [],
            "primary_blocker": None,
            "blocker_category": None,
            "missing_certs": [],
            "missing_dil": None,
            "city_matched": city_matched,
            **empty_pos_meta,
        }

    # 5. G1–G7 PASS + 1 <= gap_count <= 2 -> NEAR_MISS (Kıl Payı)
    if 1 <= gap_count <= 2 and (score_delta is None or score_delta >= -1.0):
        raw_nm = max(10, potential_score - w["near_miss_gap_penalty"] * gap_count)
        nm_score = max(5, min(potential_score - 1, raw_nm))
        return {
            "bucket": "NEAR_MISS",
            "eligible": False,
            "near_miss": True,
            "needs_guide_verification": False,
            "score": nm_score,
            "potential_score": potential_score,
            "score_delta": score_delta,
            "score_breakdown": score_breakdown,
            "band": "Kıl Payı",
            "probability": "Kıl Payı",
            "estimated_cutoff": estimated_cutoff,
            "market_band": market_band,
            "employment_regime": employment_regime,
            "application_channel": application_channel,
            "special_conditions": special_conditions,
            "checks": checks,
            "reasons": reasons,
            "blockers": blockers,
            "primary_blocker": blockers[0] if blockers else None,
            "blocker_category": first_blocker_category,
            "missing_certs": missing_certs,
            "missing_dil": missing_dil,
            "city_matched": city_matched,
            **empty_pos_meta,
        }

    # 6. 3+ belge/dil eksiği -> ELIMINATED
    return {
        "bucket": "ELIMINATED",
        "eligible": False,
        "near_miss": False,
        "needs_guide_verification": False,
        "score": 0,
        "potential_score": potential_score,
        "score_delta": score_delta,
        "score_breakdown": score_breakdown,
        "band": "Uygun Değil",
        "probability": "Uygun Değil",
        "estimated_cutoff": estimated_cutoff,
        "market_band": market_band,
        "employment_regime": employment_regime,
        "application_channel": application_channel,
        "special_conditions": special_conditions,
        "checks": checks,
        "reasons": [],
        "blockers": blockers,
        "primary_blocker": blockers[0] if blockers else None,
        "blocker_category": first_blocker_category,
        "missing_certs": missing_certs,
        "missing_dil": missing_dil,
        "city_matched": city_matched,
        **{**empty_pos_meta, "manual_verify_items": []},
    }


def _build_historical_req_v2(hp: Dict[str, Any]) -> Dict[str, Any]:
    edus = hp.get("education_levels") or [hp.get("education_level") or "lisans"]
    st = hp.get("score_type") or "P3"
    is_kura = st == "KPSS_SIZ" or hp.get("placement_type") == "iskur_kura"
    track = "ISKUR_4D_KURA" if is_kura else ("KPSS_B_4B" if hp.get("placement_type") == "aciktan_4b" else "KPSS_B_MERKEZI")
    score_by_edu: Dict[str, Dict[str, Any]] = {}
    dept_by_edu: Dict[str, List[str]] = {}
    all_depts = hp.get("required_dept_codes") or []

    for e in edus:
        score_by_edu[e] = {
            "score_type": "KPSS_SIZ" if is_kura else EDU_TO_SCORE_TYPE.get(e, st),
            "min_baraj": None if is_kura else hp.get("min_score"),
        }
        prefix = "2" if e == "ortaogretim" else ("3" if e == "onlisans" else ("4" if e == "lisans" else ""))
        lvl_depts = [c for c in all_depts if prefix and str(c).startswith(prefix)]
        dept_by_edu[e] = lvl_depts if lvl_depts else ([] if is_kura else list(all_depts))

    certs_required = []
    for cc in (hp.get("required_cert_codes") or []):
        if cc == "6225":
            certs_required.append({"code": "6225", "optional_by_transcript": True, "exempt_dept_codes": list(CERT_6225_EXEMPT_DEPT_CODES)})
        else:
            certs_required.append({"code": cc, "optional_by_transcript": False, "exempt_dept_codes": []})

    min_yds = hp.get("min_yds_level")
    cities, is_nw = extract_cities_from_texts(hp.get("city") or "", hp.get("institution") or "", hp.get("title") or "")
    inst_norm = normalize_tr(hp.get("institution") or "")
    role_text = normalize_tr(f"{hp.get('title') or ''} {hp.get('notes') or ''}")
    has_interview = track == "KPSS_B_4B"
    employment_regime = _resolve_employment_regime(track, track == "KPSS_B_4B", inst_norm)
    ptype = hp.get("placement_type") or ""
    if ptype == "merkezi":
        application_channel = "osym_ais"
    elif is_kura or ptype == "iskur_kura":
        application_channel = "iskur"
    else:
        application_channel = _resolve_application_channel(track, False, "", "", inst_norm, role_text)
    special_conditions = _extract_special_conditions(track, role_text, has_interview)
    has_spec = any(c not in ("2001", "3001", "4001") for c in all_depts)
    market_role_key = _resolve_market_role_key(track, role_text, has_spec)

    return {
        "track": track,
        "institution_sector": "devlet",
        "confidence": "high",
        "is_non_recruitment": False,
        "is_tus_dus": False,
        "is_pilot": False,
        "employment_regime": employment_regime,
        "application_channel": application_channel,
        "special_conditions": special_conditions,
        "market_role_key": market_role_key,
        "education_allowed": edus,
        "score_by_edu": score_by_edu,
        "dept_by_edu": dept_by_edu,
        "certs_required": certs_required,
        "yds": {"required": bool(min_yds), "min_level": min_yds, "min_score": YDS_CODE_TO_SCORE.get(YDS_LEVEL_TO_CODE.get(min_yds or "", ""), None)},
        "age_rule": {"max_age": hp.get("max_age"), "min_age": None, "basis": "jan1"},
        "gender": None,
        "is_4b": track == "KPSS_B_4B",
        "has_interview": has_interview,
        "cities": cities,
        "is_nationwide": is_nw,
    }


def _resolve_user_dept_codes(profile: Dict[str, Any], eff_edu: str, osym_codes: List[Dict[str, Any]]) -> Set[str]:
    """
    Explicit dept_osym_codes + map_text_to_osym_codes(department_text) her zaman BİRLEŞTİRİLİR
    (stale '4001' asla yazılan department_text'i gizleyemez!).
    Ayrıca tamamlanan öğrenim düzeyiyle uyumsuz kodlar temizlenir.
    """
    code_by_id = {c["code"]: c for c in osym_codes}
    depts: Set[str] = set()

    for raw_c in (profile.get("dept_osym_codes") or []):
        c = str(raw_c).strip()
        if not c:
            continue
        info = code_by_id.get(c)
        if info and info.get("category") == "mezuniyet":
            if info.get("education_level") in ("tum", eff_edu):
                depts.add(c)
        elif eff_edu == "ortaogretim" and c.startswith("2"):
            depts.add(c)
        elif eff_edu == "onlisans" and c.startswith("3"):
            depts.add(c)
        elif eff_edu == "lisans" and c.startswith("4"):
            depts.add(c)

    if profile.get("department_text"):
        for c in map_text_to_osym_codes(profile["department_text"], eff_edu, "mezuniyet", osym_codes):
            depts.add(c)

    if eff_edu in GENERIC_EDU_CODE:
        depts.add(GENERIC_EDU_CODE[eff_edu])

    return depts


def _resolve_user_cert_codes(profile: Dict[str, Any], osym_codes: List[Dict[str, Any]]) -> Set[str]:
    certs: Set[str] = {str(c).strip() for c in (profile.get("cert_osym_codes") or []) if str(c).strip()}
    if profile.get("certificates_text"):
        for c in map_text_to_osym_codes(profile["certificates_text"], None, "sertifika", osym_codes):
            certs.add(c)
    return expand_cert_implications(certs)


_ELIM_PRIORITY: Dict[str, int] = {
    "certs": 1,
    "yds": 2,
    "experience": 3,
    "kpss_score": 4,
    "kpss_year": 5,
    "kpss_expired": 6,
    "height_weight": 7,
    "age": 8,
    "gender": 9,
    "military": 10,
    "residence": 11,
    "city": 12,
    "ban_4b": 13,
    "department": 14,
    "education": 15,
    "track": 16,
    "status": 17,
}


def _attach_near_miss_coaching(
    near_miss_jobs: List[Dict[str, Any]],
    code_by_id: Dict[str, Dict[str, Any]],
    action_guides: Dict[str, Any],
) -> None:
    """Her NEAR_MISS kaydına 'Yetişir mi?' eylem koçluğu (coaching) ekler."""
    active_nm_req_sets: List[Set[str]] = []
    for nm in near_miss_jobs:
        if nm.get("source_kind") == "active_job":
            rs = set(nm.get("missing_certs") or [])
            if nm.get("missing_dil"):
                rs.add(YDS_LEVEL_TO_CODE.get(nm["missing_dil"], "7101"))
            active_nm_req_sets.append(rs)

    for nm in near_miss_jobs:
        req_codes: List[str] = list(nm.get("missing_certs") or [])
        md = nm.get("missing_dil")
        if md:
            dcode = YDS_LEVEL_TO_CODE.get(md, "7101")
            if dcode not in req_codes:
                req_codes.append(dcode)

        guides: List[Dict[str, Any]] = []
        short_names: List[str] = []
        for code in req_codes:
            info = code_by_id.get(code) or {}
            g = action_guides.get(code) if isinstance(action_guides, dict) else None
            name = info.get("title") or (f"YDS / YÖKDİL {md} Düzeyi" if str(code).startswith("71") and md else f"ÖSYM {code} Belgesi")
            short_names.append(CERT_SHORT_LABELS.get(code) or name)
            if isinstance(g, dict):
                guides.append({
                    "code": code,
                    "name": name,
                    "weeks": int(g.get("weeks") or info.get("acquire_time_weeks") or 4),
                    "cost_band": g.get("cost_band") or "Kuruma göre değişir",
                    "authority": g.get("authority") or info.get("acquire_source") or "Yetkili Kurum",
                    "steps": list(g.get("steps") or []),
                    "tip": g.get("tip") or "",
                })
            else:
                guides.append({
                    "code": code,
                    "name": name,
                    "weeks": int(info.get("acquire_time_weeks") or (12 if str(code).startswith("71") else 4)),
                    "cost_band": "Kuruma göre değişir",
                    "authority": info.get("acquire_source") or "Yetkili Kurum / MEB / ÖSYM",
                    "steps": [
                        f"Resmî ilan kılavuzundaki {code} nitelik kodu koşullarını kontrol edin.",
                        f"{info.get('acquire_source') or 'Yetkili kurum'} üzerinden başvuru/eğitim takvimini inceleyip barkodlu belgenizi e-Devlet'e işletin.",
                    ],
                    "tip": info.get("description") or "Belge son başvuru tarihinden önce resmen tescillenmiş olmalıdır.",
                })

        acquire_weeks = max([g["weeks"] for g in guides]) if guides else 4
        days_left: Optional[int] = nm.get("days_to_end") if nm.get("source_kind") == "active_job" else None
        req_set = set(req_codes)
        unlock_90d_count = sum(1 for rs in active_nm_req_sets if rs.intersection(req_set))
        req_label = " + ".join(short_names) if short_names else "eksik belge"

        if days_left is None:
            can_make_deadline: Optional[bool] = None
            urgency_badge = "📋 Süre belirsiz — hızlı başla"
            headline = f"{req_label} (~{acquire_weeks} hafta) ile bu kadro grubuna hazır olun"
            advice = (
                f"Başvuru kapanış tarihi kesinleşmemiş/dönemsel olan bu kadro için ortalama {acquire_weeks} haftalık "
                f"{req_label} sürecine şimdiden başlamanız, yeni ilan açıldığında doğrudan başvurmanızı sağlar."
            )
        elif days_left >= acquire_weeks * 7:
            can_make_deadline = True
            urgency_badge = "⏳ Bu ilana yetişebilir"
            headline = f"{req_label} (~{acquire_weeks} hafta) — son başvuruya {days_left} gün var, yetişebilir!"
            advice = (
                f"Tüm ana şartları sağlıyorsunuz; yalnızca {req_label} eksik. Süreç ortalama {acquire_weeks} hafta "
                f"sürdüğü için hemen başlarsanız bu ilana yetişme şansınız var ve toplam {unlock_90d_count} aktif kıl payı ilan sizin için açılır."
            )
        else:
            can_make_deadline = False
            urgency_badge = "🎯 Sonraki alıma hazırlık"
            headline = f"Bu ilana ({days_left} gün) yetişmez — ama {req_label} sonraki alımların kilidini açar"
            advice = (
                f"{req_label} edinme süresi ortalama {acquire_weeks} hafta ({acquire_weeks * 7} gün) olduğundan {days_left} gün kalan bu ilana "
                f"yetişmesi gerçekçi değildir. Ancak şimdi sürece başlarsanız önümüzdeki 90 günde açılacak benzer ilanlarda ve mevcut {unlock_90d_count} aktif kıl payı ilanda doğrudan aday olursunuz."
            )

        nm["coaching"] = {
            "can_make_deadline": can_make_deadline,
            "days_left": days_left,
            "acquire_weeks": acquire_weeks,
            "urgency_badge": urgency_badge,
            "unlock_90d_count": unlock_90d_count,
            "headline": headline,
            "advice": advice,
            "guides": guides,
        }


def build_profile_coaching(
    *,
    profile: Dict[str, Any],
    eff_edu: str,
    score_type: str,
    user_score: Optional[float],
    kpss_status: Dict[str, Any],
    dept_codes: Set[str],
    user_yds_num: Optional[float],
    user_yds_level: str,
    active_matches: List[Dict[str, Any]],
    near_miss_jobs: List[Dict[str, Any]],
    verify_guide_jobs: List[Dict[str, Any]],
    cert_impact: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Dürüst, veriye dayalı profil bazlı kariyer koçluğu üretir (v4.0)."""
    edu_lbl = EDU_LABELS.get(eff_edu, eff_edu)
    generic_code = GENERIC_EDU_CODE.get(eff_edu) or ""
    verified_count = len(active_matches)
    near_miss_count = len(near_miss_jobs)
    verify_guide_count = len(verify_guide_jobs)
    urgent_deadline_count = sum(
        1
        for m in active_matches
        if m.get("days_to_end") is not None and 0 <= int(m["days_to_end"]) <= 3
    )

    is_usable = bool(kpss_status.get("is_usable"))

    # 1. Dürüst konumlandırma (headline + score_diagnosis)
    if not is_usable or user_score is None:
        headline = (
            f"{edu_lbl} profilinizde geçerli KPSS puanı görünmüyor; şu an {verified_count} net uygun "
            f"(KPSS'siz/kura) ilan ve {verify_guide_count} kılavuz incelenmesi gereken ilan var."
        )
        score_diagnosis = (
            "Geçerli bir KPSS puanı olmadan merkezi (4/A) ve çoğu 4/B alımlara başvurulamaz. "
            "Kısa vadede İŞKUR 4/D sürekli işçi / noter kuraları ile belediye şirket alımlarına odaklanırken, "
            "bir sonraki çift yıl KPSS sınavına hazırlanmanız en rasyonel yoldur."
        )
    elif user_score < 60.0:
        headline = (
            f"{edu_lbl} ({score_type}: {user_score:.2f}) puanınız birçok kurumun 60–70 yasal barajının altında; "
            f"{verified_count} net uygun ve {near_miss_count} kıl payı fırsat tespit edildi."
        )
        score_diagnosis = (
            f"{user_score:.2f} puanla merkezi atama ({generic_code or edu_lbl}) veya 60+ barajlı belediye/4-B ilanlarının "
            "çoğunda baraj engeline takılırsınız. Gerçekçi odak: KPSS şartsız İŞKUR 4/D noter kuraları, "
            "özel belge (ÖGG 6217 / Ehliyet+SRC) destekli alımlar ve bir sonraki KPSS'de puanı en az 72+ bandına çıkarmaktır."
        )
    elif user_score < 72.0:
        headline = (
            f"{edu_lbl} ({score_type}: {user_score:.2f}) sınırda puan bandındasınız: {verified_count} doğrulanmış uygun ilan, "
            f"{near_miss_count} kıl payı fırsat ve {verify_guide_count} kılavuz inceleme ilanı bulundu."
        )
        score_diagnosis = (
            f"Açık konuşalım: {score_type} {user_score:.2f} ile ÖSYM merkezi atamalardaki genel {generic_code or '3001/4001'} "
            "kadrolarında (tabanlar genelde 82–86+ bandında) yerleşme şansı düşüktür. Asıl gerçekçi kulvarınız "
            "60–65 barajlı belediye/kurum 4/B sözleşmeli alımları, zabıta/itfaiye/destek kadroları, "
            "özel sertifika (6225 Bilgisayar, 6217 ÖGG, 6519/6551 Ehliyet) ile rekabetin düştüğü ilanlar ve KPSS şartsız İŞKUR 4/D kuralarıdır."
        )
    elif user_score < 82.0:
        headline = (
            f"{edu_lbl} ({score_type}: {user_score:.2f}) rekabetçi 4/B bandındasınız: {verified_count} doğrulanmış uygun ilan "
            f"ve {near_miss_count} kıl payı fırsat listelendi."
        )
        score_diagnosis = (
            f"{score_type} {user_score:.2f} puanı merkezi genel {generic_code or '3001/4001'} kadroları için hâlâ sınırda kalsa da "
            "(merkezi genel ~82–85), bakanlık/üniversite 4/B sözleşmeli, Adalet Bakanlığı (70+ baraj), belediye ve sertifikalı "
            "(6225/6217/6519) alımlarda doğrudan şans üretir. Branş kodunuzun açtığı alımlarda ise taban puan avantajı yakalayabilirsiniz."
        )
    else:
        headline = (
            f"{edu_lbl} ({score_type}: {user_score:.2f}) güçlü yerleştirme bandındasınız: {verified_count} doğrulanmış uygun ilan "
            f"ve {near_miss_count} kıl payı fırsat var."
        )
        score_diagnosis = (
            f"{score_type} {user_score:.2f} puanıyla hem ÖSYM merkezi atamalarında (mülakatsız 4/A ve 399 KİT) "
            "hem de 4/B sözleşmeli alımlarda güçlü bir konumdasınız. 6225/YDS gibi kaldıraç belgeleri tamamlayarak "
            "daha yüksek maaşlı ve düşük rekabetli kadroları hedefleyebilirsiniz."
        )

    # 2. Yabancı Dil / Çevirmenlik Avantajı (language_advantage)
    dept_norm = normalize_tr(profile.get("department_text") or "")
    dept_tokens = set(re.findall(r"[a-z0-9]+", dept_norm))
    lang_kws = ("ingilizce", "cevirmen", "tercuman", "almanca", "fransizca", "rusca", "ispanyolca", "arapca", "dilbilim", "mutercim", "yabanci dil")
    is_lang_dept = (
        bool(dept_codes.intersection(_LANG_DEPT_CODES))
        or any(k in dept_norm for k in lang_kws)
        or (("dil" in dept_tokens or "dili" in dept_tokens) and "turk" not in dept_tokens)
    )
    has_strong_yds = user_yds_num is not None and user_yds_num >= 60.0

    language_advantage: Optional[str] = None
    if is_lang_dept and eff_edu == "onlisans":
        if user_yds_num is None or user_yds_num < 70.0:
            language_advantage = (
                "Yabancı dil / çevirmenlik altyapınız çok değerli bir kaldıraçtır. Ön Lisans 3163 kodu doğrudan az ilan açsa da "
                "YDS/e-YDS'den 70+ (C düzeyi) alarak dil şartlı 4/B ve KİT kadrolarında öne geçebilir; DGS ile Mütercim-Tercümanlık (4155) "
                "veya İngiliz Dili (4135) lisansına tamamlayarak bakanlık, Dışişleri ve uluslararası kuruluş kadrolarının kapısını açabilirsiniz."
            )
        else:
            language_advantage = (
                f"Yabancı dil / çevirmenlik eğitiminiz ve {int(user_yds_num)}+ YDS puanınız nadir bir avantaj sağlıyor. "
                "Dil şartlı sözleşmeli 4/B, turizm/dış ilişkiler ve KİT kadrolarında rakiplerinizin büyük bölümü elenirken; "
                "DGS ile lisans tamamlama (4155/4135) planıyla kariyer tavanınızı çok daha yukarı taşıyabilirsiniz."
            )
    elif is_lang_dept:
        if user_yds_num is None or user_yds_num < 70.0:
            language_advantage = (
                "Yabancı dil ve çeviri eğitiminiz kamu atamalarında güçlü bir farklılaşma aracıdır. "
                "YDS/e-YDS 70–80+ (C/B düzeyi) belgesiyle Ticaret Bakanlığı, Dışişleri, Kültür ve Turizm, DHMİ/KİT ve "
                "Mütercim-Tercümanlık kadrolarında genel 4001 rekabetinden sıyrılabilirsiniz."
            )
        else:
            language_advantage = (
                f"Dil bölümünüz ve {int(user_yds_num)} YDS puanınız ({user_yds_level} düzeyi) kamuda doğrudan yüksek maaşlı ve "
                "düşük rekabetli kadrolara (Mütercim-Tercüman, KİT, AB/Dış İlişkiler Uzman Yrd. ve yabancı dil tazminatı) erişim sağlar."
            )
    elif has_strong_yds and user_yds_num is not None:
        if user_yds_num >= 70.0:
            language_advantage = (
                f"YDS {int(user_yds_num)} ({user_yds_level} düzeyi) puanınız büyük bir rekabet avantajı yaratır. "
                "DHMİ/TCDD gibi yüksek maaşlı KİT kadroları, 375 KHK Sözleşmeli Bilişim ve bakanlık uzman yardımcılıklarında "
                "adayların çoğunu eleyen dil barajını şimdiden aşmış durumdasınız."
            )
        else:
            language_advantage = (
                f"YDS {int(user_yds_num)} (D düzeyi) puanınız TÜİK, TCDD ve birçok 4/B teknik/uzman kadrosunun dil barajını karşılıyor. "
                "10 puanlık bir artışla 70+ (C düzeyi) bandına çıkmanız halinde KİT ve uzman yardımcılığı havuzunuz ciddi biçimde genişler."
            )

    # 3. Veriye dayalı 3 Somut Taktik Sütun (tactical_pillars — DAİMA tam 3 öğe)
    pillars: List[Dict[str, str]] = []

    if urgent_deadline_count > 0:
        pillars.append({
            "title": "Acil Başvuru Takvimi (Son 3 Gün)",
            "tag": "ACİL",
            "summary": (
                f"Şu an şartlarını eksiksiz sağladığınız {urgent_deadline_count} aktif ilanın son başvuru tarihine 3 gün veya daha az kaldı. "
                "Evraklarınızı (e-Devlet mezuniyet, KPSS sonuç belgesi) hazırlayıp son saat yoğunluğuna bırakmadan başvurun."
            ),
            "impact": f"{urgent_deadline_count} acil ilan",
        })

    if cert_impact:
        ranked_ci = sorted(
            cert_impact,
            key=lambda c: (
                0 if int(c.get("active_unlocked") or 0) > 0 else 1,
                -int(c.get("active_unlocked") or 0),
                -int(c.get("unlocked_count") or 0),
                int(c.get("weeks") or 99),
                str(c.get("code") or ""),
            ),
        )
        top_ci = ranked_ci[0]
        roi_scope = (
            f"{top_ci['active_unlocked']} aktif ve toplam {top_ci['unlocked_count']} kıl payı ilanın kilidini açar."
            if int(top_ci.get("active_unlocked") or 0) > 0
            else f"toplam {top_ci['unlocked_count']} kıl payı ilanın ve yeni dönem alımlarının kilidini açar."
        )
        pillars.append({
            "title": f"En Yüksek Getirili Belge: {top_ci['code']}",
            "tag": "BELGE ROI",
            "summary": (
                f"{top_ci['title']} (~{top_ci['weeks']} hafta, {top_ci['source']}) eksikliğini kapatmanız "
                f"{roi_scope}"
            ),
            "impact": f"+{top_ci['unlocked_count']} kadro kilidi",
        })

    if language_advantage is not None:
        pillars.append({
            "title": "Yabancı Dil & YDS / DGS Kaldıracı" if eff_edu == "onlisans" else "Yabancı Dil & YDS Kaldıracı",
            "tag": "DİL AVANTAJI",
            "summary": (
                "Yabancı dil birikiminizi resmî e-YDS (70+ C düzeyi) puanıyla belgelemek ve ön lisans için DGS ile lisans tamamlama "
                "(4155/4135) opsiyonunu değerlendirmek, genel puan rekabetinden çıkmanızı sağlar."
                if eff_edu == "onlisans"
                else "YDS/e-YDS puanınızı 70–80+ (C/B düzeyi) bandında tutarak KİT (DHMİ/TCDD), uzman yardımcılığı ve dil tazminatlı kadrolarda rakiplerinizin büyük çoğunluğunu geride bırakabilirsiniz."
            ),
            "impact": "Düşük rekabetli dil kadroları",
        })

    if verify_guide_count > 0:
        pillars.append({
            "title": "Kılavuz İncelenecek İlanları Kontrol Et",
            "tag": "DOĞRULAMA",
            "summary": (
                f"PDF nitelik tablosu henüz ayrıştırılamamış {verify_guide_count} açık kamu ilanı var; bu ilanları "
                "'Kılavuz İncelenmeli' sekmesinden açıp bölüm ve puan şartlarını resmî PDF üzerinden hızlıca doğrulayın."
            ),
            "impact": f"{verify_guide_count} ek ilan havuzu",
        })

    if user_score is not None and user_score < 75.0:
        pillars.append({
            "title": "KPSS Puan Sıçraması + Paralel 4/B & İŞKUR",
            "tag": "PUAN & KANAL",
            "summary": (
                f"Mevcut {score_type} ({user_score:.2f}) puanıyla 60–65 barajlı 4/B ve İŞKUR 4/D kura başvurularını kaçırmadan yürütürken, "
                "sıradaki KPSS'de 78+ bandını hedeflemek erişilebilir kadro sayınızı katlar."
            ),
            "impact": "+10 puan = 3x–5x kadro",
        })
    else:
        pillars.append({
            "title": "4/A Merkezi + 4/B Sözleşmeli Paralel Takip",
            "tag": "ÇİFT KANAL",
            "summary": (
                "ÖSYM merkezi tercih dönemlerini (mülakatsız 4/A ve 399 KİT) ana hedef yaparken, "
                "Kariyer Kapısı ve üniversite 4/B ilanlarını paralel izleyerek boş dönem bırakmayın."
            ),
            "impact": "Yıl boyu kesintisiz fırsat",
        })

    pillars.append({
        "title": "6225 Bilgisayar & Belge Portföyü",
        "tag": "HAZIRLIK",
        "summary": (
            "Halk Eğitim (e-Yaygın) üzerinden ücretsiz 6225 Bilgisayar İşletmenliği veya hedef kadronuza uygun "
            "6217 ÖGG / 6519 Ehliyet belgelerini tamamlamak, puan barajı sınırındaki alımlarda en hızlı farkı yaratır."
        ),
        "impact": "4–8 haftada kalıcı avantaj",
    })

    return {
        "headline": headline,
        "score_diagnosis": score_diagnosis,
        "language_advantage": language_advantage,
        "tactical_pillars": pillars[:3],
        "verified_count": verified_count,
        "near_miss_count": near_miss_count,
        "verify_guide_count": verify_guide_count,
        "urgent_deadline_count": urgent_deadline_count,
    }


def evaluate_profile_matches(
    profile: Dict[str, Any],
    active_jobs: List[Dict[str, Any]],
    historical_placements: Optional[List[Dict[str, Any]]] = None,
    osym_codes: Optional[List[Dict[str, Any]]] = None,
    ref_date: Optional[Any] = None,
    coaching_guides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Aday profilini aktif ilanlar + geçmiş atamalarla v4.0 ÖSYM & PDF kadro satırı kurallarıyla karşılaştırır.
    """
    codes_list = osym_codes if osym_codes is not None else OSYM_CODES
    code_by_id = {c["code"]: c for c in codes_list}
    hist_list = historical_placements if historical_placements is not None else HISTORICAL_PLACEMENTS
    action_guides = coaching_guides if isinstance(coaching_guides, dict) else COACHING_ACTION_GUIDES
    today_tsi = _today_tsi(ref_date)

    eff_edu, edu_note = _effective_education(profile)
    kpss_status = compute_kpss_status(profile, eff_edu, ref_date=today_tsi)
    expected_score_type = kpss_status["score_type"]
    user_score = kpss_status["user_score"]

    dept_codes = _resolve_user_dept_codes(profile, eff_edu, codes_list)
    dept_phrases = _parse_user_dept_phrases(profile.get("department_text"))
    cert_codes = _resolve_user_cert_codes(profile, codes_list)
    user_yds_num = _parse_optional_float(profile.get("yds_score"))
    user_yds_level = yds_score_to_level(profile.get("yds_score"))
    user_age = _compute_age(profile.get("birth_year"), profile.get("age"), ref_date=today_tsi)
    user_gender = normalize_tr(profile.get("gender") or "belirtilmedi")

    raw_pref_cities = [normalize_tr(c) for c in (profile.get("preferred_cities") or []) if c]
    wants_all_cities = (not raw_pref_cities) or any("turkiye geneli" in c for c in raw_pref_cities)
    pref_cities_norm: List[str] = []
    for pc in raw_pref_cities:
        if "turkiye geneli" in pc:
            continue
        mapped = CITY_ALIASES.get(pc, pc)
        if mapped not in pref_cities_norm:
            pref_cities_norm.append(mapped)

    seen_ids = set(profile.get("last_seen_job_ids") or [])

    active_matches: List[Dict[str, Any]] = []
    verify_guide_jobs: List[Dict[str, Any]] = []
    near_miss_jobs: List[Dict[str, Any]] = []
    eliminated_jobs: List[Dict[str, Any]] = []
    hist_matches: List[Dict[str, Any]] = []

    for job in (active_jobs or []):
        req_v2 = job.get("req_v2")
        if not isinstance(req_v2, dict) or not req_v2.get("track"):
            extracted = extract_job_requirements_v2(job, osym_codes=codes_list)
            req_v2 = extracted["req_v2"]

        urg = _compute_date_urgency(job, today_tsi)
        quota_exact_val = int(job.get("total_positions") or 0) if job.get("is_exact_quota") else 0
        job_kpss_free = req_v2.get("track") == "ISKUR_4D_KURA" or (
            req_v2.get("track") != "OZEL_SINAV" and bool(job.get("inferred_is_kpss_free"))
        )
        res = _evaluate_record_v2(
            is_active_job=True,
            req_v2=req_v2,
            is_cancellation=bool(job.get("is_cancellation")),
            is_expired=urg["is_expired"],
            is_upcoming=urg["is_upcoming"],
            rec_city_display=job.get("city") or "Türkiye Geneli",
            profile=profile,
            eff_edu=eff_edu,
            kpss_status=kpss_status,
            user_dept_codes=dept_codes,
            user_cert_codes=cert_codes,
            user_yds_level=user_yds_level,
            user_age=user_age,
            user_gender=user_gender,
            pref_cities_norm=pref_cities_norm,
            wants_all_cities=wants_all_cities,
            quota_val=quota_exact_val,
            osym_codes=codes_list,
            code_by_id=code_by_id,
            action_guides=action_guides,
            user_dept_phrases=dept_phrases,
            user_yds_num=user_yds_num,
            job_is_kpss_free=job_kpss_free,
            job_date_verified=job.get("date_verified"),
            job_exam_date_iso=(job.get("exam_date") or None),
        )

        record_base = {
            "source_kind": "active_job",
            "id": job.get("id"),
            "job_id": job.get("id"),
            "institution": job.get("institution"),
            "title": job.get("title"),
            "position": job.get("position"),
            "city": job.get("city") or "Türkiye Geneli",
            "quota_display": job.get("quota_display"),
            "total_positions": job.get("total_positions"),
            "application_start_date": urg["application_start_date"],
            "application_end_date": urg["application_end_date"],
            "start_date_str": job.get("start_date_str") or "",
            "end_date_str": job.get("end_date_str") or "",
            "date_verified": bool(job.get("date_verified")),
            "application_method": job.get("application_method") or "",
            "exam_date_str": job.get("exam_date_str") or "",
            "is_upcoming": urg["is_upcoming"],
            "days_to_end": urg["days_to_end"],
            "days_to_start": urg["days_to_start"],
            "urgency_bucket": urg["urgency_bucket"],
            "is_4b": bool(req_v2.get("is_4b")),
            "is_kpss_free": job_kpss_free,
            "has_interview": bool(req_v2.get("has_interview")),
            "category": job.get("category") or "",
            "category_slug": job.get("category_slug") or "",
            "source_name": job.get("source_name") or "",
            "has_pdf": bool(job.get("has_pdf")),
            "pdf_url": job.get("pdf_url"),
            "detail_url": job.get("detail_url"),
            "source_url": job.get("source_url"),
            "track": req_v2.get("track"),
            "institution_sector": req_v2.get("institution_sector"),
            "confidence": req_v2.get("confidence"),
            "is_new": bool(seen_ids) and job.get("id") not in seen_ids and res["band"] == "Yüksek Uyum",
            **res,
        }

        bkt = res["bucket"]
        if bkt == "ELIGIBLE":
            active_matches.append(record_base)
        elif bkt == "VERIFY_GUIDE":
            verify_guide_jobs.append(record_base)
        elif bkt == "NEAR_MISS":
            nm_rec = dict(record_base)
            nm_rec["id"] = f"job-{job.get('id')}"
            nm_rec["period"] = "Güncel Aktif İlan"
            near_miss_jobs.append(nm_rec)
        else:
            eliminated_jobs.append(record_base)

    for hp in hist_list:
        hp_req_v2 = _build_historical_req_v2(hp)
        res = _evaluate_record_v2(
            is_active_job=False,
            req_v2=hp_req_v2,
            is_cancellation=False,
            is_expired=False,
            is_upcoming=False,
            rec_city_display=hp.get("city") or "Türkiye Geneli",
            profile=profile,
            eff_edu=eff_edu,
            kpss_status=kpss_status,
            user_dept_codes=dept_codes,
            user_cert_codes=cert_codes,
            user_yds_level=user_yds_level,
            user_age=user_age,
            user_gender=user_gender,
            pref_cities_norm=pref_cities_norm,
            wants_all_cities=wants_all_cities,
            osym_codes=codes_list,
            code_by_id=code_by_id,
            action_guides=action_guides,
            user_dept_phrases=dept_phrases,
            user_yds_num=user_yds_num,
        )
        hp_rec = {
            "source_kind": "historical",
            **hp,
            "track": hp_req_v2["track"],
            "institution_sector": "devlet",
            "confidence": "high",
            "is_4b": hp_req_v2["is_4b"],
            **res,
        }
        if res["bucket"] == "ELIGIBLE":
            hist_matches.append(hp_rec)
        elif res["bucket"] == "NEAR_MISS":
            near_miss_jobs.append(hp_rec)

    # Deterministik sıralamalar (Python & JS %100 aynı)
    active_matches.sort(key=lambda x: (-x["score"], str(x.get("id") or "")))
    verify_guide_jobs.sort(key=lambda x: (-x["score"], str(x.get("id") or "")))
    hist_matches.sort(key=lambda x: (-x["score"], -(x.get("score_delta") or 0), str(x.get("id") or "")))
    near_miss_jobs.sort(
        key=lambda x: (
            len(x.get("missing_certs") or []) + (1 if x.get("missing_dil") else 0),
            -x["score"],
            str(x.get("id") or ""),
        )
    )
    eliminated_jobs.sort(
        key=lambda x: (
            _ELIM_PRIORITY.get(x.get("blocker_category") or "status", 99),
            str(x.get("id") or ""),
        )
    )
    eliminated_top = eliminated_jobs[:80]

    # v4.0 Kıl Payı "Yetişir mi?" Koçluğu (tüm near_miss_jobs üzerine)
    _attach_near_miss_coaching(near_miss_jobs, code_by_id, action_guides)

    # Birleşik Sertifika + YDS ROI özeti
    impact_map: Dict[str, Dict[str, Any]] = {}
    for nm in near_miss_jobs:
        is_act = nm.get("source_kind") == "active_job"
        for cc in (nm.get("missing_certs") or []):
            if cc not in impact_map:
                info = code_by_id.get(cc, {})
                impact_map[cc] = {
                    "code": cc,
                    "kind": "sertifika",
                    "title": info.get("title") or cc,
                    "unlocked_count": 0,
                    "active_unlocked": 0,
                    "historical_unlocked": 0,
                    "weeks": _guide_weeks(cc, code_by_id, action_guides),
                    "source": info.get("acquire_source") or "Yetkili Kurum",
                }
            impact_map[cc]["unlocked_count"] += 1
            if is_act:
                impact_map[cc]["active_unlocked"] += 1
            else:
                impact_map[cc]["historical_unlocked"] += 1

        md = nm.get("missing_dil")
        if md:
            dcode = YDS_LEVEL_TO_CODE.get(md, "7101")
            if dcode not in impact_map:
                info = code_by_id.get(dcode, {})
                impact_map[dcode] = {
                    "code": dcode,
                    "kind": "dil",
                    "title": info.get("title") or f"YDS / YÖKDİL {md} Düzeyi",
                    "unlocked_count": 0,
                    "active_unlocked": 0,
                    "historical_unlocked": 0,
                    "weeks": _guide_weeks(dcode, code_by_id, action_guides),
                    "source": info.get("acquire_source") or "ÖSYM YDS / e-YDS / YÖKDİL",
                }
            impact_map[dcode]["unlocked_count"] += 1
            if is_act:
                impact_map[dcode]["active_unlocked"] += 1
            else:
                impact_map[dcode]["historical_unlocked"] += 1

    cert_impact = sorted(
        impact_map.values(),
        key=lambda x: (-x["unlocked_count"], x["weeks"], x["code"]),
    )[:8]

    urgency_summary = {"critical_3d": 0, "week_7d": 0, "upcoming": 0, "normal": 0}
    track_summary = {"kpss_b": 0, "special_exam": 0, "kura": 0, "other": 0}
    for m in active_matches:
        ub = m.get("urgency_bucket") or "normal"
        if ub in urgency_summary:
            urgency_summary[ub] += 1
        tr = m.get("track") or ""
        if tr in ("KPSS_A_KARIYER", "OZEL_SINAV"):
            track_summary["special_exam"] += 1
        elif tr == "ISKUR_4D_KURA" or m.get("is_kpss_free"):
            track_summary["kura"] += 1
        elif tr in ("KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375"):
            track_summary["kpss_b"] += 1
        else:
            track_summary["other"] += 1

    roadmap = build_career_roadmap(
        profile=profile,
        eff_edu=eff_edu,
        edu_note=edu_note,
        score_type=expected_score_type,
        user_score=user_score,
        kpss_status=kpss_status,
        active_matches=active_matches,
        verify_guide_jobs=verify_guide_jobs,
        hist_matches=hist_matches,
        near_miss_jobs=near_miss_jobs,
        cert_impact=cert_impact,
    )

    profile_coaching = build_profile_coaching(
        profile=profile,
        eff_edu=eff_edu,
        score_type=expected_score_type,
        user_score=user_score,
        kpss_status=kpss_status,
        dept_codes=dept_codes,
        user_yds_num=user_yds_num,
        user_yds_level=user_yds_level,
        active_matches=active_matches,
        near_miss_jobs=near_miss_jobs,
        verify_guide_jobs=verify_guide_jobs,
        cert_impact=cert_impact,
    )

    return {
        "effective_education": eff_edu,
        "education_note": edu_note,
        "score_type": expected_score_type,
        "user_score": user_score,
        "kpss_status": kpss_status,
        "validity": kpss_status,  # Geriye uyumlu alan
        "dept_osym_codes": sorted(dept_codes),
        "cert_osym_codes": sorted(cert_codes),
        "active_matches": active_matches,
        "eligible_jobs": active_matches,  # v4.0 alias
        "verify_guide_jobs": verify_guide_jobs,
        "near_miss_jobs": near_miss_jobs,
        "near_misses": near_miss_jobs,  # Geriye uyumlu alan
        "eliminated_jobs": eliminated_top,
        "new_high_matches": [m for m in active_matches if m.get("is_new")],
        "historical_matches": hist_matches,
        "cert_impact_summary": cert_impact,
        "urgency_summary": urgency_summary,
        "track_summary": track_summary,
        "roadmap": roadmap,
        "profile_coaching": profile_coaching,
    }


evaluate_profile = evaluate_profile_matches


def build_career_roadmap(
    *,
    profile: Dict[str, Any],
    eff_edu: str,
    edu_note: Optional[str],
    score_type: str,
    user_score: Optional[float],
    kpss_status: Dict[str, Any],
    active_matches: List[Dict[str, Any]],
    verify_guide_jobs: List[Dict[str, Any]],
    hist_matches: List[Dict[str, Any]],
    near_miss_jobs: List[Dict[str, Any]],
    cert_impact: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Birleşik kpss_status okuyarak çelişkisiz 30/90/180 günlük atama yol haritası üretir."""
    immediate: List[str] = []
    medium: List[str] = []
    long_term: List[str] = []

    if edu_note:
        immediate.append(edu_note)

    k_code = kpss_status.get("code")
    is_usable = bool(kpss_status.get("is_usable"))

    if not is_usable or user_score is None:
        tier_code = "NO_KPSS_OR_EXPIRED"
        tier = "KPSS Puanı Yok / Süresi Dolmuş (KPSS'siz & Hazırlık Modu)"
        immediate.append(
            "Öncelikle İŞKUR Sürekli İşçi / Noter Kurası (Sağlık Bakanlığı, OGM, MEB) ve belediye şirketlerinin KPSS'siz ilanlarına başvurun."
        )
        medium.append(
            "Bir sonraki KPSS dönemi için (özellikle çift yıllarda Genel Bütçe alımları yoğunlaşır) haftalık deneme takvimine başlayın."
        )
    elif user_score >= 83:
        tier_code = "HIGH_SCORE"
        tier = f"Yüksek Puan Segmenti ({score_type}: {user_score:.2f} — Doğrudan Merkezi & Uzmanlık)"
        immediate.append(
            f"ÖSYM merkezi atamalarında branş ve genel kadroları ({GENERIC_EDU_CODE.get(eff_edu, '')}) ilk sıraya yazın; aktif 4/B ilanı başvurularını paralel yürütün."
        )
        if any(x.get("code") == "6225" for x in cert_impact):
            immediate.append("Merkezi VHKİ ve Bilgisayar İşletmeni kadrolarını açmak için 6225 Bilgisayar Sertifikası edinin (mevcut puanınızla doğrudan yerleşebilirsiniz).")
        medium.append("YDS puanınızı 70+ (C düzeyi) bandına taşıyarak KİT, uzman yardımcılığı ve sözleşmeli bilişim kadrolarındaki maaş/kadro havuzunu genişletin.")
    elif user_score >= 70:
        tier_code = "COMPETITIVE_SCORE"
        tier = f"Sınırda / Rekabetçi Segment ({score_type}: {user_score:.2f} — Açıktan 4/B & Belgeli Avantaj)"
        immediate.append(
            "Merkezi atama tabanları 82+ seyrettiği için puanınızı asıl değerlendireceğiniz Adalet Bakanlığı (İKM/Zabıt Katibi), KYK, Sağlık/Üniversite 4/B alımlarına odaklanın."
        )
        medium.append("Mülakatsız üniversite 4/B ilanlarında ek belge şartlı (6225, 6217, 6519) kadrolarda taban puanlar 68–76 bandına düştüğü için belge portföyünüzü güçlendirin.")
    else:
        tier_code = "SUPPORT_AND_KURA"
        tier = f"Destek & Açıktan / Kura Segmenti ({score_type}: {user_score:.2f})"
        immediate.append(
            "Merkezi atama yerine taban puanı düşük seyreden 4/B Destek Personeli, Güvenlik (6217 ÖGG), Şoför/İtfaiye (6519/6551+SRC) ve KPSS'siz İŞKUR kura ilanlarına yoğunlaşın."
        )
        medium.append("Bir yandan mevcut ek belgelerle alımlara katılırken diğer yandan sıradaki KPSS sınavıyla puanı 78+ bandına taşımayı hedefleyin.")

    if k_code == "ASSUMED_VALID_NO_DATE":
        immediate.append(
            "Hatırlatma: KPSS sınav tarihinizi profilinize girerek 2 yıllık yasal geçerlilik geri sayımını kesinleştirin."
        )
    elif k_code == "EXPIRING_SOON":
        immediate.append(
            f"Acil Zamanlama Uyarısı: KPSS puanınızın geçerliliği {kpss_status['days_left']} gün içinde doluyor ({kpss_status['expires_on']}). Açılan tüm 4/B ve merkezi tercihlere gecikmeden başvurun."
        )

    for ci in cert_impact[:2]:
        immediate.append(
            f"Kıl Payı Fırsat Önceliği: {ci['code']} ({ci['title']}) belgesini (~{ci['weeks']} hafta, {ci['source']}) alarak doğrudan +{ci['unlocked_count']} yeni kadro/fırsatı erişilebilir kılın."
        )

    high_active = sum(1 for m in active_matches if m.get("band") == "Yüksek Uyum")
    long_term.append(
        f"Şu an {len(active_matches)} net uygun ilana ({high_active} Yüksek Uyum), {len(verify_guide_jobs)} kılavuz inceleme duyurusuna ve {len(hist_matches)} geçmiş kadro referansına eşleştiniz."
    )

    fallback_recommendations: List[Dict[str, str]] = []
    if len(active_matches) < 5 or not is_usable or (user_score is not None and user_score < 70):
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
        "tier_code": tier_code,
        "tier_title": tier,
        "steps_30d": immediate,
        "steps_90d": medium or ["Sektörel ÖSYM nitelik kodlarınıza uygun 4/B kurum ilanlarını düzenli takip edin."],
        "steps_180d": long_term,
        "target_channels": ["ÖSYM Merkezi Tercih", "Kariyer Kapısı (4/B)", "Üniversite 4/B İlanları", "İŞKUR Kamu / Noter Kurası"],
        "fallback_recommendations": fallback_recommendations,
        "exam_tracks": EXAM_TRACK_REGISTRY,
    }


def simulate_what_if(
    profile: Dict[str, Any],
    delta_score: float,
    extra_cert_codes: List[str],
    jobs: List[Dict[str, Any]],
    placements: Optional[List[Dict[str, Any]]] = None,
    osym_codes: Optional[List[Dict[str, Any]]] = None,
    ref_date: Optional[Any] = None,
    base_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    'Puanım +X artsaydı veya Y belgesini alsaydım kaç yeni kadro açılırdı?' simülatörü.
    """
    base_res = base_result if base_result is not None else evaluate_profile_matches(
        profile, jobs, historical_placements=placements, osym_codes=osym_codes, ref_date=ref_date
    )

    sim_profile = dict(profile)
    sim_scores = dict(profile.get("kpss_scores") or {})
    st = base_res["score_type"]
    if st in ("P3", "P93", "P94") and delta_score:
        cur = float(sim_scores.get(st) or 0)
        sim_scores[st] = _round2(max(0.0, min(100.0, cur + float(delta_score))))
    sim_profile["kpss_scores"] = sim_scores

    sim_certs = list(profile.get("cert_osym_codes") or [])
    sim_yds = float(profile.get("yds_score") or 0)
    for ec in (extra_cert_codes or []):
        c = str(ec).strip()
        if c in YDS_CODE_TO_SCORE:
            if YDS_CODE_TO_SCORE[c] > sim_yds:
                sim_yds = float(YDS_CODE_TO_SCORE[c])
        elif c and c not in sim_certs:
            sim_certs.append(c)
    sim_profile["cert_osym_codes"] = sim_certs
    if sim_yds > 0:
        sim_profile["yds_score"] = sim_yds

    sim_res = evaluate_profile_matches(
        sim_profile, jobs, historical_placements=placements, osym_codes=osym_codes, ref_date=ref_date
    )

    base_act_ids = {m["id"] for m in base_res["active_matches"]}
    base_hist_ids = {m["id"] for m in base_res["historical_matches"]}
    unlocked_act = [m for m in sim_res["active_matches"] if m["id"] not in base_act_ids]
    unlocked_hist = [m for m in sim_res["historical_matches"] if m["id"] not in base_hist_ids]

    base_high = sum(1 for m in base_res["active_matches"] if m.get("band") == "Yüksek Uyum")
    sim_high = sum(1 for m in sim_res["active_matches"] if m.get("band") == "Yüksek Uyum")

    return {
        "applied_delta_score": float(delta_score or 0),
        "applied_extra_certs": list(extra_cert_codes or []),
        "baseline": {
            "active_count": len(base_res["active_matches"]),
            "high_count": base_high,
            "historical_count": len(base_res["historical_matches"]),
            "near_miss_count": len(base_res["near_miss_jobs"]),
            "verify_guide_count": len(base_res["verify_guide_jobs"]),
        },
        "simulated": {
            "active_count": len(sim_res["active_matches"]),
            "high_count": sim_high,
            "historical_count": len(sim_res["historical_matches"]),
            "near_miss_count": len(sim_res["near_miss_jobs"]),
            "verify_guide_count": len(sim_res["verify_guide_jobs"]),
        },
        "delta": {
            "active_diff": len(sim_res["active_matches"]) - len(base_res["active_matches"]),
            "high_diff": sim_high - base_high,
            "historical_diff": len(sim_res["historical_matches"]) - len(base_res["historical_matches"]),
            "near_miss_diff": len(sim_res["near_miss_jobs"]) - len(base_res["near_miss_jobs"]),
        },
        "newly_unlocked_active": unlocked_act,
        "newly_unlocked_historical": unlocked_hist,
    }
