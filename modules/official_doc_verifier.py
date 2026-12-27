"""
Kamu Personel Rehberi — Sıfır-Halüsinasyon Resmi PDF & Belge Doğrulayıcı (v4.1)
================================================================================
Resmi PDF kılavuzlarını ve portal belgelerini deterministik olarak ayrıştırıp:
  1. Gerçek başvuru başlangıç / bitiş tarihlerini (kanun, doğum tarihi, eski
     Resmî Gazete atfı ve sınav tarihlerinden kesin olarak ayırarak) çıkarır.
  2. Sınav tarihini (`exam_date`) ve başvuru şeklini (`application_method`)
     belirleyip kanıt cümlesini (`application_date_quote`) saklar.
  3. Taranmış (görsel tabanlı) PDF'leri dürüstçe işaretler (`is_scanned_pdf=True`)
     ve NVIDIA VL modeli için sayfa görüntüsü çıkarım yardımcısını sunar.
  4. Doğrulanmış kontenjan, KPSS, öğrenim düzeyi ve tarihleri LLM çıktılarıyla
     çapraz kontrol eder (anti-hallucination grounding).
  5. `--reconcile-local` ile yerel PDF + önbellek + jobs.json tutarlılığını onarır;
     `--sync-db` ile PostgreSQL `job_announcements` tablosunu iyileştirir.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

CACHE_SCHEMA = "4.1"
CACHE_PATH = ROOT_DIR / "data" / "pdf_positions_cache.json"
DATA_DOCS_DIR = ROOT_DIR / "data" / "documents"
WEBSITE_DOCS_DIR = ROOT_DIR / "website" / "documents"
DOCS_DOCS_DIR = ROOT_DIR / "docs" / "documents"

TR_MONTHS: Dict[int, str] = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık",
}

TR_MONTH_MAP: Dict[str, int] = {
    "ocak": 1, "subat": 2, "mart": 3, "nisan": 4, "mayis": 5, "haziran": 6,
    "temmuz": 7, "agustos": 8, "eylul": 9, "ekim": 10, "kasim": 11, "aralik": 12,
    "ock": 1, "sub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6,
    "tem": 7, "agu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12,
}

SYNTHETIC_DEADLINE_SOURCES = {
    "Resmi Gazete",
    "Kariyer Kapısı (CBİKO)",
    "ilan.gov.tr (BİK)",
    "Yerel Yönetimler & ÇSB",
    "Bakanlık Personel Portalları",
    "ÖSYM Merkezi Atama",
}

_EDU_LABELS = {
    "ilkogretim": "İlköğretim",
    "ortaogretim": "Lise / Ortaöğretim",
    "onlisans": "Ön Lisans",
    "lisans": "Lisans",
    "yukseklisans": "Yüksek Lisans",
    "doktora": "Doktora",
}

_TR_MONTH_PATTERN = (
    r"(?:ocak|şubat|subat|mart|nisan|mayıs|mayis|haziran|temmuz|"
    r"ağustos|agustos|eylül|eylul|ekim|kasım|kasim|aralık|aralik)"
)

_NUM_DATE_RX = r"\b(\d{1,2})\s*[./]\s*(\d{1,2})\s*[./]\s*(20\d{2})\b"
_TR_DATE_RX = rf"\b(\d{{1,2}})\s+({_TR_MONTH_PATTERN})\s+(20\d{{2}})\b"
_DASH_RX = r"[\-–—]"

# Bölüm başlığı yakalayıcıları (büyük/küçük harf duyarsız, TR karakter güvenli)
_APP_HEADER_RX = re.compile(
    r"(?:^|\n)\s*(?:\d+\s*[.)\-–]?\s*|[A-ZÇĞİÖŞÜ]\s*[.)\-–]?\s*)?"
    r"("
    r"BA[ŞS]VURU\s+YER[İI]\s*[,;]?\s*(?:TAR[İI]H[İI]|ZAMANI|[ŞS]EKL[İI]|S[ÜU]RES[İI])[^\n]{0,80}"
    r"|BA[ŞS]VURU\s+TAR[İI]H[İI]\s*[,;]?\s*(?:YER[İI]|[ŞS]EKL[İI]|S[ÜU]RES[İI])[^\n]{0,80}"
    r"|BA[ŞS]VURU\s+[ŞS]EKL[İI]\s*[,;]?\s*(?:YER[İI]|TAR[İI]H[İI]|ZAMANI|S[ÜU]RES[İI])[^\n]{0,80}"
    r"|BA[ŞS]VURU\s+(?:VE\s+SINAV\s+)?TAKV[İI]M[İI][^\n]{0,40}"
    r"|BA[ŞS]VURU\s+S[ÜU]RES[İI][^\n]{0,60}"
    r"|BA[ŞS]VURU\s+[İI][ŞS]LEMLER[İI][^\n]{0,60}"
    r"|BA[ŞS]VURU\s+B[İI]LG[İI]LER[İI][^\n]{0,60}"
    r"|BA[ŞS]VURU\s+TAR[İI]HLER[İI]\s*:"
    r"|SINAV\s+BA[ŞS]VURUSU[^\n]{0,40}"
    r"|SINAV\s+BA[ŞS]VURU\s+(?:YER[İI]|TAR[İI]H[İI]|[ŞS]EKL[İI])[^\n]{0,40}"
    r")",
    re.I,
)

_APP_END_RX = re.compile(
    r"(?:^|\n)\s*(?:\d+\s*[.)\-–]?\s*|[A-ZÇĞİÖŞÜ]\s*[.)\-–]?\s*)?"
    r"(?:"
    r"BA[ŞS]VURULARIN\s+DE[ĞG]ERLEND[İI]R[İI]LMES[İI]"
    r"|BA[ŞS]VURUSU\s+KABUL\s+ED[İI]LENLER[İI]N"
    r"|SINAVIN\s+YER[İI]"
    r"|SINAV\s+TAR[İI]H[İI]"
    r"|SINAV\s+KONULARI"
    r"|SINAV\s+DE[ĞG]ERLEND[İI]RME"
    r"|S[ÖO]ZL[ÜU]\s+SINAV\s+YER[İI]"
    r"|YAZILI\s+SINAV\s+YER[İI]"
    r"|DE[ĞG]ERLEND[İI]RME\s+VE\s+YERLE[ŞS]T[İI]RME"
    r"|YERLE[ŞS]T[İI]RME\s+[İI][ŞS]LEMLER[İI]"
    r"|SONU[ÇC]LARIN\s+[İI]LANI"
    r"|SINAV\s+SONU[ÇC]LARI"
    r"|D[İI][ĞG]ER\s+HUSUSLAR"
    r"|ADAYLARDAN\s+[İI]STEN[İI]LEN\s+BELGELER"
    r"|GENEL\s+[ŞS]ARTLAR"
    r"|[ÖO]ZEL\s+[ŞS]ARTLAR"
    r")",
    re.I,
)

_EXAM_SECTION_RX = re.compile(
    r"(?:^|\n)\s*(?:\d+\s*[.)\-–]?\s*)?"
    r"(?:SINAVIN\s+YER[İI]|SINAV\s+TAR[İI]H[İI]|S[ÖO]ZL[ÜU]\s+(?:VE\s+UYGULAMALI\s+)?SINAV|YAZILI\s+SINAV|KURA\s+[ÇC]EK[İI]M)[\s\S]{0,1200}",
    re.I,
)

_DISQUALIFY_LAW_RX = re.compile(
    r"(?:sayılı|kanun|yönetmelik|yonetmelik|kararname|tebliğ|teblig|genelge|esaslar|"
    r"tarihli\s+ve\s+\d+|yürürlüğe\s+giren|yururluge\s+giren|değişik|degisik|tüzük|tuzuk)",
    re.I,
)
_DISQUALIFY_BIRTH_RX = re.compile(
    r"(?:doğmuş|dogmus|doğumlu|dogumlu|doğan|dogan|yaşını\s+doldurmamış|yasini\s+doldurmamis|"
    r"yaşından\s+gün|yasindan\s+gun|yaşını\s+bitirmemiş)",
    re.I,
)
_DISQUALIFY_GAZETTE_REF_RX = re.compile(
    r"(?:resm[iî]\s*gazete|sayılı\s+resm[iî]|tarihinde\s+yayımlanmış|tarihinde\s+yayimlanmis)",
    re.I,
)
_DISQUALIFY_EXAM_LINE_RX = re.compile(
    r"(?:yazılı\s+sınav|sözlü\s+sınav|uygulamalı\s+sınav|mülakat|mulakat|"
    r"kura\s+çekim|kura\s+tarih|sınav\s+tarih|sınavın\s+yapıldığı|sınav\s+yeri|"
    r"ilan\s+edilecektir|duyurulacaktır|çağrılacaktır|cagrilacaktir|"
    r"değerlendirilmesini\s+müteakip|hak\s+kazanan\s+adaylar)",
    re.I,
)

_APP_CONTEXT_RX = re.compile(
    r"(?:başvurular|basvurular|başvuru\s+tarih|basvuru\s+tarih|son\s+başvuru|son\s+basvuru|"
    r"müracaat|muracaat|mesai\s+bitimine\s+kadar|kariyer\s*kap|elektronik\s+ortamda|"
    r"e-devlet\s+üzerinden|şahsen\s+başvur|posta\s+yolu\s+ile)",
    re.I,
)


def tr_norm(text: Optional[str]) -> str:
    """Türkçe büyük/küçük harf ve aksan güvenli ASCII normalizasyonu."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text)).replace("\xa0", " ").replace("\u200b", "")
    s = s.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")
    trans = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    return s.translate(trans)


