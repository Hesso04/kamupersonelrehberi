"""
T.C. Resmi Kamu Haberleri, Duyuruları ve Dezenformasyon Doğrulama Kazıyıcısı
Kaynaklar:
- T.C. Cumhurbaşkanlığı İletişim Başkanlığı (iletisim.gov.tr)
- Dezenformasyonla Mücadele Merkezi / DMM (dbs.iletisim.gov.tr)
- T.C. Çalışma ve Sosyal Güvenlik Bakanlığı (csgb.gov.tr)
- T.C. Hazine ve Maliye Bakanlığı (hmb.gov.tr, personel.hmb.gov.tr)
- Mevzuat Bilgi Sistemi (mevzuat.gov.tr)
"""
import json
import re
import threading
import unicodedata
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import requests
from requests.adapters import HTTPAdapter
import urllib3
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from loguru import logger

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

import os
import sys

# Proje kök dizinini sys.path'e ekle
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from core.database import get_db
from core.models import OfficialNews
from modules.content_hygiene import tr_lower
from scrapers.content_filter import ContentFilterEngine, check_audience_relevance

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 (KamuPersonelRehberi-OfficialNewsBot/2.0)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}


# Türkçe encoding bozukluğu (mojibake) düzeltme haritası
# ISO-8859-9 (Latin-5) yerine yanlış CP1252/Latin-1 ile decode edilmiş karakterler
_TR_MOJIBAKE_MAP = {
    # Çift-encode bozukluğu (UTF-8 olarak okunmuş ISO-8859-9)
    "Ã¼": "ü", "Ã–": "Ö", "Ã¶": "ö", "Ã\x9c": "Ü", "Ã§": "ç",
    "Ã‡": "Ç", "Ä°": "İ", "Ä±": "ı", "Äž": "Ğ", "Äź": "ğ",
    "ÅŸ": "ş", "Åž": "Ş",
    # Windows-1252 ile yanlış decode
    "\xfc": "ü", "\xf6": "ö", "\xdc": "Ü", "\xd6": "Ö",
    "\xe7": "ç", "\xc7": "Ç", "\xfd": "ı", "\xdd": "İ",
    "\xfe": "ş", "\xde": "Ş", "\xf0": "ğ", "\xd0": "Ğ",
    # HTML entity bozuklukları
    "&uuml;": "ü", "&ouml;": "ö", "&Uuml;": "Ü", "&Ouml;": "Ö",
    "&ccedil;": "ç", "&Ccedil;": "Ç", "&amp;": "&",
    # Yaygın bozuk sequence'lar
    "Ý": "İ", "ý": "ı", "Þ": "Ş", "þ": "ş",
}


def fix_turkish_encoding(text: str) -> str:
    """Türkçe karakter kodlama bozukluklarını (mojibake) düzeltir."""
    if not text:
        return text
    # Önce bilinen bozuk dizileri düzelt
    for wrong, correct in _TR_MOJIBAKE_MAP.items():
        text = text.replace(wrong, correct)
    # Unicode NFC normalize et (birleşik karakterleri düzelt)
    text = unicodedata.normalize("NFC", text)
    return text


def decode_response_text(resp: requests.Response) -> str:
    """
    HTTP yanıtını doğru encoding ile decode eder.
    Türkçe sitelerde UTF-8 değilse Windows-1254 / ISO-8859-9 önceliklidir;
    chardet/charset_normalizer'ın Türkçe baytları Lehçe/Baltık (iso-8859-2 / windows-1257)
    olarak yanlış çözümleyip 'ı->ż, ç->ē, ğ->š' bozulması üretmesini engeller.
    """
    content = resp.content
    # 1. Önce katı UTF-8 (BOM dahil) dene
    try:
        return content.decode("utf-8-sig")
    except (UnicodeDecodeError, LookupError):
        pass

    # 2. HTTP header veya HTML <meta charset> açıkça Türkçe ise doğrudan windows-1254 kullan
    head_snip = content[:2500].decode("ascii", errors="ignore").lower()
    hdr_ct = (resp.headers.get("Content-Type") or "").lower()
    if any(enc in hdr_ct or enc in head_snip for enc in ("windows-1254", "iso-8859-9", "latin5", "cp1254")):
        return content.decode("windows-1254", errors="replace")

    # 3. Türk siteleri için UTF-8 olmayan neredeyse tüm sayfalar windows-1254 (Latin-5) kodlamalıdır
    try:
        tr_decoded = content.decode("windows-1254")
        if not any(ch in tr_decoded for ch in ("Ã¼", "Ä±", "ÅŸ", "Ã¶", "Ã§")):
            return tr_decoded
    except Exception:
        pass

    # 4. Son yedek olarak apparent_encoding (yalnızca bilinen güvenli kodlamalar) veya utf-8 replace
    try:
        detected = (resp.apparent_encoding or "").lower()
        if detected and detected not in ("ascii", "windows-1257", "iso-8859-2", "cp1250", "iso-8859-13"):
            return content.decode(detected, errors="replace")
    except Exception:
        pass
    return content.decode("windows-1254", errors="replace")


_TR_MONTHS = {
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

_TR_KEEP_ACRONYMS = {
    "KPSS", "EKPSS", "ÖSYM", "MEB", "SGK", "TOKİ", "İŞKUR", "AFAD", "YÖK",
    "TUS", "DUS", "EUS", "DHBT", "HMGS", "ALES", "YDS", "YDTS", "DMK", "KHK",
    "4/B", "4/D", "45/A", "T.C.", "AŞ", "AİS", "PAEM", "POMEM", "PMYO",
    "DHY", "YHGM", "SBB", "ÇSGB", "MSB", "TSK", "GİB", "TÜİK", "TCDD",
    "OGM", "DSİ", "DHMİ", "EGM", "PTT", "TYP", "İUP", "VHKİ", "DMM", "AYM",
    "TBMM", "CTE", "HSK", "HMB", "KYK", "EYT", "AB", "ABD", "TL",
}
_TR_LOWER_CONJ = {"ve", "ile", "veya", "için", "de", "da", "mi", "mı", "mu", "mü"}


def _tr_capitalize(word: str) -> str:
    if not word:
        return ""
    first = word[0]
    first_up = "İ" if first == "i" else ("I" if first == "ı" else first.upper())
    rest = tr_lower(word[1:])
    return first_up + rest


def _smart_tr_title_case(title: str) -> str:
    """Tamamı büyük harf olan resmî duyuru başlıklarını kısaltmaları koruyarak Türkçe başlık biçimine çevirir."""
    raw = re.sub(r"\s+", " ", (title or "").strip())
    if not raw:
        return ""
    letters = [ch for ch in raw if ch.isalpha()]
    if not letters:
        return raw
    upper_ratio = sum(1 for ch in letters if ch.isupper()) / len(letters)
    if upper_ratio < 0.72:
        return raw

    out_words: List[str] = []
    tokens = raw.split(" ")
    for idx, tok in enumerate(tokens):
        m = re.match(r"^([^A-Za-zÇĞİÖŞÜçğıöşü0-9./]*)(.+?)([^A-Za-zÇĞİÖŞÜçğıöşü0-9./]*)$", tok)
        if not m:
            out_words.append(tok)
            continue
        lead, core, trail = m.group(1), m.group(2), m.group(3)
        core_up = core.replace("i", "İ").replace("ı", "I").upper()
        if core_up in _TR_KEEP_ACRONYMS:
            out_words.append(f"{lead}{core_up}{trail}")
        elif core_up.startswith("KPSS-") or re.match(r"^\d+[./]\d+$", core):
            out_words.append(f"{lead}{core_up}{trail}")
        elif "/" in core and all(p.replace("i", "İ").replace("ı", "I").upper() in _TR_KEEP_ACRONYMS or p.isdigit() for p in core.split("/")):
            out_words.append(f"{lead}{core_up}{trail}")
        elif idx > 0 and tr_lower(core) in _TR_LOWER_CONJ:
            out_words.append(f"{lead}{tr_lower(core)}{trail}")
        else:
            # Tire veya eğik çizgiyle ayrılmış kelimeleri ayrı ayrı düzelt
            if "-" in core:
                parts = [_tr_capitalize(p) if p.replace("i", "İ").replace("ı", "I").upper() not in _TR_KEEP_ACRONYMS else p.replace("i", "İ").replace("ı", "I").upper() for p in core.split("-")]
                out_words.append(f"{lead}{'-'.join(parts)}{trail}")
            else:
                out_words.append(f"{lead}{_tr_capitalize(core)}{trail}")
    return " ".join(out_words)


def _extract_date_from_text(text: Optional[str], allow_month_without_year: bool = False) -> Optional[datetime]:
    """Metin içindeki ISO, RSS, sayısal (DD.MM.YYYY / DD MM YYYY) veya Türkçe ay adlı tarihleri ayıklar."""
    if not text:
        return None
    s = unicodedata.normalize("NFC", str(text)).replace("\xa0", " ").strip()
    if not s:
        return None

    # 1. RSS RFC 2822 (<pubDate>)
    if any(m in s for m in (",", "GMT", "UTC", "+0", "-0")):
        try:
            dt = parsedate_to_datetime(s)
            if dt.tzinfo is not None:
                dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
            return dt
        except Exception:
            pass

    # 2. ISO 8601 (YYYY-MM-DD)
    m_iso = re.search(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})(?:[T\s](\d{1,2}):(\d{2})(?::(\d{2}))?)?", s)
    if m_iso:
        try:
            yr, mo, dy = int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
            hr = int(m_iso.group(4) or 0)
            mn = int(m_iso.group(5) or 0)
            sc = int(m_iso.group(6) or 0)
            return datetime(yr, mo, dy, hr, mn, sc)
        except ValueError:
            pass

    # 3. Sayısal Türkçe tarih: DD.MM.YYYY, DD/MM/YYYY veya DD MM YYYY
    m_num = re.search(r"\b(\d{1,2})[./\s](\d{1,2})[./\s](20\d{2})\b", s)
    if m_num:
        dy, mo, yr = int(m_num.group(1)), int(m_num.group(2)), int(m_num.group(3))
        if 1 <= mo <= 12 and 1 <= dy <= 31:
            try:
                return datetime(yr, mo, dy)
            except ValueError:
                pass

    # 4. Türkçe ay adı + yıl: "26 Ekim 2026"
    s_low = tr_lower(s)
    m_tr = re.search(r"\b(\d{1,2})\s+([a-zçğıöşü]+)\s+(20\d{2})\b", s_low)
    if m_tr:
        dy = int(m_tr.group(1))
        mo = _TR_MONTHS.get(m_tr.group(2))
        yr = int(m_tr.group(3))
        if mo and 1 <= dy <= 31:
            try:
                return datetime(yr, mo, dy)
            except ValueError:
                pass

    # 5. Yalnızca ham tarih alanında "9 Kasım" gibi yıl içermeyen Türkçe tarih varsa
    if allow_month_without_year:
        m_short = re.match(r"^\s*(\d{1,2})\s+([a-zçğıöşü]+)\b", s_low)
        if m_short:
            dy = int(m_short.group(1))
            mo = _TR_MONTHS.get(m_short.group(2))
            if mo and 1 <= dy <= 31:
                now = datetime.utcnow()
                yr = now.year
                try:
                    cand = datetime(yr, mo, dy)
                    if cand > now + timedelta(days=7):
                        cand = datetime(yr - 1, mo, dy)
                    return cand
                except ValueError:
                    pass

    return None


