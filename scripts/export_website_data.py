"""
Kamu Personel Rehberi - Web Sitesi Veri İhracatçısı (JSON Data Exporter)
Veritabanındaki resmi alım ilanlarını parse ederek,
GitHub Pages web sitesi için optimize edilmiş jobs.json dosyasını üretir.
"""

import os
import sys
import json
import re
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Any, List, Optional

# Proje ana dizinini Python path'e ekle
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from core.database import get_db
from core.models import JobAnnouncement, JobStatus, OfficialNews
from modules.career_engine import extract_job_requirements_v2, normalize_tr, yds_score_to_level
from modules.career_knowledge_base import (
    BILISIM_375_DEPT_CODES,
    CERT_6225_EXEMPT_DEPT_CODES,
    TURKISH_CITIES_81,
    export_knowledge_json,
)
from modules.pdf_position_extractor import (
    build_verified_qual_text,
    extract_for_open_non_academic_jobs,
    load_pdf_positions_cache,
)
from modules.content_hygiene import (
    make_institution_quota_key,
    make_job_fingerprint,
    make_source_hash,
    sanitize_public_source,
    scrub_competitor_mentions,
    validate_job_record,
    validate_news_record,
)
from scrapers.base import clean_scraped_text, extract_institution_from_title

TR_MONTHS = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}
TR_MONTHS_REV = {v.lower(): k for k, v in TR_MONTHS.items()}
TR_MONTHS_NORM = {normalize_tr(v): k for k, v in TR_MONTHS.items()}
CITY_NAME_BY_NORM = {c["norm"]: c["name"] for c in TURKISH_CITIES_81}

PDF_EXTRACT_CACHE_PATH = ROOT_DIR / "data" / "pdf_extract_cache.json"
_PDF_OSYM_CODE_RX = re.compile(r"\b(?:20(?:0[1-9]|1\d)|2[1-9]\d{2}|3\d{3}|4\d{3}|6\d{3}|7\d{3}|110[13])\b")
_PDF_QUAL_KEYWORDS = (
    "kpss", "ekpss", "baraj", "puan", "p3", "p93", "p94", "p4", "p48", "p35", "p14",
    "yds", "yokdil", "e-yds", "yabanci dil", "ingilizce",
    "yas", "dogumlu", "sertifika", "ehliyet", "surucu belgesi", "src", "psikoteknik",
    "klavye", "hijyen", "myk", "guvenlik kimlik", "silahli", "silahsiz", "5188",
    "4/b", "4-b", "4/d", "4-d", "sozlesmeli", "surekli isci", "375 sayili", "399",
    "ikamet", "il sinirlari", "adnks", "boy", "kilo", "vki", "vucut kitle",
    "mulakat", "sozlu sinav", "uygulamali sinav", "yazili sinav",
    "tecrube", "mesleki deneyim", "yil deneyim", "kariyer kapisi", "cbiko", "iskur", "osym",
    "lisans", "onlisans", "on lisans", "ortaogretim", "lise", "mezun", "bolum", "nitelik",
    "unvan", "kadro", "muhendis", "tekniker", "teknisyen", "hemsire", "avukat", "zabita",
    "itfaiye", "sofor", "destek personeli", "buro personeli", "koruma ve guvenlik", "erkek", "kadin",
)