def format_tr_date_iso(iso_str: Optional[str]) -> str:
    d = parse_iso_date(iso_str)
    if not d:
        return ""
    return f"{d.day:02d} {TR_MONTHS.get(d.month, '')} {d.year}"


def parse_iso_date(val: Any) -> Optional[date]:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()
    if not s:
        return None
    m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m_iso:
        try:
            return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
        except ValueError:
            return None
    m_dot = re.match(r"^(\d{1,2})[./](\d{1,2})[./](20\d{2})", s)
    if m_dot:
        try:
            return date(int(m_dot.group(3)), int(m_dot.group(2)), int(m_dot.group(1)))
        except ValueError:
            return None
    return None


def _today_tsi() -> date:
    return (datetime.now(timezone.utc) + timedelta(hours=3)).date()


def _safe_date(y: int, m: int, d: int) -> Optional[date]:
    try:
        return date(int(y), int(m), int(d))
    except (ValueError, TypeError):
        return None


def _parse_tr_month(token: str) -> Optional[int]:
    return TR_MONTH_MAP.get(tr_norm(token).strip(".,;:"))


def _clean_whitespace(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text.replace("\xa0", " ").replace("\u200b", "")).strip()


def _collapse_for_quote(text: str, max_len: int = 240) -> str:
    return re.sub(r"\s+", " ", text or "").strip()[:max_len]


def _normalize_doc_text(raw: str) -> str:
    s = (raw or "").replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    s = s.replace("\xa0", " ").replace("\u200b", "")
    # Satır içi bölünmüş tarih ayraçlarını düzelt (örn. "15/02/\n2027" -> "15/02/2027")
    s = re.sub(r"(\d{1,2}[./]\d{1,2}[./])\s*\n\s*(20\d{2})", r"\1\2", s)
    s = re.sub(r"(\d{1,2}[./])\s*\n\s*(\d{1,2}[./]20\d{2})", r"\1\2", s)
    return s


def extract_pdf_text_and_meta(pdf_bytes: bytes, max_pages: int = 15) -> Dict[str, Any]:
    """PDF baytlarından metin çıkarır ve taranmış (görsel) PDF olup olmadığını tespit eder."""
    if not pdf_bytes or len(pdf_bytes) < 100 or not pdf_bytes.startswith(b"%PDF"):
        return {"text": "", "page_count": 0, "is_scanned_pdf": False, "char_count": 0}
    has_img_marker = (b"/Subtype /Image" in pdf_bytes) or (b"/Subtype/Image" in pdf_bytes)
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        page_count = len(reader.pages)
        chunks: List[str] = []
        for idx, page in enumerate(reader.pages[:max_pages]):
            pg_txt = (page.extract_text() or "").strip()
            if pg_txt:
                chunks.append(f"--- SAYFA {idx + 1} ---\n{pg_txt}")
            if not has_img_marker:
                try:
                    if page.images:
                        has_img_marker = True
                except Exception:
                    pass
        full_txt = "\n\n".join(chunks).strip()
        char_count = len(full_txt)
        is_scanned = bool(page_count > 0 and char_count < 180 and has_img_marker)
        return {
            "text": full_txt,
            "page_count": page_count,
            "is_scanned_pdf": is_scanned,
            "char_count": char_count,
        }
    except Exception:
        return {"text": "", "page_count": 0, "is_scanned_pdf": has_img_marker, "char_count": 0}


def extract_pdf_page_images_b64(pdf_bytes: bytes, max_pages: int = 2, max_bytes: int = 900_000) -> List[str]:
    """Taranmış PDF'lerin ilk sayfalarındaki gömülü görselleri base64 JPEG data URL olarak çıkarır."""
    if not pdf_bytes or not pdf_bytes.startswith(b"%PDF"):
        return []
    out: List[str] = []
    try:
        from pypdf import PdfReader
        from PIL import Image
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages[:max_pages]:
            try:
                imgs = list(getattr(page, "images", []) or [])
            except Exception:
                continue
            for img_file in imgs:
                data = getattr(img_file, "data", None)
                if not data:
                    continue
                try:
                    im = Image.open(io.BytesIO(data)).convert("RGB")
                    if max(im.size) > 1600:
                        im.thumbnail((1600, 1600))
                    buf = io.BytesIO()
                    quality = 82
                    im.save(buf, format="JPEG", quality=quality)
                    while buf.tell() > max_bytes and quality > 45:
                        quality -= 12
                        buf = io.BytesIO()
                        im.save(buf, format="JPEG", quality=quality)
                    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                    out.append(f"data:image/jpeg;base64,{b64}")
                    if len(out) >= max_pages:
                        return out
                except Exception:
                    continue
    except Exception:
        pass
    return out


def _slice_application_section(doc_text: str) -> str:
    """Belgedeki 'BAŞVURU YERİ, TARİHİ, ŞEKLİ VE SÜRESİ' bölümünü izole eder."""
    best = ""
    for m in _APP_HEADER_RX.finditer(doc_text):
        start = m.start()
        tail = doc_text[start:start + 4500]
        # Başlıktan sonraki ilk bitiş başlığını bul (en az 40 karakter ileride)
        m_end = _APP_END_RX.search(tail[60:])
        chunk = tail[:60 + m_end.start()] if m_end else tail[:2400]
        # Tarih içeren en bilgilendirici bölümü tercih et
        if re.search(r"\b20\d{2}\b", chunk) or re.search(r"\b\d{1,2}\s*g[üu]n\b", chunk, re.I):
            if len(chunk) > len(best) or not re.search(r"\b20\d{2}\b", best):
                best = chunk
        elif not best:
            best = chunk
    return best.strip()


def _is_disqualified_context(ctx: str, allow_gazette_ref: bool = False) -> bool:
    if _DISQUALIFY_LAW_RX.search(ctx):
        return True
    if _DISQUALIFY_BIRTH_RX.search(ctx):
        return True
    if not allow_gazette_ref and _DISQUALIFY_GAZETTE_REF_RX.search(ctx):
        return True
    return False


def _validate_date_pair(sd: Optional[date], ed: Optional[date], ref_today: date) -> bool:
    if ed is None:
        return False
    if ed.year < 2025 or ed > ref_today + timedelta(days=365):
        return False
    if sd is not None:
        if sd.year < 2025:
            return False
        if ed < sd:
            return False
        if (ed - sd).days > 180:
            return False
    return True