def _parse_news_date(
    raw_date_str: Optional[str],
    title: str = "",
    allow_fallback_today: bool = False,
) -> Optional[datetime]:
    """
    Haberin gerçek yayın tarihini RSS <pubDate>, HTML tarih alanı veya başlıktaki
    Türkçe tarihten ayıklar. Eski haberlere körü körüne bugünün tarihini basmaz.
    """
    parsed = _extract_date_from_text(raw_date_str, allow_month_without_year=True)
    if parsed is not None:
        return parsed

    parsed_title = _extract_date_from_text(title, allow_month_without_year=False)
    if parsed_title is not None:
        return parsed_title

    return datetime.utcnow() if allow_fallback_today else None


def clean_text(text: Optional[str]) -> str:
    if not text:
        return ""
    raw = str(text).replace("\xa0", " ")
    if "<" in raw and ">" in raw:
        soup = BeautifulSoup(raw, "html.parser")
        cleaned = soup.get_text(separator=" ").replace("\xa0", " ").strip()
    else:
        cleaned = raw.strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    # Türkçe encoding bozukluklarını onar
    cleaned = fix_turkish_encoding(cleaned)
    return cleaned


class _WafBlockedError(RuntimeError):
    """Kaynak WAF / JS challenge arkasında olduğunda yükseltilir."""


