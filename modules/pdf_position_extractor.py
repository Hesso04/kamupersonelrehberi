"""
Kamu Personel Rehberi — Resmi PDF & Belge Tabanlı Yapısal Kadro/Pozisyon Çıkarıcı (v4.0)
========================================================================================
Açık ve yaklaşan akademik-dışı tüm kamu alım ilanlarının resmi PDF kılavuzlarını
(SBB Kamu İlan, Resmi Gazete, İŞKUR) ve resmi portal detay belgelerini (Kariyer Kapısı
CBİKO API, ilan.gov.tr BİK API, Bakanlık/ÇSB .gov.tr sayfaları) indirir, metnini ayrıştırır
ve NVIDIA NIM (nvidia/nemotron-3-ultra-550b-a55b) + deterministik ÖSYM kod eşleştirici ile
her kadro satırını yapısal JSON (positions[]) olarak çıkarıp data/pdf_positions_cache.json
dosyasına kalıcı olarak önbellekler.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qs, urljoin, urlparse

import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from core.database import get_db, get_system_setting
from core.models import JobAnnouncement
from modules.career_engine import map_text_to_osym_codes, normalize_tr
from modules.career_knowledge_base import BILISIM_375_DEPT_CODES, OSYM_CODES

CACHE_VERSION = "4.2"
CACHE_PATH = ROOT_DIR / "data" / "pdf_positions_cache.json"
DATA_DOCS_DIR = ROOT_DIR / "data" / "documents"
WEBSITE_DOCS_DIR = ROOT_DIR / "website" / "documents"
DOCS_DOCS_DIR = ROOT_DIR / "docs" / "documents"

NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
DEFAULT_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"
FALLBACK_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
DOWNLOAD_TIMEOUT = 15
LLM_TIMEOUT = 35
MAX_WEB_PDF_BYTES = 8 * 1024 * 1024  # 8 MB cap for GitHub Pages mirror copies

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

_OSYM_BY_CODE: Dict[str, Dict[str, Any]] = {c["code"]: c for c in OSYM_CODES}
_VALID_CERT_CODES: Set[str] = {c["code"] for c in OSYM_CODES if c["category"] == "sertifika"}
_VALID_DEPT_CODES_BY_EDU: Dict[str, Set[str]] = {
    "ortaogretim": {c["code"] for c in OSYM_CODES if c["category"] == "mezuniyet" and c["education_level"] == "ortaogretim"},
    "onlisans": {c["code"] for c in OSYM_CODES if c["category"] == "mezuniyet" and c["education_level"] == "onlisans"},
    "lisans": {c["code"] for c in OSYM_CODES if c["category"] == "mezuniyet" and c["education_level"] == "lisans"},
}
_GENERIC_BY_EDU = {"ortaogretim": "2001", "onlisans": "3001", "lisans": "4001"}
_VALID_EDUS = {"ilkogretim", "ortaogretim", "onlisans", "lisans", "yukseklisans", "doktora", "karma"}
_VALID_SCORE_TYPES = {"P3", "P93", "P94", "KPSS_A", "KPSS_SIZ", "EKPSS", "YDS", "ALES", "OZEL"}

_CONDENSE_KEYWORDS = (
    "kpss", "ekpss", "p3", "p93", "p94", "puan", "baraj", "taban", "en az", "asgari",
    "yas", "dogumlu", "doldurmamis", "ehliyet", "surucu belgesi", "sinifi", "src",
    "psikoteknik", "sertifika", "6225", "6519", "6551", "6552", "6555", "6556",
    "6217", "6218", "5188", "ozel guvenlik", "silahli", "silahsiz", "klavye", "hijyen",
    "myk", "yds", "yokdil", "e-yds", "yabanci dil", "ingilizce", "boy", "kilo", "vki",
    "erkek", "kadin", "cinsiyet", "mezun", "bolum", "program", "fakulte", "lisans",
    "onlisans", "on lisans", "ortaogretim", "lise", "unvan", "kadro", "adet", "pozisyon",
    "nitelik", "sart", "ozel sart", "genel sart", "ikamet", "mulakat", "sozlu", "uygulamali",
    "tecrube", "deneyim", "4/b", "4-b", "4/d", "375", "399", "657", "kura", "noter",
)

_THREAD_LOCAL = threading.local()
_CACHE_LOCK = threading.Lock()


def _load_local_env() -> None:
    env_path = ROOT_DIR / ".env"
    if not env_path.exists():
        return
    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and v and k not in os.environ:
                os.environ[k] = v
    except Exception:
        pass


def _resolve_nvidia_api_key() -> str:
    _load_local_env()
    key = (os.getenv("NVIDIA_API_KEY") or "").strip()
    if key:
        return key
    try:
        db_key = (get_system_setting("NVIDIA_API_KEY") or "").strip()
        if db_key:
            return db_key
    except Exception:
        pass
    return ""


def _get_http_session(warm_sbb: bool = False) -> requests.Session:
    sess: Optional[requests.Session] = getattr(_THREAD_LOCAL, "session", None)
    if sess is None:
        sess = requests.Session()
        sess.headers.update(DEFAULT_HEADERS)
        _THREAD_LOCAL.session = sess
        _THREAD_LOCAL.sbb_warmed = False
    if warm_sbb and not getattr(_THREAD_LOCAL, "sbb_warmed", False):
        try:
            sess.get("https://kamuilan.sbb.gov.tr/", verify=False, timeout=DOWNLOAD_TIMEOUT)
            _THREAD_LOCAL.sbb_warmed = True
        except Exception:
            pass
    return sess


def load_pdf_positions_cache(path: Path = CACHE_PATH) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_pdf_positions_cache(cache: Dict[str, Any], path: Path = CACHE_PATH) -> None:
    with _CACHE_LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.json")
        tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)


def _is_valid_pdf_bytes(data: bytes) -> bool:
    return bool(data and len(data) > 500 and data[:5] == b"%PDF-")


def _save_pdf_mirrors(job_id: int, pdf_bytes: bytes) -> str:
    """Geçerli %PDF baytlarını data/documents/sbb_<id>.pdf (+ website/docs mirror) olarak kaydeder."""
    filename = f"sbb_{job_id}.pdf"
    DATA_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    primary = DATA_DOCS_DIR / filename
    primary.write_bytes(pdf_bytes)

    if len(pdf_bytes) <= MAX_WEB_PDF_BYTES:
        for dest_dir in (WEBSITE_DOCS_DIR, DOCS_DOCS_DIR):
            try:
                dest_dir.mkdir(parents=True, exist_ok=True)
                (dest_dir / filename).write_bytes(pdf_bytes)
            except Exception:
                pass
    return f"data/documents/{filename}"


def _ensure_pdf_mirrors_from_file(job_id: int, src_path: Path) -> str:
    filename = f"sbb_{job_id}.pdf"
    DATA_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    primary = DATA_DOCS_DIR / filename
    try:
        if src_path.resolve() != primary.resolve() and not primary.exists():
            shutil.copy2(src_path, primary)
        size = src_path.stat().st_size
        if size <= MAX_WEB_PDF_BYTES:
            for dest_dir in (WEBSITE_DOCS_DIR, DOCS_DOCS_DIR):
                dest = dest_dir / filename
                if not dest.exists():
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_path, dest)
    except Exception:
        pass
    return f"data/documents/{filename}"


def _extract_text_from_pdf_bytes(pdf_bytes: bytes, max_pages: int = 15) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        chunks: List[str] = []
        for idx, page in enumerate(reader.pages[:max_pages]):
            txt = (page.extract_text() or "").strip()
            if txt:
                chunks.append(f"--- SAYFA {idx + 1} ---\n{txt}")
        return "\n\n".join(chunks).strip()
    except Exception:
        return ""


def _find_existing_local_pdf(job_id: int, pdf_path: Optional[str], official_doc_url: Optional[str]) -> Optional[Path]:
    filename = f"sbb_{job_id}.pdf"
    candidates: List[Optional[Path]] = []
    if pdf_path:
        p = Path(pdf_path)
        candidates.append(p if p.is_absolute() else ROOT_DIR / p)
    candidates.extend([
        DATA_DOCS_DIR / filename,
        WEBSITE_DOCS_DIR / filename,
        DOCS_DOCS_DIR / filename,
        DATA_DOCS_DIR / f"{job_id}.pdf",
    ])
    if official_doc_url:
        url_hash = hashlib.md5(official_doc_url.encode("utf-8", "ignore")).hexdigest()[:12]
        candidates.append(DATA_DOCS_DIR / f"sbb_doc_{url_hash}.pdf")

    for cand in candidates:
        if not cand:
            continue
        try:
            if cand.exists() and cand.stat().st_size > 500:
                with open(cand, "rb") as fh:
                    head = fh.read(5)
                if head == b"%PDF-":
                    return cand
        except OSError:
            continue
    return None


def _html_to_structured_text(html_content: str) -> str:
    """HTML belgeyi tablo satırlarını ( | ) koruyarak temiz metne çevirir."""
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "header", "footer", "nav"]):
        tag.decompose()

    # Tabloları boru (|) ile ayrılmış okunabilir satırlara dönüştür
    for table in soup.find_all("table"):
        row_lines: List[str] = []
        for tr in table.find_all("tr"):
            cells = [
                re.sub(r"\s+", " ", td.get_text(" ", strip=True)).strip()
                for td in tr.find_all(["th", "td"])
            ]
            cells = [c for c in cells if c]
            if cells:
                row_lines.append(" | ".join(cells))
        replacement = "\n" + "\n".join(row_lines) + "\n"
        table.replace_with(soup.new_string(replacement))

    raw = soup.get_text("\n", strip=True)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in raw.splitlines()]
    cleaned = "\n".join(ln for ln in lines if ln)
    return cleaned.strip()


def _clean_bbcode_and_html(text: str) -> str:
    if not text:
        return ""
    s = str(text)
    if "<" in s and ">" in s:
        s = _html_to_structured_text(s)
    # Kariyer Kapısı BBCode etiketlerini temizle
    s = re.sub(r"\[/?(?:size|color|font|b|i|u|justify|center|left|right|url|list|table|tr|td|th|\*)[^\]]*\]", " ", s, flags=re.I)
    s = s.replace("\xa0", " ").replace("\u200b", "")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln).strip()


def _fetch_kariyer_kapisi_text(url: str) -> str:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    guid = (qs.get("i") or [""])[0].strip()
    if not guid:
        m = re.search(r"[?&]i=([0-9a-fA-F-]+)", url)
        guid = m.group(1) if m else ""
    if not guid:
        return ""

    sess = _get_http_session()
    kk_headers = {
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://kariyerkapisi.gov.tr",
        "Referer": "https://kariyerkapisi.gov.tr/",
    }
    parts: List[str] = []

    def _post_json_with_retry(endpoint: str) -> Any:
        for attempt in range(2):
            try:
                resp = sess.post(
                    endpoint,
                    json={"ilanGuid": guid},
                    headers=kk_headers,
                    verify=False,
                    timeout=DOWNLOAD_TIMEOUT,
                )
                if resp.status_code == 200 and resp.text.strip():
                    return resp.json()
            except Exception:
                pass
            if attempt == 0:
                time.sleep(1.0)
        return None

    d1 = _post_json_with_retry("https://api.kariyerkapisi.gov.tr/api/ilan/GetIlanPreviewPublic")
    if isinstance(d1, dict):
        header_bits = [
            f"Kurum: {d1.get('kurumAdi') or ''}",
            f"Birim: {d1.get('birimAdi') or ''}",
            f"Başlık: {d1.get('ilanBaslik') or ''}",
            f"İlan Türü: {d1.get('ilanTuru') or ''}",
            f"Toplam Kontenjan: {d1.get('kontenjan') or ''}",
            f"Başvuru Başlangıç: {d1.get('basvuruBaslangicTarihi') or d1.get('ilanBaslangicTarihi') or ''}",
            f"Başvuru Bitiş: {d1.get('basvuruBitisTarihi') or d1.get('ilanBitisTarihi') or ''}",
            f"Sınav Tarihi: {d1.get('sinavTarihi') or ''}",
        ]
        parts.append("\n".join(h for h in header_bits if not h.endswith(": ")))
        metin = _clean_bbcode_and_html(d1.get("ilanMetni") or "")
        if metin:
            parts.append("=== ANA İLAN METNİ ===\n" + metin)

    d2 = _post_json_with_retry("https://api.kariyerkapisi.gov.tr/api/altilan/GetAltIlanInfoByIlanIdPublic")
    if isinstance(d2, list) and d2:
        sub_lines = ["=== ALT İLAN / POZİSYON DETAYLARI ==="]
        for idx, sub in enumerate(d2[:40], 1):
            if not isinstance(sub, dict):
                continue
            sb_title = sub.get("ilanBaslik") or sub.get("unvanAdi") or sub.get("unvan") or ""
            sb_kont = sub.get("kontenjan") or sub.get("kadroSayisi") or ""
            sb_sehir = sub.get("ilAdi") or sub.get("sehir") or ""
            sb_text = _clean_bbcode_and_html(sub.get("ilanMetni") or "")
            head = f"[{idx}] {sb_title}"
            if sb_kont:
                head += f" | Kontenjan: {sb_kont}"
            if sb_sehir:
                head += f" | İl: {sb_sehir}"
            sub_lines.append(head)
            if sb_text:
                sub_lines.append(sb_text)
        parts.append("\n".join(sub_lines))

    return "\n\n".join(p for p in parts if p.strip()).strip()


def _fetch_ilan_gov_tr_text(url: str) -> str:
    m = re.search(r"/ilan/(\d+)", url)
    if not m:
        return ""
    ad_id = m.group(1)
    sess = _get_http_session()
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json-patch+json",
        "Origin": "https://www.ilan.gov.tr",
        "Referer": url,
        "X-Request-Origin": "IGT-UI",
        "X-Requested-With": "XMLHttpRequest",
    }
    try:
        r = sess.get(
            f"https://www.ilan.gov.tr/api/api/services/app/AdDetail/GetAdDetail?id={ad_id}",
            headers=headers,
            verify=False,
            timeout=DOWNLOAD_TIMEOUT,
        )
        if r.status_code == 200:
            res = (r.json() or {}).get("result") or {}
            content_html = res.get("content") or ""
            title = res.get("title") or ""
            adv = res.get("advertiserName") or ""
            city = res.get("addressCityName") or ""
            body = _html_to_structured_text(content_html)
            if body:
                head = f"Kurum: {adv}\nBaşlık: {title}\nŞehir: {city}\n"
                return (head + "\n" + body).strip()
    except Exception:
        pass
    return ""


def fetch_official_document_text(
    job_id: int,
    source_name: str,
    official_doc_url: Optional[str],
    source_url: Optional[str],
    pdf_path: Optional[str],
) -> Tuple[str, str, Optional[str], str]:
    """
    İlanın resmi belgesini (yerel PDF, SBB PDF, Resmi Gazete PDF/HTML, İŞKUR PDF,
    Kariyer Kapısı API, ilan.gov.tr API veya .gov.tr HTML) çeker.
    Dönüş: (extracted_text, source_type, local_pdf_rel_path, status_note)
    """
    # 1. Yerel önbellekte geçerli PDF varsa hemen oku
    local_pdf = _find_existing_local_pdf(job_id, pdf_path, official_doc_url)
    if local_pdf:
        try:
            pdf_bytes = local_pdf.read_bytes()
            rel = _ensure_pdf_mirrors_from_file(job_id, local_pdf)
            txt = _extract_text_from_pdf_bytes(pdf_bytes)
            if len(txt) >= 120:
                return txt, "local_pdf", rel, f"local_pdf:{len(txt)}c"
        except Exception:
            pass

    target_url = (official_doc_url or "").strip() or (source_url or "").strip()
    if not target_url:
        return "", "none", None, "no_url"

    low_url = target_url.lower()

    # 2. SBB Kamu İlan PDF (Session + Referer ile)
    if "kamuilan.sbb.gov.tr/ilandetay.aspx" in low_url:
        sess = _get_http_session(warm_sbb=True)
        for attempt in range(2):
            try:
                r = sess.get(
                    target_url,
                    headers={"Referer": "https://kamuilan.sbb.gov.tr/"},
                    verify=False,
                    timeout=DOWNLOAD_TIMEOUT,
                )
                if r.status_code == 200 and _is_valid_pdf_bytes(r.content):
                    rel = _save_pdf_mirrors(job_id, r.content)
                    txt = _extract_text_from_pdf_bytes(r.content)
                    if len(txt) >= 120:
                        return txt, "sbb_pdf", rel, f"sbb_pdf:{len(txt)}c"
                    return "", "sbb_pdf_scanned", rel, f"sbb_pdf_low_text:{len(txt)}c"
                if attempt == 0:
                    _THREAD_LOCAL.sbb_warmed = False
                    sess = _get_http_session(warm_sbb=True)
            except Exception as e:
                if attempt == 1:
                    return "", "sbb_err", None, f"sbb_err:{str(e)[:80]}"
        return "", "sbb_no_pdf", None, "sbb_not_pdf"

    # 3. Kariyer Kapısı (CBİKO) Resmi Public API
    if "kariyerkapisi.gov.tr" in low_url and "ilandetay" in low_url:
        txt = _fetch_kariyer_kapisi_text(target_url)
        if len(txt) >= 120:
            return txt, "kariyer_kapisi_api", None, f"kk_api:{len(txt)}c"
        return "", "kk_empty", None, f"kk_empty:{len(txt)}c"

    # 4. ilan.gov.tr (BİK) Resmi Detail API
    if "ilan.gov.tr/ilan/" in low_url:
        txt = _fetch_ilan_gov_tr_text(target_url)
        if len(txt) >= 120:
            return txt, "ilan_gov_tr_api", None, f"igt_api:{len(txt)}c"
        return "", "igt_empty", None, f"igt_empty:{len(txt)}c"

    # 5. Resmi Gazete / İŞKUR / Bakanlık / ÇSB / Diğer Resmi .gov.tr Belgeler
    sess = _get_http_session()
    try:
        r = sess.get(target_url, verify=False, timeout=DOWNLOAD_TIMEOUT)
        if r.status_code != 200:
            return "", "http_err", None, f"http_{r.status_code}"

        if _is_valid_pdf_bytes(r.content):
            rel = _save_pdf_mirrors(job_id, r.content)
            txt = _extract_text_from_pdf_bytes(r.content)
            src_tag = "resmi_gazete_pdf" if "resmigazete" in low_url else ("iskur_pdf" if "iskur" in low_url else "official_pdf")
            if len(txt) >= 120:
                return txt, src_tag, rel, f"{src_tag}:{len(txt)}c"
            return "", f"{src_tag}_scanned", rel, f"{src_tag}_low_text:{len(txt)}c"

        # HTML sayfa çözümü (Resmi Gazete windows-1254 / utf-8 duyarlı)
        raw_bytes = r.content
        encoding = "utf-8"
        m_cs = re.search(rb"charset=[\"']?([A-Za-z0-9_\-]+)", raw_bytes[:2048], re.I)
        if m_cs:
            encoding = m_cs.group(1).decode("ascii", "ignore") or "utf-8"
        elif "resmigazete.gov.tr" in low_url:
            encoding = "windows-1254"
        elif r.apparent_encoding:
            encoding = r.apparent_encoding

        html_str = raw_bytes.decode(encoding, "ignore")
        txt = _html_to_structured_text(html_str)

        # Sayfa metni kısa ve içinde resmi .pdf eki varsa onu da indir
        if len(txt) < 1200:
            soup = BeautifulSoup(html_str, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                if ".pdf" in href.lower():
                    pdf_url = urljoin(target_url, href)
                    if ".gov.tr" in pdf_url.lower() or ".bel.tr" in pdf_url.lower() or ".edu.tr" in pdf_url.lower():
                        try:
                            rp = sess.get(pdf_url, verify=False, timeout=DOWNLOAD_TIMEOUT)
                            if rp.status_code == 200 and _is_valid_pdf_bytes(rp.content):
                                rel = _save_pdf_mirrors(job_id, rp.content)
                                ptxt = _extract_text_from_pdf_bytes(rp.content)
                                if len(ptxt) >= 120:
                                    combined = f"{txt}\n\n=== EKLİ RESMİ PDF ===\n{ptxt}".strip()
                                    return combined, "official_html_pdf", rel, f"html_pdf:{len(combined)}c"
                        except Exception:
                            pass
                        break

        if len(txt) >= 120:
            src_tag = "resmi_gazete_html" if "resmigazete" in low_url else "official_html"
            return txt, src_tag, None, f"{src_tag}:{len(txt)}c"
        return "", "html_too_short", None, f"html_short:{len(txt)}c"
    except Exception as e:
        return "", "fetch_err", None, f"fetch_err:{str(e)[:80]}"


def prepare_doc_text_for_llm(raw_text: str, max_chars: int = 14000) -> str:
    """Belge metnini tablo ve özel şart satırlarını koruyarak LLM bütçesine sıkıştırır."""
    cleaned = raw_text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in cleaned.splitlines()]
    lines = [ln for ln in lines if ln]
    full = "\n".join(lines)
    if len(full) <= max_chars:
        return full

    head_budget = int(max_chars * 0.68)
    tail_budget = max_chars - head_budget - 40
    head = full[:head_budget]
    rest = full[head_budget:]

    kept_tail: List[str] = []
    seen: Set[str] = set()
    cur = 0
    for ln in rest.splitlines():
        low = normalize_tr(ln)
        if not low or low in seen:
            continue
        if "|" in ln or any(kw in low for kw in _CONDENSE_KEYWORDS):
            seen.add(low)
            kept_tail.append(ln)
            cur += len(ln) + 1
            if cur >= tail_budget:
                break

    if kept_tail:
        return f"{head}\n\n--- DEVAM (ŞARTLAR & TABLO) ---\n" + "\n".join(kept_tail)
    return full[:max_chars]


_SYSTEM_PROMPT = """Sen Türkiye kamu personeli alım ilanları (657 DMK, 4/A, 4/B, 4/D, 375 KHK, 399 KHK, Belediye Zabıta/İtfaiye, Kariyer Kapısı, İŞKUR, Resmi Gazete) konusunda uzman bir Belge Ayrıştırma Mühendisisin.

