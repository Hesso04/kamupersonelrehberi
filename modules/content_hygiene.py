"""
Kamu Personel Rehberi — Kalıcı İçerik Hijyeni, Çelişki ve Sahte İlan/Haber Kalkanı
===================================================================================
Hem tek seferlik derin temizlik (`--prune`) hem de kazıyıcı/ihraç/SSG aşamalarında
sürekli koruma sağlar:
  1. Türkçe büyük/küçük harf güvenli normalizasyon (`İ` -> `i`, `I` -> `ı`).
  2. İlan doğrulama: resmi URL, çelişkili tarih, geçmiş/bayat tarih, sahte/test
     başlık, sonuç/iptal gürültüsü ve mükerrer kayıt tespiti.
  3. Haber doğrulama: metin içi eski tarih çelişkisi, sentetik/sahte kaynak,
     protokol/alakasız içerik (ContentFilterEngine) ve bayatlık kontrolü.
  4. DB + editorial_news.json + yetim statik haber klasörleri otomatik temizliği.
"""

import argparse
import hashlib
import json
import re
import shutil
import sys
import time
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

TR_MONTH_MAP = {
    "ocak": 1, "oca": 1,
    "şubat": 2, "subat": 2, "şub": 2, "sub": 2,
    "mart": 3, "mar": 3,
    "nisan": 4, "nis": 4,
    "mayıs": 5, "mayis": 5, "may": 5,
    "haziran": 6, "haz": 6,
    "temmuz": 7, "tem": 7,
    "ağustos": 8, "agustos": 8, "ağu": 8, "agu": 8,
    "eylül": 9, "eylul": 9, "eyl": 9,
    "ekim": 10, "eki": 10,
    "kasım": 11, "kasim": 11, "kas": 11,
    "aralık": 12, "aralik": 12, "ara": 12,
}

FAKE_OR_TEST_RX = re.compile(
    r"\b(test|deneme|örnek|ornek|dummy|lorem|sample|fake|sahte|placeholder|silinecek|asdf|xxx)\b",
    re.I,
)

NON_HIRING_RESULT_RX = re.compile(
    r"(sınav\s+sonuç|sinav\s+sonuc|nihai\s+sonuç|yerleştirme\s+sonuç|mülakat\s+sonuç|"
    r"başvuru\s+sonuçlarına\s+ilişkin|sözlü/uygulamalı\s+sınav\s+tarih|"
    r"kazananlar\s+listesi|aday\s+listesi|evrak\s+teslim\s+duyurusu|"
    r"münhal.*noterlik|birinci\s+sınıf\s+noter|noterlik\s+atama)",
    re.I,
)

CANCEL_OR_CORRECTION_RX = re.compile(
    r"(\biptal\b|iptal\s+ilanı|düzeltme\s+ilanı|duzeltme\s+ilani|ilan\s+iptali)",
    re.I,
)

SYNTHETIC_NEWS_TITLES = [
    "kamu görevlileri ve sözleşmeli personel mevzuatında güncel değişiklikler",
]

OFFICIAL_DOMAIN_HINTS = (
    ".gov.tr", ".edu.tr", ".bel.tr", ".org.tr", ".pol.tr", ".tsk.tr",
    ".av.tr", ".k12.tr", "ilan.gov.tr", "resmigazete.gov.tr", "iskur.gov.tr",
    "cbiko.gov.tr", "osym.gov.tr", "toki.gov.tr", "aa.com.tr", "trt.net.tr", "trthaber.com",
    "kamupersonelrehberiniz.me",
)
NEWS_EXTRA_DOMAIN_HINTS = ("memurlar.net",)

PRIVATE_COMPETITOR_DOMAINS = (
    "memurlar.net", "isinolsa.com", "kamupersoneli.net", "kamuajans.com",
    "mymemur.com", "kpsscafe.com.tr", "kamubulteni.com", "kamuhaber.com",
    "kamupersonelialimi.com", "personelalim.com", "kariyer.net", "eleman.net",
    "haberler.com", "mynet.com", "sabah.com.tr", "hurriyet.com.tr",
    "sozcu.com.tr", "milliyet.com.tr", "haber7.com", "ensonhaber.com",
    "ntv.com.tr", "cnnturk.com", "haberturk.com", "yenisafak.com",
    "star.com.tr", "takvim.com.tr", "aksam.com.tr", "cumhuriyet.com.tr",
)

PRIVATE_COMPETITOR_NAME_RX = re.compile(
    r"(?:https?://)?(?:www\.)?(?:"
    r"memurlar\.net|memurlernet|isinolsa(?:\.com)?|kamupersoneli(?:\.net)?|"
    r"kamuajans(?:\.com)?|mymemur(?:\.com)?|kpsscafe(?:\.com\.tr)?|"
    r"kamubulteni(?:\.com)?|kamupersonelialimi(?:\.com)?|haberler\.com|"
    r"mynet(?:\.com)?|kariyer\.net|eleman\.net"
    r")(?:/[^\s<>\"']*)?",
    re.I,
)