def _extract_range_from_text(text: str, ref_today: date, in_app_section: bool = False) -> Optional[Tuple[date, date, str]]:
    """Verilen metinden tarih aralığı (start, end, quote) çıkarır."""
    flat = re.sub(r"\s+", " ", text or "")

    weekday_opt = r"(?:\s+(?:pazartesi|salı|sali|çarşamba|carsamba|perşembe|persembe|cuma|cumartesi|pazar))?"
    time_opt = r"(?:\s*\(?\s*saat\s*[:.]?\s*\d{1,2}[:.]\d{2}(?:['’]?(?:ten|tan|den|dan|de|da|te|ta))?\s*\)?)?"
    time_filler = rf"{weekday_opt}(?:\s+(?:günü|gunu|tarihi|tarihinde))?{time_opt}"
    range_sep = (
        rf"(?:{weekday_opt}(?:\s+(?:günü|gunu|tarihi|tarihinde))?\s*\(?\s*saat\s*[:.]?\s*\d{{1,2}}[:.]\d{{2}}\s*['’]?(?:ten|tan|den|dan)\s*\)?\s+|"
        rf"{time_filler}\s*(?:tarihinden|tarihi\s+ile|"
        rf"tarihinde\s+{time_opt}\s*ba[şs]lay(?:ıp|ip|acak),?(?:\s+olup|\s+ve)?(?:\s+ba[şs]vurular)?|"
        rf"{_DASH_RX}|\bile\b|\bila\b))\s*(?:en\s+geç\s+)?"
    )

    # 1. Sayısal aralık: "15/02/2027 - 17/02/2027", "[14.12.2026] – [29.12.2026]", "28/12/2026 Pazartesi günü saat 08.30’dan 08/01/2027", tablo başlangıç/son başvuru
    num_range_patterns = [
        rf"\[?{_NUM_DATE_RX}\]?{range_sep}\[?{_NUM_DATE_RX}\]?",
        rf"(?:başlangıç|baslangic|başlama|baslama)(?:\s+tarihi)?\s*[:\-]?\s*\[?{_NUM_DATE_RX}\]?\s*[^\d]{{1,50}}(?:bitiş|bitis|son\s+başvuru|son\s+basvuru)(?:\s+tarihi)?\s*[:\-]?\s*\[?{_NUM_DATE_RX}\]?",
    ]
    for pat in num_range_patterns:
        for m in re.finditer(pat, flat, flags=re.I):
            sd = _safe_date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            ed = _safe_date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
            ctx = flat[max(0, m.start() - 60):min(len(flat), m.end() + 80)]
            if _is_disqualified_context(ctx):
                continue
            if re.search(r"(?:sınav|kura)\s+(?:tarihi|tarihleri|günü)\s*[:\-]?\s*$", flat[max(0, m.start() - 40):m.start()], re.I):
                continue
            if not in_app_section and _DISQUALIFY_EXAM_LINE_RX.search(ctx):
                if not re.search(r"başvuru|basvuru|müracaat|muracaat", flat[max(0, m.start() - 60):m.end() + 30], re.I):
                    continue
            if sd and ed and _validate_date_pair(sd, ed, ref_today):
                return sd, ed, _collapse_for_quote(ctx)

    # 2. Türkçe ay isimli tam aralık: "15 Şubat 2027 - 17 Şubat 2027" / "14 Aralık 2026 saat 09.00 – 23 Aralık 2026"
    tr_full_pat = rf"{_TR_DATE_RX}{range_sep}{_TR_DATE_RX}"
    for m in re.finditer(tr_full_pat, flat, flags=re.I):
        m1 = _parse_tr_month(m.group(2))
        m2 = _parse_tr_month(m.group(5))
        if not (m1 and m2):
            continue
        sd = _safe_date(int(m.group(3)), m1, int(m.group(1)))
        ed = _safe_date(int(m.group(6)), m2, int(m.group(4)))
        ctx = flat[max(0, m.start() - 60):min(len(flat), m.end() + 80)]
        if _is_disqualified_context(ctx):
            continue
        if re.search(r"(?:sınav|kura)\s+(?:tarihi|tarihleri|günü)\s*[:\-]?\s*$", flat[max(0, m.start() - 40):m.start()], re.I):
            continue
        if sd and ed and _validate_date_pair(sd, ed, ref_today):
            return sd, ed, _collapse_for_quote(ctx)

    # 3. Ortak ay/yıl aralığı: "15 - 17 Şubat 2027" / "15 ila 17 Şubat 2027" (saat sonundaki ".00" yakalanmaz!)
    tr_shared_pat = rf"(?<![.:])\b(\d{{1,2}})\s*(?:{_DASH_RX}|\bile\b|\bila\b)\s*(\d{{1,2}})\s+({_TR_MONTH_PATTERN})\s+(20\d{{2}})"
    for m in re.finditer(tr_shared_pat, flat, flags=re.I):
        mon = _parse_tr_month(m.group(3))
        if not mon:
            continue
        yr = int(m.group(4))
        sd = _safe_date(yr, mon, int(m.group(1)))
        ed = _safe_date(yr, mon, int(m.group(2)))
        ctx = flat[max(0, m.start() - 60):min(len(flat), m.end() + 80)]
        if _is_disqualified_context(ctx):
            continue
        if sd and ed and _validate_date_pair(sd, ed, ref_today):
            return sd, ed, _collapse_for_quote(ctx)

    # 4. Yıl belirtilmemiş "22 Aralık - 28 Aralık" (sadece yakın dönem context'te, publish/today yılıyla)
    tr_noyear_pat = (
        rf"(?<![.:])\b(\d{{1,2}})\s+({_TR_MONTH_PATTERN})\s*(?:{_DASH_RX}|\bile\b|\bila\b)\s*(\d{{1,2}})\s+({_TR_MONTH_PATTERN})\b"
    )
    for m in re.finditer(tr_noyear_pat, flat, flags=re.I):
        m1 = _parse_tr_month(m.group(2))
        m2 = _parse_tr_month(m.group(4))
        if not (m1 and m2):
            continue
        ctx = flat[max(0, m.start() - 60):min(len(flat), m.end() + 80)]
        if _is_disqualified_context(ctx):
            continue
        if not _APP_CONTEXT_RX.search(ctx):
            continue
        y1 = ref_today.year + 1 if (ref_today.month >= 10 and m1 <= 4) else ref_today.year
        y2 = ref_today.year + 1 if (ref_today.month >= 10 and m2 <= 4) else ref_today.year
        sd = _safe_date(y1, m1, int(m.group(1)))
        ed = _safe_date(y2, m2, int(m.group(3)))
        if sd and ed and ed < sd:
            ed = _safe_date(y2 + 1, m2, int(m.group(3)))
        if sd and ed and _validate_date_pair(sd, ed, ref_today):
            return sd, ed, _collapse_for_quote(ctx)

    return None


def _extract_single_deadline_from_text(text: str, ref_today: date) -> Optional[Tuple[date, str]]:
    """Tekli açık son başvuru tarihini çıkarır ('Son Başvuru Tarihi: 15.01.2027', 'en geç ... tarihine kadar')."""
    flat = re.sub(r"\s+", " ", text or "")
    patterns = [
        rf"(?:son\s+başvuru\s*(?:tarihi)?|son\s+basvuru\s*(?:tarihi)?|başvuru\s+bitiş\s*(?:tarihi)?|basvuru\s+bitis\s*(?:tarihi)?)\s*[:\-–]?\s*(?:{_NUM_DATE_RX}|{_TR_DATE_RX})",
        rf"(?:en\s+geç|en\s+gec)\s*(?:{_NUM_DATE_RX}|{_TR_DATE_RX})\s*(?:tarihi|günü|gunu)?[^\.]{{0,40}}(?:kadar|saat|mesai)",
        rf"(?:{_NUM_DATE_RX}|{_TR_DATE_RX})\s*(?:tarihi|günü|gunu)\s*(?:mesai\s+bitimine\s+kadar|saat\s*\d{{1,2}}[:.]\d{{2}}['’]?(?:y?e|y?a)?\s+kadar|kadar)",
    ]
    for pat in patterns:
        for m in re.finditer(pat, flat, flags=re.I):
            ctx = flat[max(0, m.start() - 50):min(len(flat), m.end() + 70)]
            if _is_disqualified_context(ctx):
                continue
            if _DISQUALIFY_EXAM_LINE_RX.search(ctx) and not re.search(r"son\s+başvuru|son\s+basvuru|başvuru\s+bitiş", ctx, re.I):
                continue
            ed: Optional[date] = None
            if m.group(1) and m.group(2) and m.group(3):
                ed = _safe_date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            elif m.group(4) and m.group(5) and m.group(6):
                mon = _parse_tr_month(m.group(5))
                if mon:
                    ed = _safe_date(int(m.group(6)), mon, int(m.group(4)))
            if ed and _validate_date_pair(None, ed, ref_today):
                return ed, _collapse_for_quote(ctx)
    return None


def _extract_exam_date(doc_text: str, ref_today: date) -> Optional[str]:
    """Sınav / kura / mülakat tarihini ayrı alanda döndürür (başvuru tarihiyle karışmaz)."""
    search_pool = [m.group(0) for m in _EXAM_SECTION_RX.finditer(doc_text)]
    if not search_pool:
        search_pool = [doc_text]
    for chunk in search_pool:
        flat = re.sub(r"\s+", " ", chunk)
        pats = [
            rf"(?:yazılı|sözlü|uygulamalı|mülakat|kura(?:\s+çekim[i]?)?)[^\.\n]{{0,50}}(?:sınav[ıi]?\s+)?(?:{_NUM_DATE_RX}|{_TR_DATE_RX})",
            rf"(?:sınav|sinav)\s*(?:tarihi)?\s*[:\-–]?\s*(?:{_NUM_DATE_RX}|{_TR_DATE_RX})",
        ]
        for pat in pats:
            for m in re.finditer(pat, flat, flags=re.I):
                ctx = flat[max(0, m.start() - 20):min(len(flat), m.end() + 40)]
                if _DISQUALIFY_LAW_RX.search(ctx) or _DISQUALIFY_BIRTH_RX.search(ctx):
                    continue
                ed: Optional[date] = None
                if m.group(1) and m.group(2) and m.group(3):
                    ed = _safe_date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                elif m.group(4) and m.group(5) and m.group(6):
                    mon = _parse_tr_month(m.group(5))
                    if mon:
                        ed = _safe_date(int(m.group(6)), mon, int(m.group(4)))
                if ed and 2025 <= ed.year <= ref_today.year + 2:
                    return ed.isoformat()
    return None


def extract_application_method(app_section_text: str, full_text: str = "") -> str:
    """Başvuru kanalını/şeklini deterministik olarak sınıflandırır."""
    src = app_section_text or full_text[:5000] or ""
    norm = tr_norm(src)
    if not norm:
        return ""
    if "kariyer kapisi" in norm or "kariyerkapisi.gov.tr" in norm or "cbiko" in norm:
        return "Kariyer Kapısı (e-Devlet)"
    if "esube.iskur.gov.tr" in norm or "alo 170" in norm or ("iskur" in norm and "basvur" in norm):
        return "İŞKUR (e-Şube / ALO 170)"

    sahsen_only = bool(re.search(
        r"posta\s+(?:veya|ya\s+da|ile)?\s*(?:diger|elektronik|kargo)?\s*(?:sekillerde\s+)?(?:yapilan\s+)?basvurular\s+kabul\s+edilmeyecek|"
        r"basvurular\s+(?:yalnizca|sadece)\s+sahsen|"
        r"sahsen\s+yapilacaktir[^\.]{0,90}kabul\s+edilmeyecek",
        norm,
    ))
    if sahsen_only:
        return "Sadece Şahsen"

    has_email = bool(re.search(r"elektronik\s+ortamda|e-?posta|mail\s+adres|@[a-z0-9.\-]+\.(?:gov|bel|edu)\.tr", norm))
    has_inperson = "sahsen" in norm
    has_mail = bool(re.search(r"posta\s+yolu|iadeli\s+taahhutlu|kargo", norm))

    if has_email and (has_inperson or has_mail):
        return "E-Posta veya Şahsen / Posta"
    if has_inperson and has_mail:
        return "Şahsen veya Posta"
    if has_inperson:
        return "Şahsen Başvuru"
    if has_email:
        return "E-Posta / Elektronik Başvuru"
    if "e-devlet" in norm:
        return "e-Devlet / Online"
    if re.search(r"sinav\.|personeltemin\.|basvuru\.", norm):
        return "Kurum Web Portalı / Elektronik"
    return ""