Görevin: Verilen RESMİ belge metnindeki tüm alım kadrolarını/pozisyonlarını sıfır halüsinasyonla, %100 belgeye sadık biçimde yapısal JSON'a dönüştürmektir.

KESİN KURALLAR:
1. YALNIZCA geçerli bir JSON nesnesi döndür. Markdown çiti (```json), açıklama veya yorum yazma.
2. Belgede geçmeyen hiçbir bölüm, puan, yaş, ehliyet veya sertifika UYDURMA.
3. Tabloda aynı unvan için farklı öğrenim/bölüm grupları varsa (örn. Zabıta Memuru Sıra 1 Lisans İİBF 18 adet, Sıra 2 Lisans Mühendislik 5 adet, Sıra 3 Ön Lisans 13 adet) HER SATIRI AYRI obje olarak positions[] dizisine koy!
4. Çok illi/çok satırlı (25+ satır) tablolarda yalnızca ili değişip (unvan, education_level, departments, score_type, min_kpss, cert_codes) BİREBİR aynı olan satırları tek satırda birleştir ve adet değerlerini topla (en fazla 25 satır döndür).
5. "Başvuru Genel ve Özel Şartları" bölümündeki ortak şartları (örn. 30 veya 35 yaş sınırı, ortak KPSS puan türü/barajı, ortak YDS barajı, boy/kilo şartı, sözlü/uygulamalı sınav) ilgili TÜM positions[] satırlarına uygula.
6. "Herhangi bir lisans / önlisans / ortaöğretim programından mezun olmak" yazıyorsa accepts_any_department: true, departments: [], osym_codes: ["4001"] / ["3001"] / ["2001"] yap.
7. Özel bölüm listesi varsa accepts_any_department: false yap ve belgedeki TÜM bölüm adlarını departments[] içine tek tek yaz (örn. ["Mahalli İdareler", "Mahalli İdareler (Zabıta)", "Yerel Yönetimler", "Halkla İlişkiler", "Adalet", "Acil Durum ve Afet Yönetimi", "İlk ve Acil Yardım"]).
8. education_level SADECE şu değerlerden biri olabilir: "ilkogretim", "ortaogretim", "onlisans", "lisans", "yukseklisans", "doktora", "karma".
9. score_type SADECE şu değerlerden biri olabilir: "P3", "P93", "P94", "KPSS_A", "KPSS_SIZ", "EKPSS", "YDS", "ALES", "OZEL".
10. gender: Yalnızca erkek ise "erkek", yalnızca kadın ise "kadin", Erkek/Kadın veya belirtilmemiş ise null yap.
11. Belge üniversite akademik kadro ilanıysa (Öğretim Üyesi, Araştırma Görevlisi, Öğretim Görevlisi, Profesör, Doçent, Dr. Öğr. Üyesi) is_academic_doc: true yap.
12. Belge ihale, satış, iptal, sınav sonucu, evrak teslimi veya kurum içi görevde yükselme duyurusuysa is_non_recruitment_doc: true yap.
13. Sık kullanılan ÖSYM/belge kodları referansı:
    - Genel: 2001 (Lise), 3001 (Ön Lisans), 4001 (Lisans)
    - Ön Lisans: 3003 Adalet, 3005 Acil Durum ve Afet Yönetimi / İtfaiyecilik, 3011 İlk ve Acil Yardım (Paramedik), 3163 Uygulamalı İngilizce ve Çevirmenlik, 3167 Halkla İlişkiler ve Tanıtım, 3173 Muhasebe, 3175 Dış Ticaret, 3179 Büro Yönetimi, 3183 Bankacılık ve Sigortacılık, 3207 Mahalli İdareler / Yerel Yönetimler, 3209 Maliye, 3225 İşletme Yönetimi, 3249 Bilgisayar Programcılığı, 3293 Elektrik/Elektronik, 3319 Makine, 3327 Harita ve Kadastro, 3331 İnşaat, 3366 İSG, 3389 Özel Güvenlik ve Koruma, 3395 Sosyal Hizmetler, 3397 Aşçılık
    - Lisans: 4133 Psikoloji/PDR, 4155 Mütercim-Tercümanlık, 4177 Sosyal Hizmet, 4273 Halkla İlişkiler ve Reklamcılık, 4419 Hukuk, 4421 İktisat, 4429 ÇEKO, 4431 İşletme, 4453 Maliye, 4459 Kamu Yönetimi / Siyaset Bilimi, 4463 Uluslararası İlişkiler, 4469 Yerel Yönetimler, 4502 YBS, 4503 Mimarlık, 4507 Harita Müh, 4531 Bilgisayar/Yazılım Müh, 4575 Çevre Müh, 4581 Gıda Müh, 4605 Hemşirelik, 4611 Elektrik-Elektronik Müh, 4617 Veteriner, 4639 Makine Müh, 4661 İnşaat Müh, 4669 Orman Müh, 4677 Ziraat Müh, 4689 Endüstri Müh
    - Sertifika/Belge: 6225 Bilgisayar Sertifikası, 6519 B Ehliyet, 6551 C/CE Ehliyet, 6552 D/DE Ehliyet, 6555 SRC, 6556 Psikoteknik, 6506 Klavye/Daktilo, 6514 G Sınıfı İş Makinesi, 6217 Silahsız ÖGG, 6218 Silahlı ÖGG, 6229 Hijyen/Aşçılık, 6341 MYK, 6325 İlk Yardım/Cankurtaran

14. BAŞVURU TARİHİ KURALI: application_start_date ve application_end_date (YYYY-MM-DD) alanlarına YALNIZCA "Başvuru Yeri, Tarihi, Şekli ve Süresi" bölümündeki veya "Başvuru Tarihleri:" satırındaki gerçek başvuru tarihlerini yaz. Kanun tarihi (örn. 13/10/1983), doğum tarihi, eski Resmî Gazete sayısı veya sınav tarihini ASLA başvuru tarihi olarak yazma! Sınav/mülakat tarihini exam_date alanına yaz; belgede başvuru tarihi yoksa null bırak.
15. KESİN SERTİFİKA VE KİŞİSEL ŞART KURALI:
    - "En az (C) sınıfı sürücü belgesi" yazıyorsa cert_codes YALNIZCA ["6551"] olsun (6552 ekleme!). "En az (D) sınıfı" ise ["6552"]. "En az (B) sınıfı" ise ["6519"].
    - "Silahlı/silahsız özel güvenlik" veya "silahlı veya silahsız" yazıyorsa cert_codes YALNIZCA ["6217"] olsun (6218 ekleme!). Yalnızca "silahlı" zorunluysa ["6218"].
    - Doğum tarihi sınırı (min_birth_date / max_birth_date YYYY-MM-DD), boy şartı (height_min_male_cm / height_min_female_cm cm cinsinden), kilo toleransı (weight_tolerance_kg), en az mesleki tecrübe yılı (min_experience_years), KPSS sınav yılları (kpss_years örn. [2026]), sıkı askerlik (yalnızca tecil kabul edilmeyen terhis/muaf şartında requires_military_completed: true), il sınırlı ikamet (residence_city) ve vardiya (shift_work) bilgilerini SADECE belgede açıkça yazıyorsa doldur.

İSTENEN JSON ŞEMASI:
{
  "pdf_verified": true,
  "is_academic_doc": false,
  "is_non_recruitment_doc": false,
  "application_start_date": "2027-02-15",
  "application_end_date": "2027-02-17",
  "application_date_quote": "Başvurular 15/02/2027 - 17/02/2027 tarihleri arasında...",
  "application_method": "E-Posta veya Şahsen / Posta",
  "exam_date": "2027-02-26",
  "summary_tr": "Kısa, rakamlı ve net 1-2 cümlelik Türkçe özet",
  "positions": [
    {
      "sira": 1,
      "unvan": "Kadro / Pozisyon Unvanı",
      "adet": 1,
      "education_level": "lisans",
      "accepts_any_department": false,
      "departments": ["Bölüm 1", "Bölüm 2"],
      "osym_codes": ["4459"],
      "score_type": "P3",
      "min_kpss": 65,
      "cert_codes": ["6519"],
      "cert_notes": ["En az (B) sınıfı sürücü belgesi"],
      "yds_min_score": null,
      "max_age": 30,
      "min_birth_date": null,
      "max_birth_date": null,
      "height_min_male_cm": 167,
      "height_min_female_cm": 160,
      "weight_tolerance_kg": 10,
      "min_experience_years": null,
      "kpss_years": [2026],
      "requires_military_completed": false,
      "residence_city": null,
      "shift_work": false,
      "gender": null,
      "special_notes": ["Boy-kilo şartı", "Sözlü ve uygulamalı sınav"]
    }
  ]
}"""


def _parse_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    if not raw_text:
        return None
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw_text.strip(), flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    m = re.search(r"\{[\s\S]*\}", cleaned)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def _coerce_int(val: Any, min_v: int, max_v: int) -> Optional[int]:
    if val is None or val == "" or isinstance(val, bool):
        return None
    try:
        n = int(round(float(str(val).replace(",", ".").strip())))
        if min_v <= n <= max_v:
            return n
    except Exception:
        pass
    return None


def _coerce_kpss(val: Any) -> Optional[float]:
    if val is None or val == "" or isinstance(val, bool):
        return None
    try:
        m = re.search(r"\d+(?:[.,]\d+)?", str(val))
        if not m:
            return None
        f = float(m.group(0).replace(",", "."))
        if 40.0 <= f <= 100.0:
            return int(f) if f.is_integer() else round(f, 2)
    except Exception:
        pass
    return None


def _normalize_edu(val: Any) -> str:
    s = normalize_tr(str(val or ""))
    if s in _VALID_EDUS:
        return s
    if "on lisans" in s or "onlisans" in s or "myo" in s or "2 yillik" in s:
        return "onlisans"
    if "ortaogretim" in s or "lise" in s:
        return "ortaogretim"
    if "ilkogretim" in s or "ortaokul" in s or "ilkokul" in s:
        return "ilkogretim"
    if "yuksek lisans" in s or "yukseklisans" in s:
        return "yukseklisans"
    if "doktora" in s:
        return "doktora"
    if "lisans" in s or "fakulte" in s or "4 yillik" in s:
        return "lisans"
    return "karma"


def _normalize_score_type(val: Any, edu: str, min_kpss: Optional[float]) -> str:
    s = re.sub(r"\s+", "", str(val or "").upper())
    if s in _VALID_SCORE_TYPES:
        return s
    if "P93" in s or "KPSSP93" in s:
        return "P93"
    if "P94" in s or "KPSSP94" in s:
        return "P94"
    if "P3" in s or "KPSSP3" in s:
        return "P3"
    if "EKPSS" in s:
        return "EKPSS"
    if "ALES" in s:
        return "ALES"
    if "YDS" in s or "YOKDIL" in s:
        return "YDS"
    if "SIZ" in s or "KURA" in s or "YOK" in s or "NONE" in s:
        return "KPSS_SIZ"
    if re.search(r"\bP(?:[1-9]\d?|1[0-4]\d)\b", s):
        return "KPSS_A"
    if min_kpss is not None:
        if edu == "onlisans":
            return "P93"
        if edu == "ortaogretim":
            return "P94"
        if edu == "lisans":
            return "P3"
    return "KPSS_SIZ" if edu == "ilkogretim" else "OZEL"


def _normalize_gender(val: Any) -> Optional[str]:
    s = normalize_tr(str(val or ""))
    if not s or "erkek/kadin" in s or "kadin/erkek" in s or ("erkek" in s and "kadin" in s) or s in ("none", "null", "farketmez", "her ikisi"):
        return None
    if "erkek" in s:
        return "erkek"
    if "kadin" in s or "bayan" in s:
        return "kadin"
    return None


def _ground_position_row(raw_pos: Dict[str, Any], idx: int) -> Optional[Dict[str, Any]]:
    if not isinstance(raw_pos, dict):
        return None
    unvan = re.sub(r"\s+", " ", str(raw_pos.get("unvan") or "")).strip()
    if not unvan or len(unvan) < 2:
        return None

    adet = _coerce_int(raw_pos.get("adet"), 1, 50000) or 1
    edu = _normalize_edu(raw_pos.get("education_level"))
    min_kpss = _coerce_kpss(raw_pos.get("min_kpss"))
    score_type = _normalize_score_type(raw_pos.get("score_type"), edu, min_kpss)
    if edu == "karma" and score_type in ("P3", "P93", "P94"):
        edu = {"P3": "lisans", "P93": "onlisans", "P94": "ortaogretim"}[score_type]
    elif edu in ("lisans", "yukseklisans", "doktora") and score_type in ("P93", "P94"):
        score_type = "KPSS_A" if re.search(r"mufettis|uzman yardim|denetmen|kontrolor|kaymakam", normalize_tr(unvan)) else "P3"
    elif edu == "onlisans" and score_type in ("P3", "P94"):
        score_type = "P93"
    elif edu == "ortaogretim" and score_type in ("P3", "P93"):
        score_type = "P94"
    if score_type == "KPSS_SIZ":
        min_kpss = None

    raw_depts = raw_pos.get("departments")
    departments: List[str] = []
    if isinstance(raw_depts, list):
        seen_d: Set[str] = set()
        for d in raw_depts:
            ds = re.sub(r"\s+", " ", str(d or "")).strip(" -•,;")
            if not ds or len(ds) < 2:
                continue
            dn = normalize_tr(ds)
            if dn in ("herhangi bir bolum", "herhangi bir lisans", "herhangi bir onlisans", "herhangi bir ortaogretim", "tum bolumler", "yok", "belirtilmemis"):
                continue
            if dn not in seen_d:
                seen_d.add(dn)
                departments.append(ds)

    accepts_any = bool(raw_pos.get("accepts_any_department"))
    if not departments and any(
        k in normalize_tr(str(raw_pos.get("departments") or "") + " " + " ".join(str(x) for x in (raw_pos.get("special_notes") or [])))
        for k in ("herhangi bir lisans", "herhangi bir onlisans", "herhangi bir ortaogretim", "herhangi bir lise")
    ):
        accepts_any = True

    # ÖSYM bölüm kodlarını deterministik olarak doğrula + zenginleştir
    # (Belge bölüm listesi varsa halüsinasyon kodları engellemek için deterministik eşleştirme esastır!)
    osym_codes: List[str] = []
    valid_edu_codes = _VALID_DEPT_CODES_BY_EDU.get(edu)

    # 1. Önce departments[] içindeki her bölüm adını 213-kodlu OSYM_CODES ile deterministik eşle
    unmatched_depts = 0
    if edu in ("ortaogretim", "onlisans", "lisans") and departments:
        for dept_name in departments:
            matched = map_text_to_osym_codes(dept_name, education_level=edu, category="mezuniyet", osym_codes=OSYM_CODES)
            spec_m = [mc for mc in matched if mc not in ("2001", "3001", "4001")]
            if spec_m:
                for mc in spec_m:
                    if mc not in osym_codes:
                        osym_codes.append(mc)
            else:
                unmatched_depts += 1

    # 2. LLM'in önerdiği kodları SADECE eşleşmeyen bölüm varsa veya departments[] boşsa yedek olarak al
    # (Tüm bölümler deterministik eşleştiyse LLM'in fazladan eklediği kodları - örn. Maliye/Uİ - reddet!)
    if not departments or unmatched_depts > 0 or edu not in ("ortaogretim", "onlisans", "lisans"):
        raw_codes = raw_pos.get("osym_codes")
        if isinstance(raw_codes, list):
            for c in raw_codes:
                cs = str(c or "").strip()
                if not cs or cs not in _OSYM_BY_CODE:
                    continue
                if _OSYM_BY_CODE[cs]["category"] != "mezuniyet":
                    continue
                if valid_edu_codes is not None and cs not in valid_edu_codes:
                    continue
                # Eğer departments[] varsa, bu kodun başlık/anahtar kelimesi departments metninde geçmeli
                if departments and cs not in ("2001", "3001", "4001"):
                    dept_blob = normalize_tr(" ".join(departments))
                    code_obj = _OSYM_BY_CODE[cs]
                    title_tokens = [t for t in re.findall(r"[a-z]{4,}", normalize_tr(code_obj["title"])) if t not in ("mezun", "olmak", "lisans", "onlisans", "programindan", "alanindan", "fakultesi", "bolumu", "muhendisligi")]
                    kw_hit = any(kw in dept_blob for kw in code_obj.get("keywords", []))
                    tok_hit = any(tok in dept_blob for tok in title_tokens)
                    if not (kw_hit or tok_hit):
                        continue
                if cs not in osym_codes:
                    osym_codes.append(cs)

    # 3. Genel kod (2001/3001/4001) temizliği + 375 KHK Bilişim yönetmelik atıf koruması
    gen_code = _GENERIC_BY_EDU.get(edu)
    specific_codes = [c for c in osym_codes if c not in ("2001", "3001", "4001")]
    dept_norm_blob = normalize_tr(" ".join(departments) + " " + unvan)
    if (
        edu == "lisans"
        and not specific_codes
        and not accepts_any
        and ("bilisim" in dept_norm_blob)
        and any(k in dept_norm_blob for k in ("yonetmelik", "6. madde", "6 madde", "375", "sozlesmeli bilisim"))
    ):
        specific_codes = list(BILISIM_375_DEPT_CODES)

    if accepts_any:
        osym_codes = [gen_code] if gen_code else []
        departments = []
    elif specific_codes:
        osym_codes = specific_codes
    elif gen_code and not departments:
        osym_codes = [gen_code]
    else:
        osym_codes = []

    # Sertifika kodlarını ve notlarını doğrula + zenginleştir
    cert_notes: List[str] = []
    raw_cn = raw_pos.get("cert_notes")
    if isinstance(raw_cn, list):
        seen_cn: Set[str] = set()
        for cn in raw_cn:
            cns = re.sub(r"\s+", " ", str(cn or "")).strip(" -•,;")
            if cns and normalize_tr(cns) not in seen_cn:
                seen_cn.add(normalize_tr(cns))
                cert_notes.append(cns)

    cert_codes: List[str] = []
    raw_cc = raw_pos.get("cert_codes")
    if isinstance(raw_cc, list):
        for cc in raw_cc:
            ccs = str(cc or "").strip()
            if ccs in _VALID_CERT_CODES and ccs not in cert_codes:
                cert_codes.append(ccs)

    # cert_notes üzerinden eksik sertifika kodlarını deterministik yakala
    cert_blob = " ".join(cert_notes)
    if cert_blob:
        mapped_certs = map_text_to_osym_codes(cert_blob, category="sertifika", osym_codes=OSYM_CODES)
        for mc in mapped_certs:
            if mc in _VALID_CERT_CODES and mc not in cert_codes:
                cert_codes.append(mc)
        cb_norm = normalize_tr(cert_blob)
        if ("(b)" in cb_norm or "b sinifi" in cb_norm or "en az b" in cb_norm) and "6519" not in cert_codes and "6551" not in cert_codes and "6552" not in cert_codes:
            cert_codes.append("6519")
        if ("(c)" in cb_norm or "c sinifi" in cb_norm or "ce sinifi" in cb_norm) and "6551" not in cert_codes:
            cert_codes.append("6551")
        if ("(d)" in cb_norm or "d sinifi" in cb_norm or "de sinifi" in cb_norm) and "6552" not in cert_codes:
            cert_codes.append("6552")

    # Üst-kapsanan sertifikaları sadeleştir + v4.2 deterministik hatalı kod temizliği
    if "6218" in cert_codes and "6217" in cert_codes:
        cert_codes = [c for c in cert_codes if c != "6217"]
    if ("6551" in cert_codes or "6552" in cert_codes) and "6519" in cert_codes:
        cert_codes = [c for c in cert_codes if c != "6519"]

    yds_min = _coerce_int(raw_pos.get("yds_min_score"), 40, 100)
    max_age = _coerce_int(raw_pos.get("max_age"), 18, 65)
    gender = _normalize_gender(raw_pos.get("gender"))

    special_notes: List[str] = []
    raw_sn = raw_pos.get("special_notes")
    if isinstance(raw_sn, list):
        seen_sn: Set[str] = set()
        for sn in raw_sn:
            sns = re.sub(r"\s+", " ", str(sn or "")).strip(" -•,;")
            if sns and normalize_tr(sns) not in seen_sn:
                seen_sn.add(normalize_tr(sns))
                special_notes.append(sns[:220])

    # Doğum tarihi, boy/kilo, tecrübe, KPSS yılı, askerlik, ikamet, vardiya doğrulaması
    def _coerce_iso_birth(v: Any) -> Optional[str]:
        s = str(v or "").strip()
        if re.match(r"^(?:19|20)\d{2}-\d{2}-\d{2}$", s):
            yr = int(s[:4])
            if 1955 <= yr <= 2012:
                return s
        return None

    min_bd = _coerce_iso_birth(raw_pos.get("min_birth_date"))
    max_bd = _coerce_iso_birth(raw_pos.get("max_birth_date"))
    h_male = _coerce_int(raw_pos.get("height_min_male_cm"), 150, 210)
    h_female = _coerce_int(raw_pos.get("height_min_female_cm"), 140, 200)
    w_tol = _coerce_int(raw_pos.get("weight_tolerance_kg"), 5, 25)
    min_exp = _coerce_int(raw_pos.get("min_experience_years"), 1, 20)
    kpss_years: List[int] = []
    if isinstance(raw_pos.get("kpss_years"), list):
        for ky in raw_pos["kpss_years"]:
            ky_i = _coerce_int(ky, 2022, 2027)
            if ky_i is not None and ky_i not in kpss_years:
                kpss_years.append(ky_i)
        kpss_years.sort()
    req_mil_strict = bool(raw_pos.get("requires_military_completed"))
    res_city_raw = normalize_tr(str(raw_pos.get("residence_city") or "")).strip()
    res_city = res_city_raw if res_city_raw and len(res_city_raw) >= 3 else None
    shift_w = bool(raw_pos.get("shift_work"))

    kpss_score_types: List[str] = []
    raw_kst = raw_pos.get("kpss_score_types")
    if isinstance(raw_kst, list):
        for kt in raw_kst:
            m_kt = re.match(r"^(?:KPSS\s*[-]?\s*)?P(\d{1,2})$", str(kt or "").strip().upper())
            if m_kt:
                num = int(m_kt.group(1))
                if (1 <= num <= 48) or num in (93, 94):
                    tok = f"P{num}"
                    if tok not in kpss_score_types:
                        kpss_score_types.append(tok)
        kpss_score_types.sort(key=lambda s: int(s[1:]))

    row_out = {
        "sira": idx,
        "unvan": unvan[:160],
        "adet": adet,
        "education_level": edu,
        "accepts_any_department": accepts_any,
        "departments": departments[:40],
        "osym_codes": osym_codes,
        "score_type": score_type,
        "kpss_score_types": kpss_score_types,
        "min_kpss": min_kpss,
        "cert_codes": cert_codes,
        "cert_notes": cert_notes[:12],
        "yds_min_score": yds_min,
        "max_age": max_age,
        "min_birth_date": min_bd,
        "max_birth_date": max_bd,
        "age_basis": str(raw_pos.get("age_basis") or "").strip() or None,
        "height_min_male_cm": h_male,
        "height_min_female_cm": h_female,
        "weight_tolerance_kg": w_tol,
        "min_experience_years": min_exp,
        "kpss_years": kpss_years,
        "requires_military_completed": req_mil_strict,
        "residence_city": res_city,
        "shift_work": shift_w,
        "gender": gender,
        "special_notes": special_notes[:10],
    }
    try:
        from modules.official_doc_verifier import _fix_row_cert_codes
        row_out["cert_codes"] = _fix_row_cert_codes(row_out, "", False)
    except Exception:
        pass
    return row_out


def extract_positions_with_llm(
    job_title: str,
    institution: str,
    doc_text: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
) -> Optional[Dict[str, Any]]:
    """Resmi belge metninden NVIDIA NIM ile yapısal positions[] JSON çıkarır."""
    if not api_key or len(doc_text.strip()) < 100:
        return None

    condensed = prepare_doc_text_for_llm(doc_text, max_chars=14000)
    compact_hint = (
        "\nNOT: Belge çok satırlı/çok illidir. Aynı (unvan, education_level, departments, score_type, min_kpss, cert_codes) "
        "grubuna ait tüm illeri TEK satırda birleştirip adetlerini topla; EN FAZLA 15 benzersiz pozisyon grubu döndür ve special_notes dizisini kısa (en fazla 2 madde) tut."
        if len(doc_text) > 15000
        else ""
    )
    user_prompt = (
        f"KURUM: {institution}\n"
        f"İLAN BAŞLIĞI: {job_title}\n\n"
        f"=== RESMİ BELGE METNİ ===\n{condensed}\n"
        f"=== BELGE SONU ===\n\n"
        f"Yukarıdaki resmi belgedeki TÜM kadro/pozisyon satırlarını ve şartları eksiksiz biçimde istenen JSON şemasıyla döndür.{compact_hint}"
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    models_to_try = [model]
    if FALLBACK_MODEL and FALLBACK_MODEL != model:
        models_to_try.append(FALLBACK_MODEL)

    for mdl in models_to_try:
        payload: Dict[str, Any] = {
            "model": mdl,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.05,
            "max_tokens": 4500,
        }
        if "nemotron" in mdl.lower():
            payload["chat_template_kwargs"] = {"enable_thinking": False}

        for attempt in range(2):
            try:
                r = requests.post(NVIDIA_ENDPOINT, headers=headers, json=payload, timeout=LLM_TIMEOUT)
                if r.status_code == 200:
                    msg = (r.json().get("choices") or [{}])[0].get("message") or {}
                    raw_reply = (msg.get("content") or "").strip()
                    parsed = _parse_json_object(raw_reply)
                    if parsed is not None:
                        return parsed
                    break
                if r.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                    time.sleep(2.0)
                    continue
                break
            except requests.exceptions.Timeout:
                if attempt == 0:
                    time.sleep(1.5)
                    continue
                break
            except Exception:
                if attempt == 0:
                    time.sleep(1.0)
                    continue
                break
    return None


def normalize_llm_result(raw_json: Dict[str, Any]) -> Dict[str, Any]:
    is_acad = bool(raw_json.get("is_academic_doc"))
    is_non_rec = bool(raw_json.get("is_non_recruitment_doc"))
    summary_tr = re.sub(r"\s+", " ", str(raw_json.get("summary_tr") or "")).strip()[:500]

    raw_positions = raw_json.get("positions")
    positions: List[Dict[str, Any]] = []
    if isinstance(raw_positions, list):
        for item in raw_positions:
            grounded = _ground_position_row(item, len(positions) + 1)
            if grounded:
                positions.append(grounded)

    pdf_verified = bool(raw_json.get("pdf_verified")) and (
        bool(positions) or is_acad or is_non_rec
    )
    return {
        "pdf_verified": pdf_verified,
        "is_academic_doc": is_acad,
        "is_non_recruitment_doc": is_non_rec,
        "summary_tr": summary_tr,
        "positions": positions,
        "llm_dates": {
            "application_start_date": str(raw_json.get("application_start_date") or "").strip(),
            "application_end_date": str(raw_json.get("application_end_date") or "").strip(),
            "application_date_quote": str(raw_json.get("application_date_quote") or "").strip()[:240],
            "application_method": str(raw_json.get("application_method") or "").strip()[:80],
            "exam_date": str(raw_json.get("exam_date") or "").strip(),
        },
    }


def build_verified_qual_text(entry: Dict[str, Any]) -> str:
    """Doğrulanmış positions[] kaydından extract_job_requirements_v2 ve arama için temiz nitelik metni üretir."""
    if not entry or not entry.get("pdf_verified"):
        return ""
    parts: List[str] = []
    summary = (entry.get("summary_tr") or "").strip()
    if summary:
        parts.append(summary)

    for p in (entry.get("positions") or [])[:25]:
        bits: List[str] = []
        if p.get("unvan"):
            bits.append(f"{p.get('adet', 1)} {p['unvan']}")
        edu = p.get("education_level") or ""
        if edu:
            bits.append(edu)
        if p.get("accepts_any_department"):
            if edu == "lisans":
                bits.append("herhangi bir lisans (4001)")
            elif edu == "onlisans":
                bits.append("herhangi bir önlisans (3001)")
            elif edu == "ortaogretim":
                bits.append("herhangi bir ortaöğretim (2001)")
        elif p.get("departments"):
            bits.append(", ".join(p["departments"][:15]))
        if p.get("osym_codes"):
            bits.append("ÖSYM:" + ",".join(p["osym_codes"]))
        if p.get("score_type"):
            st = p["score_type"]
            mk = p.get("min_kpss")
            bits.append(f"KPSS {st} en az {mk} puan" if mk is not None else st)
        if p.get("cert_codes"):
            bits.append("Belge:" + ",".join(p["cert_codes"]))
        if p.get("cert_notes"):
            bits.append("; ".join(p["cert_notes"][:4]))
        if p.get("yds_min_score") is not None:
            bits.append(f"YDS en az {p['yds_min_score']}")
        if p.get("max_age") is not None:
            bits.append(f"{p['max_age']} yaş")
        if p.get("gender"):
            bits.append(f"sadece {p['gender']}")
        if p.get("special_notes"):
            bits.append("; ".join(p["special_notes"][:3]))
        parts.append(" | ".join(bits))

    return " ".join(parts).strip()[:4500]


def _select_target_jobs(only_ids: Optional[List[int]] = None) -> List[Dict[str, Any]]:
    """
    Açık / yakında başlayan tüm akademik-dışı ilanları (veya belirli ID listesini)
    doğrudan veritabanından seçer (yeni kazınan ilanlarda 0 tur gecikme!).
    """
    _ACAD_RE = re.compile(
        r"\b(ogretim\s+uyesi|ogretim\s+gorevlisi|arastirma\s+gorevlisi|profesor|docent|dr\.\s*ogretim|akademik\s+personel|akademik\s+kadro)\b",
        re.IGNORECASE,
    )
    _CANC_RE = re.compile(r"\b(iptal|duzeltme\s+ilani)\b", re.IGNORECASE)

    results: List[Dict[str, Any]] = []
    with get_db() as db:
        if only_ids:
            uniq_ids = list(dict.fromkeys(only_ids))
            db_rows = db.query(JobAnnouncement).filter(JobAnnouncement.id.in_(uniq_ids)).all()
            by_id = {r.id: r for r in db_rows}
            ordered = [by_id[i] for i in uniq_ids if i in by_id]
        else:
            today_tsi = (datetime.now(timezone.utc) + timedelta(hours=3)).date()
            all_rows = db.query(JobAnnouncement).order_by(JobAnnouncement.id.desc()).all()
            ordered = []
            for r in all_rows:
                if r.application_end_date and r.application_end_date.date() < today_tsi:
                    continue
                blob_norm = normalize_tr(f"{r.title or ''} {r.position or ''} {r.institution or ''}")
                if _ACAD_RE.search(blob_norm) or _CANC_RE.search(blob_norm):
                    continue
                ordered.append(r)

        for r in ordered:
            results.append({
                "id": r.id,
                "title": r.title or "",
                "institution": r.institution or "",
                "source_name": r.source_name or "",
                "source_url": r.source_url or "",
                "official_doc_url": r.official_doc_url or "",
                "pdf_path": r.pdf_path or "",
                "raw_content": r.raw_content or "",
            })
    return results


def _process_single_job(
    job: Dict[str, Any],
    cache: Dict[str, Any],
    api_key: str,
    model: str,
    force: bool = False,
) -> Tuple[int, str, Optional[Dict[str, Any]]]:
    jid = int(job["id"])
    key = str(jid)
    existing = cache.get(key)

    # Doğrulanmış önbellek varsa uzak ağ çağrısı yapmadan doğrudan kullan
    if (
        not force
        and isinstance(existing, dict)
        and existing.get("version") == CACHE_VERSION
        and existing.get("pdf_verified") is True
        and (
            bool(existing.get("positions"))
            or bool(existing.get("is_academic_doc"))
            or bool(existing.get("is_non_recruitment_doc"))
        )
    ):
        if not existing.get("pdf_local_path"):
            local_cand = _find_existing_local_pdf(jid, job["pdf_path"], job["official_doc_url"])
            if local_cand:
                existing["pdf_local_path"] = _ensure_pdf_mirrors_from_file(jid, local_cand)
        return jid, "CACHE_HIT", existing

    doc_text, src_type, local_pdf_rel, fetch_note = fetch_official_document_text(
        job_id=jid,
        source_name=job["source_name"],
        official_doc_url=job["official_doc_url"],
        source_url=job["source_url"],
        pdf_path=job["pdf_path"],
    )

    # 0. Deterministik tarih/belge bayrak çıkarımı (her belgede sıfır halüsinasyon!)
    from modules.official_doc_verifier import (
        detect_document_flags,
        extract_application_dates,
        extract_pdf_text_and_meta,
        parse_iso_date,
        reconcile_verified_dates,
    )
    pub_d = None
    for u_cand in (job.get("source_url") or "", job.get("official_doc_url") or ""):
        m_rg = re.search(r"/(20\d{2})(\d{2})(\d{2})-\d+", u_cand)
        if m_rg:
            pub_d = parse_iso_date(f"{m_rg.group(1)}-{m_rg.group(2)}-{m_rg.group(3)}")
            if pub_d:
                break

    is_scanned_pdf = False
    if local_pdf_rel:
        try:
            p_abs = ROOT_DIR / local_pdf_rel if not Path(local_pdf_rel).is_absolute() else Path(local_pdf_rel)
            if p_abs.exists():
                p_meta = extract_pdf_text_and_meta(p_abs.read_bytes())
                is_scanned_pdf = bool(p_meta.get("is_scanned_pdf"))
        except Exception:
            pass

    det_dates = extract_application_dates(doc_text, publish_date=pub_d, title=job.get("title") or "") if len(doc_text.strip()) >= 120 and src_type != "db_raw_content" else extract_application_dates("", title=job.get("title") or "")
    doc_flags = detect_document_flags(doc_text, title=job.get("title") or "") if src_type != "db_raw_content" else {"is_cancellation_or_correction": False, "is_non_recruitment": False, "is_academic_doc": False}

    # Uzak portal boş/timeout dönerse veritabanındaki raw_content metnini yedek olarak dene
    # (Ancak asla taranmış veya kısa DB metnini pdf_verified=True gibi göstermeyiz!)
    if len(doc_text.strip()) < 120:
        if is_scanned_pdf:
            entry = {
                "version": CACHE_VERSION,
                "job_id": jid,
                "text_sha256": "",
                "source_type": "scanned_pdf",
                "is_scanned_pdf": True,
                "pdf_local_path": local_pdf_rel,
                "extracted_at": datetime.now(timezone.utc).isoformat(),
                "pdf_verified": False,
                "is_academic_doc": False,
                "is_non_recruitment_doc": False,
                "summary_tr": "",
                "positions": [],
                "date_verified": False,
                "date_source": "scanned_pdf_pending_vl",
                "fetch_note": fetch_note,
            }
            return jid, f"SCANNED_PDF({fetch_note})", entry
        raw_db = _clean_bbcode_and_html(job.get("raw_content") or "")
        if len(raw_db) >= 120:
            doc_text = raw_db
            src_type = "db_raw_content"
            fetch_note = f"db_raw:{len(raw_db)}c"

    if len(doc_text.strip()) < 120:
        # Mevcut doğrulanmış kaydı geçici ağ/portal hatası yüzünden ASLA ezme
        if (
            isinstance(existing, dict)
            and existing.get("version") in ("4.0", CACHE_VERSION)
            and existing.get("pdf_verified") is True
        ):
            return jid, f"CACHE_KEEP({fetch_note})", existing

        entry = {
            "version": CACHE_VERSION,
            "job_id": jid,
            "text_sha256": "",
            "source_type": src_type,
            "is_scanned_pdf": is_scanned_pdf,
            "pdf_local_path": local_pdf_rel,
            "extracted_at": datetime.now(timezone.utc).isoformat(),
            "pdf_verified": False,
            "is_academic_doc": False,
            "is_non_recruitment_doc": False,
            "summary_tr": "",
            "positions": [],
            **det_dates,
            "fetch_note": fetch_note,
        }
        return jid, f"SKIP({fetch_note})", entry

    text_sha = hashlib.sha256(doc_text.encode("utf-8", "ignore")).hexdigest()
    if (
        not force
        and isinstance(existing, dict)
        and existing.get("version") == CACHE_VERSION
        and existing.get("text_sha256") == text_sha
        and existing.get("pdf_verified") is True
        and existing.get("date_verified") is not None
    ):
        if local_pdf_rel and not existing.get("pdf_local_path"):
            existing["pdf_local_path"] = local_pdf_rel
        return jid, "CACHE_HIT", existing

    raw_llm = extract_positions_with_llm(
        job_title=job["title"],
        institution=job["institution"],
        doc_text=doc_text,
        api_key=api_key,
        model=model,
    )
    if raw_llm is None:
        return jid, f"LLM_FAIL({fetch_note})", None

    norm = normalize_llm_result(raw_llm)
    llm_dates = norm.pop("llm_dates", None)
    reconciled_dates = reconcile_verified_dates(det_dates, llm_dates, doc_text)
    if doc_flags.get("is_cancellation_or_correction"):
        norm["is_non_recruitment_doc"] = True
    if src_type == "db_raw_content":
        norm["pdf_verified"] = False
        norm["positions"] = []

    personal_meta: Dict[str, Any] = {}
    if not norm["is_academic_doc"] and not norm["is_non_recruitment_doc"] and (norm["positions"] or len(doc_text.strip()) >= 120):
        try:
            from modules.official_doc_verifier import enrich_positions_with_pdf_conditions
            enr_pos, enr_summary = enrich_positions_with_pdf_conditions(norm["positions"], doc_text=doc_text)
            norm["positions"] = enr_pos
            personal_meta = {
                "personal_conditions": enr_summary["personal_conditions"],
                "kpss_years": enr_summary["kpss_years"],
            }
        except Exception:
            pass

    entry = {
        "version": CACHE_VERSION,
        "job_id": jid,
        "text_sha256": text_sha,
        "source_type": src_type,
        "is_scanned_pdf": is_scanned_pdf,
        "pdf_local_path": local_pdf_rel,
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "fetch_note": fetch_note,
        "model": model,
        "is_cancellation_or_correction": bool(doc_flags.get("is_cancellation_or_correction")),
        **reconciled_dates,
        **norm,
        **personal_meta,
    }
    tag = "VERIFIED" if norm["pdf_verified"] else "UNVERIFIED"
    if norm["is_academic_doc"]:
        tag += "_ACADEMIC"
    elif norm["is_non_recruitment_doc"]:
        tag += "_NONREC"
    if reconciled_dates.get("date_verified"):
        tag += f"_DATE({reconciled_dates.get('application_end_date')})"
    return jid, f"{tag}(rows={len(norm['positions'])}, {src_type})", entry


def extract_for_open_non_academic_jobs(
    max_workers: int = 4,
    force: bool = False,
    only_ids: Optional[List[int]] = None,
    skip_sync_db: bool = False,
    max_seconds: Optional[int] = None,
    max_llm: Optional[int] = None,
) -> Dict[str, Any]:
    """Açık/yaklaşan akademik-dışı tüm ilanlar için paralel PDF + belge ayrıştırmasını yürütür."""
    api_key = _resolve_nvidia_api_key()
    model = (os.getenv("PDF_EXTRACTOR_MODEL") or DEFAULT_MODEL).strip()
    cache = load_pdf_positions_cache()
    targets = _select_target_jobs(only_ids=only_ids)

    print(
        f"🔎 PDF/Belge Pozisyon Çıkarıcı v{CACHE_VERSION}: {len(targets)} hedef ilan, "
        f"max_workers={max_workers}, max_llm={max_llm or 'sınırsız'}, "
        f"max_seconds={max_seconds or 'sınırsız'}, model={model}"
    )
    if not api_key:
        print("⚠️ NVIDIA_API_KEY bulunamadı; yalnızca mevcut önbellek kullanılabilir.")
        return {"total": len(targets), "verified": 0, "failed": len(targets), "cache_hits": 0}

    t0 = time.perf_counter()
    stats = {
        "total": len(targets),
        "verified": 0,
        "verified_positions": 0,
        "academic_detected": 0,
        "non_recruitment_detected": 0,
        "cache_hits": 0,
        "skipped_no_doc": 0,
        "llm_failed": 0,
        "deferred": 0,
    }

    pending_targets: List[Dict[str, Any]] = []
    if not force:
        for job in targets:
            existing = cache.get(str(job["id"]))
            if (
                isinstance(existing, dict)
                and existing.get("version") == CACHE_VERSION
                and (existing.get("pdf_verified") or existing.get("is_non_recruitment_doc") or existing.get("is_academic_doc"))
            ):
                stats["cache_hits"] += 1
                if existing.get("pdf_verified"):
                    stats["verified"] += 1
                    stats["verified_positions"] += len(existing.get("positions") or [])
                    if existing.get("is_academic_doc"):
                        stats["academic_detected"] += 1
                    if existing.get("is_non_recruitment_doc"):
                        stats["non_recruitment_detected"] += 1
                continue
            pending_targets.append(job)
    else:
        pending_targets = list(targets)

    if max_llm and max_llm > 0 and len(pending_targets) > max_llm:
        stats["deferred"] = len(pending_targets) - max_llm
        print(
            f"⏱️ --max-llm={max_llm}: {stats['cache_hits']} cache-hit, "
            f"{max_llm} yeni ilan bu döngüde işlenecek, {stats['deferred']} ilan sonraki döngüye ertelendi.",
            flush=True,
        )
        pending_targets = pending_targets[:max_llm]

    completed = 0
    budget_hit = False
    pool = ThreadPoolExecutor(max_workers=max_workers)
    try:
        futures = {
            pool.submit(_process_single_job, job, cache, api_key, model, force): job
            for job in pending_targets
        }
        for fut in as_completed(futures):
            if max_seconds and max_seconds > 0 and (time.perf_counter() - t0) >= max_seconds:
                budget_hit = True
                for f in futures:
                    if not f.done():
                        if f.cancel():
                            stats["deferred"] += 1
                print(
                    f"⏱️ --max-seconds={max_seconds} bütçesi doldu; "
                    f"kalan işler sonraki döngüye ertelendi (ertelenen={stats['deferred']}).",
                    flush=True,
                )
                break

            job = futures[fut]
            completed += 1
            try:
                jid, status, entry = fut.result()
            except Exception as e:
                jid = int(job["id"])
                status = f"EXC({str(e)[:60]})"
                entry = None

            if entry is not None:
                with _CACHE_LOCK:
                    cache[str(jid)] = entry
                if status == "CACHE_HIT":
                    stats["cache_hits"] += 1
                if entry.get("pdf_verified"):
                    stats["verified"] += 1
                    stats["verified_positions"] += len(entry.get("positions") or [])
                    if entry.get("is_academic_doc"):
                        stats["academic_detected"] += 1
                    if entry.get("is_non_recruitment_doc"):
                        stats["non_recruitment_detected"] += 1
                elif status.startswith("SKIP") or status.startswith("SCANNED_PDF"):
                    stats["skipped_no_doc"] += 1
            else:
                stats["llm_failed"] += 1

            print(f"  [{completed:03d}/{len(pending_targets):03d}] ID={jid} -> {status} | {job['title'][:52]}", flush=True)
            if completed % 5 == 0:
                save_pdf_positions_cache(cache)
    finally:
        pool.shutdown(wait=not budget_hit, cancel_futures=budget_hit)

    save_pdf_positions_cache(cache)
    if not skip_sync_db:
        try:
            from modules.official_doc_verifier import sync_verified_facts_to_db
            sync_verified_facts_to_db(cache)
        except Exception as sync_err:
            print(f"⚠️ Doğrulanmış DB senkronizasyon uyarısı: {sync_err}")
    elapsed = round(time.perf_counter() - t0, 1)
    stats["elapsed_sec"] = elapsed
    print(
        f"✅ Tamamlandı ({elapsed}s): {stats['verified']}/{stats['total']} pdf_verified=True "
        f"({stats['verified_positions']} kadro satırı, {stats['academic_detected']} akademik, "
        f"{stats['non_recruitment_detected']} alım-dışı, {stats['cache_hits']} cache, "
        f"{stats['skipped_no_doc']} belge-yok, {stats['llm_failed']} llm-hata, "
        f"{stats['deferred']} ertelendi)"
    )
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Resmi PDF & Belge Yapısal Pozisyon Çıkarıcı (v4.0)")
    parser.add_argument("--workers", type=int, default=4, help="Eşzamanlı iş parçacığı sayısı (varsayılan: 4)")
    parser.add_argument("--force", action="store_true", help="Önbelleği yoksayıp yeniden ayrıştır")
    parser.add_argument("--ids", type=str, default="", help="Yalnızca belirli ilan ID'leri (virgülle ayrılmış, örn: 1190,1567)")
    parser.add_argument("--skip-sync-db", action="store_true", help="Bitişte official_doc_verifier.sync_verified_facts_to_db çağrısını atla (çift çalışmayı önler)")
    parser.add_argument("--max-seconds", type=int, default=0, help="Yeni LLM/PDF işleri için maksimum süre bütçesi (saniye, 0=sınırsız)")
    parser.add_argument("--max-llm", type=int, default=0, help="Döngü başına maksimum yeni PDF/LLM ilanı (0=sınırsız)")
    args = parser.parse_args()

    only_ids: Optional[List[int]] = None
    if args.ids.strip():
        only_ids = [int(x.strip()) for x in args.ids.split(",") if x.strip().isdigit()]

    extract_for_open_non_academic_jobs(
        max_workers=max(1, args.workers),
        force=args.force,
        only_ids=only_ids,
        skip_sync_db=args.skip_sync_db,
        max_seconds=args.max_seconds or None,
        max_llm=args.max_llm or None,
    )


if __name__ == "__main__":
    main()