MOJIBAKE_GARBLED_RX = re.compile(r"[żēš]|Ã¼|Ä±|ÅŸ|Ã¶|Ã§|ÄŸ|Ã‡|Ä°")

_PUBLIC_INSTITUTION_RULES = (
    (r"\b(ösym|osym|e-yds|e-ydts|ydts|yks|ales|dgs|tus|dus|eus|hmgs|ekpss|kpss)\b", "ÖSYM"),
    (r"\b(hsk|hakimler ve savcılar)\b", "Hakimler ve Savcılar Kurulu"),
    (r"\b(resmi gazete|resmî gazete|cumhurbaşkanlığı kararnamesi)\b", "Resmi Gazete"),
    (r"\b(meb|milli eğitim|öğretmen)\b", "Milli Eğitim Bakanlığı"),
    (r"\b(sağlık bakanlığı|hastane|hekim|hemşire)\b", "Sağlık Bakanlığı"),
    (r"\b(adalet bakanlığı|cte|infaz koruma|zabıt katibi|arabulucu)\b", "Adalet Bakanlığı"),
    (r"\b(içişleri bakanlığı|emniyet|polis|jandarma|afad)\b", "İçişleri Bakanlığı"),
    (r"\b(çsgb|çalışma ve sosyal güvenlik|işkur)\b", "Çalışma ve Sosyal Güvenlik Bakanlığı"),
    (r"\b(sgk|sosyal güvenlik kurumu|emekli)\b", "Sosyal Güvenlik Kurumu"),
    (r"\b(toki|sosyal konut)\b", "TOKİ"),
    (r"\b(hazine ve maliye|bütçe|gelir idaresi|gib)\b", "Hazine ve Maliye Bakanlığı"),
    (r"\b(aile ve sosyal hizmetler)\b", "Aile ve Sosyal Hizmetler Bakanlığı"),
    (r"\b(tarım ve orman|ogm|dsi)\b", "Tarım ve Orman Bakanlığı"),
    (r"\b(ulaştırma|tcdd|karayolları|kgm|ptt|dhmi)\b", "Ulaştırma ve Altyapı Bakanlığı"),
    (r"\b(msb|milli savunma|tsk)\b", "Milli Savunma Bakanlığı"),
    (r"\b(yök|üniversite|rektörlük)\b", "Yükseköğretim & Üniversiteler"),
    (r"\b(memur-sen|kamu-sen|kesk|sendika|toplu sözleşme|seyyanen|ek zam|refah payı)\b", "Kamu Sendikaları & Özlük Hakları"),
)


def make_source_hash(source_url: Optional[str]) -> str:
    """İç eşleştirme için rakip URL'yi dışarı sızdırmadan kısa SHA-1 özeti üretir."""
    u = str(source_url or "").strip().rstrip("/")
    if not u:
        return ""
    return hashlib.sha1(u.encode("utf-8")).hexdigest()[:16]


def is_private_or_competitor_source(
    source_name: Optional[str] = "",
    institution: Optional[str] = "",
    source_url: Optional[str] = "",
) -> bool:
    """Kaynak adı, kurum alanı veya URL özel/rakip bir haber veya kariyer sitesine aitse True döner."""
    combined = f"{source_name or ''} {institution or ''} {source_url or ''}"
    if PRIVATE_COMPETITOR_NAME_RX.search(combined):
        return True
    u = str(source_url or "").strip()
    if u:
        try:
            host = (urlparse(u).netloc or "").lower().split(":")[0]
        except Exception:
            host = ""
        if host:
            if any(d in host for d in PRIVATE_COMPETITOR_DOMAINS):
                return True
            if not any(host.endswith(h) or h in host for h in OFFICIAL_DOMAIN_HINTS):
                return True
    return False


def infer_public_institution_from_title(title: Optional[str], fallback: str = "Kamu Gündemi") -> str:
    """Haber başlığından ilgili gerçek kamu kurumunu veya gündem başlığını çıkarır."""
    low = tr_lower(title or "")
    for pat, label in _PUBLIC_INSTITUTION_RULES:
        if re.search(pat, low):
            return label
    return fallback