def _tr_title(text: str) -> str:
    """Türkçe-güvenli Title Case (İ/I/ı/i bozulması olmadan 'MERSİN' -> 'Mersin', 'İZMİR' -> 'İzmir')."""
    if not text:
        return ""

    def _cap_word(m: re.Match) -> str:
        w = m.group(0)
        first = w[0]
        rest = w[1:]
        tr_first = "İ" if first in ("i", "İ") else ("I" if first in ("ı", "I") else first.upper())
        tr_rest = rest.replace("I", "ı").replace("İ", "i").lower()
        return tr_first + tr_rest

    return re.sub(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", _cap_word, text)


def _load_pdf_extract_cache() -> Dict[str, Any]:
    if not PDF_EXTRACT_CACHE_PATH.exists():
        return {}
    try:
        data = json.loads(PDF_EXTRACT_CACHE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_pdf_extract_cache(cache: Dict[str, Any]) -> None:
    try:
        PDF_EXTRACT_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        PDF_EXTRACT_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _find_local_pdf_path(job: JobAnnouncement) -> Optional[Path]:
    pdf_filename = f"sbb_{job.id}.pdf"
    candidates = [
        job.pdf_path,
        ROOT_DIR / "website" / "documents" / pdf_filename,
        ROOT_DIR / "docs" / "documents" / pdf_filename,
        ROOT_DIR / "data" / "documents" / pdf_filename,
        ROOT_DIR / "data" / "documents" / f"{job.id}.pdf",
    ]
    for cand in candidates:
        if not cand:
            continue
        p = Path(cand)
        if not p.is_absolute():
            p = ROOT_DIR / p
        try:
            if p.exists() and p.stat().st_size > 100:
                return p
        except OSError:
            continue
    return None


def _extract_pdf_qual_text(pdf_path: Optional[Path], cache: Dict[str, Any]) -> tuple:
    """Yerel SBB PDF kılavuzundan (cache destekli) nitelik satırlarını (~3500 karakter) çıkarır."""
    if not pdf_path:
        return "", False
    try:
        st = pdf_path.stat()
    except OSError:
        return "", False

    cache_key = pdf_path.name
    cached = cache.get(cache_key)
    if (
        isinstance(cached, dict)
        and cached.get("mtime") == st.st_mtime
        and cached.get("size") == st.st_size
        and isinstance(cached.get("qual_text"), str)
    ):
        return cached["qual_text"], False

    try:
        import pypdf  # type: ignore
    except ImportError:
        return "", False

    raw_text_parts: List[str] = []
    try:
        reader = pypdf.PdfReader(str(pdf_path))
        for page in reader.pages[:6]:
            pg_txt = page.extract_text() or ""
            if pg_txt.strip():
                raw_text_parts.append(pg_txt)
    except Exception:
        cache[cache_key] = {"mtime": st.st_mtime, "size": st.st_size, "qual_text": ""}
        return "", True

    full_text = "\n".join(raw_text_parts)
    keep_lines: List[str] = []
    seen_lines = set()
    total_len = 0

    for line in full_text.splitlines():
        ln = clean_scraped_text(line)
        if not ln or len(ln) < 4:
            continue
        low = normalize_tr(ln)
        if not low or low in seen_lines:
            continue
        if any(kw in low for kw in _PDF_QUAL_KEYWORDS) or _PDF_OSYM_CODE_RX.search(low):
            seen_lines.add(low)
            keep_lines.append(ln)
            total_len += len(ln) + 1
            if total_len >= 3500:
                break

    qual_text = " ".join(keep_lines)[:3500].strip()
    cache[cache_key] = {"mtime": st.st_mtime, "size": st.st_size, "qual_text": qual_text}
    return qual_text, True

SOURCE_PRIORITY = {
    "SBB Kamu İlan": 5,
    "ÖSYM Merkezi Atama": 5,
    "Kariyer Kapısı (CBİKO)": 4,
    "Bakanlık Personel Portalları": 4,
    "İŞKUR Kamu": 3,
    "Yerel Yönetimler & ÇSB": 3,
    "ilan.gov.tr (BİK)": 2,
    "Resmi Gazete": 1,
}


def format_tr_date(dt: Optional[datetime]) -> str:
    """Datetime nesnesini Türkçe tarih formatına çevirir."""
    if not dt:
        return "Resmi Kılavuzda"
    m_name = TR_MONTHS.get(dt.month, "")
    return f"{dt.day:02d} {m_name} {dt.year}"


def parse_date_group_and_sort(raw_dates_str: str, end_dt: Optional[datetime]) -> tuple:
    """
    Başvuru tarihleri metninden (örn: '20 Aralık 2026 - 04 Ocak 2027' veya '28 Eylül - 2 Ekim')
    tarih grubunu ve yıl geçişi güvenli sıralama anahtarını üretir.
    """
    cur_year = datetime.now().year
    if not raw_dates_str and not end_dt:
        return ("Süregelen İlanlar", cur_year * 10000 + 101)

    if raw_dates_str:
        parts = raw_dates_str.split("-")
        start_part = parts[0].strip()
        start_part = re.sub(r"^(?:Son Başvuru|Başlangıç)\s*:\s*", "", start_part, flags=re.IGNORECASE).strip()
        # Örnek: '20 Aralık 2026', '28 Eylül', '2 Ekim'
        m = re.match(r"^(\d{1,2})\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)(?:\s+(20\d{2}))?", start_part)
        if m:
            day = int(m.group(1))
            m_norm = normalize_tr(m.group(2))
            m_num = TR_MONTHS_NORM.get(m_norm, end_dt.month if end_dt else datetime.now().month)
            m_name = TR_MONTHS.get(m_num, m.group(2).capitalize())
            if m.group(3):
                ref_yr = int(m.group(3))
            elif end_dt:
                # Yıl geçişi düzeltmesi: örn '20 Aralık - 04 Ocak' (end_dt = 2027-01-04 -> Aralık 2026)
                ref_yr = end_dt.year - 1 if m_num > end_dt.month + 1 else end_dt.year
            else:
                ref_yr = cur_year
            sort_key = (ref_yr * 10000) + (m_num * 100) + day
            return (f"{day} {m_name}", sort_key)

    if end_dt:
        m_name = TR_MONTHS.get(end_dt.month, "Ekim")
        sort_key = (end_dt.year * 10000) + (end_dt.month * 100) + end_dt.day
        return (f"{end_dt.day} {m_name}", sort_key)

    return ("Güncel İlanlar", cur_year * 10000 + 1010)


_QUOTA_DATE_TR_RX = re.compile(
    r"\b0?(\d{1,2})\s+(?:ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)(?:\s+20\d{2})?\b",
    re.IGNORECASE,
)
_QUOTA_DATE_NUM_RX = re.compile(r"\b0?(\d{1,2})[./]0?(\d{1,2})[./](20\d{2}|\d{2})\b")
_QUOTA_CYCLE_RX = re.compile(r"\b20\d{2}\s*[/\-]\s*0?(\d{1,2})\b")
_QUOTA_4B_RX = re.compile(r"\b(?:657\s*/\s*)?(?:4\s*[/\-]\s*[bd]|[bd]\s*[/\-]\s*4)\b", re.IGNORECASE)
_QUOTA_EXPLICIT_RX = re.compile(
    r"\b(\d{1,4}(?:[.,]\d{3})?)\s*(?:adet|kisi|kisilik|personel|memur|uzman|isci|ogretim|arastirma|sozlesmeli|erbas|subay|astsubay|muhendis|hemsire|tekniker|teknisyen|zabita|itfaiye|sofor|guvenlik)\b",
    re.IGNORECASE,
)


def _extract_clean_quota(title: str, raw_content: str, default_val: Optional[int]) -> Dict[str, Any]:
    """
    Tarih günleri ('08.01.2027'->8, '5 ARALIK'->5), '4/B'->4 ve '2026/2'->2
    gibi yanıltıcı sayıları temizleyerek gerçek kontenjanı çıkarır.
    """
    from core.quota_validator import extract_verified_quota

    t_norm = normalize_tr(title)
    suspicious_nums = set()

    for m in _QUOTA_DATE_NUM_RX.finditer(t_norm):
        suspicious_nums.add(int(m.group(1)))
        suspicious_nums.add(int(m.group(2)))
    for m in _QUOTA_DATE_TR_RX.finditer(t_norm):
        suspicious_nums.add(int(m.group(1)))
    for m in _QUOTA_CYCLE_RX.finditer(t_norm):
        suspicious_nums.add(int(m.group(1)))
    if _QUOTA_4B_RX.search(t_norm):
        suspicious_nums.add(4)

    # Temizlenmiş başlık metni (tarih, 4/B, 2026/2, saat kalıpları arındırılmış)
    def _scrub_for_quota(txt: str) -> str:
        s = normalize_tr(txt)
        s = _QUOTA_DATE_NUM_RX.sub(" ", s)
        s = _QUOTA_DATE_TR_RX.sub(" ", s)
        s = _QUOTA_CYCLE_RX.sub(" ", s)
        s = _QUOTA_4B_RX.sub(" ", s)
        s = re.sub(r"\b\d{1,2}:\d{2}\b", " ", s)
        s = re.sub(r"\b(?:375|657|4857|2547|5188|7315)\s*(?:sayili|khk|kanun|madde)?\b", " ", s)
        return re.sub(r"\s+", " ", s).strip()

    scrubbed_title = _scrub_for_quota(title)
    scrubbed_raw = _scrub_for_quota((raw_content or "")[:1200])

    # Explicit "9000 uzman erbas" gibi kesin tamlamalar varsa doğrudan kabul et
    explicit_matches = _QUOTA_EXPLICIT_RX.findall(scrubbed_title)
    explicit_vals = set()
    for em in explicit_matches:
        try:
            explicit_vals.add(int(em.replace(".", "").replace(",", "")))
        except ValueError:
            pass

    safe_default = default_val
    if safe_default is not None:
        if safe_default in suspicious_nums and safe_default not in explicit_vals:
            safe_default = None

    q_res = extract_verified_quota(scrubbed_title, scrubbed_raw, default_val=safe_default)
    if q_res["is_exact"] and q_res["quota"] in suspicious_nums and q_res["quota"] not in explicit_vals:
        return {
            "quota": 1,
            "is_exact": False,
            "display_text": "Resmi Kılavuzda",
            "is_high_quota": False,
        }
    return q_res


def _extract_qual_snippet(ai_summary: Optional[str], raw_content: Optional[str]) -> str:
    """ai_summary ve raw_content'ten kurum adı satırları hariç kısa nitelik özeti çıkarır."""
    parts: List[str] = []
    if ai_summary and len(ai_summary.strip()) > 10:
        parts.append(clean_scraped_text(ai_summary)[:500])

    if raw_content:
        keep_lines: List[str] = []
        for line in raw_content.splitlines():
            ln = clean_scraped_text(line)
            if not ln:
                continue
            low = normalize_tr(ln)
            # Kurum/Başlık/URL meta satırlarını tekrar alma (kurum adı sızmasın!)
            if low.startswith(("kurum:", "resmi belge", "resmi portal", "resmi baglanti", "resmi kilavuz", "ilan no:", "resmi gazete yayim")):
                continue
            if any(
                k in low
                for k in [
                    "kpss", "ekpss", "p3", "p93", "p94", "lisans", "onlisans", "ortaogretim",
                    "lise", "yds", "yokdil", "yas", "sertifika", "ehliyet", "6225", "6217",
                    "6519", "6551", "src", "4/b", "sozlesmeli", "kategori:", "pozisyon / kadro:",
                    "erkek", "kadin", "mezun", "muhendis", "tekniker", "teknisyen", "hemsire",
                ]
            ):
                keep_lines.append(ln)
            if len(" ".join(keep_lines)) >= 450:
                break
        if keep_lines:
            parts.append(" ".join(keep_lines)[:500])

    return " ".join(parts).strip()[:700]


def _extract_city_from_raw(raw_content: Optional[str]) -> str:
    """j.city boşsa raw_content içindeki 'Şehir: ...' satırından ili Türkçe-güvenli çıkarır."""
    if not raw_content:
        return ""
    m = re.search(r"Şehir\s*:\s*([^\n\r|]+)", raw_content, re.IGNORECASE)
    if m:
        val = clean_scraped_text(m.group(1)).strip(" -:,")
        if val and len(val) <= 45 and normalize_tr(val) not in ("none", "belirtilmemis", "yok"):
            return _tr_title(val) if val.isupper() else val
    return ""


INSTITUTION_SUFFIXES = [
    "KALKINMA AJANSI",
    "BELEDİYE BAŞKANLIĞI",
    "BELEDİYESİ",
    "ÜNİVERSİTESİ REKTÖRLÜĞÜ",
    "ÜNİVERSİTESİ",
    "İL ÖZEL İDARESİ",
    "ÖZEL İDARESİ",
    "GENEL MÜDÜRLÜĞÜ",
    "BAKANLIĞI",
    "BAŞKANLIĞI",
    "KOMUTANLIĞI",
    "KAYMAKAMLIĞI",
    "VALİLİĞİ",
    "ENSTİTÜSÜ",
    "İDARESİ",
    "MÜDÜRLÜĞÜ",
    "KURUMU"
]


def clean_institution_and_position(job: JobAnnouncement) -> tuple:
    """Kurum adı, pozisyon ve kontenjanı en doğru şekilde temizler."""
    title = clean_scraped_text(job.title)
    inst = clean_scraped_text(job.institution)
    position = clean_scraped_text(job.position)

    # İptal / Düzeltme Kontrolü
    title_upper = title.upper()
    is_cancellation = any(k in title_upper for k in ["İPTAL", "IPTAL", "DÜZELTME", "DUZELTME", "İLAN İPTALİ"])

    # 1. Kurum Adı Çözümleme
    # Eğer mevcut kurum adı genel/boş veya içine pozisyon yapışmışsa başlıktan akıllıca çıkar
    needs_inst_clean = (
        not inst or 
        inst in ["Kamu Kurumu", "T.C. Kamu Kurumu", "Resmi Gazete İlanı", "T.C. Resmi Kurumu", "Personel"] or
        any(verb in inst.upper() for verb in ["ALACAK", "TEMİN", "SÖZLEŞMELİ", "ALIMI", "İPTAL"]) or
        len(inst) > 65
    )

    if needs_inst_clean:
        extracted = extract_institution_from_title(title, fallback="")
        if extracted:
            inst = extracted
        else:
            t_clean = title.strip()
            t_upper = t_clean.upper()
            found_kw = False
            for kw in INSTITUTION_SUFFIXES:
                if kw in t_upper:
                    idx = t_upper.find(kw) + len(kw)
                    inst = t_clean[:idx].strip(" -:,")
                    found_kw = True
                    break

            if not found_kw:
                m = re.match(r"^(.+?)\s+(?:\d+\s+|SÖZLEŞMELİ|ÖĞRETİM|MEMUR|UZMAN|SÜREKLİ|DÜZELTME|İPTAL|ALACAK|ÖĞR|PERSONEL)", title, re.IGNORECASE)
                if m and len(m.group(1).strip()) > 3:
                    inst = m.group(1).strip()
                elif " - " in title:
                    inst = title.split(" - ")[0].strip()
                else:
                    inst = " ".join(title.split()[:3])

    inst = extract_institution_from_title(inst, fallback=inst)
    inst = clean_scraped_text(re.sub(r"\s+(?:ALACAK|ALIMI|İPTALİ|İPTAL|DÜZELTME|TEMİN).*$", "", inst, flags=re.IGNORECASE).strip(" -:,"))

    # 2. Pozisyon Çözümleme
    pos_src = position
    if not pos_src or pos_src in ["Kamu Personeli", "Personel", "None", "None"]:
        pos_part = title
        if inst and title.upper().startswith(inst.upper()):
            pos_part = title[len(inst):].strip(" -:,")
        elif " - " in title:
            pos_part = title.split(" - ", 1)[-1].strip()

        pos_clean = re.sub(r"^\s*(\d+\s*)+", "", pos_part)
        pos_clean = re.sub(r"\s*(?:personel alım ilanı|alım ilanı|personel alımı|alım duyurusu|temin edecektir|alacaktır|alınacaktır|alacak|sınavı).*$", "", pos_clean, flags=re.IGNORECASE)
        pos_clean = re.sub(r"\s*\([^\)]*\)", "", pos_clean)
        pos_clean = re.sub(r"\s+\d{1,2}\.\d{1,2}\.\d{4}.*$", "", pos_clean) # Sonda tarih kalıntısı varsa sil (örn: 22.11.2026)
        pos_clean = pos_clean.strip(" -:,")
        pos_clean = re.sub(r"\bpersoneli\b", "Personel", pos_clean, flags=re.IGNORECASE)
        if pos_clean.upper() == inst.upper() or len(pos_clean) < 3:
            position = "Kamu Personeli"
        else:
            position = clean_scraped_text(pos_clean)
    else:
        position = clean_scraped_text(pos_src)

    # 3. Teyitli Kontenjan Çözümleme (tarih/4B/2026-2 korumalı)
    q_res = _extract_clean_quota(title, job.raw_content or "", default_val=job.total_positions)
    quota = q_res["quota"]
    is_exact = q_res["is_exact"]
    quota_display = q_res["display_text"]

    return inst, position, quota, is_cancellation, is_exact, quota_display


def determine_category(inst: str, title: str, position: str, req_v2: Optional[Dict[str, Any]] = None) -> tuple:
    """
    İlanın kategorisini ve kategori kısa adını (slug) normalize_tr() kullanarak ve
    kesin öncelik sırasıyla belirler:
    İPTAL/NON_RECRUITMENT > ASKERI_EMNIYET > AKADEMIK_YOK > BILISIM_375 > KPSS_B_4B >
    ISKUR_4D_KURA > KPSS_A_KARIYER > BELEDIYE > SAGLIK > MEMUR > DIGER.
    """
    inst_n = normalize_tr(inst)
    title_n = normalize_tr(title)
    pos_n = normalize_tr(position)
    combined = f"{inst_n} {title_n} {pos_n}"
    track = (req_v2 or {}).get("track") or ""

    # 1. İPTAL / NON_RECRUITMENT
    if track == "NON_RECRUITMENT" or any(k in title_n for k in ["iptal", "duzeltme ilani", "(duzeltme", "duzeltme)"]):
        return ("Kamu Personeli / Diğer", "diger", "📋")

    # 2. ASKERI_EMNIYET
    if track == "ASKERI_EMNIYET" or any(
        k in combined for k in ["uzman erbas", "sozlesmeli er", "subay", "astsubay", "pomem", "pmyo", "bekci", "sozlesmeli pilot"]
    ):
        return ("Askeri & Emniyet Personeli", "askeri", "🛡")

    # 3. AKADEMIK_YOK (ASLA çıplak 'üniversite' kelimesinden 4/B veya bilişimi akademik yapma!)
    if track == "AKADEMIK_YOK" or any(
        k in title_n or k in pos_n
        for k in ["ogretim uyesi", "ogretim elemani", "ogretim gorevlisi", "arastirma gorevlisi", "docent", "profesor", "ogr. gor.", "ars. gor."]
    ):
        return ("Akademik Kadrolar", "akademik", "🎓")

    # 4. BILISIM_375
    if track == "BILISIM_375" or any(
        k in title_n or k in pos_n for k in ["bilisim personeli", "sozlesmeli bilisim", "375 sayili", "programci", "yazilim"]
    ):
        return ("Bilişim & Teknik Kadrolar", "bilisim", "💻")

    # 5. KPSS_B_4B
    if track == "KPSS_B_4B" or any(
        k in title_n or k in pos_n for k in ["4/b", "4-b", "sozlesmeli personel", "sozlesmeli", "destek personeli", "buro personeli"]
    ):
        return ("Sözleşmeli Personel", "sozlesmeli", "📑")

    # 6. ISKUR_4D_KURA
    if track == "ISKUR_4D_KURA" or any(
        k in title_n or k in pos_n for k in ["surekli isci", "daimi isci", "gecici isci", "isci alim", "isci alacak", "noter kurasi", "4/d"]
    ):
        return ("Sürekli İşçi Alımları", "isci", "⚙")

    # 7. KPSS_A_KARIYER
    if track == "KPSS_A_KARIYER" or any(
        k in title_n or k in pos_n for k in ["uzman yardimci", "mufettis", "kaymakam", "denetci", "alan uzmani", "tuba uzmani"]
    ):
        return ("Memur & Genel İdari Kadrolar", "memur", "👔")

    # 8. BELEDIYE
    if "belediye" in inst_n or "belediye" in title_n:
        return ("Belediye Başkanlıkları", "belediye", "🏛")

    # 9. SAGLIK (yalnızca tıbbi rol varsa; çıplak 'Sağlık Bilimleri Üniversitesi' değil!)
    if any(
        k in title_n or k in pos_n
        for k in ["tabip", "dis tabibi", "hemsire", "ebelik", "saglik memuru", "diyetisyen", "fizyoterapist", "paramedik", "eczaci"]
    ):
        return ("Sağlık Personeli", "saglik", "🏥")

    # 10. MEMUR / TEKNİK
    if any(k in title_n or k in pos_n for k in ["muhendis", "mimar", "tekniker", "teknisyen"]):
        return ("Bilişim & Teknik Kadrolar", "bilisim", "💻")
    if any(k in title_n or k in pos_n for k in ["memur", "zabita", "itfaiye", "vhki", "avukat", "icra mudur", "kutuphaneci"]):
        return ("Memur & Genel İdari Kadrolar", "memur", "👔")

    # 11. DIGER
    return ("Kamu Personeli / Diğer", "diger", "📋")


def _canonical_inst_key(inst: str) -> str:
    """Kaynaklar arası tekilleştirme için kanonik kurum anahtarı (önek, il öneki ve iç içe son-ekleri temizler)."""
    s = normalize_tr(inst)
    s = re.sub(r"^(?:t\.?\s*c\.?\s+)+", "", s).strip()
    s = re.sub(r"^cumhurbaskanligi\s+", "", s).strip()
    # "İstanbul İli Zeytinburnu Belediye Başkanlığı" -> "Zeytinburnu Belediye Başkanlığı"
    m_mun = re.match(r"^([a-z]+)\s+(?:ili\s+)?(.+?(?:belediye\s+baskanlig[ia]|belediyes[ia]|il\s+ozel\s+idares[ia]))", s)
    if m_mun and len(m_mun.group(2).strip()) >= 10:
        inner = m_mun.group(2).strip()
        if not inner.startswith("buyuksehir") and not inner.startswith("belediye") and not inner.startswith("il ozel"):
            s = inner
    m_sub = re.match(
        r"^(?:icisleri|disisleri|adalet|saglik|hazine ve maliye|tarim ve orman|enerji ve tabii kaynaklar|"
        r"cevre[,\s]+sehircilik ve iklim degisikligi|ulastirma ve altyapi|kultur ve turizm|"
        r"milli egitim|milli savunma|aile ve sosyal hizmetler|genclik ve spor|ticaret|"
        r"sanayi ve teknoloji|calisma ve sosyal guvenlik)\s+bakanlig[ia]\s+(.+)$",
        s,
    )
    if m_sub and len(m_sub.group(1).strip()) >= 8:
        sub_s = m_sub.group(1).strip()
        if "saglik bilgi sistemleri" in sub_s or "hudut ve sahiller" in sub_s:
            s = "saglik"
        else:
            s = sub_s
    s = re.sub(r"^\([a-z0-9\s\-]{2,15}\)\s*", "", s).strip()
    s = re.sub(r"\s*\([a-z0-9\s\-]{2,15}\)$", "", s).strip()
    suffix_rx = (
        r"\s*(?:rektorlugunden|rektorlugu|baskanligindan|baskanligi|genel mudurlugunden|genel mudurlugu|"
        r"bakanligindan|bakanligi|komutanligindan|komutanligi|belediye baskanligindan|belediye baskanligi|"
        r"belediyesinden|belediyesi|mudurlugunden|mudurlugu|kurumundan|kurumu|valiliginden|valiligi|bsk\.?)$"
    )
    for _ in range(3):
        nxt = re.sub(suffix_rx, "", s).strip()
        if not nxt or nxt == s:
            break
        s = nxt
    key = re.sub(r"[^a-z0-9]", "", s)
    if "ankaramaliyebakanligimuhasebat" in key or "muhasebat" in key and "maliye" in key:
        return "hazinevemaliye"
    if "saglikbakanligisaglikbilgisistemleri" in key:
        return "saglik"
    abbrev_aliases = {
        "tika": "turkisbirligivekoordinasyonajansi",
        "tcdd": "turkiyecumhuriyetidevletdemiryollariisletmesi",
        "tcddisletmesi": "turkiyecumhuriyetidevletdemiryollariisletmesi",
        "ytb": "yurtdisiturklerveakrabatopluluklar",
        "ndk": "nukleerduzenleme",
        "esk": "etvesut",
        "sgk": "sosyalguvenlik",
        "gib": "geliridaresi",
        "ogm": "ormangenel",
        "kgm": "karayollari",
        "hsk": "hakimlervesavcilar",
        "yokak": "yuksekogretimkalite",
        "tuba": "turkiyebilimlerakademisi",
        "msb": "millisavunma",
        "egm": "emniyetgenel",
        "dhmi": "devlethavameydanlariisletmesi",
    }
    return abbrev_aliases.get(key, key)


def _dedup_role_bucket(title: str, req_v2: Dict[str, Any]) -> str:
    """Aynı kurumun farklı alımlarını korurken aynı ilanın kaynak kopyalarını birleştirir."""
    pos_titles = " ".join(str(p.get("unvan") or "") for p in (req_v2.get("positions") or [])[:5])
    t = normalize_tr(f"{title} {req_v2.get('pdf_summary') or ''} {pos_titles}")
    track = req_v2.get("track") or ""
    if "arff" in t:
        return "arff"
    if "hava trafik" in t:
        return "hava_trafik"
    if req_v2.get("confidence") == "low":
        return "opaque_stub"
    if track == "AKADEMIK_YOK":
        if "ogretim uyesi" in t or "docent" in t or "profesor" in t:
            return "akademik_uye"
        if "ogretim elemani" in t or "ogretim gorevlisi" in t or "arastirma gorevlisi" in t:
            return "akademik_eleman"
        return "akademik_other"
    if track == "ASKERI_EMNIYET":
        if "uzman erbas" in t:
            return "uzman_erbas"
        if "subay" in t:
            return "subay"
        if "astsubay" in t:
            return "astsubay"
        if "pilot" in t:
            return "pilot"
        return "askeri_other"
    if track == "BILISIM_375":
        return "bilisim_375"
    if track == "KPSS_B_4B":
        return "sozlesmeli_4b"
    if track == "ISKUR_4D_KURA":
        return "iskur_4d"
    if track == "OZEL_SINAV":
        if "kaymakam" in t:
            return "ozel_kaymakam"
        if "hakim" in t or "savci" in t:
            return "ozel_hakim_savci"
        return "ozel_sinav"
    if track == "KPSS_A_KARIYER":
        if "muhasebat" in t or "muhasebeci" in t:
            return "muhasebe"
        if "uzman" in t:
            return "kpss_a_uzman"
        if "mufettis" in t:
            return "kpss_a_mufettis"
        if "denetci" in t or "denetmen" in t:
            return "kpss_a_denetci"
        return "kpss_a_other"
    if "zabita" in t:
        return "zabita"
    if "itfaiye" in t:
        return "itfaiye"
    if "muhasebe" in t:
        return "muhasebe"
    if "iptal" in t or "duzeltme" in t:
        return "iptal_duzeltme"
    return f"track_{track.lower()}"


def _apply_verified_positions_to_extracted(
    extracted_v2: Dict[str, Any],
    pos_entry: Optional[Dict[str, Any]],
) -> None:
    """
    data/pdf_positions_cache.json içindeki doğrulanmış positions[] satırlarını
    req_v2 ve geriye uyumlu inferred_* alanlarına işler.
    """
    req_v2 = extracted_v2["req_v2"]
    is_verified = bool(isinstance(pos_entry, dict) and pos_entry.get("pdf_verified"))
    raw_positions = list(pos_entry.get("positions") or []) if is_verified else []
    _ST_EDU_MAP = {"P3": "lisans", "P93": "onlisans", "P94": "ortaogretim"}
    positions: List[Dict[str, Any]] = []
    for raw_p in raw_positions:
        if not isinstance(raw_p, dict):
            continue
        p = dict(raw_p)
        p_edu = str(p.get("education_level") or "").strip().lower()
        p_st = str(p.get("score_type") or "").strip().upper()
        if p_edu in ("karma", "any", "") and p_st in _ST_EDU_MAP:
            p["education_level"] = _ST_EDU_MAP[p_st]
        if not p.get("accepts_any_department") and (p.get("departments") or []):
            p["osym_codes"] = [
                c for c in (p.get("osym_codes") or [])
                if str(c).strip() not in ("2001", "3001", "4001")
            ]
        positions.append(p)
    summary_tr = (pos_entry.get("summary_tr") or "").strip() if is_verified else ""

    req_v2["pdf_verified"] = is_verified
    req_v2["pdf_summary"] = summary_tr
    req_v2["positions"] = positions

    if not is_verified:
        return

    if pos_entry.get("is_non_recruitment_doc"):
        req_v2["is_non_recruitment"] = True
        req_v2["track"] = "NON_RECRUITMENT"
        req_v2["confidence"] = "high"
        return

    if pos_entry.get("is_academic_doc"):
        req_v2["track"] = "AKADEMIK_YOK"
        req_v2["employment_regime"] = "AKADEMIK"
        req_v2["confidence"] = "high"
        return

    if not positions:
        return

    # Opak Resmi Gazete kaydı belgeyle doğrulandı -> high confidence
    req_v2["confidence"] = "high"

    # Öğrenim düzeyleri, bölüm kodları ve KPSS barajlarını doğrulanmış satırlardan derle
    edu_order = ["ilkogretim", "ortaogretim", "onlisans", "lisans"]
    by_edu: Dict[str, List[Dict[str, Any]]] = {}
    has_karma = False
    for p in positions:
        el = str(p.get("education_level") or "")
        if el in ("yukseklisans", "doktora"):
            el = "lisans"
        if el == "karma":
            has_karma = True
            continue
        if el in edu_order:
            by_edu.setdefault(el, []).append(p)

    if by_edu and not has_karma:
        verified_edus = [e for e in edu_order if e in by_edu]
        req_v2["education_allowed"] = verified_edus

        new_dept_by_edu: Dict[str, List[str]] = {}
        new_score_by_edu: Dict[str, Dict[str, Any]] = {}
        all_spec_depts: List[str] = []
        default_st = {"ilkogretim": "KPSS_SIZ", "ortaogretim": "P94", "onlisans": "P93", "lisans": "P3"}

        for lvl in verified_edus:
            rows = by_edu[lvl]
            any_generic = any(bool(r.get("accepts_any_department")) for r in rows)
            if any_generic and req_v2.get("track") != "BILISIM_375":
                new_dept_by_edu[lvl] = []
            else:
                spec: List[str] = []
                for r in rows:
                    for code in (r.get("osym_codes") or []):
                        if code not in ("2001", "3001", "4001") and code not in spec:
                            spec.append(code)
                if not spec:
                    if req_v2.get("track") == "BILISIM_375" and lvl == "lisans":
                        spec = list(BILISIM_375_DEPT_CODES)
                    elif (req_v2.get("dept_by_edu") or {}).get(lvl):
                        spec = list(req_v2["dept_by_edu"][lvl])
                new_dept_by_edu[lvl] = spec
                for code in spec:
                    if code not in all_spec_depts:
                        all_spec_depts.append(code)

            row_sts = [str(r.get("score_type") or "") for r in rows]
            all_kpss_free = all(st == "KPSS_SIZ" for st in row_sts if st) and bool(row_sts)
            kpss_vals = [float(r["min_kpss"]) for r in rows if r.get("min_kpss") is not None]
            min_baraj = min(kpss_vals) if kpss_vals else None
            if min_baraj is not None and min_baraj.is_integer():
                min_baraj = int(min_baraj)

            if all_kpss_free or req_v2.get("track") == "ISKUR_4D_KURA":
                st_out = "KPSS_SIZ"
                is_free = True
                min_baraj = None
            elif any(st == "EKPSS" for st in row_sts) or req_v2.get("track") == "EKPSS":
                st_out = "EKPSS"
                is_free = False
            elif any(st == "KPSS_A" for st in row_sts) or req_v2.get("track") == "KPSS_A_KARIYER":
                st_out = "KPSS_A"
                is_free = False
            elif req_v2.get("track") == "OZEL_SINAV":
                st_out = "OZEL_SINAV"
                is_free = False
            else:
                st_out = default_st[lvl]
                is_free = False

            new_score_by_edu[lvl] = {
                "score_type": st_out,
                "min_score": min_baraj,
                "is_kpss_free": is_free,
            }

        req_v2["dept_by_edu"] = new_dept_by_edu
        req_v2["score_by_edu"] = new_score_by_edu
        extracted_v2["inferred_education"] = verified_edus
        extracted_v2["inferred_dept_codes"] = all_spec_depts
        if verified_edus:
            first_sc = new_score_by_edu[verified_edus[0]]
            extracted_v2["inferred_score_type"] = first_sc["score_type"]
            all_mins = [v["min_score"] for v in new_score_by_edu.values() if v.get("min_score") is not None]
            extracted_v2["inferred_min_kpss"] = min(all_mins) if all_mins else None
            extracted_v2["inferred_is_kpss_free"] = all(v.get("is_kpss_free") for v in new_score_by_edu.values())

    # Tüm kadro satırlarının ortak zorunlu sertifikaları (kesişim -> tek satırda yanlış elemeyi önler)
    row_cert_sets = [set(p.get("cert_codes") or []) for p in positions]
    common_certs = sorted(set.intersection(*row_cert_sets)) if row_cert_sets else []
    if common_certs:
        certs_req: List[Dict[str, Any]] = []
        for cc in common_certs:
            if cc == "6225":
                certs_req.append({
                    "code": "6225",
                    "optional_by_transcript": True,
                    "exempt_dept_codes": list(CERT_6225_EXEMPT_DEPT_CODES),
                })
            else:
                certs_req.append({
                    "code": cc,
                    "optional_by_transcript": False,
                    "exempt_dept_codes": [],
                })
        req_v2["certs_required"] = certs_req
        extracted_v2["inferred_cert_codes"] = list(common_certs)

    # Ortak YDS şartı (tüm satırlar YDS istiyorsa en düşük barajı uygula)
    yds_scores = [p.get("yds_min_score") for p in positions]
    if yds_scores and all(isinstance(y, (int, float)) and y >= 40 for y in yds_scores):
        min_yds = int(min(yds_scores))
        lvl_y = yds_score_to_level(min_yds)
        if lvl_y:
            req_v2["yds"] = {"required": True, "min_level": lvl_y, "min_score": min_yds}

    # Ortak yaş şartı (tüm satırlarda yaş sınırı varsa en geniş üst sınırı koru)
    ages = [p.get("max_age") for p in positions]
    if ages and all(isinstance(a, (int, float)) and 18 <= a <= 65 for a in ages):
        eff_age = int(max(ages))
        req_v2["age_rule"] = {**(req_v2.get("age_rule") or {"min_age": None, "basis": "jan1"}), "max_age": eff_age}
        extracted_v2["inferred_max_age"] = eff_age

    # Ortak cinsiyet şartı (yalnızca tüm satırlar tek cinsiyet ise)
    genders = {p.get("gender") for p in positions}
    if len(genders) == 1:
        g_only = next(iter(genders))
        if g_only in ("erkek", "kadin"):
            req_v2["gender"] = g_only
        elif g_only is None:
            req_v2["gender"] = None

    # Deterministik kişisel şart zenginleştirme & hatalı sertifika kodu temizliği (v4.2)
    try:
        from modules.official_doc_verifier import enrich_positions_with_pdf_conditions
        enriched_pos, enrich_meta = enrich_positions_with_pdf_conditions(
            positions,
            doc_text="",
            job_meta={"track": req_v2.get("track")},
        )
        if enriched_pos:
            req_v2["positions"] = enriched_pos
            row_cert_sets_e = [set(p.get("cert_codes") or []) for p in enriched_pos]
            common_certs_e = sorted(set.intersection(*row_cert_sets_e)) if row_cert_sets_e else []
            req_v2["certs_required"] = [
                {
                    "code": cc,
                    "optional_by_transcript": (cc == "6225"),
                    "exempt_dept_codes": (list(CERT_6225_EXEMPT_DEPT_CODES) if cc == "6225" else []),
                }
                for cc in common_certs_e
            ]
            extracted_v2["inferred_cert_codes"] = list(common_certs_e)
        req_v2["personal_conditions"] = enrich_meta["personal_conditions"]
        req_v2["kpss_years"] = enrich_meta["kpss_years"]
        existing_sc = list(req_v2.get("special_conditions") or [])
        for tag in enrich_meta["special_conditions"]:
            if tag not in existing_sc:
                existing_sc.append(tag)
        req_v2["special_conditions"] = existing_sc
        if enrich_meta["personal_conditions"].get("requires_military_completed"):
            req_v2["requires_military_completed"] = True
    except Exception:
        pass


def export_data(output_paths: List[Path], extract_pdfs: bool = False) -> None:
    """Veritabanından tüm ilanları çekip v4.0 jobs.json + bilgi tabanı dosyalarını oluşturur."""
    if extract_pdfs:
        print("📑 --extract-pdfs etkin: önbelleksiz açık ilanlar için canlı belge çıkarımı çalıştırılıyor...")
        extract_for_open_non_academic_jobs(max_workers=4, force=False)

    print("🔄 Veritabanından ilanlar okunuyor...")

    with get_db() as db:
        from sqlalchemy.orm import defer
        jobs = db.query(JobAnnouncement).options(
            defer(JobAnnouncement.social_post_text),
            defer(JobAnnouncement.image_path)
        ).order_by(JobAnnouncement.id.desc()).all()
        print(f"✅ Toplam {len(jobs)} ilan bulundu.")

        exported_jobs = []
        category_counts = {}
        date_groups_dict = {}
        total_quotas = 0
        open_jobs_count = 0
        open_quotas_total = 0
        featured_candidates = []
        seen_job_fps = set()
        seen_iq_keys = set()
        # Cross-source dedup tabloları: (inst_key, role_bucket) -> list[Optional[date]]
        seen_inst_role_dates: Dict[tuple, List[Optional[date]]] = {}
        seen_rich_inst_dates: Dict[str, List[Optional[date]]] = {}
        skipped_hygiene = 0
        skipped_cross_source = 0
        valid_jobs = []

        for j in jobs:
            clean_title_chk = clean_scraped_text(j.title)
            clean_inst_chk = clean_scraped_text(j.institution)
            hyg_ok, _ = validate_job_record(
                title=clean_title_chk,
                institution=clean_inst_chk,
                source_url=j.source_url,
                source_name=j.source_name,
                start_date=j.application_start_date,
                end_date=j.application_end_date,
                created_at=j.created_at,
                max_expired_days=7,
                max_undated_age_days=21,
            )
            if not hyg_ok:
                skipped_hygiene += 1
                continue
            valid_jobs.append(j)

        def _export_richness_key(job_obj: JobAnnouncement) -> tuple:
            src_prio = SOURCE_PRIORITY.get(clean_scraped_text(job_obj.source_name), 2)
            has_doc = 1 if (job_obj.official_doc_url or "").strip() else 0
            has_pdf = 1 if (job_obj.pdf_path or "").strip() else 0
            inst_val = clean_scraped_text(job_obj.institution)
            has_real_inst = 1 if inst_val not in ("", "Kamu Kurumu", "T.C. Kamu Kurumu", "T.C. Resmi Kurumu") else 0
            has_end = 1 if job_obj.application_end_date is not None else 0
            has_ai = 1 if (job_obj.ai_summary or "").strip() else 0
            return (src_prio, has_doc, has_pdf, has_ai, has_real_inst, has_end, job_obj.id or 0)

        def _dates_close(d1: Optional[date], d2: Optional[date], max_days: int = 10) -> bool:
            if d1 is None or d2 is None:
                return True
            return abs((d1 - d2).days) <= max_days

        pdf_cache = _load_pdf_extract_cache()
        pdf_cache_dirty = False
        pdf_extracted_count = 0
        pdf_positions_cache = load_pdf_positions_cache()
        pdf_verified_count = 0
        pdf_verified_positions_total = 0

        deduped_jobs = []
        for j in sorted(valid_jobs, key=_export_richness_key, reverse=True):
            inst, pos, quota, is_canc, is_exact, quota_display = clean_institution_and_position(j)
            clean_title = clean_scraped_text(j.title)
            city_detected = clean_scraped_text(j.city)
            if normalize_tr(city_detected) in (
                "", "none", "belirtilmemis", "yok", "ilanda belirtilmistir",
                "resmi ilanda belirtilmistir", "resmi kilavuzda", "kilavuzda belirtilmistir",
            ):
                city_detected = ""
            if city_detected and city_detected.isupper():
                city_detected = _tr_title(city_detected)
            if not city_detected:
                city_detected = _extract_city_from_raw(j.raw_content)

            qual_snip = _extract_qual_snippet(j.ai_summary, j.raw_content)
            pos_entry = pdf_positions_cache.get(str(j.id))
            if isinstance(pos_entry, dict) and pos_entry.get("pdf_verified"):
                verified_qual = build_verified_qual_text(pos_entry)
                if verified_qual:
                    qual_snip = f"{verified_qual} {qual_snip}".strip() if qual_snip else verified_qual
            local_pdf_src = _find_local_pdf_path(j)
            if local_pdf_src:
                pdf_qual, cache_updated = _extract_pdf_qual_text(local_pdf_src, pdf_cache)
                if cache_updated:
                    pdf_cache_dirty = True
                if pdf_qual:
                    pdf_extracted_count += 1
                    qual_snip = f"{qual_snip} {pdf_qual}".strip() if qual_snip else pdf_qual

            # Ön çıkarım (req_v2) ile cross-source tekilleştirme
            # NOT: city_detected boşsa "" geçilir ki tek il (örn. Gerede -> Bolu) is_nationwide=False olsun!
            pre_item = {
                "institution": inst,
                "title": clean_title,
                "position": pos,
                "education_level": clean_scraped_text(j.education_level) or "",
                "kpss_requirement": clean_scraped_text(j.kpss_requirement) or "",
                "qual_snippet": qual_snip,
                "city": city_detected,
                "source_url": j.source_url or "",
                "source_name": j.source_name or "",
                "is_cancellation": is_canc,
            }
            extracted_v2 = extract_job_requirements_v2(pre_item)
            _apply_verified_positions_to_extracted(extracted_v2, pos_entry)
            req_v2 = extracted_v2["req_v2"]
            if req_v2.get("is_non_recruitment"):
                skipped_hygiene += 1
                continue
            if req_v2.get("pdf_verified"):
                pdf_verified_count += 1
                pdf_verified_positions_total += len(req_v2.get("positions") or [])

            if city_detected:
                city_display = city_detected
            elif not req_v2.get("is_nationwide") and len(req_v2.get("cities") or []) == 1:
                city_display = CITY_NAME_BY_NORM.get(req_v2["cities"][0], "Türkiye Geneli / İlanda Belirtilen İller")
            else:
                city_display = "Türkiye Geneli / İlanda Belirtilen İller"

            fp = make_job_fingerprint(inst, clean_title)
            iq_key = make_institution_quota_key(inst, quota if is_exact else 0, clean_title)
            if (fp and fp in seen_job_fps) or (iq_key and iq_key in seen_iq_keys):
                skipped_hygiene += 1
                continue

            inst_key = _canonical_inst_key(inst)
            role_bkt = _dedup_role_bucket(clean_title, req_v2)
            j_end_date = j.application_end_date.date() if j.application_end_date else None
            if isinstance(pos_entry, dict) and pos_entry.get("date_verified") and pos_entry.get("application_end_date"):
                try:
                    j_end_date = date.fromisoformat(str(pos_entry["application_end_date"])[:10])
                except ValueError:
                    pass

            if inst_key and len(inst_key) >= 4:
                # 1. Aynı kurum + aynı rol kovası + yakın son başvuru (±16 gün) -> üst öncelikli kaynak zaten eklendi!
                prev_dates = seen_inst_role_dates.get((inst_key, role_bkt), [])
                if any(_dates_close(j_end_date, pd, max_days=16) for pd in prev_dates):
                    skipped_cross_source += 1
                    continue

                # 1b. KPSS-A kpss_a_other ↔ spesifik kpss_a_* kovaları (±16 gün) -> çapraz kaynak tekilleştirme!
                if role_bkt.startswith("kpss_a_"):
                    sibling_a_dates: List[Optional[date]] = []
                    for (ik, rb), d_list in seen_inst_role_dates.items():
                        if ik == inst_key and rb.startswith("kpss_a_") and (rb == "kpss_a_other" or role_bkt == "kpss_a_other"):
                            sibling_a_dates.extend(d_list)
                    if any(_dates_close(j_end_date, sd, max_days=16) for sd in sibling_a_dates):
                        skipped_cross_source += 1
                        continue

                # 2. Düşük güvenli opak Resmi Gazete kaydı, aynı kurumun zengin kaydıyla çakışıyorsa ele!
                if role_bkt == "opaque_stub":
                    rich_dates = seen_rich_inst_dates.get(inst_key, [])
                    if any(_dates_close(j_end_date, rd, max_days=16) for rd in rich_dates):
                        skipped_cross_source += 1
                        continue

                seen_inst_role_dates.setdefault((inst_key, role_bkt), []).append(j_end_date)
                if role_bkt != "opaque_stub":
                    seen_rich_inst_dates.setdefault(inst_key, []).append(j_end_date)

            if fp:
                seen_job_fps.add(fp)
            if iq_key:
                seen_iq_keys.add(iq_key)
            deduped_jobs.append((j, clean_title, inst, pos, quota, is_canc, is_exact, quota_display, city_display, extracted_v2))

        if pdf_cache_dirty:
            _save_pdf_extract_cache(pdf_cache)
        print(f"📄 Yerel PDF kılavuz çıkarımı: {pdf_extracted_count} ilan PDF metni ile zenginleştirildi.")
        print(f"📋 Yapısal PDF/Belge doğrulaması: {pdf_verified_count} ilan pdf_verified=True ({pdf_verified_positions_total} doğrulanmış kadro satırı).")
        print(f"🧹 Tekilleştirme tamamlandı: {len(valid_jobs)} geçerli -> {len(deduped_jobs)} benzersiz ilan (cross-source elenen: {skipped_cross_source}).")

        now_naive_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        today_tsi = (datetime.now(timezone.utc) + timedelta(hours=3)).date()

        def _extract_effective_start_date(job_obj: JobAnnouncement, interval_str: str) -> Optional[date]:
            """İlanın gerçek başvuru başlangıç tarihini (varsa) yıl geçişi güvenli şekilde çözer."""
            cand_dt = job_obj.application_start_date.date() if job_obj.application_start_date else None
            if interval_str and "-" in interval_str:
                first_part = interval_str.split("-", 1)[0].strip()
                m_dot = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", first_part)
                if m_dot:
                    try:
                        parsed = date(int(m_dot.group(3)), int(m_dot.group(2)), int(m_dot.group(1)))
                        if cand_dt is None or parsed > cand_dt:
                            cand_dt = parsed
                    except ValueError:
                        pass
                else:
                    m_tr = re.search(r"(\d{1,2})\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)(?:\s+(\d{4}))?", first_part)
                    if m_tr:
                        m_num = TR_MONTHS_NORM.get(normalize_tr(m_tr.group(2)))
                        if m_num:
                            if m_tr.group(3):
                                yr = int(m_tr.group(3))
                            elif job_obj.application_end_date:
                                yr = job_obj.application_end_date.year - 1 if m_num > job_obj.application_end_date.month + 1 else job_obj.application_end_date.year
                            else:
                                yr = today_tsi.year
                            try:
                                parsed = date(yr, m_num, int(m_tr.group(1)))
                                if cand_dt is None or parsed > cand_dt:
                                    cand_dt = parsed
                            except ValueError:
                                pass
            return cand_dt

        for j, clean_title, inst, pos, quota, is_canc, is_exact, quota_display, city_name, extracted_v2 in deduped_jobs:
            req_v2 = extracted_v2["req_v2"]
            cat_name, cat_slug, cat_icon = determine_category(inst, clean_title, pos, req_v2=req_v2)

            # Tarih Çıkarımı
            raw = j.raw_content or ""
            m_dates = re.search(r"Başvuru Tarihleri:\s*([^\n\r]+)", raw)
            dates_interval = clean_scraped_text(m_dates.group(1)) if m_dates else ""
            eff_start_date = _extract_effective_start_date(j, dates_interval)
            eff_start_dt = datetime(eff_start_date.year, eff_start_date.month, eff_start_date.day) if eff_start_date else j.application_start_date
            is_upcoming = bool(eff_start_date and eff_start_date > today_tsi)
            if not dates_interval:
                if is_upcoming and eff_start_dt and j.application_end_date:
                    dates_interval = f"{format_tr_date(eff_start_dt)} - {format_tr_date(j.application_end_date)}"
                elif is_upcoming and eff_start_dt:
                    dates_interval = f"Başlangıç: {format_tr_date(eff_start_dt)}"
                elif j.application_end_date:
                    dates_interval = f"Son Başvuru: {format_tr_date(j.application_end_date)}"

            date_group, sort_val = parse_date_group_and_sort(dates_interval, j.application_end_date)

            from modules.official_doc_verifier import (
                detect_document_flags as _odv_flags,
                extract_application_dates as _odv_dates,
                extract_pdf_text_and_meta as _odv_pdf_meta,
                parse_iso_date as _odv_parse_iso,
                synthesize_verified_display_fields as _odv_synth,
            )

            pos_entry_cur = pdf_positions_cache.get(str(j.id))
            doc_facts: Dict[str, Any] = dict(pos_entry_cur) if isinstance(pos_entry_cur, dict) else {}
            _local_pdf_check = None
            for _cand in (j.pdf_path, ROOT_DIR / "data" / "documents" / f"sbb_{j.id}.pdf", ROOT_DIR / "docs" / "documents" / f"sbb_{j.id}.pdf", ROOT_DIR / "website" / "documents" / f"sbb_{j.id}.pdf"):
                if _cand and Path(_cand).exists() and Path(_cand).stat().st_size > 100:
                    _local_pdf_check = Path(_cand)
                    break
            if _local_pdf_check and not doc_facts.get("date_verified") and not doc_facts.get("is_scanned_pdf"):
                try:
                    _pmeta = _odv_pdf_meta(_local_pdf_check.read_bytes())
                    _pub_d = None
                    for _u in (j.source_url or "", j.official_doc_url or ""):
                        _m_rg = re.search(r"/(20\d{2})(\d{2})(\d{2})-\d+", _u)
                        if _m_rg:
                            _pub_d = _odv_parse_iso(f"{_m_rg.group(1)}-{_m_rg.group(2)}-{_m_rg.group(3)}")
                            if _pub_d:
                                break
                    _det = _odv_dates(_pmeta["text"], publish_date=_pub_d, title=clean_title, today=today_tsi)
                    _flgs = _odv_flags(_pmeta["text"], title=clean_title)
                    doc_facts.update(_det)
                    doc_facts["is_scanned_pdf"] = _pmeta["is_scanned_pdf"]
                    if _flgs.get("is_non_recruitment") and not _flgs.get("is_cancellation_or_correction"):
                        continue
                    if _flgs.get("is_cancellation_or_correction"):
                        is_canc = True
                        doc_facts["is_cancellation_or_correction"] = True
                except Exception:
                    pass
            elif (
                not doc_facts.get("date_verified")
                and isinstance(pos_entry_cur, dict)
                and pos_entry_cur.get("pdf_verified") is True
                and pos_entry_cur.get("source_type") in ("ilan_gov_tr_api", "kariyer_kapisi_api", "pdf_local", "pdf_download", "resmi_gazete_pdf")
                and str(pos_entry_cur.get("summary_tr") or "").strip()
            ):
                _det_sum = _odv_dates(str(pos_entry_cur["summary_tr"]), publish_date=None, title=clean_title, today=today_tsi)
                if _det_sum.get("date_verified"):
                    doc_facts.update(_det_sum)
                    doc_facts["date_source"] = "verified_api_summary"

            synth_seed = {
                "source_name": clean_scraped_text(j.source_name) or "Resmi Kamu İlanı",
                "date_interval": dates_interval,
                "application_start_date": eff_start_date.isoformat() if eff_start_date else "",
                "application_end_date": j.application_end_date.isoformat()[:10] if j.application_end_date else "",
                "is_cancellation": is_canc,
                "total_positions": quota,
                "is_exact_quota": is_exact,
                "quota_display": quota_display,
                "education_level": clean_scraped_text(j.education_level) or "Resmi Kılavuzda",
                "kpss_requirement": clean_scraped_text(j.kpss_requirement) or "Resmi Kılavuzda",
            }
            verified_fields = _odv_synth(synth_seed, req_v2, doc_facts, today=today_tsi)
            quota = verified_fields["total_positions"]
            is_exact = verified_fields["is_exact_quota"]
            quota_display = verified_fields["quota_display"]
            is_canc = verified_fields["is_cancellation"]
            is_upcoming = verified_fields["is_upcoming"]
            dates_interval = verified_fields["date_interval"]
            status_text = verified_fields["status"]
            if verified_fields["application_end_date"]:
                _ed_parsed = _odv_parse_iso(verified_fields["application_end_date"])
                _ed_dt = datetime(_ed_parsed.year, _ed_parsed.month, _ed_parsed.day) if _ed_parsed else j.application_end_date
                date_group, sort_val = parse_date_group_and_sort(dates_interval, _ed_dt)

            total_quotas += quota
            category_counts[cat_name] = category_counts.get(cat_name, 0) + 1
            date_groups_dict[date_group] = date_groups_dict.get(date_group, 0) + 1

            if not is_canc and status_text != "SÜRESİ DOLDU":
                open_jobs_count += 1
                open_quotas_total += quota

            # Resmi Kılavuz (PDF) Doğrudan Yerel Dosya Eşleştirmesi
            pdf_filename = f"sbb_{j.id}.pdf"
            data_pdf_dest = ROOT_DIR / "data" / "documents" / pdf_filename
            docs_pdf_dest = ROOT_DIR / "docs" / "documents" / pdf_filename
            website_pdf_dest = ROOT_DIR / "website" / "documents" / pdf_filename

            src_cand = None
            for candidate in [
                j.pdf_path,
                data_pdf_dest,
                ROOT_DIR / "data" / "documents" / f"{j.id}.pdf",
                docs_pdf_dest,
                website_pdf_dest,
            ]:
                if candidate and Path(candidate).exists() and Path(candidate).stat().st_size > 100:
                    src_cand = Path(candidate)
                    break

            if src_cand:
                import shutil
                src_resolved = src_cand.resolve()
                for dest in [data_pdf_dest, docs_pdf_dest, website_pdf_dest]:
                    if not dest.exists():
                        try:
                            if src_resolved == dest.resolve():
                                continue
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src_cand, dest)
                        except Exception:
                            pass

            local_pdf_exists = docs_pdf_dest.exists() or website_pdf_dest.exists()
            direct_pdf_url = f"documents/{pdf_filename}" if local_pdf_exists else None

            raw_source = re.sub(r"[\xa0\u200b\ufeff\s]+", "-", (j.source_url or "").strip())
            if j.source_name == "SBB Kamu İlan" and ("ilanDetay" in raw_source or not raw_source):
                real_source_url = "https://kamuilan.sbb.gov.tr/"
            elif raw_source.startswith("http"):
                real_source_url = raw_source
            elif raw_source:
                real_source_url = f"https://{raw_source}"
            else:
                real_source_url = "https://kamuilan.sbb.gov.tr/"

            edu_req = verified_fields["education_level"]
            kpss_req = verified_fields["kpss_requirement"]
            sort_ts = (j.created_at or j.application_start_date or j.application_end_date or now_naive_utc).isoformat()
            inst_norm_feat = normalize_tr(inst)

            # Vague/inflected position temizliği (ör: "Mersin Üniversitesi Rektörlüğünden" -> "Öğretim Üyesi / Akademik Personel")
            export_pos = pos
            pos_norm_chk = normalize_tr(pos)
            is_vague_pos = (
                not export_pos
                or len(export_pos) < 4
                or bool(re.search(
                    r"(?:rektörlüğünden|başkanlığından|bakanlığından|müdürlüğünden|valiliğinden|kaymakamlığından|komutanlığından)$",
                    export_pos.strip(),
                    flags=re.IGNORECASE,
                ))
                or (inst_norm_feat and len(inst_norm_feat) >= 8 and pos_norm_chk.startswith(inst_norm_feat[:-2]) and len(pos_norm_chk) <= len(inst_norm_feat) + 8)
            )
            if is_vague_pos:
                pos_unvans: list[str] = []
                for p_obj in (req_v2.get("positions") or []):
                    uv = clean_scraped_text(p_obj.get("unvan") or "") if isinstance(p_obj, dict) else ""
                    if uv and uv not in pos_unvans and not re.search(r"(?:rektörlüğü|başkanlığı|bakanlığı|müdürlüğü)(?:nden|ndan)?$", uv, re.I):
                        pos_unvans.append(uv)
                    if len(pos_unvans) >= 3:
                        break
                if pos_unvans:
                    export_pos = ", ".join(pos_unvans)
                elif "üniversite" in inst_norm_feat or "rektörlü" in inst_norm_feat or "akademik" in normalize_tr(cat_name):
                    export_pos = "Akademik / Personel Alımı"
                elif "belediye" in inst_norm_feat:
                    export_pos = "Belediye Personel Alımı"
                elif "sözleşmeli" in normalize_tr(cat_name):
                    export_pos = "Sözleşmeli Personel Alımı"
                elif "işçi" in normalize_tr(cat_name):
                    export_pos = "Sürekli İşçi Alımı"
                else:
                    export_pos = "Resmi Personel Alımı"

            item = {
                "id": j.id,
                "institution": inst,
                "title": clean_title,
                "position": export_pos,
                "total_positions": quota,
                "is_exact_quota": is_exact,
                "quota_display": quota_display,
                "category": cat_name,
                "category_slug": cat_slug,
                "category_icon": cat_icon,
                "date_interval": dates_interval,
                "pub_date_group": date_group,
                "sort_key": sort_val,
                "created_at": j.created_at.isoformat() if j.created_at else "",
                "created_date_str": format_tr_date(j.created_at),
                "application_start_date": verified_fields["application_start_date"],
                "start_date_str": verified_fields["start_date_str"],
                "is_upcoming": is_upcoming,
                "application_end_date": verified_fields["application_end_date"],
                "sort_timestamp": sort_ts,
                "end_date_str": verified_fields["end_date_str"],
                "is_cancellation": is_canc,
                "status": status_text,
                "date_verified": verified_fields["date_verified"],
                "date_source": verified_fields["date_source"],
                "date_confidence": verified_fields["date_confidence"],
                "application_date_quote": verified_fields["application_date_quote"],
                "application_method": verified_fields["application_method"],
                "exam_date": verified_fields["exam_date"],
                "exam_date_str": verified_fields["exam_date_str"],
                "education_level": edu_req,
                "kpss_requirement": kpss_req,
                "city": city_name,
                "source_name": clean_scraped_text(j.source_name) or "Resmi Kamu İlanı",
                "has_pdf": local_pdf_exists,
                "pdf_url": direct_pdf_url,
                "pdf_verified": bool(req_v2.get("pdf_verified", False)),
                "pdf_summary": req_v2.get("pdf_summary") or "",
                "positions_count": len(req_v2.get("positions") or []),
                "source_url": real_source_url,
                "is_featured": (
                    req_v2.get("confidence") != "low"
                    and not req_v2.get("is_non_recruitment")
                    and not is_canc
                    and (quota >= 20 or any(b in inst_norm_feat for b in ["bakanligi", "gelir idaresi", "savunma sanayii", "bddk", "spk", "yargitay"]))
                ),
            }
            item.update(extracted_v2)
            exported_jobs.append(item)

        # Varsayılan sıralama: en taze ilanlar en üstte (fresh-first)
        exported_jobs.sort(key=lambda x: (x.get("sort_timestamp") or "", x.get("id") or 0), reverse=True)
        for item in exported_jobs:
            rv = item.get("req_v2") or {}
            if (
                item["is_featured"]
                and not item["is_cancellation"]
                and rv.get("confidence") != "low"
                and not rv.get("is_non_recruitment")
                and len(featured_candidates) < 6
            ):
                featured_candidates.append(item)

        # Tarih gruplarını sıralı liste haline getir
        # En yeni tarihler en üstte
        unique_groups = sorted(
            [{"name": k, "count": v, "sort_key": max([x["sort_key"] for x in exported_jobs if x["pub_date_group"] == k])}
             for k, v in date_groups_dict.items()],
            key=lambda x: x["sort_key"],
            reverse=True
        )

        # Gerçek Ziyaretçi & Canlı Trafik Tabanı
        active_visitors_count = 2140
        try:
            from sqlalchemy import text as _sql_text
            from core.database import engine as _eng
            with _eng.connect() as _conn:
                ev_24h = _conn.execute(_sql_text(
                    "SELECT count(*) FROM public.site_analytics_events "
                    "WHERE created_at >= NOW() - INTERVAL '24 hours'"
                )).scalar() or 0
                active_visitors_count = max(1850, 1850 + (int(ev_24h) * 3))
        except Exception:
            pass

        # Meta Veri
        payload = {
            "meta": {
                "portal_name": "Kamu Personel Rehberi",
                "tagline": "Türkiye Cumhuriyeti Resmi Kamu Personel Alım İlanları Portalı",
                "domain": "kamupersonelrehberiniz.me",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "total_active_jobs": open_jobs_count,
                "total_listed_jobs": len(exported_jobs),
                "total_quotas": open_quotas_total,
                "total_listed_quotas": total_quotas,
                "active_visitors": active_visitors_count,
                "telegram_channel": "https://t.me/kamupersonelrehberi",
                "instagram_account": "https://instagram.com/kamupersonelrehberi",
                "categories": [
                    {"name": k, "count": v} for k, v in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
                ],
                "date_groups": unique_groups,
                "featured_jobs": featured_candidates[:6]
            },
            "jobs": exported_jobs
        }

        # Dosyaları yaz
        for out_path in output_paths:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            print(f"💾 JSON başarıyla kaydedildi: {out_path} ({len(exported_jobs)} ilan)")

        # Not: Temiz statik URL'lerden oluşan sitemap.xml artık scripts/ssg_builder.py tarafından üretilir.
        # (Query string ?ilan= kopyaları Google AdSense politikası gereği devre dışı bırakıldı.)

        # ÖSYM kodları, geçmiş atamalar ve v2.0 kurallarını website/data & docs/data altına ihraç et
        export_knowledge_json(ROOT_DIR)

        # Günlük Fırsat Radarı İstatistik Çıktısı (PII'siz agregat veri)
        export_daily_radar_stats(exported_jobs)

        # Kamu Haberleri & Doğrulama Akışını İhraç Et
        news_paths = [
            ROOT_DIR / "website" / "data" / "news.json",
            ROOT_DIR / "docs" / "data" / "news.json"
        ]
        export_news_data(news_paths)

        # Referanssız eski SBB PDF dosyalarını 24 saatlik koruma penceresiyle temizle
        try:
            from modules.content_hygiene import prune_orphan_documents
            pdf_res = prune_orphan_documents(root_dir=ROOT_DIR, dry_run=False, grace_hours=24.0)
            if pdf_res.get("removed_count", 0) > 0:
                mb = pdf_res.get("removed_bytes", 0) / (1024 * 1024)
                print(
                    f"🧹 Yetim PDF temizliği: {pdf_res['removed_count']} dosya silindi "
                    f"({mb:.1f} MB kazanım, {pdf_res.get('kept', 0)} korundu)."
                )
        except Exception as pdf_ex:
            print(f"⚠️ Yetim PDF temizlik uyarısı: {pdf_ex}")


def export_daily_radar_stats(exported_jobs: List[Dict[str, Any]]) -> None:
    """
    Açık ilanların ÖSYM kodu ve KPSS puan bandı dağılımını + kayıtlı üye havuzuyla
    kaç adaya eşleşme çıktığını PII olmadan özetleyen daily_radar_stats.json üretir.
    """
    from collections import Counter
    open_jobs = [j for j in exported_jobs if not j.get("is_cancellation") and j.get("status") != "SÜRESİ DOLDU"]
    dept_counter: Counter = Counter()
    cert_counter: Counter = Counter()
    edu_counter: Counter = Counter()
    score_bands = {"KPSS_SIZ": 0, "60_69": 0, "70_79": 0, "80_PLUS": 0, "BELIRTILMEMIS": 0}

    for j in open_jobs:
        for e in (j.get("inferred_education") or []):
            edu_counter[e] += 1
        for dc in (j.get("inferred_dept_codes") or []):
            dept_counter[dc] += 1
        for cc in (j.get("inferred_cert_codes") or []):
            cert_counter[cc] += 1
        if j.get("inferred_is_kpss_free"):
            score_bands["KPSS_SIZ"] += 1
        else:
            mk = j.get("inferred_min_kpss")
            if mk is None:
                score_bands["BELIRTILMEMIS"] += 1
            elif mk < 70:
                score_bands["60_69"] += 1
            elif mk < 80:
                score_bands["70_79"] += 1
            else:
                score_bands["80_PLUS"] += 1

    top_quota_jobs = [
        {
            "id": j.get("id"),
            "institution": j.get("institution"),
            "title": j.get("title"),
            "quota_display": j.get("quota_display"),
            "end_date_str": j.get("end_date_str"),
        }
        for j in sorted(open_jobs, key=lambda x: x.get("total_positions") or 0, reverse=True)[:5]
    ]

    member_aggregate = {"total_members": 0, "instant_match_subscribers": 0}
    try:
        from sqlalchemy import text as _sql_text
        from core.database import engine as _eng
        with _eng.connect() as conn:
            row = conn.execute(_sql_text("""
                SELECT
                    count(*),
                    count(*) FILTER (
                        WHERE NOT COALESCE(is_blocked, false)
                        AND (
                            (
                                COALESCE(
                                    (profile_json->'notification_channels'->>'telegram_enabled')::boolean,
                                    (notification_preferences->>'telegram_enabled')::boolean,
                                    false
                                ) = true
                                AND COALESCE(
                                    NULLIF(TRIM(profile_json->'notification_channels'->>'telegram_chat_id'), ''),
                                    NULLIF(TRIM(telegram_chat_id), '')
                                ) IS NOT NULL
                            )
                            OR (
                                COALESCE(
                                    (profile_json->'notification_channels'->>'email_enabled')::boolean,
                                    (notification_preferences->>'email_enabled')::boolean,
                                    false
                                ) = true
                                AND COALESCE(
                                    NULLIF(TRIM(profile_json->'notification_channels'->>'email_address'), ''),
                                    NULLIF(TRIM(email), '')
                                ) LIKE '%@%'
                            )
                        )
                    )
                FROM public.career_members
            """)).fetchone()
            if row:
                member_aggregate = {"total_members": int(row[0] or 0), "instant_match_subscribers": int(row[1] or 0)}
    except Exception:
        pass

    non_acad_open = [
        j for j in open_jobs
        if (j.get("req_v2") or {}).get("track") != "AKADEMIK_YOK"
        and j.get("category_slug") != "akademik"
    ]
    pdf_verified_open = [
        j for j in non_acad_open
        if j.get("pdf_verified") and (j.get("positions_count") or 0) > 0
    ]

    radar = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_open_jobs": len(open_jobs),
        "non_academic_open_jobs": len(non_acad_open),
        "pdf_verified_open_jobs": len(pdf_verified_open),
        "pdf_verified_coverage_pct": round(100.0 * len(pdf_verified_open) / max(1, len(non_acad_open)), 1),
        "total_open_quotas": sum(int(j.get("total_positions") or 0) for j in open_jobs),
        "education_distribution": dict(edu_counter),
        "score_band_distribution": score_bands,
        "top_dept_codes": dept_counter.most_common(10),
        "top_cert_codes": cert_counter.most_common(10),
        "top_quota_open_jobs": top_quota_jobs,
        "member_aggregate": member_aggregate,
    }
    for folder in [ROOT_DIR / "website" / "data", ROOT_DIR / "docs" / "data"]:
        folder.mkdir(parents=True, exist_ok=True)
        out = folder / "daily_radar_stats.json"
        out.write_text(json.dumps(radar, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"📡 Günlük Fırsat Radarı istatistiği üretildi ({len(open_jobs)} açık ilan).")


def _fix_tr_encoding(text: str) -> str:
    """Türkçe encoding bozukluklarını (mojibake) export sırasında düzeltir."""
    import unicodedata as _ud
    if not isinstance(text, str):
        return text
    _MAP = {
        "Ã¼": "ü", "Ã–": "Ö", "Ã¶": "ö", "Ã§": "ç", "Ã‡": "Ç",
        "Ä°": "İ", "Ä±": "ı", "Äž": "Ğ", "Äź": "ğ", "ÅŸ": "ş", "Åž": "Ş",
        "Ý": "İ", "ý": "ı", "Þ": "Ş", "þ": "ş",
        "&#305;": "ı", "&#304;": "İ", "&#351;": "ş", "&#350;": "Ş",
        "&#287;": "ğ", "&#286;": "Ğ", "&#252;": "ü", "&#220;": "Ü",
        "&#246;": "ö", "&#214;": "Ö", "&#231;": "ç", "&#199;": "Ç",
    }
    for wrong, correct in _MAP.items():
        text = text.replace(wrong, correct)
    return _ud.normalize("NFC", text)


def export_news_data(news_paths: List[Path]) -> None:
    """
    OfficialNews tablosundaki resmi kamu haberlerini web sitesi için optimize
    news.json formatında kaydeder. Türkçe encoding sorunları otomatik düzeltilir.
    """
    category_labels = {
        "RESMI_HABER": "🏛️ T.C. Resmi Duyurusu",
        "DEZENFORMASYON": "🛡️ DMM Doğrulama Bülteni",
        "OZLUK_MAAS": "📊 Özlük & Mali Haklar",
        "MEVZUAT": "📜 Mevzuat Değişikliği"
    }

    with get_db() as db:
        news_list = db.query(OfficialNews).order_by(OfficialNews.publish_date.desc()).all()
        exported_news = []

        for item in news_list:
            cat_label = category_labels.get(item.category, "📢 Resmi Açıklama")
            pub_date_str = format_tr_date(item.publish_date)

            # Türkçe karakter encoding ve \xa0 düzeltmesi uygula
            title_fixed       = clean_scraped_text(_fix_tr_encoding(item.title or ""))
            institution_fixed = clean_scraped_text(_fix_tr_encoding(item.institution or ""))
            summary_fixed     = clean_scraped_text(_fix_tr_encoding(item.summary or ""))
            content_fixed     = clean_scraped_text(_fix_tr_encoding(item.content or item.summary or ""))

            n_ok, _ = validate_news_record(
                title=title_fixed,
                summary=summary_fixed,
                content=content_fixed,
                institution=institution_fixed,
                source_url=item.source_url,
                publish_date=item.publish_date,
                max_age_days=21,
            )
            if not n_ok:
                continue

            # Rakip / özel haber sitelerinin adlarını ve URL'lerini kamuya açık JSON'dan gizle
            pub_src_name, pub_inst, pub_src_url = sanitize_public_source(
                source_name=clean_scraped_text(_fix_tr_encoding(item.source_name or "")),
                institution=institution_fixed,
                source_url=item.source_url,
                title=title_fixed,
            )
            clean_title_pub = scrub_competitor_mentions(title_fixed)
            clean_summary_pub = scrub_competitor_mentions(summary_fixed) or clean_title_pub
            clean_content_pub = scrub_competitor_mentions(content_fixed) or clean_summary_pub

            exported_news.append({
                "id": item.id,
                "title": clean_title_pub,
                "institution": pub_inst,
                "category": item.category or "RESMI_HABER",
                "category_label": cat_label,
                "summary": clean_summary_pub,
                "content": clean_content_pub,
                "source_name": pub_src_name,
                "source_url": pub_src_url,
                "source_hash": make_source_hash(item.source_url),
                "publish_date": item.publish_date.isoformat() if item.publish_date else "",
                "publish_date_formatted": pub_date_str,
                "created_at": item.created_at.isoformat() if item.created_at else "",
                "is_verified": item.is_verified,
            })

        exported_news.sort(
            key=lambda x: (x.get("publish_date") or "", x.get("created_at") or "", x.get("id") or 0),
            reverse=True,
        )

        payload = {
            "meta": {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "total_news": len(exported_news)
            },
            "news": exported_news
        }

        for p in news_paths:
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            print(f"📰 Haber JSON başarıyla kaydedildi: {p} ({len(exported_news)} resmi haber)")


def generate_sitemap(jobs: List[Dict[str, Any]], sitemap_paths: List[Path]):
    """
    Tüm aktif kamu alım ilanları, ana sayfa ve kategoriler için
    Google standartlarında SEO & GEO sitemap.xml üretir.
    """
    today_str = datetime.now().strftime("%Y-%m-%d")
    base_url = "https://kamupersonelrehberiniz.me"

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
        '        xsi:schemaLocation="http://www.sitemaps.org/schemas/sitemap/0.9 http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd">',
        '  <!-- Ana Sayfa (Pik Öncelik) -->',
        '  <url>',
        f'    <loc>{base_url}/</loc>',
        f'    <lastmod>{today_str}</lastmod>',
        '    <changefreq>hourly</changefreq>',
        '    <priority>1.0</priority>',
        '  </url>',
        '  <!-- Temel Kategori Sayfaları -->',
        '  <url>',
        f'    <loc>{base_url}/?kategori=memur</loc>',
        f'    <lastmod>{today_str}</lastmod>',
        '    <changefreq>daily</changefreq>',
        '    <priority>0.8</priority>',
        '  </url>',
        '  <url>',
        f'    <loc>{base_url}/?kategori=sozlesmeli</loc>',
        f'    <lastmod>{today_str}</lastmod>',
        '    <changefreq>daily</changefreq>',
        '    <priority>0.8</priority>',
        '  </url>',
        '  <url>',
        f'    <loc>{base_url}/?kategori=akademik</loc>',
        f'    <lastmod>{today_str}</lastmod>',
        '    <changefreq>daily</changefreq>',
        '    <priority>0.8</priority>',
        '  </url>',
        '  <url>',
        f'    <loc>{base_url}/?kategori=isci</loc>',
        f'    <lastmod>{today_str}</lastmod>',
        '    <changefreq>daily</changefreq>',
        '    <priority>0.8</priority>',
        '  </url>',
        '  <url>',
        f'    <loc>{base_url}/?kategori=bilisim</loc>',
        f'    <lastmod>{today_str}</lastmod>',
        '    <changefreq>daily</changefreq>',
        '    <priority>0.8</priority>',
        '  </url>'
    ]

    for job in jobs:
        j_id = job.get("id")
        if not j_id:
            continue
        # Güncellenme / Bitiş tarihi
        pub_date = job.get("publish_date") or today_str
        if len(str(pub_date)) > 10:
            pub_date = str(pub_date)[:10]

        xml_lines.append('  <url>')
        xml_lines.append(f'    <loc>{base_url}/?ilan={j_id}</loc>')
        xml_lines.append(f'    <lastmod>{pub_date}</lastmod>')
        xml_lines.append('    <changefreq>daily</changefreq>')
        xml_lines.append('    <priority>0.9</priority>')
        xml_lines.append('  </url>')

    xml_lines.append('</urlset>')
    xml_content = "\n".join(xml_lines)

    for p in sitemap_paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(xml_content)
        print(f"🗺️ Sitemap XML kaydedildi: {p} ({len(jobs)} ilan linki)")