class OfficialNewsScraper:
    """
    Resmi devlet portallarından reklamsız, teyitli kamu haberleri toplayan servis.
    Akıllı filtreleme kalkanı ile protokol/tören haberlerini eler, kitle odaklı haberleri önceler.
    """

    def __init__(self):
        self._thread_local = threading.local()
        self._last_source_stats: List[Dict[str, Any]] = []

    def _build_session(self) -> requests.Session:
        sess = requests.Session()
        adapter = HTTPAdapter(
            max_retries=Retry(
                total=1,
                connect=0,
                backoff_factor=0.2,
                status_forcelist=[429, 500, 502, 503, 504],
            )
        )
        sess.mount("http://", adapter)
        sess.mount("https://", adapter)
        sess.headers.update(HEADERS)
        return sess

    @property
    def session(self) -> requests.Session:
        sess = getattr(self._thread_local, "session", None)
        if sess is None:
            sess = self._build_session()
            self._thread_local.session = sess
        return sess

    def _write_health_report(self) -> None:
        payload = {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "total_sources": len(self._last_source_stats),
            "sources": self._last_source_stats,
        }
        root = Path(project_root)
        for rel in ("website/data/news_scraper_health.json", "docs/data/news_scraper_health.json"):
            try:
                out_p = root / rel
                out_p.parent.mkdir(parents=True, exist_ok=True)
                out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception as ex:
                logger.warning(f"Haber sağlık raporu yazılamadı ({rel}): {ex}")

    def fetch_all(self) -> List[Dict[str, Any]]:
        """Tüm resmi kaynakları paralel (6 iş parçacığı) tarar, sırayı koruyarak sağlık raporu ve haber listesi döner."""
        sources = [
            ("ÖSYM Duyuruları", self.fetch_osym_duyurular),
            ("MEB Personel RSS", self.fetch_meb_personel_rss),
            ("Sağlık Bakanlığı YHGM", self.fetch_yhgm_saglik_duyurular),
            ("İŞKUR Duyuruları", self.fetch_iskur_duyurular),
            ("YÖK Duyuruları", self.fetch_yok_duyurular),
            ("AFAD Duyuruları", self.fetch_afad_duyurular),
            ("Resmî Gazete Fihrist", self.fetch_mevzuat_updates),
            ("TOKİ Haber Portalı", self.fetch_toki_haberler),
            ("MEB Haber Portalı", self.fetch_meb_duyurular),
            ("İletişim Başkanlığı", self.fetch_iletisim_baskanligi),
            ("Dezenformasyonla Mücadele Merkezi", self.fetch_dmm_dezenformasyon),
            ("ÇSGB Duyuruları", self.fetch_csgb_duyurular),
            ("Hazine ve Maliye Bakanlığı", self.fetch_hmb_duyurular),
            ("Aile ve Sosyal Hizmetler Bakanlığı", self.fetch_aile_duyurular),
            ("Anadolu Ajansı", self.fetch_aa_egitim_kariyer),
            ("TRT Haber Türkiye", self.fetch_trt_turkiye),
            ("TRT Haber Ekonomi", self.fetch_trt_ekonomi),
            ("TRT Haber Eğitim", self.fetch_trt_egitim),
            ("TRT Haber Gündem", self.fetch_trt_gundem),
            ("TRT Haber Sağlık", self.fetch_trt_saglik),
            ("TRT Haber Son Dakika", self.fetch_trt_sondakika),
            ("SGK Duyuruları", self.fetch_sgk_duyurular),
        ]

        def _run_one(src_label: str, fetcher) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
            stat = {
                "source_name": src_label,
                "status": "empty",
                "found": 0,
                "saved": 0,
                "error": "",
            }
            fetched_items: List[Dict[str, Any]] = []
            try:
                items = fetcher()
                for it in items:
                    it.setdefault("_health_source", src_label)
                fetched_items.extend(items)
                stat["found"] = len(items)
                stat["status"] = "ok" if items else "empty"
                logger.info(f"{src_label}: {len(items)} haber/duyuru çekildi.")
            except _WafBlockedError as waf_ex:
                stat["status"] = "blocked_waf"
                stat["error"] = str(waf_ex)[:200]
                logger.warning(f"{src_label} WAF/JS engeli: {waf_ex}")
            except Exception as e:
                err_low = tr_lower(str(e))
                if any(tok in err_low for tok in ("cloudflare", "captcha", "403", "blocked")):
                    stat["status"] = "blocked"
                else:
                    stat["status"] = "error"
                stat["error"] = str(e)[:200]
                logger.warning(f"{src_label} tarama hatası: {e}")
            return fetched_items, stat

        ordered_results: List[Optional[Tuple[List[Dict[str, Any]], Dict[str, Any]]]] = [None] * len(sources)
        with ThreadPoolExecutor(max_workers=6) as pool:
            future_to_idx = {
                pool.submit(_run_one, src_label, fetcher): idx
                for idx, (src_label, fetcher) in enumerate(sources)
            }
            for fut in as_completed(future_to_idx):
                idx = future_to_idx[fut]
                ordered_results[idx] = fut.result()

        news_items: List[Dict[str, Any]] = []
        source_stats: List[Dict[str, Any]] = []
        for entry in ordered_results:
            if entry is None:
                continue
            items_part, stat_part = entry
            news_items.extend(items_part)
            source_stats.append(stat_part)

        self._last_source_stats = source_stats
        self._write_health_report()
        return news_items

    def fetch_osym_duyurular(self) -> List[Dict[str, Any]]:
        """ÖSYM Başkanlığı karşılama ekranı ve KarsilamaSonrasiIndex güncel duyurularını gerçek tarihleriyle çeker."""
        results: List[Dict[str, Any]] = []
        seen_titles = set()
        seen_urls = set()

        # 1. Karşılama ekranı (varsa güncel flaş tercih/kılavuz duyurusu)
        try:
            resp_splash = self.session.get("https://www.osym.gov.tr/", timeout=12, verify=False)
            if resp_splash.status_code == 200:
                soup_s = BeautifulSoup(decode_response_text(resp_splash), "html.parser")
                title_el = soup_s.select_one("div.wpage-title")
                if title_el:
                    splash_title = clean_text(title_el.get_text(" "))
                    if len(splash_title) >= 20:
                        first_pdf = soup_s.select_one("a.wpage-sonuc-link[href$='.pdf']")
                        splash_url = (first_pdf.get("href") or "").strip() if first_pdf else "https://www.osym.gov.tr/"
                        if not splash_url.startswith("http"):
                            splash_url = f"https://www.osym.gov.tr/{splash_url.lstrip('/')}"
                        seen_titles.add(tr_lower(splash_title))
                        seen_urls.add(splash_url)
                        results.append({
                            "title": _smart_tr_title_case(splash_title),
                            "institution": "T.C. Ölçme, Seçme ve Yerleştirme Merkezi (ÖSYM)",
                            "category": "ATAMA_KADRO",
                            "summary": f"ÖSYM Başkanlığı resmi duyurusu yayımlandı: {splash_title}. Tercih/kılavuz tabloları ve aday işlemleri erişime açılmıştır.",
                            "content": f"Ölçme, Seçme ve Yerleştirme Merkezi (ÖSYM) tarafından yayımlanan güncel duyuru: {splash_title}. Adaylar kılavuz, tablo ve başvuru işlemlerini ais.osym.gov.tr ve osym.gov.tr adreslerinden takip edebilirler.",
                            "source_name": "ÖSYM Resmi Duyurular",
                            "source_url": splash_url,
                            "publish_date": datetime.utcnow(),
                        })
        except Exception as ex:
            logger.debug(f"ÖSYM karşılama ekranı atlandı: {ex}")

        # 2. Ana duyuru listesi (KarsilamaSonrasiIndex)
        resp_main = self.session.get("https://www.osym.gov.tr/Home/KarsilamaSonrasiIndex", timeout=15, verify=False)
        if resp_main.status_code == 200:
            soup_m = BeautifulSoup(decode_response_text(resp_main), "html.parser")
            for a in soup_m.find_all("a", href=True):
                href = (a.get("href") or "").strip()
                raw_t = clean_text(a.get_text(" "))
                par_txt = clean_text(a.parent.get_text(" ")) if a.parent else ""
                if len(raw_t) < 20 or not re.search(r"\b\d{2}\.\d{2}\.20\d{2}\b", par_txt):
                    continue
                low_t = tr_lower(raw_t)
                if "bakım çalışması" in low_t or "maintenance" in low_t:
                    continue
                clean_title = re.sub(r"^\d{2}\.\d{2}\.20\d{2}\s*", "", raw_t).strip()
                clean_title = _smart_tr_title_case(clean_title)
                if len(clean_title) < 20 or tr_lower(clean_title) in seen_titles:
                    continue
                full_url = href if href.startswith("http") else f"https://www.osym.gov.tr/{href.lstrip('/')}"
                if full_url in seen_urls:
                    continue
                pub_date = _parse_news_date(par_txt, clean_title, allow_fallback_today=False)
                if pub_date is None:
                    continue
                seen_titles.add(tr_lower(clean_title))
                seen_urls.add(full_url)
                results.append({
                    "title": clean_title,
                    "institution": "T.C. Ölçme, Seçme ve Yerleştirme Merkezi (ÖSYM)",
                    "category": "ATAMA_KADRO",
                    "summary": f"ÖSYM Başkanlığı resmi duyurusu: {clean_title}. Adaylar ayrıntılara ÖSYM resmi portalı ve AİS üzerinden ulaşabilir.",
                    "content": f"T.C. Ölçme, Seçme ve Yerleştirme Merkezi (ÖSYM) tarafından {pub_date.strftime('%d.%m.%Y')} tarihinde yayımlanan resmi duyuru: {clean_title}. Başvuru, sınav, tercih ve sonuç sorgulama işlemleri ais.osym.gov.tr üzerinden yürütülmektedir.",
                    "source_name": "ÖSYM Resmi Duyurular",
                    "source_url": full_url,
                    "publish_date": pub_date,
                })
                if len(results) >= 15:
                    break
        return results

    def fetch_meb_personel_rss(self) -> List[Dict[str, Any]]:
        """MEB Personel Genel Müdürlüğü resmi duyuru RSS akışını çeker."""
        results: List[Dict[str, Any]] = []
        rss_url = "https://personel.meb.gov.tr/meb_iys_dosyalar/xml/rss_duyurular.xml"
        resp = self.session.get(rss_url, timeout=12, verify=False)
        if resp.status_code != 200 or b"<item" not in resp.content[:12000]:
            return results
        xml_bytes = resp.content.lstrip(b"\xef\xbb\xbf")
        root = ET.fromstring(xml_bytes)
        seen_urls = set()
        for item in root.findall(".//item")[:20]:
            raw_title = clean_text(item.findtext("title"))
            title = _smart_tr_title_case(raw_title)
            link = clean_text(item.findtext("link"))
            desc = clean_text(item.findtext("description"))
            pub_date = _parse_news_date(item.findtext("pubDate"), title, allow_fallback_today=False)
            if not title or len(title) < 18 or not link or pub_date is None or link in seen_urls:
                continue
            seen_urls.add(link)
            results.append({
                "title": title,
                "institution": "T.C. Millî Eğitim Bakanlığı — Personel Genel Müdürlüğü",
                "category": "ATAMA_KADRO",
                "summary": (desc[:420] if desc and len(desc) > 25 else f"MEB Personel Genel Müdürlüğü duyurusu: {title}. Başvuru takvimi ve kılavuz bilgileri yayımlandı."),
                "content": (desc[:1200] if desc and len(desc) > 25 else f"T.C. Millî Eğitim Bakanlığı Personel Genel Müdürlüğü tarafından {pub_date.strftime('%d.%m.%Y')} tarihinde yayımlanan resmi duyuru: {title}."),
                "source_name": "MEB Personel Genel Müdürlüğü",
                "source_url": link,
                "publish_date": pub_date,
            })
            if len(results) >= 15:
                break
        return results

    def fetch_yhgm_saglik_duyurular(self) -> List[Dict[str, Any]]:
        """Sağlık Bakanlığı Yönetim Hizmetleri Genel Müdürlüğü (YHGM) atama, kura ve personel alımı duyurularını çeker."""
        results: List[Dict[str, Any]] = []
        resp = self.session.get("https://yhgm.saglik.gov.tr/", timeout=14, verify=False)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(decode_response_text(resp), "html.parser")
        seen_urls = set()
        for div in soup.select("div.col-xl-10"):
            a = div.find("a", href=True)
            if not a:
                continue
            href = (a.get("href") or "").strip()
            if not href or "/TR-" not in href:
                continue
            raw_title = clean_text(a.get("title") or a.get_text(" "))
            title = _smart_tr_title_case(raw_title)
            if len(title) < 20:
                continue
            full_url = href if href.startswith("http") else f"https://yhgm.saglik.gov.tr/{href.lstrip('/')}"
            if full_url in seen_urls:
                continue
            row_txt = clean_text(div.parent.get_text(" ")) if div.parent else ""
            pub_date = _parse_news_date(row_txt, title, allow_fallback_today=False)
            if pub_date is None:
                continue
            seen_urls.add(full_url)
            low_t = tr_lower(title)
            cat = "ISCI_SOZLESMELI" if any(k in low_t for k in ("işçi", "isci", "sözleşmeli")) else "ATAMA_KADRO"
            results.append({
                "title": title,
                "institution": "T.C. Sağlık Bakanlığı (YHGM)",
                "category": cat,
                "summary": f"Sağlık Bakanlığı Yönetim Hizmetleri Genel Müdürlüğü resmi duyurusu: {title}.",
                "content": f"T.C. Sağlık Bakanlığı Yönetim Hizmetleri Genel Müdürlüğü (YHGM) tarafından {pub_date.strftime('%d.%m.%Y')} tarihinde yayımlanan resmi duyuru: {title}. Başvuru ve kura ayrıntıları yhgm.saglik.gov.tr portalında yer almaktadır.",
                "source_name": "Sağlık Bakanlığı YHGM",
                "source_url": full_url,
                "publish_date": pub_date,
            })
            if len(results) >= 12:
                break
        return results

    def fetch_iskur_duyurular(self) -> List[Dict[str, Any]]:
        """Türkiye İş Kurumu (İŞKUR) resmi duyurularını çeker."""
        results: List[Dict[str, Any]] = []
        resp = self.session.get("https://www.iskur.gov.tr/duyurular/", timeout=14, verify=False)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(decode_response_text(resp), "html.parser")
        seen_urls = set()
        for a in soup.select("a[href*='/duyurular/']"):
            href = (a.get("href") or "").strip()
            if href.rstrip("/") in ("/duyurular", "/en/duyurular") or "/en/" in href:
                continue
            raw_title = clean_text(a.get_text(" "))
            if len(raw_title) < 20:
                continue
            par_txt = clean_text(a.parent.get_text(" ")) if a.parent else ""
            pub_date = _parse_news_date(par_txt, raw_title, allow_fallback_today=False)
            if pub_date is None:
                continue
            full_url = href if href.startswith("http") else f"https://www.iskur.gov.tr/{href.lstrip('/')}"
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)
            title = _smart_tr_title_case(raw_title)
            results.append({
                "title": title,
                "institution": "Türkiye İş Kurumu (İŞKUR)",
                "category": "ISCI_SOZLESMELI",
                "summary": f"İŞKUR resmi duyurusu: {title}. İş arayanlar, kamu işçisi adayları ve istihdam programları kapsamındaki güncel bilgiler.",
                "content": f"Türkiye İş Kurumu (İŞKUR) tarafından {pub_date.strftime('%d.%m.%Y')} tarihinde yayımlanan resmi duyuru: {title}. Ayrıntılar esube.iskur.gov.tr ve iskur.gov.tr üzerinden takip edilebilir.",
                "source_name": "İŞKUR Resmi Duyurular",
                "source_url": full_url,
                "publish_date": pub_date,
            })
            if len(results) >= 10:
                break
        return results

    def fetch_yok_duyurular(self) -> List[Dict[str, Any]]:
        """Yükseköğretim Kurulu (YÖK) resmi duyurularını gerçek yayın tarihleriyle çeker."""
        results: List[Dict[str, Any]] = []
        resp = self.session.get("https://www.yok.gov.tr/tr/announcements", timeout=14, verify=False)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(decode_response_text(resp), "html.parser")
        seen_urls = set()
        detail_checks = 0
        for item in soup.select(".item-content")[:12]:
            a = item.select_one("h3.title a[href]") or item.select_one("a[href*='/tr/announcements/']")
            if not a:
                continue
            href = (a.get("href") or "").strip()
            raw_title = clean_text(a.get_text(" "))
            if len(raw_title) < 20 or not href:
                continue
            full_url = href if href.startswith("http") else f"https://www.yok.gov.tr/{href.lstrip('/')}"
            if full_url in seen_urls:
                continue
            card_txt = clean_text(item.get_text(" "))
            pub_date = _parse_news_date(card_txt, raw_title, allow_fallback_today=False)
            if pub_date is None and detail_checks < 4:
                detail_checks += 1
                try:
                    dr = self.session.get(full_url, timeout=6, verify=False)
                    if dr.status_code == 200:
                        dsoup = BeautifulSoup(decode_response_text(dr), "html.parser")
                        date_el = dsoup.select_one("time, .date, .entry-date, .post-date, .meta-date")
                        d_txt = clean_text(date_el.get_text(" ")) if date_el else clean_text(dsoup.get_text(" ")[:800])
                        pub_date = _parse_news_date(d_txt, raw_title, allow_fallback_today=False)
                except Exception:
                    pub_date = None
            if pub_date is None:
                continue
            seen_urls.add(full_url)
            title = _smart_tr_title_case(raw_title)
            summary = card_txt.replace(raw_title, "", 1).strip() if raw_title in card_txt else card_txt
            results.append({
                "title": title,
                "institution": "Yükseköğretim Kurulu (YÖK)",
                "category": "ATAMA_KADRO",
                "summary": (summary[:420] if len(summary) > 30 else f"YÖK resmi duyurusu: {title}"),
                "content": (summary[:1000] if len(summary) > 30 else f"Yükseköğretim Kurulu (YÖK) tarafından {pub_date.strftime('%d.%m.%Y')} tarihinde yayımlanan resmi duyuru: {title}."),
                "source_name": "YÖK Resmi Duyurular",
                "source_url": full_url,
                "publish_date": pub_date,
            })
            if len(results) >= 8:
                break
        return results

    def fetch_afad_duyurular(self) -> List[Dict[str, Any]]:
        """AFAD personel alımı, uzman/denetçi yardımcısı ve sınav duyurularını çeker."""
        results: List[Dict[str, Any]] = []
        resp = self.session.get("https://www.afad.gov.tr/duyurular", timeout=14, verify=False)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(decode_response_text(resp), "html.parser")
        seen_urls = set()
        for a in soup.find_all("a", href=True):
            href = (a.get("href") or "").strip()
            if not href or href.startswith("#") or href.startswith("javascript"):
                continue
            raw_title = clean_text(a.get_text(" "))
            if len(raw_title) < 22:
                continue
            par_txt = clean_text(a.parent.get_text(" ")) if a.parent else ""
            pub_date = _parse_news_date(par_txt, raw_title, allow_fallback_today=False)
            if pub_date is None:
                continue
            if href.startswith("//"):
                full_url = "https:" + href
            elif href.startswith("http"):
                full_url = href
            else:
                full_url = f"https://www.afad.gov.tr/{href.lstrip('/')}"
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)
            title = _smart_tr_title_case(raw_title)
            results.append({
                "title": title,
                "institution": "Afet ve Acil Durum Yönetimi Başkanlığı (AFAD)",
                "category": "ATAMA_KADRO",
                "summary": f"AFAD resmi duyurusu: {title}. Giriş sınavı, kadro ve takvim ayrıntıları afad.gov.tr üzerinden paylaşıldı.",
                "content": f"İçişleri Bakanlığı Afet ve Acil Durum Yönetimi Başkanlığı (AFAD) tarafından {pub_date.strftime('%d.%m.%Y')} tarihinde yayımlanan resmi duyuru: {title}.",
                "source_name": "AFAD Resmi Duyurular",
                "source_url": full_url,
                "publish_date": pub_date,
            })
            if len(results) >= 8:
                break
        return results

    def fetch_toki_haberler(self) -> List[Dict[str, Any]]:
        """TOKİ Sosyal Konut, Kura Çekimi ve İndirim Kampanyası haberlerini çeker."""
        results = []
        url = "https://www.toki.gov.tr/haberler"
        resp = self.session.get(url, timeout=12, verify=False)
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            seen = set()
            for a in soup.find_all("a", href=True):
                href = a.get("href", "").strip()
                if "/haber/" in href:
                    raw_title = clean_text(a.get_text())
                    title = re.sub(r"(?i)\s*devamı\s*", "", raw_title).strip()
                    pub_date = _parse_news_date(title, title, allow_fallback_today=False)
                    clean_title = re.sub(r"^\d{1,2}\s+[A-Za-zÇĞİÖŞÜçğıöşü]+\s+\d{4}", "", title).strip()
                    if len(clean_title) >= 20 and pub_date is not None and clean_title not in seen:
                        seen.add(clean_title)
                        full_url = href if href.startswith("http") else f"https://www.toki.gov.tr/{href.lstrip('/')}"
                        results.append({
                            "title": f"🏠 {clean_title}",
                            "institution": "T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı (TOKİ)",
                            "category": "SOSYAL_HAK_TOKI",
                            "summary": f"TOKİ resmi duyurusu: {clean_title}. Sosyal konut teslimleri, kura tarihleri ve başvuru süreci detayları.",
                            "content": f"Toplu Konut İdaresi Başkanlığı (TOKİ) tarafından paylaşılan resmi kamu duyurusu: {clean_title}. Detaylar ve takvim toki.gov.tr adresinde ilan edilmiştir.",
                            "source_name": "TOKİ Haber Portalı",
                            "source_url": full_url,
                            "publish_date": pub_date
                        })
                        if len(results) >= 8:
                            break
        return results

    def fetch_meb_duyurular(self) -> List[Dict[str, Any]]:
        """Milli Eğitim Bakanlığı öğretmen atama, sınav rehberi ve norm kadro haberlerini çeker."""
        results = []
        url = "https://www.meb.gov.tr/"
        resp = self.session.get(url, timeout=12)
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            seen = set()
            for a in soup.find_all("a", href=True):
                href = a.get("href", "").strip()
                if any(k in href for k in ["/haber/", "/duyuru/"]):
                    title = clean_text(a.get_text())
                    if len(title) > 25 and title not in seen:
                        seen.add(title)
                        full_url = href if href.startswith("http") else f"https://www.meb.gov.tr/{href.lstrip('/')}"
                        parent_txt = clean_text(a.parent.get_text(" ")) if a.parent else ""
                        pub_date = _parse_news_date(parent_txt, title, allow_fallback_today=True)
                        results.append({
                            "title": f"📚 {title}",
                            "institution": "T.C. Millî Eğitim Bakanlığı",
                            "category": "ATAMA_KADRO",
                            "summary": f"Millî Eğitim Bakanlığı resmi duyurusu: {title}",
                            "content": f"T.C. Millî Eğitim Bakanlığı tarafından yayımlanan güncel kamu bülteni: {title}",
                            "source_name": "MEB Haber Portalı",
                            "source_url": full_url,
                            "publish_date": pub_date
                        })
                        if len(results) >= 8:
                            break
        return results

    def fetch_iletisim_baskanligi(self) -> List[Dict[str, Any]]:
        """İletişim Başkanlığı RSS akışını veya haber portalını çeker."""
        results = []
        rss_url = "https://www.iletisim.gov.tr/turkce/haberler/rss"
        parsed_rss = False
        try:
            resp = self.session.get(rss_url, timeout=12)
            if resp.status_code == 200 and b"<item" in resp.content[:8000]:
                xml_bytes = resp.content.lstrip(b"\xef\xbb\xbf")
                root = ET.fromstring(xml_bytes)
                for item in root.findall(".//item")[:10]:
                    title = clean_text(item.findtext("title"))
                    link = clean_text(item.findtext("link"))
                    desc = clean_text(item.findtext("description"))
                    pub_raw = item.findtext("pubDate")
                    pub_date = _parse_news_date(pub_raw, title, allow_fallback_today=False)
                    if title and link and pub_date is not None:
                        parsed_rss = True
                        results.append({
                            "title": title,
                            "institution": "T.C. İletişim Başkanlığı",
                            "category": "RESMI_HABER",
                            "summary": desc[:320] + "..." if len(desc) > 320 else desc,
                            "content": desc,
                            "source_name": "İletişim Başkanlığı Haber Portalı",
                            "source_url": link,
                            "publish_date": pub_date
                        })
        except Exception:
            parsed_rss = False

        if not parsed_rss:
            web_url = "https://www.iletisim.gov.tr/turkce/haberler"
            resp = self.session.get(web_url, timeout=12)
            if resp.status_code == 200:
                page_text = decode_response_text(resp)
                soup = BeautifulSoup(page_text, "html.parser")
                seen_urls = set()
                for entry in soup.select("article.entry, .entry")[:12]:
                    link_el = entry.select_one("a[href*='/turkce/haberler/']")
                    if not link_el:
                        continue
                    title_el = entry.select_one(".entry__title") or link_el
                    title = clean_text(title_el.get_text())
                    href = (link_el.get("href") or "").strip()
                    if len(title) < 20 or not href:
                        continue
                    full_url = href if href.startswith("http") else f"https://www.iletisim.gov.tr/{href.lstrip('/')}"
                    if full_url in seen_urls:
                        continue
                    seen_urls.add(full_url)
                    entry_text = clean_text(entry.get_text(" "))
                    pub_date = _parse_news_date(entry_text, title, allow_fallback_today=False)
                    if pub_date is None:
                        continue
                    results.append({
                        "title": title,
                        "institution": "T.C. İletişim Başkanlığı",
                        "category": "RESMI_HABER",
                        "summary": f"T.C. Cumhurbaşkanlığı İletişim Başkanlığı resmi açıklaması: {title}",
                        "content": title,
                        "source_name": "İletişim Başkanlığı Haber Portalı",
                        "source_url": full_url,
                        "publish_date": pub_date
                    })
                    if len(results) >= 8:
                        break
        return results

    def fetch_dmm_dezenformasyon(self) -> List[Dict[str, Any]]:
        """Dezenformasyonla Mücadele Merkezi bültenlerini çeker."""
        results = []
        url = "https://www.iletisim.gov.tr/turkce/dezenformasyon-bulteni"
        resp = self.session.get(url, timeout=12)
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            seen_urls = set()
            for entry in soup.select("article.entry, .entry")[:12]:
                a_el = entry.select_one(".entry__title a[href]") or entry.select_one("a[href$='.pdf']") or entry.select_one("a[href]")
                if not a_el:
                    continue
                title_el = entry.select_one(".entry__title") or a_el
                title = clean_text(title_el.get_text())
                href = (a_el.get("href") or "").strip()
                if not href or len(title) < 15:
                    continue
                full_url = href if href.startswith("http") else f"https://www.iletisim.gov.tr/{href.lstrip('/')}"
                if full_url in seen_urls:
                    continue
                seen_urls.add(full_url)
                entry_text = clean_text(entry.get_text(" "))
                pub_date = _parse_news_date(entry_text, title, allow_fallback_today=False)
                if pub_date is None:
                    continue
                results.append({
                    "title": f"🛡️ [DMM DOĞRULAMA] {title}",
                    "institution": "Dezenformasyonla Mücadele Merkezi (DMM)",
                    "category": "DEZENFORMASYON",
                    "summary": "Kamuoyundaki asılsız iddialara ve kamu kurumlarıyla ilgili dezenformasyonlara karşı resmi gerçekler ve doğrulama raporu.",
                    "content": f"{title} kapsamında kamuoyunu yanıltmaya yönelik haberlerin resmi doğrulaması ve gerçekler.",
                    "source_name": "Dezenformasyonla Mücadele Merkezi",
                    "source_url": full_url,
                    "publish_date": pub_date
                })
                if len(results) >= 6:
                    break
        return results

    def fetch_csgb_duyurular(self) -> List[Dict[str, Any]]:
        """Çalışma ve Sosyal Güvenlik Bakanlığı duyurularını çeker."""
        results = []
        url = "https://www.csgb.gov.tr/duyurular/"
        resp = self.session.get(url, timeout=12)
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            cards = soup.select("a[href*='/duyurular/']")
            seen_titles = set()
            for c in cards:
                raw_text = clean_text(c.get_text(" "))
                href = (c.get("href") or "").strip()
                if not raw_text or len(raw_text) <= 20:
                    continue
                pub_date = _parse_news_date(raw_text, raw_text, allow_fallback_today=False)
                if pub_date is None:
                    continue
                clean_title = re.sub(r"^\d{1,2}\s+[A-Za-zÇĞİÖŞÜçğıöşü]+\s+\d{4}\s*", "", raw_text).strip()
                clean_title = re.sub(r"(?i)\s*duyuru\s+detayı\s+için\s+tıklayın\.?\s*$", "", clean_title).strip()
                if len(clean_title) < 20 or clean_title in seen_titles:
                    continue
                seen_titles.add(clean_title)
                full_url = href if href.startswith("http") else f"https://www.csgb.gov.tr/{href.lstrip('/')}"
                results.append({
                    "title": f"📊 {clean_title}",
                    "institution": "T.C. Çalışma ve Sosyal Güvenlik Bakanlığı",
                    "category": "OZLUK_MAAS",
                    "summary": f"Çalışma hayatı, kamu çalışanları, sendikal haklar ve sosyal güvenlik mevzuatına ilişkin bakanlık resmi duyurusu: {clean_title}",
                    "content": clean_title,
                    "source_name": "ÇSGB Resmi Duyurular",
                    "source_url": full_url,
                    "publish_date": pub_date
                })
                if len(results) >= 8:
                    break
        return results

    def fetch_hmb_duyurular(self) -> List[Dict[str, Any]]:
        """Hazine ve Maliye Bakanlığı genel ve personel duyurularını çeker."""
        results = []
        url = "https://www.hmb.gov.tr/bakanlik-duyurulari"
        resp = self.session.get(url, timeout=12)
        if resp.status_code in (403, 429, 503):
            raise _WafBlockedError(f"HMB HTTP {resp.status_code} WAF engeli")
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            cards = soup.select("a[href*='duyuru']")
            if len(resp.content) < 10000 and not cards:
                raise _WafBlockedError("HMB portalı WAF/JS korumalı (statik duyuru linki yok)")
            seen = set()
            for c in cards[:8]:
                raw_text = clean_text(c.get_text(" "))
                href = (c.get("href") or "").strip()
                pub_date = _parse_news_date(raw_text, raw_text, allow_fallback_today=False)
                if len(raw_text) > 20 and pub_date is not None and raw_text not in seen:
                    seen.add(raw_text)
                    full_url = href if href.startswith("http") else f"https://www.hmb.gov.tr/{href.lstrip('/')}"
                    results.append({
                        "title": f"💰 {raw_text}",
                        "institution": "T.C. Hazine ve Maliye Bakanlığı",
                        "category": "OZLUK_MAAS",
                        "summary": f"Mali konular, memur maaş katsayıları, genelgeler ve merkezi sınav duyuruları: {raw_text}",
                        "content": raw_text,
                        "source_name": "Hazine ve Maliye Bakanlığı",
                        "source_url": full_url,
                        "publish_date": pub_date
                    })
        return results

    def fetch_aile_duyurular(self) -> List[Dict[str, Any]]:
        """Aile ve Sosyal Hizmetler Bakanlığı personel ve sosyal hizmet duyurularını çeker."""
        results = []
        url = "https://www.aile.gov.tr/duyurular/"
        resp = self.session.get(url, timeout=12, verify=False)
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            seen = set()
            for a in soup.select("a[href*='/duyurular/']"):
                href = (a.get("href") or "").strip()
                if href.rstrip("/") == "/duyurular":
                    continue
                raw_text = clean_text(a.get_text(" "))
                parent_txt = clean_text(a.parent.get_text(" ")) if a.parent else ""
                pub_date = _parse_news_date(parent_txt, raw_text, allow_fallback_today=False)
                clean_title = re.sub(r"^\d{1,2}\s+[A-Za-zÇĞİÖŞÜçğıöşü]+\s+\d{4}\s*", "", raw_text).strip()
                if len(clean_title) >= 20 and pub_date is not None and clean_title not in seen:
                    seen.add(clean_title)
                    full_url = href if href.startswith("http") else f"https://www.aile.gov.tr/{href.lstrip('/')}"
                    results.append({
                        "title": f"🏛️ {clean_title}",
                        "institution": "T.C. Aile ve Sosyal Hizmetler Bakanlığı",
                        "category": "RESMI_HABER",
                        "summary": f"T.C. Aile ve Sosyal Hizmetler Bakanlığı resmi duyurusu: {clean_title}",
                        "content": clean_title,
                        "source_name": "Aile ve Sosyal Hizmetler Bakanlığı",
                        "source_url": full_url,
                        "publish_date": pub_date
                    })
                    if len(results) >= 6:
                        break
        return results

    def fetch_mevzuat_updates(self) -> List[Dict[str, Any]]:
        """T.C. Resmî Gazete günlük fihristinden mevzuat, yönetmelik ve ücret tarifesi duyurularını çeker."""
        results: List[Dict[str, Any]] = []
        resp = self.session.get("https://www.resmigazete.gov.tr/", timeout=14, verify=False)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(decode_response_text(resp), "html.parser")

        page_head_txt = clean_text(soup.get_text(" ")[:1200])
        rg_date = _parse_news_date(page_head_txt, "", allow_fallback_today=False)
        if rg_date is None:
            rg_date = datetime.utcnow()

        seen_urls = set()
        links = soup.select("div.fihrist-item a[href], #html-content a[href]")
        for a in links:
            href = (a.get("href") or "").strip()
            if not href or "ilanlar/eskiilanlar" in href.lower():
                continue
            raw_title = clean_text(a.get_text(" "))
            raw_title = re.sub(r"^[–—\-•·\s]+", "", raw_title).strip()
            if len(raw_title) < 20:
                continue
            full_url = href if href.startswith("http") else f"https://www.resmigazete.gov.tr/{href.lstrip('/')}"
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)
            title = _smart_tr_title_case(raw_title)
            results.append({
                "title": f"{title} Resmî Gazete'de yayımlandı",
                "institution": "T.C. Resmî Gazete",
                "category": "MEVZUAT",
                "summary": f"T.C. Resmî Gazete {rg_date.strftime('%d.%m.%Y')} tarihli sayısında yayımlanan mevzuat metni: {title}.",
                "content": f"T.C. Resmî Gazete'nin {rg_date.strftime('%d.%m.%Y')} tarihli sayısında yer alan {title} başlıklı düzenleme resmigazete.gov.tr adresinde yayımlandı.",
                "source_name": "T.C. Resmî Gazete",
                "source_url": full_url,
                "publish_date": rg_date,
            })
            if len(results) >= 20:
                break
        return results

    def generate_social_post_text(self, item: Dict[str, Any]) -> str:
        """
        Sosyal medya kanalları için editoryal haber diliyle (Haber Ağzı) metin üretir.
        Dış kaynak linki verilmez, sadece kamupersonelrehberiniz.me yer alır ve DM/yorum tetikleyicisi eklenir.
        """
        title = item.get("title", "")
        institution = item.get("institution", "")
        summary = item.get("summary", "")
        category = item.get("category", "")

        cat_tag = "#KamuHaberleri"
        cat_badge = "📢 RESMİ AÇIKLAMA"
        if category == "DEZENFORMASYON":
            cat_tag = "#Doğrulama #DMM"
            cat_badge = "🛡️ DEZENFORMASYONLA MÜCADELE MERKEZİ DOĞRULAMASI"
        elif category == "OZLUK_MAAS":
            cat_tag = "#MemurMaaşları #ÖzlükHakları"
            cat_badge = "📊 ÖZLÜK & MALİ HAKLAR BÜLTENİ"
        elif category == "ATAMA_KADRO":
            cat_tag = "#KPSS #ÖSYM #Atama"
            cat_badge = "🎯 SINAV, KILAVUZ & ATAMA BÜLTENİ"
        elif category == "SOSYAL_HAK_TOKI":
            cat_tag = "#TOKİ #SosyalKonut #Kura"
            cat_badge = "🏠 TOKİ SOSYAL KONUT & KURA GELİŞMESİ"
        elif category == "ISCI_SOZLESMELI":
            cat_tag = "#Sürekliİşçi #4B #Kadro"
            cat_badge = "👷 SÜREKLİ İŞÇİ & SÖZLEŞMELİ PERSONEL"
        elif category == "MEVZUAT":
            cat_tag = "#Mevzuat #ResmiGazete"
            cat_badge = "📜 YASAL MEVZUAT DEĞİŞİKLİĞİ"

        lines = [
            f"🏛️ <b>{cat_badge}</b>",
            f"📍 <b>Kurum:</b> {institution}",
            "",
            f"<b>{title}</b>",
            "",
            f"📝 <b>Resmi Açıklama Özeti:</b>\n{summary}",
            "",
            "ℹ️ <i>Kamu çalışanları ve adaylar için doğrudan birinci elden resmi teyitli bilgidir. Reklamsız ve aracısız devlet kaynağıdır.</i>",
            "",
            "💬 <b>Haber detayları & resmi kılavuz için:</b> Yoruma <b>KILAVUZ</b> veya <b>LİNK</b> yazın; resmi duyuru bağlantısı otomatik olarak DM ile iletilecektir.",
            "🌐 <b>Tüm Kamu Haberleri & İlanlar:</b> https://kamupersonelrehberiniz.me",
            "",
            f"{cat_tag} #KamuPersoneli #Memur #Haber"
        ]
        return "\n".join(lines)

    def purge_expired_news(self) -> int:
        """21 günden eski haberleri veritabanından ve havuzdan kalıcı olarak temizler."""
        purged = 0
        cutoff_date = datetime.utcnow() - timedelta(days=21)
        try:
            with get_db() as db:
                deleted_rows = db.query(OfficialNews).filter(OfficialNews.publish_date < cutoff_date).delete(synchronize_session=False)
                db.commit()
                purged = deleted_rows or 0
                if purged > 0:
                    logger.info(f"🧹 [OTOMATİK TEMİZLİK] 21 günden eski {purged} adet haber sistem havuzundan silindi.")
        except Exception as e:
            logger.warning(f"Eski haber temizleme hatası: {e}")
        return purged

    def save_to_db(self, items: List[Dict[str, Any]]) -> int:
        """Akıllı filtre kalkanından geçen ve mükerrer olmayan haberleri veritabanına kaydeder."""
        # Öncelikle 21 günden eski haberleri temizle (content_hygiene 21 gün ve AdSense kapısıyla tam uyumlu)
        self.purge_expired_news()

        cutoff_date = datetime.utcnow() - timedelta(days=21)
        saved_count = 0
        filtered_out_count = 0
        saved_by_source: Dict[str, int] = {}

        with get_db() as db:
            for item in items:
                # 0. Tarih doğrulaması: tarihi olmayan veya 21 günden eski haberleri kabul etme
                pub_date = item.get("publish_date")
                if pub_date is None:
                    pub_date = _parse_news_date(None, item.get("title", ""), allow_fallback_today=False)
                if pub_date is None:
                    logger.debug(f"⏳ [TARİH EKSİK ELENDİ] Tarihsiz haber atlandı: {str(item.get('title', ''))[:40]}")
                    continue
                if getattr(pub_date, "tzinfo", None) is not None:
                    pub_date = pub_date.astimezone(timezone.utc).replace(tzinfo=None)
                if pub_date < cutoff_date:
                    logger.debug(f"⏳ [ZAMAN AŞIMI ELENDİ] 21 günden eski haber atlandı: {item.get('title', '')[:40]}")
                    continue

                # 1. Merkezi Hijyen, Tarih Çelişkisi ve Kitle Filtre Kalkanı
                from modules.content_hygiene import validate_news_record
                is_clean, hygiene_reason = validate_news_record(
                    title=item["title"],
                    summary=item.get("summary", ""),
                    content=item.get("content", ""),
                    institution=item.get("institution", ""),
                    source_url=item.get("source_url", ""),
                    publish_date=pub_date,
                    max_age_days=21,
                )
                if not is_clean:
                    filtered_out_count += 1
                    logger.info(f"🚫 [HİJYEN ELENDİ] '{item['title'][:55]}' -> {hygiene_reason}")
                    continue

                filter_res = ContentFilterEngine.filter_item(
                    title=item["title"],
                    content=item.get("content", ""),
                    summary=item.get("summary", ""),
                    institution=item.get("institution", ""),
                    strict_mode=True,
                )
                if not filter_res.is_allowed:
                    filtered_out_count += 1
                    logger.info(f"🚫 [FİLTRE ELENDİ] '{item['title'][:55]}' -> {filter_res.reject_reason}")
                    continue

                # Filtre kategorisi daha spesifikse kullan
                if filter_res.category and filter_res.category != "RESMI_HABER":
                    item["category"] = filter_res.category

                safe_title = str(item["title"] or "").strip()[:380]
                safe_inst = str(item["institution"] or "Kamu Gündemi").strip()[:240]
                safe_src = str(item["source_name"] or "Resmi Kaynak").strip()[:190]
                safe_url = str(item["source_url"] or "").strip()[:490]

                # 2. Başlık veya kaynak URL kontrolü
                existing = db.query(OfficialNews).filter(
                    (OfficialNews.title == safe_title) |
                    (OfficialNews.source_url == safe_url)
                ).first()

                if not existing:
                    try:
                        with db.begin_nested():
                            social_text = self.generate_social_post_text({
                                **item,
                                "title": safe_title,
                                "institution": safe_inst,
                                "source_name": safe_src,
                            })
                            news_entry = OfficialNews(
                                title=safe_title,
                                institution=safe_inst,
                                category=item.get("category", "RESMI_HABER"),
                                summary=str(item.get("summary") or "")[:900],
                                content=str(item.get("content") or ""),
                                source_name=safe_src,
                                source_url=safe_url,
                                image_url=item.get("image_url"),
                                social_post_text=social_text,
                                publish_date=pub_date,
                                is_verified=True,
                                is_social_published=False
                            )
                            db.add(news_entry)
                            db.flush()
                        saved_count += 1
                        src_key = item.get("_health_source") or safe_src or ""
                        if src_key:
                            saved_by_source[src_key] = saved_by_source.get(src_key, 0) + 1
                    except Exception as row_ex:
                        logger.warning(f"⚠️ Haber DB kayıt atlandı ('{safe_title[:48]}'): {row_ex}")
            db.commit()

        if self._last_source_stats:
            for st in self._last_source_stats:
                st["saved"] = saved_by_source.get(st["source_name"], 0)
            self._write_health_report()

        if filtered_out_count > 0:
            logger.info(f"🛡️ Filtre Kalkanı Raporu: {filtered_out_count} protokol/bürokratik haber kitle ilgisi taşımadığı için elendi.")
        return saved_count

    def fetch_memurlernet_rss(self) -> List[Dict[str, Any]]:
        """
        memurlar.net — Türkiye'nin en büyük kamu haberleri ve kamu çalışanları portalı.
        Önce RSS XML uç noktalarını dener; 404 veya HTML dönerse aktif kamu/memur/KPSS/atama/maaş/mevzuat
        sayfalarından haberleri çeker.
        """
        results: List[Dict[str, Any]] = []
        seen_urls = set()

        rss_urls = [
            ("https://www.memurlar.net/haber/rss.xml", "memurlar.net Genel Haberler"),
            ("https://www.memurlar.net/haber/ekonomi/rss.xml", "memurlar.net Ekonomi & Maaş"),
        ]
        for rss_url, source_label in rss_urls:
            try:
                resp = self.session.get(rss_url, timeout=12)
                if resp.status_code != 200 or b"<item" not in resp.content[:8000]:
                    continue
                xml_bytes = resp.content.lstrip(b"\xef\xbb\xbf")
                root = ET.fromstring(xml_bytes)
                for item in root.findall(".//item")[:15]:
                    title = re.sub(r"\s+\d{1,2}:\d{2}\s*$", "", clean_text(item.findtext("title"))).strip()
                    link = clean_text(item.findtext("link"))
                    desc = clean_text(item.findtext("description"))
                    pub_date = _parse_news_date(item.findtext("pubDate"), title, allow_fallback_today=False)
                    if not title or not link or pub_date is None:
                        continue
                    if link in seen_urls:
                        continue
                    seen_urls.add(link)
                    from modules.content_hygiene import infer_public_institution_from_title
                    inferred_inst = infer_public_institution_from_title(title)
                    results.append({
                        "title": title,
                        "institution": inferred_inst,
                        "category": "RESMI_HABER",
                        "summary": desc[:400] if desc else title,
                        "content": desc[:400] if desc else title,
                        "source_name": "Kamu Personel Rehberi — Gündem Masası",
                        "source_url": link,
                        "publish_date": pub_date,
                    })
            except Exception as e:
                logger.debug(f"memurlar.net RSS ({rss_url}) atlandı: {e}")

        if results:
            return results

        # RSS uç noktaları 404 verdiğinde aktif web sayfalarını tara
        kamu_keywords = (
            "kamu", "memur", "kpss", "atama", "maaş", "maas", "ücret", "ucret",
            "mevzuat", "sözleşmeli", "sozlesmeli", "işçi", "isci", "kadro",
            "personel", "emekli", "bakanlık", "kurumu", "sınav", "sinav", "tercih",
            "uzman", "öğretmen", "ogretmen", "polis", "jandarma", "sağlık", "saglik",
        )
        web_targets = [
            ("https://www.memurlar.net/", "memurlar.net Kamu Gündemi", True),
            ("https://www.memurlar.net/kategori/kamu-personeli/", "memurlar.net Kamu Personeli", False),
            ("https://www.memurlar.net/kategori/kpss/", "memurlar.net KPSS", False),
            ("https://www.memurlar.net/kategori/ekonomi/", "memurlar.net Ekonomi", False),
            ("https://www.memurlar.net/kategori/ogretmen/", "memurlar.net Öğretmen", False),
            ("https://www.memurlar.net/kategori/mevzuat/", "memurlar.net Mevzuat", False),
        ]
        for page_url, source_label, is_homepage in web_targets:
            resp = self.session.get(page_url, timeout=12)
            if resp.status_code == 403 or "just a moment" in resp.text[:2000].lower():
                raise RuntimeError(f"memurlar.net Cloudflare/HTTP {resp.status_code} engeli")
            if resp.status_code != 200:
                continue
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            for a in soup.select("a[href*='/haber/']"):
                href = (a.get("href") or "").strip()
                if "/haber/gonder" in href.lower() or "/ilan/" in href.lower() or "/reklam" in href.lower():
                    continue
                if href.startswith("//"):
                    full_url = "https:" + href
                elif href.startswith("/"):
                    full_url = "https://www.memurlar.net" + href
                elif href.startswith("http"):
                    full_url = href
                else:
                    continue
                if full_url in seen_urls:
                    continue

                raw_full = re.sub(r"\s+\d{1,2}:\d{1,2}\s*$", "", clean_text(a.get_text(" "))).strip()
                if len(raw_full) < 22:
                    continue
                low_full = tr_lower(raw_full)
                # Sponsorlu ilan, reklam veya rakip site kanal promosyonlarını doğrudan atla
                if any(ad in low_full for ad in (
                    "ilandır", "ilandir", "reklam", "sponsorlu", "maxipuan", "kredi kampanya",
                    "kanalına katılın", "kanalımıza abone", "memurlar.net", "whatsapp kanal", "bize ulaşın"
                )):
                    continue

                # Kart içinde hem başlık hem özet paragrafı varsa sadece başlığı ayıkla
                head_tag = a.find(["h1", "h2", "h3", "h4", "strong"])
                raw_title = clean_text(head_tag.get_text(" ")) if head_tag else raw_full
                if len(raw_title) < 18:
                    raw_title = raw_full
                raw_title = re.sub(r"\s+\d{1,2}:\d{1,2}\s*$", "", raw_title).strip()

                if is_homepage:
                    pub_date = _parse_news_date(None, raw_full, allow_fallback_today=True)
                    clean_title = raw_title
                else:
                    # Kategori listelerinde baştaki "9 Kasım ..." tarihini ayıkla
                    pub_date = _parse_news_date(raw_full, raw_full, allow_fallback_today=False)
                    if pub_date is None:
                        continue
                    clean_title = re.sub(r"^\d{1,2}\s+[A-Za-zÇĞİÖŞÜçğıöşü]+(?:\s+\d{4})?\s*", "", raw_title).strip()

                clean_title = re.sub(r"\s+\d{1,2}:\d{1,2}\s*$", "", clean_title).strip()
                if len(clean_title) > 160:
                    m_sent = re.match(r"^(.{25,155}?[.!?])(?:\s|$)", clean_title)
                    clean_title = m_sent.group(1).strip() if m_sent else clean_title[:155].rsplit(" ", 1)[0].strip()
                if len(clean_title) < 20:
                    continue
                low_t = tr_lower(clean_title)
                if not any(kw in low_t for kw in kamu_keywords):
                    continue

                from modules.content_hygiene import infer_public_institution_from_title
                inferred_inst = infer_public_institution_from_title(clean_title)
                seen_urls.add(full_url)
                results.append({
                    "title": clean_title,
                    "institution": inferred_inst,
                    "category": "RESMI_HABER",
                    "summary": raw_full[:400],
                    "content": raw_full[:1200],
                    "source_name": "Kamu Personel Rehberi — Gündem Masası",
                    "source_url": full_url,
                    "publish_date": pub_date,
                })
                if len(results) >= 35:
                    return results

        return results

    def fetch_aa_egitim_kariyer(self) -> List[Dict[str, Any]]:
        """
        Anadolu Ajansı — Eğitim, Ekonomi, Güncel, Sağlık ve Politika resmi haber RSS akışları.
        KPSS, öğretmen ataması, maaş/ekonomi ve kamu yönetimi haberlerini toplar.
        """
        from modules.content_hygiene import infer_public_institution_from_title

        results = []
        seen_urls = set()
        feeds = [
            ("https://www.aa.com.tr/tr/rss/default?cat=egitim", "ATAMA_KADRO", "Anadolu Ajansı — Eğitim & Kariyer"),
            ("https://www.aa.com.tr/tr/rss/default?cat=ekonomi", "OZLUK_MAAS", "Anadolu Ajansı — Ekonomi & Maliye"),
            ("https://www.aa.com.tr/tr/rss/default?cat=guncel", "RESMI_HABER", "Anadolu Ajansı — Güncel"),
            ("https://www.aa.com.tr/tr/rss/default?cat=saglik", "ATAMA_KADRO", "Anadolu Ajansı — Sağlık"),
            ("https://www.aa.com.tr/tr/rss/default?cat=politika", "MEVZUAT", "Anadolu Ajansı — Kamu & Politika"),
        ]
        for rss_url, default_cat, src_label in feeds:
            try:
                resp = self.session.get(rss_url, timeout=15)
                if resp.status_code != 200:
                    continue
                xml_bytes = resp.content.lstrip(b"\xef\xbb\xbf")
                root = ET.fromstring(xml_bytes)
                for item in root.findall(".//item")[:45]:
                    title = clean_text(item.findtext("title"))
                    link = clean_text(item.findtext("link"))
                    desc = clean_text(item.findtext("description"))
                    pub_date = _parse_news_date(item.findtext("pubDate"), title, allow_fallback_today=False)
                    if not title or not link or pub_date is None or link in seen_urls:
                        continue
                    seen_urls.add(link)
                    summary = clean_text(desc)[:450] if desc else ""
                    inferred_inst = infer_public_institution_from_title(title)
                    if inferred_inst == "Kamu Gündemi":
                        inferred_inst = "Anadolu Ajansı"
                    results.append({
                        "title": title,
                        "institution": inferred_inst,
                        "category": default_cat,
                        "summary": summary or f"Resmi kamu gündemi aktarımı: {title}",
                        "content": summary or title,
                        "source_name": src_label,
                        "source_url": link,
                        "publish_date": pub_date
                    })
            except Exception as ex:
                logger.debug(f"AA RSS ({rss_url}) atlandı: {ex}")
        return results

    def _fetch_trt_rss(self, rss_url: str, default_cat: str, src_label: str, limit: int = 60) -> List[Dict[str, Any]]:
        """TRT Haber resmi RSS akışlarını okuyup temiz yapılandırılmış bülten listesi döndürür."""
        from modules.content_hygiene import infer_public_institution_from_title

        results: List[Dict[str, Any]] = []
        seen_urls = set()
        resp = self.session.get(rss_url, timeout=15)
        if resp.status_code != 200 or b"<item" not in resp.content[:12000]:
            return results
        xml_bytes = resp.content.lstrip(b"\xef\xbb\xbf")
        root = ET.fromstring(xml_bytes)
        for item in root.findall(".//item")[:limit]:
            title = clean_text(item.findtext("title"))
            link = clean_text(item.findtext("link"))
            raw_desc = item.findtext("description") or ""
            desc = clean_text(BeautifulSoup(raw_desc, "html.parser").get_text(" ")) if "<" in raw_desc else clean_text(raw_desc)
            pub_date = _parse_news_date(item.findtext("pubDate"), title, allow_fallback_today=False)
            if not title or not link or pub_date is None or link in seen_urls:
                continue
            seen_urls.add(link)
            inferred_inst = infer_public_institution_from_title(title)
            if inferred_inst == "Kamu Gündemi":
                inferred_inst = "TRT Haber"
            results.append({
                "title": title,
                "institution": inferred_inst,
                "category": default_cat,
                "summary": desc[:480] if desc else title,
                "content": desc[:1000] if desc else title,
                "source_name": src_label,
                "source_url": link,
                "publish_date": pub_date,
            })
        return results

    def fetch_trt_turkiye(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/turkiye_articles.rss", "RESMI_HABER", "TRT Haber — Türkiye", limit=60)

    def fetch_trt_ekonomi(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/ekonomi_articles.rss", "OZLUK_MAAS", "TRT Haber — Ekonomi & Maliye", limit=60)

    def fetch_trt_egitim(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/egitim_articles.rss", "ATAMA_KADRO", "TRT Haber — Eğitim", limit=60)

    def fetch_trt_gundem(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/gundem_articles.rss", "RESMI_HABER", "TRT Haber — Gündem", limit=60)

    def fetch_trt_saglik(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/saglik_articles.rss", "ATAMA_KADRO", "TRT Haber — Sağlık", limit=60)

    def fetch_trt_sondakika(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/sondakika_articles.rss", "RESMI_HABER", "TRT Haber — Son Dakika", limit=60)

    def fetch_sgk_duyurular(self) -> List[Dict[str, Any]]:
        """
        SGK — Sosyal Güvenlik Kurumu Başkanlığı.
        Emeklilik, prim, bağkur, sağlık aktivasyonu ve istihdam teşviki duyurularını çeker.
        """
        results = []
        url = "https://www.sgk.gov.tr/Duyuru"
        resp = self.session.get(url, timeout=12, verify=False)
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            seen = set()
            cards = soup.select("a[href*='/duyuru/detay/']") or soup.select("a.announcement-card")
            for a in cards:
                href = (a.get("href") or "").strip()
                raw_text = clean_text(a.get_text(" "))
                if not raw_text or len(raw_text) < 25:
                    continue
                pub_date = _parse_news_date(raw_text, raw_text, allow_fallback_today=False)
                if pub_date is None:
                    continue
                clean_title = re.sub(r"^\d{1,2}\s+[A-Za-zÇĞİÖŞÜçğıöşü]+\s+\d{4}\s*", "", raw_text).strip()
                if len(clean_title) < 20 or clean_title in seen:
                    continue
                seen.add(clean_title)
                full_url = href if href.startswith("http") else f"https://www.sgk.gov.tr/{href.lstrip('/')}"
                results.append({
                    "title": f"🏦 {clean_title}",
                    "institution": "T.C. Sosyal Güvenlik Kurumu Başkanlığı (SGK)",
                    "category": "OZLUK_MAAS",
                    "summary": f"SGK resmi duyurusu: {clean_title}. Emeklilik, sigortalılık ve sosyal güvence hakları hakkında.",
                    "content": clean_title,
                    "source_name": "SGK Resmi Duyurular",
                    "source_url": full_url,
                    "publish_date": pub_date
                })
                if len(results) >= 8:
                    break
        return results

    def sync_to_local_json(self, max_age_days: int = 21) -> int:
        """
        Veritabanı olmadan (DATABASE_URL yokken) resmî haber kaynaklarını tarar,
        v3.0 Kamu Alaka Filtresi + hijyen + mükerrerlik kontrolünden geçirir,
        mevcut website/data/news.json içindeki geçerli güncel kayıtlarla birleştirerek
        website/data/news.json ve docs/data/news.json dosyalarını günceller.
        """
        from modules.content_hygiene import (
            make_source_hash,
            sanitize_public_source,
            scrub_competitor_mentions,
            validate_news_record,
        )

        root = Path(project_root)
        news_paths = [
            root / "website" / "data" / "news.json",
            root / "docs" / "data" / "news.json",
        ]
        tr_month_names = {
            1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
            7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık",
        }
        category_labels = {
            "ATAMA_KADRO": "🎯 Atama & Kadro",
            "ISCI_SOZLESMELI": "👷 İşçi & Sözleşmeli",
            "OZLUK_MAAS": "📊 Özlük & Mali Haklar",
            "SOSYAL_HAK_TOKI": "🏠 TOKİ & Sosyal Konut",
            "DEZENFORMASYON": "🛡️ DMM Doğrulama Bülteni",
            "MEVZUAT": "📜 Mevzuat Değişikliği",
            "RESMI_HABER": "🏛️ T.C. Resmi Duyurusu",
        }

        def _fmt_tr(dt: datetime) -> str:
            return f"{dt.day:02d} {tr_month_names.get(dt.month, '')} {dt.year}".strip()

        def _norm_fp(t: str) -> str:
            return re.sub(r"[^a-z0-9çğıöşü]", "", tr_lower(t or ""))[:80]

        cutoff_dt = datetime.utcnow() - timedelta(days=max_age_days)
        fetched = self.fetch_all()
        existing_rows: List[Dict[str, Any]] = []
        max_id = 1000
        if news_paths[0].exists():
            try:
                old_payload = json.loads(news_paths[0].read_text(encoding="utf-8"))
                for row in old_payload.get("news", []):
                    existing_rows.append(row)
                    try:
                        max_id = max(max_id, int(row.get("id") or 0))
                    except (TypeError, ValueError):
                        pass
            except Exception as ex:
                logger.warning(f"Mevcut news.json okunamadı: {ex}")

        merged: List[Dict[str, Any]] = []
        seen_urls = set()
        seen_hashes = set()
        seen_fps = set()
        next_id = max_id + 1
        saved_by_source: Dict[str, int] = {}

        def _accept_and_add(raw: Dict[str, Any], is_new: bool) -> bool:
            nonlocal next_id
            raw_title = clean_text(raw.get("title") or "")
            raw_title = re.sub(r"^[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]+\s*", "", raw_title).strip()
            raw_inst = clean_text(raw.get("institution") or "")
            raw_sum = clean_text(raw.get("summary") or raw_title)
            raw_cnt = clean_text(raw.get("content") or raw_sum)
            raw_src = clean_text(raw.get("source_name") or "")
            raw_url = str(raw.get("source_url") or "").strip()

            pd = raw.get("publish_date")
            if isinstance(pd, str):
                pd = _parse_news_date(pd, raw_title, allow_fallback_today=False)
            if pd is None:
                pd = _parse_news_date(None, raw_title, allow_fallback_today=False)
            if pd is None:
                return False
            if getattr(pd, "tzinfo", None) is not None:
                pd = pd.astimezone(timezone.utc).replace(tzinfo=None)
            if pd < cutoff_dt:
                return False

            ok_h, _ = validate_news_record(
                title=raw_title,
                summary=raw_sum,
                content=raw_cnt,
                institution=raw_inst,
                source_url=raw_url,
                publish_date=pd,
                max_age_days=max_age_days,
            )
            if not ok_h:
                return False

            fres = ContentFilterEngine.filter_item(
                title=raw_title,
                content=raw_cnt,
                summary=raw_sum,
                institution=raw_inst,
                strict_mode=True,
            )
            if not fres.is_allowed:
                return False

            pub_sn, pub_inst, pub_url = sanitize_public_source(
                source_name=raw_src,
                institution=raw_inst,
                source_url=raw_url,
                title=raw_title,
            )
            src_hash = str(raw.get("source_hash") or make_source_hash(raw_url)).strip()
            fp = _norm_fp(raw_title)
            if not fp or fp in seen_fps:
                return False
            if pub_url and pub_url in seen_urls:
                return False
            if src_hash and src_hash in seen_hashes:
                return False

            clean_title_pub = scrub_competitor_mentions(raw_title)
            clean_sum_pub = scrub_competitor_mentions(raw_sum) or clean_title_pub
            clean_cnt_pub = scrub_competitor_mentions(raw_cnt) or clean_sum_pub
            cat = fres.category if fres.category and fres.category != "RESMI_HABER" else (raw.get("category") or "RESMI_HABER")

            rec_id = raw.get("id")
            if rec_id is None:
                rec_id = next_id
                next_id += 1

            merged.append({
                "id": rec_id,
                "title": clean_title_pub,
                "institution": pub_inst,
                "category": cat,
                "category_label": category_labels.get(cat, "🏛️ T.C. Resmi Duyurusu"),
                "summary": clean_sum_pub[:900],
                "content": clean_cnt_pub[:2000],
                "source_name": pub_sn,
                "source_url": pub_url,
                "source_hash": src_hash,
                "publish_date": pd.isoformat(),
                "publish_date_formatted": _fmt_tr(pd),
                "created_at": raw.get("created_at") or datetime.now(timezone.utc).isoformat(),
                "is_verified": True,
            })
            seen_fps.add(fp)
            if pub_url:
                seen_urls.add(pub_url)
            if src_hash:
                seen_hashes.add(src_hash)
            if is_new:
                src_key = raw.get("_health_source") or pub_sn
                saved_by_source[src_key] = saved_by_source.get(src_key, 0) + 1
            return True

        # Önce taze çekilen resmî kaynaklar, sonra mevcut geçerli arşiv kayıtları
        new_added = 0
        for item in fetched:
            if _accept_and_add(item, is_new=True):
                new_added += 1
        kept_existing = 0
        for old_item in existing_rows:
            if _accept_and_add(old_item, is_new=False):
                kept_existing += 1

        merged.sort(key=lambda x: (x.get("publish_date") or "", str(x.get("id") or "")), reverse=True)
        payload = {
            "meta": {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "total_news": len(merged),
            },
            "news": merged,
        }
        raw_json = json.dumps(payload, ensure_ascii=False, indent=2)
        for p in news_paths:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(raw_json, encoding="utf-8")

        if self._last_source_stats:
            for st in self._last_source_stats:
                st["saved"] = saved_by_source.get(st["source_name"], 0)
            self._write_health_report()

        logger.info(
            f"📰 Yerel haber senkronizasyonu tamamlandı: {new_added} yeni + {kept_existing} mevcut = {len(merged)} onaylı kamu haberi."
        )
        return len(merged)


def run_news_scraper() -> int:
    """Tek fonksiyonla taramayı çalıştırıp yeni haber sayısını döner."""
    logger.info("Resmi kamu haberleri taraması başlatılıyor...")
    scraper = OfficialNewsScraper()
    items = scraper.fetch_all()
    count = scraper.save_to_db(items)
    logger.info(f"Kamu haberleri taraması tamamlandı: {count} yeni haber eklendi.")
    return count


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi Resmi Haber Tarayıcısı")
    parser.add_argument(
        "--local-sync",
        action="store_true",
        help="Veritabanı olmadan doğrudan website/data/news.json ve docs/data/news.json dosyalarını güncelle",
    )
    args = parser.parse_args()
    if args.local_sync:
        total = OfficialNewsScraper().sync_to_local_json(max_age_days=21)
        print(f"Toplam {total} onaylı kamu haberi yerel JSON dosyalarına yazıldı.")
    else:
        count = run_news_scraper()
        print(f"Toplam {count} yeni resmi haber kaydedildi.")