def scrub_competitor_mentions(text_in: Optional[str]) -> str:
    """Metin veya HTML içindeki özel/rakip site adı, URL ve kalıplarını temizler."""
    if not text_in:
        return ""
    s = str(text_in)
    s = re.sub(r"(?:memurlar\.net|isinolsa|kamupersoneli\.net|kamuajans|mymemur)\s*(?:kamu\s+gündemi|kamu\s+personeli|genel\s+haberler|ekonomi\s*&?\s*maaş|kpss|haberi)?\s*[:\-–—]?\s*", "", s, flags=re.I)
    s = PRIVATE_COMPETITOR_NAME_RX.sub("Kamu Personel Rehberi", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()


def sanitize_public_source(
    source_name: Optional[str] = "",
    institution: Optional[str] = "",
    source_url: Optional[str] = "",
    title: Optional[str] = "",
) -> Tuple[str, str, str]:
    """
    Kamuya açık tüm JSON, HTML ve sosyal medya çıktılarında özel/rakip site adlarını
    ve giden bağlantılarını gizler; resmi devlet kurumlarını (.gov.tr vb.) aynen korur.
    Dönüş: (public_source_name, public_institution, public_source_url)
    """
    sn = str(source_name or "").strip()
    inst = str(institution or "").strip()
    su = str(source_url or "").strip()

    if is_private_or_competitor_source(sn, inst, su):
        pub_inst = inst if (inst and not is_private_or_competitor_source("", inst, "")) else infer_public_institution_from_title(title)
        return ("Kamu Personel Rehberi — Gündem Masası", pub_inst, "")

    clean_sn = scrub_competitor_mentions(sn) or "Resmi Kamu Kaynağı"
    clean_inst = scrub_competitor_mentions(inst) or infer_public_institution_from_title(title, fallback="T.C. Resmi Kurum")
    return (clean_sn, clean_inst, su)


GENERIC_NEWS_NAV_TITLES = {
    "başvuru kılavuzu",
    "sınav takvimi",
    "sonuçları",
    "duyurular",
    "devamı",
}

_JOB_FP_FILLER_RX = re.compile(
    r"\b(?:alımı|alimi|alım|alim|alacak|alınacaktır|alinacaktir|alacaktır|"
    r"ilanı|ilani|duyurusu|adet|kişi|kisi|rektörlüğünden|rektörlüğü|"
    r"bakanlığından|başkanlığından|komutanlığından|belediye\s+başkanlığından)\b"
)

GENERIC_INST_KEYS = {
    "",
    "kamukurumu",
    "tckamukurumu",
    "tcresmikurumu",
    "resmikurumu",
    "resmigazeteilani",
    "resmigazeteilanı",
    "resmigazete",
}


def _classify_job_role_bucket(title: Optional[str]) -> str:
    """Farklı kadro türlerinin (örn: Öğretim Üyesi vs Öğretim Elemanı) aynı kontenjanda çarpışmasını önler."""
    t = tr_lower(title)
    if "öğretim üyesi" in t or "ogretim uyesi" in t:
        return "ogretim_uyesi"
    if "öğretim elemanı" in t or "ogretim elemani" in t or "öğretim görevlisi" in t:
        return "ogretim_elemani"
    if "araştırma görevlisi" in t or "arastirma gorevlisi" in t:
        return "arastirma_gorevlisi"
    if "bilişim" in t or "bilisim" in t or "yazılım" in t:
        return "bilisim"
    if "sürekli işçi" in t or "surekli isci" in t or "işçi" in t:
        return "isci"
    if "sözleşmeli" in t or "sozlesmeli" in t or "4/b" in t:
        return "sozlesmeli"
    if "zabıta" in t or "zabita" in t or "itfaiye" in t:
        return "zabita_itfaiye"
    if "memur" in t or "müfettiş" in t or "uzman" in t or "kaymakam" in t:
        return "memur_uzman"
    return "general"


def tr_lower(text: Optional[str]) -> str:
    """Türkçe `İ`/`I` kombinasyon bozulması olmadan (i\u0307 üretmeden) güvenli küçük harf."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text)).replace("\xa0", " ")
    s = s.replace("İ", "i").replace("I", "ı").lower()
    s = s.replace("\u0307", "")
    return s


def make_job_fingerprint(institution: Optional[str], title: Optional[str]) -> str:
    """Kurum ve başlık üzerinden Türkçe güvenli, kaynaklar arası mükerrer ilan parmak izi üretir."""
    norm_inst = re.sub(r"\s+", " ", tr_lower(institution)).strip()
    norm_title = re.sub(r"\s+", " ", tr_lower(title)).strip()

    norm_inst_clean = re.sub(r"^t\.?\s*c\.?\s+", "", norm_inst).strip()
    norm_title_clean = re.sub(r"^t\.?\s*c\.?\s+", "", norm_title).strip()

    norm_body = norm_title_clean
    if norm_inst_clean and norm_inst_clean not in ("kamu kurumu", "resmi gazete ilanı", "resmi kurumu"):
        if norm_body.startswith(norm_inst_clean):
            norm_body = norm_body[len(norm_inst_clean):]
            norm_body = re.sub(r"^(?:nd[ae]n)?[\s\-:,/]*", "", norm_body)
    else:
        norm_inst_clean = ""

    norm_inst_stripped = _JOB_FP_FILLER_RX.sub(" ", norm_inst_clean)
    norm_body_stripped = _JOB_FP_FILLER_RX.sub(" ", norm_body)

    inst_alnum = re.sub(r"[^a-z0-9çğıöşü]", "", norm_inst_stripped)
    body_alnum = re.sub(r"[^a-z0-9çğıöşü]", "", norm_body_stripped)
    # Tamamen jenerik ("... Rektörlüğünden") başlıklarda farklı duyurular kurum adına sıkışmasın
    if len(body_alnum) < 4:
        return ""
    return inst_alnum + body_alnum


def make_institution_quota_key(institution: Optional[str], total_positions: Any, title: Optional[str] = "") -> str:
    """Kurum + kontenjan (>= 5) + kadro sınıfı üzerinden kaynaklar arası mükerrerlik anahtarı üretir."""
    try:
        qty = int(total_positions or 0)
    except (TypeError, ValueError):
        return ""
    if qty < 5:
        return ""

    norm_inst = re.sub(r"\s+", " ", tr_lower(institution)).strip()
    norm_inst = re.sub(r"^t\.?\s*c\.?\s+", "", norm_inst).strip()
    norm_inst = re.sub(
        r"(?:(?<=[ığüşöçaeıiouü])nd[ae]n|['’](?:nd[ae]n|t[ae]n|d[ae]n))$",
        "",
        norm_inst,
    ).strip()
    norm_inst = re.sub(r"[^a-z0-9çğıöşü]", "", norm_inst)
    if not norm_inst or norm_inst in GENERIC_INST_KEYS:
        return ""
    role_bucket = _classify_job_role_bucket(title)
    return f"{norm_inst}::{qty}::{role_bucket}"


def is_valid_official_url(url: Optional[str], allow_news_portals: bool = False) -> bool:
    if not url:
        return False
    u = str(url).strip().lower()
    if not (u.startswith("http://") or u.startswith("https://")):
        return False
    if any(sp in u for sp in (" ", "\n", "\t")):
        return False
    hints = OFFICIAL_DOMAIN_HINTS + (NEWS_EXTRA_DOMAIN_HINTS if allow_news_portals else ())
    return any(dom in u for dom in hints)


def extract_embedded_tr_dates(text: Optional[str]) -> List[date]:
    """Metin içindeki '04 Ekim 2026', '15.11.2026' gibi tarihleri çıkarır."""
    if not text:
        return []
    found: List[date] = []
    t = tr_lower(text)
    for m in re.finditer(r"\b(\d{1,2})\s+([a-zçğıöşü]+)\s+(20\d{2})\b", t):
        day = int(m.group(1))
        mon = TR_MONTH_MAP.get(m.group(2))
        yr = int(m.group(3))
        if mon and 1 <= day <= 31:
            try:
                found.append(date(yr, mon, day))
            except ValueError:
                pass
    for m in re.finditer(r"\b(\d{1,2})[./](\d{1,2})[./](20\d{2})\b", t):
        day, mon, yr = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mon <= 12 and 1 <= day <= 31:
            try:
                found.append(date(yr, mon, day))
            except ValueError:
                pass
    return found


def _to_date(val: Any) -> Optional[date]:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()[:10]
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def validate_job_record(
    *,
    title: Optional[str],
    institution: Optional[str],
    source_url: Optional[str],
    source_name: Optional[str] = "",
    start_date: Any = None,
    end_date: Any = None,
    created_at: Any = None,
    max_expired_days: int = 7,
    max_undated_age_days: int = 21,
    today: Optional[date] = None,
) -> Tuple[bool, str]:
    """
    Bir ilanın sitede yayınlanmaya / veritabanında tutulmaya uygun olup olmadığını denetler.
    Dönüş: (uygun_mu, red_sebebi)
    """
    ref_today = today or date.today()
    t = (title or "").strip()
    inst = (institution or "").strip()
    t_low = tr_lower(t)
    inst_low = tr_lower(inst)

    if len(t) < 8:
        return False, "baslik_cok_kisa"
    if FAKE_OR_TEST_RX.search(t_low) or FAKE_OR_TEST_RX.search(inst_low):
        return False, "sahte_veya_test_icerik"
    if not is_valid_official_url(source_url):
        return False, "gecersiz_veya_resmi_olmayan_url"

    sd = _to_date(start_date)
    ed = _to_date(end_date)
    cd = _to_date(created_at)

    # Tarih çelişkileri
    if sd and ed and ed < sd:
        return False, "celiskili_tarih_bitis_baslangictan_once"
    if ed and (ed.year < ref_today.year - 1 or ed > ref_today + timedelta(days=365)):
        return False, "mantiksiz_bitis_tarihi"

    # Başlıkta çok eski yıl (örn. 2024 ve öncesi) varsa
    years_in_title = [int(y) for y in re.findall(r"\b(20\d{2})\b", t)]
    if years_in_title and max(years_in_title) <= ref_today.year - 2:
        return False, "baslikta_cok_eski_yil"

    # Süresi dolmuş ilan kontrolü
    if ed is not None:
        days_expired = (ref_today - ed).days
        if days_expired > max_expired_days:
            return False, f"suresi_{days_expired}_gun_once_doldu"
    else:
        # Bitiş tarihi yoksa oluşturulma tarihine göre bayatlık kontrolü
        if cd is not None and (ref_today - cd).days > max_undated_age_days:
            return False, "bitis_tarihi_yok_ve_bayat"

    # Sınav sonucu / iptal / düzeltme ilanları: süresi geçmişse veya başvuruya açık değilse kaldır
    if NON_HIRING_RESULT_RX.search(t_low):
        return False, "alim_degil_sonuc_duyurusu"
    if CANCEL_OR_CORRECTION_RX.search(t_low) and (ed is None or ed < ref_today):
        return False, "suresi_gecmis_iptal_veya_duzeltme"

    return True, "ok"


def validate_news_record(
    *,
    title: Optional[str],
    summary: Optional[str] = "",
    content: Optional[str] = "",
    institution: Optional[str] = "",
    source_url: Optional[str] = "",
    publish_date: Any = None,
    max_age_days: int = 21,
    today: Optional[date] = None,
) -> Tuple[bool, str]:
    """
    Bir resmi haber veya editoryal makalenin güncel, gerçek ve kitleye uygun olup olmadığını denetler.
    """
    from scrapers.content_filter import ContentFilterEngine

    ref_today = today or date.today()
    t = re.sub(r"\s+", " ", (title or "").replace("\xa0", " ")).strip()
    t_low = tr_lower(t)
    t_nav = re.sub(r"^[^a-z0-9çğıöşü]+", "", t_low).strip()

    if len(t) < 18 or t_nav in GENERIC_NEWS_NAV_TITLES:
        return False, "baslik_cok_kisa_veya_genel_navigasyon"
    if MOJIBAKE_GARBLED_RX.search(t):
        return False, "bozuk_karakter_kodlamasi"
    if FAKE_OR_TEST_RX.search(t_low):
        return False, "sahte_veya_test_haber"
    if any(s in t_low for s in SYNTHETIC_NEWS_TITLES):
        return False, "sentetik_sablon_haber"
    if source_url and not is_valid_official_url(source_url, allow_news_portals=True):
        return False, "resmi_olmayan_haber_url"

    pd = _to_date(publish_date)
    if pd:
        if pd > ref_today + timedelta(days=2):
            return False, "gelecek_tarih_celiskisi"
        if (ref_today - pd).days > max_age_days:
            return False, f"haber_{ (ref_today - pd).days }_gun_eski"

    # Başlık içine gömülü tarih çelişkisi (örn: "04 Ekim 2026 ..." Kasım sonunda taze haber gibi durmasın)
    embedded_dates = extract_embedded_tr_dates(t)
    if embedded_dates:
        latest_emb = max(embedded_dates)
        if (ref_today - latest_emb).days > max_age_days:
            return False, f"basliktaki_tarih_bayat_{latest_emb.isoformat()}"

    # Eski yıl kontrolü
    years_in_title = [int(y) for y in re.findall(r"\b(20\d{2})\b", t)]
    if years_in_title and max(years_in_title) <= ref_today.year - 2:
        return False, "baslikta_cok_eski_yil"

    # Kitle & Protokol Filtresi (strict_mode=True)
    fres = ContentFilterEngine.filter_item(
        title=t,
        content=content or "",
        summary=summary or "",
        institution=institution or "",
        strict_mode=True,
    )
    if not fres.is_allowed:
        return False, f"icerik_filtresi:{fres.reject_reason or 'alakasiz'}"

    return True, "ok"


def prune_database_and_editorial(
    *,
    db_job_max_expired_days: int = 14,
    news_max_age_days: int = 21,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Veritabanındaki (job_announcements, official_news) ve editorial_news.json içindeki
    tarihi geçmiş, çelişkili, sahte, mükerrer ve alakasız kayıtları temizler.
    """
    from core.database import get_db
    from core.models import JobAnnouncement, OfficialNews

    stats: Dict[str, Any] = {
        "jobs_total_before": 0,
        "jobs_removed_hygiene": 0,
        "jobs_removed_duplicates": 0,
        "jobs_remaining": 0,
        "job_reasons": {},
        "news_total_before": 0,
        "news_removed": 0,
        "news_remaining": 0,
        "news_reasons": {},
        "editorial_before": 0,
        "editorial_removed": 0,
        "editorial_remaining": 0,
        "orphan_haber_dirs_removed": 0,
    }

    with get_db() as db:
        from scrapers.base import clean_scraped_text, extract_institution_from_title

        # 1. İLANLAR
        jobs = db.query(JobAnnouncement).order_by(JobAnnouncement.id.desc()).all()
        stats["jobs_total_before"] = len(jobs)
        seen_fp: set = set()
        seen_iq: set = set()
        seen_doc: set = set()
        to_delete_job_ids: List[int] = []
        valid_jobs: List[Tuple[JobAnnouncement, str, str, str]] = []

        for j in jobs:
            clean_title = clean_scraped_text(j.title)
            clean_inst = clean_scraped_text(j.institution)
            clean_pos = clean_scraped_text(j.position)

            if not clean_inst or clean_inst in (
                "Kamu Kurumu",
                "T.C. Kamu Kurumu",
                "Resmi Gazete İlanı",
                "T.C. Resmi Kurumu",
            ):
                extracted_inst = extract_institution_from_title(clean_title, fallback=clean_inst or "Kamu Kurumu")
                if extracted_inst and extracted_inst != clean_inst:
                    clean_inst = extracted_inst

            ok, reason = validate_job_record(
                title=clean_title,
                institution=clean_inst,
                source_url=j.source_url,
                source_name=j.source_name,
                start_date=j.application_start_date,
                end_date=j.application_end_date,
                created_at=j.created_at,
                max_expired_days=db_job_max_expired_days,
                max_undated_age_days=21,
            )
            if not ok:
                to_delete_job_ids.append(j.id)
                stats["jobs_removed_hygiene"] += 1
                key = reason.split("_")[0] if reason.startswith("suresi_") else reason
                stats["job_reasons"][key] = stats["job_reasons"].get(key, 0) + 1
                continue

            valid_jobs.append((j, clean_title, clean_inst, clean_pos))

        def _richness_key(entry: Tuple[JobAnnouncement, str, str, str]) -> tuple:
            job_obj, _, clean_inst_val, _ = entry
            is_sbb = 1 if (job_obj.source_name or "") == "SBB Kamu İlan" else 0
            has_doc = 1 if (job_obj.official_doc_url or "").strip() else 0
            has_pdf = 1 if (job_obj.pdf_path or "").strip() else 0
            has_real_inst = 1 if clean_inst_val not in ("", "Kamu Kurumu", "T.C. Kamu Kurumu", "T.C. Resmi Kurumu") else 0
            has_end = 1 if job_obj.application_end_date is not None else 0
            return (is_sbb, has_doc, has_pdf, has_real_inst, has_end, job_obj.id or 0)

        for j, clean_title, clean_inst, clean_pos in sorted(valid_jobs, key=_richness_key, reverse=True):
            # Mevcut "Cumhurbaşkanlığı" gibi yarım kesilmiş kurum adlarını da onar
            if clean_inst == "Cumhurbaşkanlığı":
                clean_inst = extract_institution_from_title(clean_title, fallback=clean_inst)
            fp = make_job_fingerprint(clean_inst, clean_title)
            iq_key = make_institution_quota_key(clean_inst, j.total_positions, clean_title)
            doc_key = (j.official_doc_url or "").strip().lower()
            is_dup = (
                (fp and fp in seen_fp)
                or (iq_key and iq_key in seen_iq)
                or (doc_key and doc_key in seen_doc)
            )
            if is_dup:
                to_delete_job_ids.append(j.id)
                stats["jobs_removed_duplicates"] += 1
                continue

            if not dry_run:
                if clean_title and clean_title != j.title:
                    j.title = clean_title[:340]
                if clean_inst and clean_inst != j.institution:
                    j.institution = clean_inst[:240]
                if clean_pos and clean_pos != j.position:
                    j.position = clean_pos[:290]

            if fp:
                seen_fp.add(fp)
            if iq_key:
                seen_iq.add(iq_key)
            if doc_key:
                seen_doc.add(doc_key)

        if to_delete_job_ids and not dry_run:
            for i in range(0, len(to_delete_job_ids), 200):
                chunk = to_delete_job_ids[i:i + 200]
                db.query(JobAnnouncement).filter(JobAnnouncement.id.in_(chunk)).delete(synchronize_session=False)
            db.commit()
        elif not dry_run:
            db.commit()

        stats["jobs_remaining"] = stats["jobs_total_before"] - len(to_delete_job_ids)

        # 2. RESMİ HABERLER
        news_rows = db.query(OfficialNews).order_by(OfficialNews.id.desc()).all()
        stats["news_total_before"] = len(news_rows)
        seen_news_fp: set = set()
        to_delete_news_ids: List[int] = []

        for n in news_rows:
            ok, reason = validate_news_record(
                title=n.title,
                summary=n.summary,
                content=n.content,
                institution=n.institution,
                source_url=n.source_url,
                publish_date=n.publish_date,
                max_age_days=news_max_age_days,
            )
            nfp = re.sub(r"[^a-z0-9çğıöşü]", "", tr_lower(n.title or ""))[:90]
            if not ok:
                to_delete_news_ids.append(n.id)
                stats["news_removed"] += 1
                rk = reason.split(":")[0]
                stats["news_reasons"][rk] = stats["news_reasons"].get(rk, 0) + 1
                continue
            if nfp and nfp in seen_news_fp:
                to_delete_news_ids.append(n.id)
                stats["news_removed"] += 1
                stats["news_reasons"]["mukerrer_haber"] = stats["news_reasons"].get("mukerrer_haber", 0) + 1
                continue
            if nfp:
                seen_news_fp.add(nfp)

        if to_delete_news_ids and not dry_run:
            db.query(OfficialNews).filter(OfficialNews.id.in_(to_delete_news_ids)).delete(synchronize_session=False)
            db.commit()

        stats["news_remaining"] = stats["news_total_before"] - len(to_delete_news_ids)

    # 3. EDİTORYAL HABERLER (editorial_news.json) + YETİM STATİK HTML KLASÖRLERİ
    ed_paths = [
        ROOT_DIR / "website" / "data" / "editorial_news.json",
        ROOT_DIR / "docs" / "data" / "editorial_news.json",
    ]
    primary_ed = ed_paths[0]
    kept_slugs: set = set()
    if primary_ed.exists():
        data = json.loads(primary_ed.read_text(encoding="utf-8"))
        arts = data.get("articles", [])
        stats["editorial_before"] = len(arts)
        kept = []
        seen_slugs = set()
        for a in arts:
            slug = str(a.get("slug") or "").strip()
            headline = str(a.get("headline") or a.get("title") or "").strip()
            excerpt = str(a.get("excerpt") or a.get("meta_description") or "")
            ok, _ = validate_news_record(
                title=headline,
                summary=excerpt,
                content=excerpt,
                institution=str(a.get("institution") or ""),
                source_url=str(a.get("source_url") or ""),
                publish_date=a.get("publish_date"),
                max_age_days=max(30, news_max_age_days),
            )
            if ok and slug and slug not in seen_slugs:
                seen_slugs.add(slug)
                kept.append(a)
                kept_slugs.add(slug)
            else:
                stats["editorial_removed"] += 1

        stats["editorial_remaining"] = len(kept)
        if not dry_run:
            data["articles"] = kept
            data.setdefault("meta", {})["total_approved"] = len(kept)
            data["meta"]["generated_at"] = datetime.now(timezone.utc).isoformat()
            raw_out = json.dumps(data, ensure_ascii=False, indent=2)
            for ep in ed_paths:
                ep.parent.mkdir(parents=True, exist_ok=True)
                ep.write_text(raw_out, encoding="utf-8")

        # Yetim haber/<slug>/ dizinlerini temizle
        for base in [ROOT_DIR / "website" / "haber", ROOT_DIR / "docs" / "haber"]:
            if not base.exists():
                continue
            for child in list(base.iterdir()):
                if child.is_dir() and child.name not in kept_slugs:
                    stats["orphan_haber_dirs_removed"] += 1
                    if not dry_run:
                        shutil.rmtree(child, ignore_errors=True)

    try:
        stats["orphan_pdfs"] = prune_orphan_documents(root_dir=ROOT_DIR, dry_run=dry_run)
    except Exception as pdf_ex:
        stats["orphan_pdfs"] = {"skipped": True, "reason": str(pdf_ex)[:180]}

    return stats


def prune_orphan_documents(
    root_dir: Path = ROOT_DIR,
    dry_run: bool = False,
    min_jobs_guard: int = 20,
    grace_hours: float = 24.0,
) -> Dict[str, Any]:
    """
    jobs.json (açık + arşiv tüm ilanlar) ve docs/website HTML sayfalarında artık
    hiçbir referansı kalmamış yetim PDF dosyalarını docs/documents/ ve
    website/documents/ altından güvenli biçimde temizler.
    """
    root_path = Path(root_dir)
    jobs_path = root_path / "website" / "data" / "jobs.json"
    if not jobs_path.exists():
        jobs_path = root_path / "docs" / "data" / "jobs.json"

    result: Dict[str, Any] = {
        "skipped": False,
        "dry_run": bool(dry_run),
        "jobs_count": 0,
        "referenced_count": 0,
        "kept": 0,
        "removed_count": 0,
        "removed_bytes": 0,
        "skipped_grace": 0,
    }

    if not jobs_path.exists():
        result["skipped"] = True
        result["reason"] = "jobs_json_missing"
        return result

    try:
        jobs_payload = json.loads(jobs_path.read_text(encoding="utf-8"))
        jobs = jobs_payload.get("jobs", []) if isinstance(jobs_payload, dict) else []
    except Exception as ex:
        result["skipped"] = True
        result["reason"] = f"jobs_json_error: {ex}"
        return result

    if not isinstance(jobs, list) or len(jobs) < min_jobs_guard:
        result["skipped"] = True
        result["reason"] = "insufficient_jobs"
        result["jobs_count"] = len(jobs) if isinstance(jobs, list) else 0
        return result

    result["jobs_count"] = len(jobs)

    doc_ref_rx = re.compile(r"documents/([A-Za-z0-9._-]+)")
    keep_names: set = set()
    for job in jobs:
        blob = json.dumps(job, ensure_ascii=False)
        for match_name in doc_ref_rx.findall(blob):
            keep_names.add(match_name)
        direct_pdf = job.get("direct_pdf_url") if isinstance(job, dict) else None
        if direct_pdf:
            pdf_name = Path(str(direct_pdf)).name
            if pdf_name:
                keep_names.add(pdf_name)

    for site_sub in ("docs", "website"):
        site_dir = root_path / site_sub
        if not site_dir.exists():
            continue
        for html_file in site_dir.rglob("*.html"):
            try:
                txt = html_file.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for match_name in doc_ref_rx.findall(txt):
                keep_names.add(match_name)

    result["referenced_count"] = len(keep_names)
    cutoff_ts = time.time() - (grace_hours * 3600.0) if grace_hours > 0 else None

    for rel_doc_dir in (("docs", "documents"), ("website", "documents")):
        doc_dir = root_path.joinpath(*rel_doc_dir)
        if not doc_dir.exists():
            continue
        for pdf_file in sorted(doc_dir.glob("*.pdf")):
            if not pdf_file.is_file():
                continue
            if pdf_file.name in keep_names:
                result["kept"] += 1
                continue
            try:
                st = pdf_file.stat()
            except OSError:
                continue
            if cutoff_ts is not None and st.st_mtime > cutoff_ts:
                result["skipped_grace"] += 1
                continue
            result["removed_count"] += 1
            result["removed_bytes"] += st.st_size
            if not dry_run:
                try:
                    pdf_file.unlink()
                except OSError:
                    result["removed_count"] -= 1
                    result["removed_bytes"] -= st.st_size

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi — İçerik Hijyeni ve Temizlik Motoru")
    parser.add_argument("--prune", action="store_true", help="DB ve editorial_news.json üzerinde kalıcı temizlik uygular")
    parser.add_argument("--dry-run", action="store_true", help="Silme yapmadan neyin temizleneceğini raporlar")
    parser.add_argument("--prune-pdfs", action="store_true", help="DB bağlantısı gerektirmeden yalnızca yetim PDF dosyalarını temizler")
    parser.add_argument("--pdf-grace-hours", type=float, default=24.0, help="Yetim PDF silme öncesi koruma penceresi (saat, varsayılan: 24)")
    parser.add_argument("--max-expired-days", type=int, default=14, help="DB'de tutulacak max süresi geçmiş ilan günü (varsayılan: 14)")
    parser.add_argument("--news-max-age-days", type=int, default=21, help="Haberler için max gün (varsayılan: 21)")
    args = parser.parse_args()

    if args.prune_pdfs:
        res_pdf = prune_orphan_documents(
            root_dir=ROOT_DIR,
            dry_run=args.dry_run,
            grace_hours=args.pdf_grace_hours,
        )
        mode_pdf = "DRY-RUN" if args.dry_run else "PRUNE APPLIED"
        print(f"🧹 [{mode_pdf}] Yetim PDF Raporu:")
        print(json.dumps(res_pdf, ensure_ascii=False, indent=2))
        return

    res = prune_database_and_editorial(
        db_job_max_expired_days=args.max_expired_days,
        news_max_age_days=args.news_max_age_days,
        dry_run=args.dry_run or not args.prune,
    )
    mode = "DRY-RUN" if (args.dry_run or not args.prune) else "PRUNE APPLIED"
    print(f"🧹 [{mode}] İçerik Hijyen Raporu:")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