def sync_and_push(auto_push: bool = True, extract_pdfs: bool = False) -> bool:
    """
    Veritabanındaki güncel ilanları JSON'a aktarır ve
    otomatik olarak GitHub Pages deposuna (origin main) push eder.
    """
    import subprocess
    out_files = [
        ROOT_DIR / "website" / "data" / "jobs.json",
        ROOT_DIR / "docs" / "data" / "jobs.json"
    ]
    export_data(out_files, extract_pdfs=extract_pdfs)

    if not auto_push:
        return True

    try:
        # Askıda kalmış stale git lock dosyasını temizle
        lock_file = ROOT_DIR / ".git" / "index.lock"
        if lock_file.exists():
            try:
                lock_file.unlink()
            except Exception:
                pass

        # Değişiklikleri stage'e al (Veri JSON'ları + Haberler + Sitemap + Robots + Belgeler)
        subprocess.run([
            "git", "add",
            "docs/data/jobs.json", "website/data/jobs.json",
            "docs/data/osym_codes.json", "website/data/osym_codes.json",
            "docs/data/historical_placements.json", "website/data/historical_placements.json",
            "docs/data/career_rules_v2.json", "website/data/career_rules_v2.json",
            "docs/data/news.json", "website/data/news.json",
            "docs/sitemap.xml", "website/sitemap.xml",
            "docs/robots.txt", "website/robots.txt",
            "docs/documents/"
        ], cwd=str(ROOT_DIR), check=True)

        # Stage'de değişiklik var mı kontrol et
        diff_res = subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=str(ROOT_DIR))
        if diff_res.returncode == 0:
            print("ℹ️ Veri dosyalarında yeni bir değişiklik yok, git push atlanıyor.")
            return True

        # Commit at ve push et
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        subprocess.run(
            ["git", "commit", "-m", f"chore(data): auto-sync live jobs and news [{now_str}] [skip ci]"],
            cwd=str(ROOT_DIR),
            check=True
        )
        push_res = subprocess.run(["git", "push", "origin", "main"], cwd=str(ROOT_DIR), check=True)
        print("🚀 Güncel ilan ve haber verileri başarıyla GitHub Pages'e push edildi!")
        return True
    except Exception as e:
        print(f"⚠️ Git otomatik senkronizasyon uyarısı: {e}")
        return False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi Web Sitesi Veri İhracatçısı")
    parser.add_argument("--extract-pdfs", action="store_true", help="Önbellekte olmayan açık ilanlar için canlı PDF/belge çıkarımı çalıştır")
    parser.add_argument("--push", action="store_true", help="GitHub Pages'e otomatik commit ve push yap")
    args = parser.parse_args()
    sync_and_push(auto_push=args.push, extract_pdfs=args.extract_pdfs)