def detect_document_flags(doc_text: str, title: str = "") -> Dict[str, bool]:
    """İptal/düzeltme, alım-dışı (ihale/sonuç) ve akademik belge bayraklarını tespit eder."""
    head = (title or "") + "\n" + (doc_text or "")[:2000]
    head_norm = tr_norm(head)
    title_norm = tr_norm(title or "")

    is_cancel = bool(re.search(
        r"\biptal\s+ilani\b|\bilan\s+iptali\b|\bduzeltme\s+ilani\b|\biptal\s+edilmistir\b|\bkadrolar\s+iptal\b",
        head_norm,
    )) or bool(re.search(r"\b(iptal|duzeltme\s+ilani)\b", title_norm))

    is_academic = bool(re.search(
        r"\b(ogretim\s+uyesi|ogretim\s+elemani|ogretim\s+gorevlisi|arastirma\s+gorevlisi|"
        r"dr\.\s*ogretim\s+uyesi|docent\s+kadro|profesor\s+kadro|2547\s+sayili)\b",
        head_norm,
    ))

    non_rec_rx = re.compile(
        r"\b(ihale\s+ilani|acik\s+ihale|satis\s+ilani|kira\s+ilani|sinav\s+sonuc|"
        r"nihai\s+sonuc|kazananlar\s+listesi|gorevde\s+yukselme|unvan\s+degisikligi|"
        r"evrak\s+teslim\s+duyurusu|mulakat\s+sonuc|"
        r"munhal\s+(?:birinci|ikinci|ucuncu|\d+\.?)\s*sinif\s+noterlik\w*|birinci\s+sinif\s+noter\w*|"
        r"noterlik\s+atama|noter\s+nakil)\b",
        re.I,
    )
    has_hiring_terms = bool(is_academic) or bool(re.search(
        r"\b(personel\s+alim|memur\s+alim|isci\s+alim|kadro\s+alim|sozlesmeli\s+personel|"
        r"ilk\s+defa\s+atanmak|uzman\s+yardimcisi\s+giris|mufettis\s+yardimcisi\s+giris)\b",
        head_norm,
    ))
    is_non_rec = bool(is_cancel or (non_rec_rx.search(title_norm) or (non_rec_rx.search(head_norm) and not has_hiring_terms)))

    return {
        "is_cancellation_or_correction": is_cancel,
        "is_non_recruitment": is_non_rec,
        "is_academic_doc": is_academic,
    }


def extract_application_dates(
    doc_text: str,
    publish_date: Optional[date] = None,
    title: str = "",
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Resmi belge metninden sıfır-halüsinasyonlu başvuru tarihleri, sınav tarihi ve başvuru şeklini çıkarır.
    """
    ref_today = today or _today_tsi()
    norm_text = _normalize_doc_text(doc_text or "")
    empty = {
        "date_verified": False,
        "application_start_date": "",
        "application_end_date": "",
        "exam_date": None,
        "application_date_quote": "",
        "date_source": "none",
        "date_confidence": "low",
        "application_method": "",
    }
    if len(norm_text.strip()) < 60:
        return empty

    app_section = _slice_application_section(norm_text)
    app_method = extract_application_method(app_section, norm_text)
    exam_date = _extract_exam_date(norm_text, ref_today)

    # 1. Öncelik: İzole edilmiş BAŞVURU bölümündeki açık tarih aralığı
    if app_section:
        rng = _extract_range_from_text(app_section, ref_today, in_app_section=True)
        if rng:
            sd, ed, quote = rng
            return {
                "date_verified": True,
                "application_start_date": sd.isoformat() if sd else "",
                "application_end_date": ed.isoformat(),
                "exam_date": exam_date,
                "application_date_quote": quote,
                "date_source": "pdf_explicit_range",
                "date_confidence": "high",
                "application_method": app_method,
            }
        single = _extract_single_deadline_from_text(app_section, ref_today)
        if single:
            ed, quote = single
            return {
                "date_verified": True,
                "application_start_date": publish_date.isoformat() if (publish_date and publish_date <= ed) else "",
                "application_end_date": ed.isoformat(),
                "exam_date": exam_date,
                "application_date_quote": quote,
                "date_source": "pdf_explicit_deadline",
                "date_confidence": "high",
                "application_method": app_method,
            }

    # 2. Öncelik: Başvuru bağlamlı paragraflarda açık aralık / tekli son tarih (SBB/API/Kariyer Kapısı)
    app_lines = []
    lines = norm_text.splitlines()
    for i, ln in enumerate(lines):
        if _APP_CONTEXT_RX.search(ln):
            snippet = " ".join(lines[max(0, i - 1):min(len(lines), i + 3)])
            app_lines.append(snippet)
    app_blob = "\n".join(app_lines)
    if app_blob:
        rng = _extract_range_from_text(app_blob, ref_today)
        if rng:
            sd, ed, quote = rng
            return {
                "date_verified": True,
                "application_start_date": sd.isoformat() if sd else "",
                "application_end_date": ed.isoformat(),
                "exam_date": exam_date,
                "application_date_quote": quote,
                "date_source": "pdf_explicit_range",
                "date_confidence": "high",
                "application_method": app_method,
            }
        single = _extract_single_deadline_from_text(app_blob, ref_today)
        if single:
            ed, quote = single
            return {
                "date_verified": True,
                "application_start_date": publish_date.isoformat() if (publish_date and publish_date <= ed) else "",
                "application_end_date": ed.isoformat(),
                "exam_date": exam_date,
                "application_date_quote": quote,
                "date_source": "pdf_explicit_deadline",
                "date_confidence": "medium",
                "application_method": app_method,
            }

    # 3. Öncelik: Açık göreli Resmî Gazete süresi (yalnızca publish_date biliniyorsa!)
    if publish_date:
        rel_rx = re.compile(
            r"(?:resm[iî]\s*gazete\s*['’]?\s*de\s*(?:yay[ıi]mland[ıi][ğg][ıi]|yay[ıi]nland[ıi][ğg][ıi])\s+tarih(?:ten|inden)\s+itibaren|"
            r"ilan(?:[ıi]n)?\s+(?:resm[iî]\s*gazete\s*['’]?\s*de\s*)?yay[ıi]m\s+tarihi\s+itibar[ıi]yl[ae]|"
            r"ilan(?:[ıi]n)?\s*yay[ıi]m\s+tarih(?:ten|inden)\s+itibaren)\s*"
            r"(\d{1,2})\s*(?:\([^)]+\)\s*)?(?:iş\s*günü|is\s*gunu|gün|gun)?\s*"
            r"(?:gündür|gundur|gün\s+olup|gun\s+olup|gün\s+süreyle|gun\s+sureyle|gün\s+içinde|gün\s+içerisinde|"
            r"içinde|icinde|içerisinde|icerisinde|süreyle|sureyle|olup|kadar|dür|dur)",
            re.I,
        )
        flat_pool = app_section or norm_text
        m_rel = rel_rx.search(re.sub(r"\s+", " ", flat_pool))
        if m_rel:
            days = int(m_rel.group(1))
            if 1 <= days <= 60:
                flat_s = re.sub(r"\s+", " ", flat_pool)
                ctx = _collapse_for_quote(flat_s[max(0, m_rel.start() - 40):min(len(flat_s), m_rel.end() + 50)])
                # "iş günü" değilse takvim günü ekle; iş günü ise yaklaşık +ceil(days*7/5) yerine muhafazakâr notla bırak
                if re.search(r"iş\s*günü|is\s*gunu", m_rel.group(0), re.I):
                    # Takvim günü bazında hafta sonlarını atla
                    cur = publish_date
                    added = 0
                    while added < days:
                        cur += timedelta(days=1)
                        if cur.weekday() < 5:
                            added += 1
                    ed = cur
                else:
                    ed = publish_date + timedelta(days=days)
                if _validate_date_pair(publish_date, ed, ref_today):
                    return {
                        "date_verified": True,
                        "application_start_date": publish_date.isoformat(),
                        "application_end_date": ed.isoformat(),
                        "exam_date": exam_date,
                        "application_date_quote": ctx,
                        "date_source": "pdf_relative_duration",
                        "date_confidence": "medium",
                        "application_method": app_method,
                    }

    return {
        **empty,
        "exam_date": exam_date,
        "application_method": app_method,
    }


def _date_appears_in_text(d: date, doc_text: str) -> bool:
    """Anti-hallucination: LLM'in verdiği gün+ay/yıl çifti gerçekten belge metninde geçiyor mu?"""
    if not doc_text:
        return False
    norm = tr_norm(doc_text)
    dd = f"{d.day:02d}"
    d_plain = str(d.day)
    mm = f"{d.month:02d}"
    m_plain = str(d.month)
    yr = str(d.year)
    m_name_norm = tr_norm(TR_MONTHS.get(d.month, ""))

    num_rx = rf"\b0?{d.day}\s*[./]\s*0?{d.month}\s*[./]\s*{yr}\b"
    if re.search(num_rx, norm):
        return True
    tr_rx = rf"\b0?{d.day}\s+{re.escape(m_name_norm)}(?:\s+{yr})?\b"
    if re.search(tr_rx, norm):
        return True
    # "15 - 17 Şubat 2027" ortak ay aralığı
    shared_rx = rf"\b0?{d.day}\s*(?:[\-–—]|ile|ila)\s*\d{{1,2}}\s+{re.escape(m_name_norm)}\b"
    if re.search(shared_rx, norm):
        return True
    _ = (dd, d_plain, mm, m_plain)
    return False


def reconcile_verified_dates(
    det_facts: Dict[str, Any],
    llm_facts: Optional[Dict[str, Any]],
    doc_text: str,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Deterministik bölüm-farkındalıklı PDF tarih çıkarımı her zaman önceliklidir.
    LLM tarihi yalnızca deterministik boşsa VE belge metninde birebir geçiyorsa kabul edilir.
    """
    ref_today = today or _today_tsi()
    out = dict(det_facts or {})
    if out.get("date_verified") and out.get("date_confidence") == "high":
        if llm_facts and not out.get("application_method") and llm_facts.get("application_method"):
            out["application_method"] = str(llm_facts["application_method"]).strip()[:80]
        if llm_facts and not out.get("exam_date") and parse_iso_date(llm_facts.get("exam_date")):
            ex_d = parse_iso_date(llm_facts["exam_date"])
            if ex_d and _date_appears_in_text(ex_d, doc_text):
                out["exam_date"] = ex_d.isoformat()
        return out

    if not llm_facts or not isinstance(llm_facts, dict):
        return out

    l_sd = parse_iso_date(llm_facts.get("application_start_date"))
    l_ed = parse_iso_date(llm_facts.get("application_end_date"))
    if l_ed and _validate_date_pair(l_sd, l_ed, ref_today) and _date_appears_in_text(l_ed, doc_text):
        sd_ok = bool(l_sd and _date_appears_in_text(l_sd, doc_text))
        out["date_verified"] = True
        out["application_start_date"] = l_sd.isoformat() if sd_ok else (out.get("application_start_date") or "")
        out["application_end_date"] = l_ed.isoformat()
        out["date_source"] = "llm_grounded"
        out["date_confidence"] = "medium"
        if llm_facts.get("application_date_quote"):
            out["application_date_quote"] = _collapse_for_quote(str(llm_facts["application_date_quote"]))
    if not out.get("application_method") and llm_facts.get("application_method"):
        out["application_method"] = str(llm_facts["application_method"]).strip()[:80]
    if not out.get("exam_date"):
        ex_d = parse_iso_date(llm_facts.get("exam_date"))
        if ex_d and _date_appears_in_text(ex_d, doc_text):
            out["exam_date"] = ex_d.isoformat()
    return out


def _derive_kpss_display(req_v2: Dict[str, Any], current_kpss: str) -> str:
    cur = (current_kpss or "").strip()
    if cur and "belirtil" not in tr_norm(cur) and "kilavuz" not in tr_norm(cur):
        return cur
    positions = req_v2.get("positions") or []
    score_by_edu = req_v2.get("score_by_edu") or {}
    if positions:
        st_set = []
        min_scores = []
        all_free = True
        for p in positions:
            st = str(p.get("score_type") or "").strip().upper()
            if st and st != "KPSS_SIZ":
                all_free = False
                if st not in st_set:
                    st_set.append(st)
            elif not st:
                all_free = False
            mk = p.get("min_kpss")
            if isinstance(mk, (int, float)) and mk >= 40:
                min_scores.append(int(mk) if float(mk).is_integer() else round(float(mk), 1))
        if all_free and any(str(p.get("score_type") or "").upper() == "KPSS_SIZ" for p in positions):
            return "KPSS Şartsız"
        if st_set:
            label_st = "/".join(s.replace("KPSS_A", "KPSS-A").replace("KPSS_B", "KPSS-B") for s in st_set[:3])
            if label_st == "OZEL":
                return "Özel Sınav / Kılavuzda"
            if label_st == "ALES":
                return "ALES / Akademik Şartlı"
            if label_st == "YDS":
                return "YDS / Yabancı Dil Şartlı"
            prefix = label_st if label_st.startswith("KPSS") or label_st.startswith("EKPSS") else f"KPSS {label_st}"
            if min_scores:
                return f"{prefix} (En Az {min(min_scores)})"
            return prefix
    if score_by_edu:
        vals = list(score_by_edu.values())
        if all(bool(v.get("is_kpss_free")) for v in vals if isinstance(v, dict)):
            return "KPSS Şartsız"
        sts = []
        mins = []
        for v in vals:
            if not isinstance(v, dict):
                continue
            st = str(v.get("score_type") or "").upper()
            if st and st not in ("KPSS_SIZ", "OZEL") and st not in sts:
                sts.append(st)
            mv = v.get("min_score") if v.get("min_score") is not None else v.get("min_baraj")
            if isinstance(mv, (int, float)) and mv >= 40:
                mins.append(int(mv) if float(mv).is_integer() else round(float(mv), 1))
        if sts:
            prefix = "/".join(s.replace("KPSS_A", "KPSS-A").replace("KPSS_B", "KPSS-B") for s in sts[:3])
            if not (prefix.startswith("KPSS") or prefix.startswith("EKPSS") or prefix.startswith("ALES")):
                prefix = f"KPSS {prefix}"
            if mins:
                return f"{prefix} (En Az {min(mins)})"
            return prefix
    return cur or "Resmi Kılavuzda"


def _derive_edu_display(req_v2: Dict[str, Any], current_edu: str) -> str:
    cur = (current_edu or "").strip()
    if cur and "belirtil" not in tr_norm(cur) and "kilavuz" not in tr_norm(cur):
        return cur
    order = ["ilkogretim", "ortaogretim", "onlisans", "lisans", "yukseklisans", "doktora"]
    edu_set = set()
    for p in (req_v2.get("positions") or []):
        el = str(p.get("education_level") or "").strip().lower()
        if el in _EDU_LABELS:
            edu_set.add(el)
    if not edu_set:
        for el in (req_v2.get("education_allowed") or []):
            el_s = str(el or "").strip().lower()
            if el_s in _EDU_LABELS:
                edu_set.add(el_s)
    ordered = [_EDU_LABELS[e] for e in order if e in edu_set]
    if ordered:
        return ", ".join(ordered)
    return cur or "Resmi Kılavuzda Belirtilmiştir"


def _is_likely_synthetic_deadline(
    source_name: str,
    start_d: Optional[date],
    end_d: Optional[date],
    raw_interval: str = "",
) -> bool:
    if not start_d or not end_d:
        return False
    if source_name not in SYNTHETIC_DEADLINE_SOURCES:
        return False
    span = (end_d - start_d).days
    # Eski kazıyıcılarda sabit +15 gün (ÖSYM'de +12 gün) uyduruldu; doğrulanmış PDF/API kanıtı yoksa nötralize edilir.
    if span == 15 or (source_name == "ÖSYM Merkezi Atama" and span == 12):
        return True
    return False


def synthesize_verified_display_fields(
    job_dict: Dict[str, Any],
    req_v2: Dict[str, Any],
    doc_facts: Optional[Dict[str, Any]] = None,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Bir ilan için doğrulanmış PDF/API bilgilerini kullanarak sıfır çelişkili
    görüntüleme alanlarını (tarihler, durum, kontenjan, KPSS, öğrenim) hesaplar.
    """
    ref_today = today or _today_tsi()
    facts = doc_facts if isinstance(doc_facts, dict) else {}
    source_name = str(job_dict.get("source_name") or "").strip()
    raw_interval = str(job_dict.get("date_interval") or "").strip()
    is_canc = bool(job_dict.get("is_cancellation") or facts.get("is_cancellation_or_correction"))

    # 1. Tarih Doğrulama & Sentetik +15g Nötralizasyonu
    date_verified = bool(facts.get("date_verified"))
    date_source = str(facts.get("date_source") or "none")
    app_method = str(facts.get("application_method") or "").strip()
    exam_date = facts.get("exam_date") or None
    date_quote = str(facts.get("application_date_quote") or "").strip()

    eff_start = parse_iso_date(facts.get("application_start_date")) if date_verified else None
    eff_end = parse_iso_date(facts.get("application_end_date")) if date_verified else None

    if not date_verified:
        cur_sd = parse_iso_date(job_dict.get("application_start_date"))
        cur_ed = parse_iso_date(job_dict.get("application_end_date"))
        # SBB liste başlığındaki gerçek tarih aralığı veya İŞKUR tablo son tarihi korunur
        if source_name == "SBB Kamu İlan" and raw_interval and "-" in raw_interval and "belirtil" not in tr_norm(raw_interval):
            eff_start, eff_end = cur_sd, cur_ed
            date_verified = bool(cur_ed)
            date_source = "sbb_portal_listing" if date_verified else "none"
        elif source_name == "İŞKUR Kamu" and cur_ed and not _is_likely_synthetic_deadline(source_name, cur_sd, cur_ed, raw_interval):
            eff_start, eff_end = cur_sd, cur_ed
            date_verified = True
            date_source = "iskur_table"
        elif _is_likely_synthetic_deadline(source_name, cur_sd, cur_ed, raw_interval):
            # Eski kazıyıcının uydurduğu sahte +15g tarihi nötralize et!
            eff_start, eff_end = None, None
            date_verified = False
            date_source = "neutralized_synthetic"
        else:
            eff_start, eff_end = cur_sd, cur_ed
            date_source = "unverified_db" if cur_ed else "none"

    # Mantık tutarlılığı
    if eff_start and eff_end and eff_end < eff_start:
        eff_start = None

    # 2. Tarih metinleri & durum
    is_upcoming = bool(eff_start and eff_start > ref_today and not is_canc)
    if eff_start and eff_end and eff_start != eff_end:
        date_interval = f"{format_tr_date_iso(eff_start.isoformat())} - {format_tr_date_iso(eff_end.isoformat())}"
    elif eff_end:
        date_interval = f"Son Başvuru: {format_tr_date_iso(eff_end.isoformat())}"
    elif eff_start:
        date_interval = f"Başlangıç: {format_tr_date_iso(eff_start.isoformat())}"
    else:
        date_interval = "Resmi Kılavuzda"

    if is_canc:
        status_text = "İPTAL / DÜZELTME"
        is_upcoming = False
    elif eff_end and eff_end < ref_today:
        status_text = "SÜRESİ DOLDU"
        is_upcoming = False
    elif is_upcoming:
        status_text = "YAKINDA BAŞLIYOR"
    else:
        status_text = "BAŞVURUYA AÇIK"

    # 3. Kontenjan (doğrulanmış positions[] toplamı varsa placeholder "1 / Resmi Kılavuzda" yerine onu yaz!)
    positions = req_v2.get("positions") or []
    cur_quota = int(job_dict.get("total_positions") or 1)
    cur_exact = bool(job_dict.get("is_exact_quota"))
    cur_qdisp = str(job_dict.get("quota_display") or "Resmi Kılavuzda")
    if positions and req_v2.get("pdf_verified"):
        pos_sum = sum(int(p.get("adet") or 0) for p in positions if isinstance(p, dict))
        if pos_sum > 0 and (not cur_exact or cur_quota <= 1):
            cur_quota = pos_sum
            cur_exact = True
            cur_qdisp = f"{pos_sum:,} Kişi".replace(",", ".")

    # 4. KPSS & Öğrenim (yalnızca doğrulanmış req_v2 / positions[] varsa placeholder'ı değiştir)
    has_structured_truth = bool(req_v2.get("pdf_verified") or positions)
    edu_out = _derive_edu_display(req_v2, str(job_dict.get("education_level") or "")) if has_structured_truth else (str(job_dict.get("education_level") or "") or "Resmi Kılavuzda Belirtilmiştir")
    kpss_out = _derive_kpss_display(req_v2, str(job_dict.get("kpss_requirement") or "")) if has_structured_truth else (str(job_dict.get("kpss_requirement") or "") or "Resmi İlanda Belirtilmiştir")

    # 5. Başvuru kanalı yedeği
    if not app_method:
        ch = str(req_v2.get("application_channel") or "")
        if ch == "kariyer_kapisi":
            app_method = "Kariyer Kapısı (e-Devlet)"
        elif ch == "iskur":
            app_method = "İŞKUR (e-Şube / ALO 170)"

    return {
        "application_start_date": eff_start.isoformat() if eff_start else "",
        "application_end_date": eff_end.isoformat() if eff_end else "",
        "start_date_str": format_tr_date_iso(eff_start.isoformat()) if eff_start else "",
        "end_date_str": format_tr_date_iso(eff_end.isoformat()) if eff_end else "Resmi Kılavuzda",
        "date_interval": date_interval,
        "is_upcoming": is_upcoming,
        "is_cancellation": is_canc,
        "status": status_text,
        "date_verified": date_verified,
        "date_source": date_source,
        "date_confidence": str(facts.get("date_confidence") or ("high" if date_source in ("sbb_portal_listing", "iskur_table") else "low")),
        "application_date_quote": date_quote,
        "application_method": app_method,
        "exam_date": exam_date or "",
        "exam_date_str": format_tr_date_iso(exam_date) if exam_date else "",
        "total_positions": cur_quota,
        "is_exact_quota": cur_exact,
        "quota_display": cur_qdisp,
        "education_level": edu_out,
        "kpss_requirement": kpss_out,
    }


def _find_local_pdf_for_job(job_id: int) -> Optional[Path]:
    fname = f"sbb_{job_id}.pdf"
    for folder in (DOCS_DOCS_DIR, WEBSITE_DOCS_DIR, DATA_DOCS_DIR):
        p = folder / fname
        if p.exists() and p.stat().st_size > 100:
            return p
    return None


def _parse_pub_date_from_job(job: Dict[str, Any]) -> Optional[date]:
    # Resmi Gazete URL'sinden kesin yayım tarihini al (örn: .../2026/12/20261226-4-12.pdf)
    for url_key in ("source_url", "official_doc_url"):
        u = str(job.get(url_key) or "")
        m = re.search(r"/(20\d{2})(\d{2})(\d{2})-\d+", u)
        if m:
            d = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if d:
                return d
    return parse_iso_date(job.get("created_at"))


def enrich_scraped_job(job: Any, scraper: Any = None) -> Dict[str, Any]:
    """
    ScraperManager tarafından yeni bulunan bir ilanın resmi belgesini (PDF / API)
    indirip deterministik olarak doğrular; sahte +15 gün tarih üretmeden doldurur.
    """
    doc_text = ""
    local_pdf_path: Optional[str] = getattr(job, "pdf_path", None)
    url = str(getattr(job, "official_doc_url", None) or getattr(job, "source_url", None) or "").strip()

    try:
        if local_pdf_path and Path(local_pdf_path).exists():
            meta = extract_pdf_text_and_meta(Path(local_pdf_path).read_bytes())
            doc_text = meta["text"]
        elif scraper is not None and hasattr(scraper, "download_pdf") and url:
            dl_path, ext_txt = scraper.download_pdf(url)
            if dl_path:
                local_pdf_path = str(dl_path)
                if ext_txt and len(ext_txt) >= 120:
                    doc_text = ext_txt
                elif Path(dl_path).exists():
                    doc_text = extract_pdf_text_and_meta(Path(dl_path).read_bytes())["text"]
        elif url and url.lower().endswith(".pdf") and scraper is not None and hasattr(scraper, "session"):
            r = scraper.session.get(url, verify=False, timeout=12)
            if r.status_code == 200 and r.content.startswith(b"%PDF"):
                DATA_DOCS_DIR.mkdir(parents=True, exist_ok=True)
                import hashlib
                h = hashlib.md5(url.encode("utf-8", "ignore")).hexdigest()[:12]
                out_p = DATA_DOCS_DIR / f"rg_doc_{h}.pdf"
                out_p.write_bytes(r.content)
                local_pdf_path = str(out_p)
                doc_text = extract_pdf_text_and_meta(r.content)["text"]
    except Exception:
        pass

    if not doc_text:
        doc_text = str(getattr(job, "raw_content", "") or "")

    pub_dt = getattr(job, "publish_date", None)
    pub_d = pub_dt.date() if isinstance(pub_dt, datetime) else (pub_dt if isinstance(pub_dt, date) else None)
    dates = extract_application_dates(doc_text, publish_date=pub_d, title=str(getattr(job, "title", "") or ""))
    flags = detect_document_flags(doc_text, title=str(getattr(job, "title", "") or ""))

    return {
        "pdf_path": local_pdf_path,
        "dates": dates,
        "flags": flags,
    }


def _load_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _fallback_extract_institution_from_title(title: str, fallback: str = "T.C. Kamu Kurumu") -> str:
    cleaned = re.sub(r"\s+", " ", (title or "").replace("\xa0", " ")).strip()
    if not cleaned:
        return fallback
    low = tr_norm(cleaned)
    suffixes = (
        "belediye baskanligi",
        "belediyesi",
        "universitesi rektorlugu",
        "universitesi",
        "il ozel idaresi",
        "ozel idaresi",
        "genel mudurlugu",
        "bakanligi",
        "komutanligi",
        "baskanligi",
        "kalkinma ajansi",
        "enstitusu",
        "idaresi",
        "kurumu",
        "mudurlugu",
    )
    for suf in suffixes:
        m = re.search(rf"(?:^|\s)({re.escape(suf)}(?:nd[ae]n)?)(?=$|[\s:,/\-])", low)
        if m:
            end_idx = m.end(1)
            cand = cleaned[:end_idx] if len(low) == len(cleaned) else cleaned
            cand = re.sub(r"(?:(?<=[ığüşöçaeıiouü])nd[ae]n|['’](?:nd[ae]n|t[ae]n|d[ae]n))$", "", cand.strip(" -:,"), flags=re.IGNORECASE)
            if len(cand.strip()) >= 3:
                return cand.strip(" -:,")
    return fallback


def _fallback_parse_date_group_and_sort(raw_dates_str: str, end_dt: Optional[datetime]) -> Tuple[str, int]:
    cur_year = _today_tsi().year
    if not raw_dates_str and not end_dt:
        return ("Süregelen İlanlar", cur_year * 10000 + 101)
    if raw_dates_str:
        start_part = re.sub(
            r"^(?:Son Başvuru|Başlangıç)\s*:\s*", "", raw_dates_str.split("-")[0].strip(), flags=re.IGNORECASE
        ).strip()
        m = re.match(r"^(\d{1,2})\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)(?:\s+(20\d{2}))?", start_part)
        if m:
            day = int(m.group(1))
            m_num = TR_MONTH_MAP.get(tr_norm(m.group(2)), end_dt.month if end_dt else _today_tsi().month)
            m_name = TR_MONTHS.get(m_num, m.group(2).capitalize())
            if m.group(3):
                ref_yr = int(m.group(3))
            elif end_dt:
                ref_yr = end_dt.year - 1 if m_num > end_dt.month + 1 else end_dt.year
            else:
                ref_yr = cur_year
            return (f"{day} {m_name}", (ref_yr * 10000) + (m_num * 100) + day)
    if end_dt:
        m_name = TR_MONTHS.get(end_dt.month, "Ekim")
        return (f"{end_dt.day} {m_name}", (end_dt.year * 10000) + (end_dt.month * 100) + end_dt.day)
    return ("Güncel İlanlar", cur_year * 10000 + 1010)


def _heal_institution_name(inst: str, title: str) -> str:
    try:
        from scrapers.base import extract_institution_from_title
    except ImportError:
        extract_institution_from_title = _fallback_extract_institution_from_title
    cur = (inst or "").strip()
    t = (title or "").strip()
    cur_norm = tr_norm(cur)
    if cur and ("ozel idare" in cur_norm or "il ozel" in cur_norm) and not cur_norm.endswith("idaresi"):
        fixed = extract_institution_from_title(t, fallback=cur)
        if fixed and len(fixed) > len(cur):
            return fixed
    if not cur or cur in ("Kamu Kurumu", "T.C. Kamu Kurumu", "Resmi Gazete İlanı", "T.C. Resmi Kurumu"):
        return extract_institution_from_title(t, fallback=cur or "Kamu Kurumu")
    return cur


_SRC_PRIORITY = {
    "SBB Kamu İlan": 5,
    "Resmi Gazete": 4,
    "Kariyer Kapısı (CBİKO)": 3,
    "İŞKUR Kamu": 3,
    "ilan.gov.tr (BİK)": 2,
}


def _canonical_inst_key_local(inst: str) -> str:
    s = tr_norm(inst)
    s = re.sub(r"^(?:t\.?\s*c\.?\s+)+", "", s).strip()
    s = re.sub(r"^cumhurbaskanligi\s+", "", s).strip()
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
        s = "saglik" if ("saglik bilgi sistemleri" in sub_s or "hudut ve sahiller" in sub_s) else sub_s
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
    if "ankaramaliyebakanligimuhasebat" in key or ("muhasebat" in key and "maliye" in key):
        return "hazinevemaliye"
    if "saglikbakanligisaglikbilgisistemleri" in key:
        return "saglik"
    aliases = {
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
    return aliases.get(key, key)


def _dedup_role_bucket_local(job: Dict[str, Any]) -> str:
    rv = job.get("req_v2") if isinstance(job.get("req_v2"), dict) else {}
    pos_titles = " ".join(str(p.get("unvan") or "") for p in (rv.get("positions") or [])[:5])
    verified_txt = tr_norm(f"{pos_titles} {rv.get('pdf_summary') or ''}")
    t = tr_norm(f"{job.get('title') or ''} {job.get('position') or ''} {rv.get('pdf_summary') or ''} {pos_titles}")
    track = str(rv.get("track") or "")
    # Önce doğrulanmış PDF/pozisyon metnine bak (örn: #2110 başlıkta 'Zabıta' dese de PDF'i 'İtfaiye Eri')
    for src_t in (verified_txt, t):
        if "arff" in src_t:
            return "arff"
        if "hava trafik" in src_t:
            return "hava_trafik"
        if "zabita" in src_t:
            return "zabita"
        if "itfaiye" in src_t:
            return "itfaiye"
        if "muhasebat" in src_t or "muhasebeci" in src_t or "muhasebe" in src_t:
            return "muhasebe"
    # Doğrulanmamış, pozisyonsuz ve özet metni boş genel 1-kontenjanlı "İlk Defa Atanmak Üzere Memur" kayıtlarını opaque_stub say
    if (
        not job.get("date_verified")
        and not pos_titles.strip()
        and not str(rv.get("pdf_summary") or "").strip()
        and int(job.get("total_positions") or 0) <= 1
        and (rv.get("confidence") == "low" or "ilk defa atanmak uzere memur" in t)
    ):
        return "opaque_stub"
    if track == "AKADEMIK_YOK":
        if "ogretim uyesi" in t or "docent" in t or "profesor" in t:
            return "akademik_uye"
        if "ogretim elemani" in t or "ogretim gorevlisi" in t or "arastirma gorevlisi" in t:
            return "akademik_eleman"
        return "akademik_other"
    if track == "ASKERI_EMNIYET":
        for tok in ("uzman erbas", "subay", "astsubay", "pilot"):
            if tok in t:
                return tok.replace(" ", "_")
        return "askeri_other"
    if track == "BILISIM_375":
        return "bilisim_375"
    if track == "KPSS_B_4B":
        return "sozlesmeli_4b"
    if track == "ISKUR_4D_KURA":
        return "iskur_4d"
    if track == "KPSS_A_KARIYER":
        if "uzman" in t:
            return "kpss_a_uzman"
        if "mufettis" in t:
            return "kpss_a_mufettis"
        if "denetci" in t or "denetmen" in t:
            return "kpss_a_denetci"
        return "kpss_a_other"
    if "sozlesmeli personel" in t or "4/b" in t:
        return "sozlesmeli_4b"
    if "surekli isci" in t or "daimi isci" in t:
        return "iskur_4d"
    if "ilk defa atanmak uzere memur" in t:
        return "memur_genel"
    if "iptal" in t or "duzeltme" in t:
        return "iptal_duzeltme"
    if "memur" in t:
        return "memur_genel"
    return f"track_{track.lower() or 'genel'}"


def _dates_close_local(d1: Optional[date], d2: Optional[date], max_days: int = 16) -> bool:
    if d1 is None or d2 is None:
        return True
    return abs((d1 - d2).days) <= max_days


def reconcile_local_artifacts() -> Dict[str, Any]:
    """
    Tüm yerel docs/documents/*.pdf dosyalarını deterministik olarak tarayıp
    data/pdf_positions_cache.json, website/data/jobs.json ve docs/data/jobs.json
    dosyalarını sıfır çelişkili gerçek verilerle günceller.
    """
    try:
        from scripts.export_website_data import parse_date_group_and_sort
    except ImportError:
        parse_date_group_and_sort = _fallback_parse_date_group_and_sort

    jobs_path = WEBSITE_DOCS_DIR.parent / "data" / "jobs.json"
    if not jobs_path.exists():
        jobs_path = DOCS_DOCS_DIR.parent / "data" / "jobs.json"
    payload = _load_json(jobs_path)
    jobs: List[Dict[str, Any]] = payload.get("jobs", [])
    cache = _load_json(CACHE_PATH)
    today_tsi = _today_tsi()

    stats = {
        "total_jobs": len(jobs),
        "pdfs_parsed": 0,
        "scanned_pdfs": 0,
        "dates_verified_from_pdf": 0,
        "dates_recovered_from_api_summary": 0,
        "dates_updated": 0,
        "synthetic_neutralized": 0,
        "cancellations_detected": 0,
        "non_recruitment_removed": 0,
        "duplicates_removed": 0,
        "quotas_fixed": 0,
        "kpss_fixed": 0,
        "edu_fixed": 0,
        "inst_fixed": 0,
    }

    cleaned_jobs: List[Dict[str, Any]] = []
    has_local_pdf_map: Dict[int, bool] = {}

    for j in jobs:
        jid = int(j.get("id") or 0)
        key = str(jid)
        cache_entry = cache.get(key) if isinstance(cache.get(key), dict) else {}
        req_v2 = j.get("req_v2") if isinstance(j.get("req_v2"), dict) else {}

        # Kurum adı onarımı (örn: "Bilecik İl Özel" -> "Bilecik İl Özel İdaresi")
        new_inst = _heal_institution_name(j.get("institution") or "", j.get("title") or "")
        if new_inst != (j.get("institution") or ""):
            j["institution"] = new_inst
            stats["inst_fixed"] += 1

        pdf_file = _find_local_pdf_for_job(jid)
        has_local_pdf_map[jid] = bool(pdf_file)
        doc_facts: Dict[str, Any] = dict(cache_entry) if cache_entry else {}
        is_non_rec_doc = False

        if pdf_file:
            stats["pdfs_parsed"] += 1
            meta = extract_pdf_text_and_meta(pdf_file.read_bytes())
            pub_d = _parse_pub_date_from_job(j)
            det = extract_application_dates(meta["text"], publish_date=pub_d, title=j.get("title") or "", today=today_tsi)
            flags = detect_document_flags(meta["text"], title=j.get("title") or "")
            doc_facts = {
                **doc_facts,
                "version": CACHE_SCHEMA,
                "job_id": jid,
                "is_scanned_pdf": meta["is_scanned_pdf"],
                **det,
                "is_cancellation_or_correction": flags["is_cancellation_or_correction"],
                "is_non_recruitment_doc": bool(flags["is_non_recruitment"] and not flags["is_cancellation_or_correction"]),
            }
            if flags["is_non_recruitment"] and not flags["is_cancellation_or_correction"]:
                is_non_rec_doc = True
            if flags["is_cancellation_or_correction"]:
                j["is_cancellation"] = True
                stats["cancellations_detected"] += 1
            if meta["is_scanned_pdf"]:
                stats["scanned_pdfs"] += 1
                doc_facts["date_verified"] = False
                doc_facts["date_source"] = "scanned_pdf_pending_vl"
            elif det.get("date_verified"):
                stats["dates_verified_from_pdf"] += 1
            cache[key] = doc_facts

        # Yerel PDF yoksa (veya taranmış/tarihsizse) doğrulanmış API özetindeki açık tarihleri kurtar
        if (
            not is_non_rec_doc
            and not doc_facts.get("date_verified")
            and cache_entry.get("pdf_verified") is True
            and cache_entry.get("source_type") in ("ilan_gov_tr_api", "kariyer_kapisi_api", "pdf_local", "pdf_download", "resmi_gazete_pdf")
            and str(cache_entry.get("summary_tr") or "").strip()
        ):
            det_sum = extract_application_dates(
                str(cache_entry["summary_tr"]), publish_date=None, title=j.get("title") or "", today=today_tsi
            )
            if det_sum.get("date_verified"):
                doc_facts.update(det_sum)
                doc_facts["date_source"] = "verified_api_summary"
                cache[key] = {**cache_entry, **doc_facts, "version": CACHE_SCHEMA}
                stats["dates_recovered_from_api_summary"] += 1

        if is_non_rec_doc:
            stats["non_recruitment_removed"] += 1
            j["detail_url"] = None
            continue

        old_end = j.get("application_end_date") or ""
        old_quota = j.get("total_positions")
        old_kpss = j.get("kpss_requirement") or ""
        old_edu = j.get("education_level") or ""

        synth = synthesize_verified_display_fields(j, req_v2, doc_facts, today=today_tsi)
        if synth["date_source"] == "neutralized_synthetic":
            stats["synthetic_neutralized"] += 1
        if synth["application_end_date"] != old_end and synth["application_end_date"]:
            stats["dates_updated"] += 1
        if synth["total_positions"] != old_quota:
            stats["quotas_fixed"] += 1
        if synth["kpss_requirement"] != old_kpss:
            stats["kpss_fixed"] += 1
        if synth["education_level"] != old_edu:
            stats["edu_fixed"] += 1

        j.update(synth)
        if synth["application_end_date"]:
            end_d = parse_iso_date(synth["application_end_date"])
            end_dt = datetime(end_d.year, end_d.month, end_d.day) if end_d else None
            dg, sk = parse_date_group_and_sort(synth["date_interval"], end_dt)
            j["pub_date_group"] = dg
            j["sort_key"] = sk
        cleaned_jobs.append(j)

    # Çapraz kaynak tekilleştirme: en doğrulanmış ve zengin kaydı koru!
    def _rank_job(x: Dict[str, Any]) -> Tuple[int, int, int, int, int, int, int]:
        jid_x = int(x.get("id") or 0)
        tp = int(x.get("total_positions") or 0)
        has_real_q = 1 if (tp > 1 or bool(x.get("is_exact_quota"))) else 0
        src_p = _SRC_PRIORITY.get(str(x.get("source_name") or ""), 1)
        return (
            1 if x.get("date_verified") else 0,
            1 if has_local_pdf_map.get(jid_x) else 0,
            has_real_q,
            1 if x.get("pdf_verified") else 0,
            src_p,
            tp,
            jid_x,
        )

    ranked_jobs = sorted(cleaned_jobs, key=_rank_job, reverse=True)
    kept_jobs: List[Dict[str, Any]] = []
    seen_inst_role_dates: Dict[Tuple[str, str], List[Optional[date]]] = {}
    seen_rich_inst_dates: Dict[str, List[Optional[date]]] = {}

    for j in ranked_jobs:
        if j.get("is_cancellation"):
            kept_jobs.append(j)
            continue
        inst_key = _canonical_inst_key_local(str(j.get("institution") or ""))
        role_bkt = _dedup_role_bucket_local(j)
        end_d = parse_iso_date(j.get("application_end_date"))
        if inst_key and len(inst_key) >= 4:
            if role_bkt != "opaque_stub":
                prev_dates = seen_inst_role_dates.get((inst_key, role_bkt), [])
                if any(_dates_close_local(end_d, pd, max_days=16) for pd in prev_dates):
                    stats["duplicates_removed"] += 1
                    continue
                if role_bkt.startswith("kpss_a_") or role_bkt == "muhasebe":
                    sib_dates: List[Optional[date]] = []
                    for (ik, rb), d_list in seen_inst_role_dates.items():
                        if ik == inst_key and rb == role_bkt:
                            sib_dates.extend(d_list)
                        elif ik == inst_key and rb.startswith("kpss_a_") and (rb == "kpss_a_other" or role_bkt == "kpss_a_other"):
                            sib_dates.extend(d_list)
                    if any(_dates_close_local(end_d, sd, max_days=16) for sd in sib_dates):
                        stats["duplicates_removed"] += 1
                        continue
            else:
                rich_dates = seen_rich_inst_dates.get(inst_key, [])
                if any(_dates_close_local(end_d, rd, max_days=16) for rd in rich_dates):
                    stats["duplicates_removed"] += 1
                    continue
            seen_inst_role_dates.setdefault((inst_key, role_bkt), []).append(end_d)
            if role_bkt != "opaque_stub":
                seen_rich_inst_dates.setdefault(inst_key, []).append(end_d)
        kept_jobs.append(j)

    # Eski sıralamayı koru (sort_key desc, id desc)
    kept_jobs.sort(key=lambda x: (int(x.get("sort_key") or 0), int(x.get("id") or 0)), reverse=True)
    payload["jobs"] = kept_jobs

    # Meta sayaçlarını güncelle
    open_jobs = [x for x in kept_jobs if not x.get("is_cancellation") and x.get("status") != "SÜRESİ DOLDU"]
    payload.setdefault("meta", {})["total_active_jobs"] = len(open_jobs)
    payload["meta"]["total_quotas"] = sum(int(x.get("total_positions") or 0) for x in open_jobs)
    payload["meta"]["total_listed_quotas"] = sum(int(x.get("total_positions") or 0) for x in kept_jobs)
    payload["meta"]["generated_at"] = datetime.now(timezone.utc).isoformat()

    _save_json(CACHE_PATH, cache)
    for out_p in (ROOT_DIR / "website" / "data" / "jobs.json", ROOT_DIR / "docs" / "data" / "jobs.json"):
        _save_json(out_p, payload)

    print("=" * 72)
    print("  Resmi PDF Tarih & Veri Doğrulama Raporu (--reconcile-local)")
    print("=" * 72)
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print(f"  open_jobs_after: {len(open_jobs)} / {len(kept_jobs)}")
    return stats


def sync_verified_facts_to_db(cache: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    DATABASE_URL tanımlıysa doğrulanmış PDF/API tarih, kontenjan, KPSS, öğrenim ve kurum
    bilgilerini doğrudan PostgreSQL `job_announcements` tablosuna işler.
    """
    import os
    if not (os.getenv("DATABASE_URL") or "").strip():
        print("ℹ️ DATABASE_URL tanımlı değil; --sync-db atlandı.")
        return {"skipped": True}

    from core.database import get_db
    from core.models import JobAnnouncement
    from modules.pdf_position_extractor import fetch_official_document_text

    loaded_cache = cache if isinstance(cache, dict) else _load_json(CACHE_PATH)
    today_tsi = _today_tsi()
    updated = 0
    checked = 0

    with get_db() as db:
        rows = db.query(JobAnnouncement).order_by(JobAnnouncement.id.desc()).all()
        for r in rows:
            if r.application_end_date and (today_tsi - r.application_end_date.date()).days > 14:
                continue
            checked += 1
            key = str(r.id)
            entry = loaded_cache.get(key) if isinstance(loaded_cache.get(key), dict) else {}

            if not entry.get("date_verified") or entry.get("version") != CACHE_SCHEMA:
                doc_text, src_type, local_pdf_rel, _ = fetch_official_document_text(
                    job_id=int(r.id),
                    source_name=r.source_name or "",
                    official_doc_url=r.official_doc_url,
                    source_url=r.source_url,
                    pdf_path=r.pdf_path,
                )
                if doc_text and len(doc_text) >= 120:
                    pub_d = _parse_pub_date_from_job({
                        "source_url": r.source_url,
                        "official_doc_url": r.official_doc_url,
                        "created_at": r.created_at.isoformat() if r.created_at else "",
                    })
                    det = extract_application_dates(doc_text, publish_date=pub_d, title=r.title or "", today=today_tsi)
                    flags = detect_document_flags(doc_text, title=r.title or "")
                    entry = {
                        **entry,
                        "version": CACHE_SCHEMA,
                        "job_id": int(r.id),
                        "source_type": src_type,
                        "pdf_local_path": local_pdf_rel or entry.get("pdf_local_path"),
                        **det,
                        "is_cancellation_or_correction": flags["is_cancellation_or_correction"],
                    }
                    loaded_cache[key] = entry

            changed = False
            new_inst = _heal_institution_name(r.institution or "", r.title or "")
            if new_inst and new_inst != (r.institution or ""):
                r.institution = new_inst[:240]
                changed = True

            if entry.get("date_verified"):
                sd = parse_iso_date(entry.get("application_start_date"))
                ed = parse_iso_date(entry.get("application_end_date"))
                if sd:
                    sd_dt = datetime(sd.year, sd.month, sd.day)
                    if r.application_start_date is None or r.application_start_date.date() != sd:
                        r.application_start_date = sd_dt
                        changed = True
                if ed:
                    ed_dt = datetime(ed.year, ed.month, ed.day)
                    if r.application_end_date is None or r.application_end_date.date() != ed:
                        r.application_end_date = ed_dt
                        changed = True

            positions = entry.get("positions") or []
            if positions and entry.get("pdf_verified"):
                pos_sum = sum(int(p.get("adet") or 0) for p in positions if isinstance(p, dict))
                if pos_sum > 0 and (not r.total_positions or r.total_positions <= 1) and pos_sum > 1:
                    r.total_positions = pos_sum
                    changed = True
                edu_txt = _derive_edu_display({"positions": positions}, r.education_level or "")
                kpss_txt = _derive_kpss_display({"positions": positions}, r.kpss_requirement or "")
                if edu_txt and "Belirtilmiştir" not in edu_txt and edu_txt != (r.education_level or ""):
                    r.education_level = edu_txt[:195]
                    changed = True
                if kpss_txt and "Belirtilmiştir" not in kpss_txt and kpss_txt != (r.kpss_requirement or ""):
                    r.kpss_requirement = kpss_txt[:145]
                    changed = True

            if changed:
                updated += 1

        if updated:
            db.commit()

    _save_json(CACHE_PATH, loaded_cache)
    print(f"✅ --sync-db tamamlandı: {checked} ilan kontrol edildi, {updated} veritabanı kaydı doğrulanan verilerle güncellendi.")
    return {"checked": checked, "updated": updated}


def main() -> None:
    parser = argparse.ArgumentParser(description="Resmi PDF & Belge Tarih/Veri Doğrulayıcı (v4.1)")
    parser.add_argument("--reconcile-local", action="store_true", help="Yerel PDF + cache + jobs.json doğrula ve onar")
    parser.add_argument("--sync-db", action="store_true", help="Açık ilanların doğrulanmış bilgilerini PostgreSQL DB'ye işle")
    args = parser.parse_args()

    if args.reconcile_local:
        reconcile_local_artifacts()
    if args.sync_db:
        sync_verified_facts_to_db()
    if not args.reconcile_local and not args.sync_db:
        reconcile_local_artifacts()


if __name__ == "__main__":
    main()
