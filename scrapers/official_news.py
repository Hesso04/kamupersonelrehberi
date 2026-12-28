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
import unicodedata
import xml.etree.ElementTree as ET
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
    "ocak": 1, "şubat": 2, "subat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "mayis": 5,
    "haziran": 6, "temmuz": 7, "ağustos": 8, "agustos": 8, "eylül": 9, "eylul": 9,
    "ekim": 10, "kasım": 11, "kasim": 11, "aralık": 12, "aralik": 12,
}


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
        self.session = requests.Session()
        adapter = HTTPAdapter(
            max_retries=Retry(
                total=1,
                connect=1,
                backoff_factor=0.3,
                status_forcelist=[429, 500, 502, 503, 504],
            )
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.headers.update(HEADERS)
        self._last_source_stats: List[Dict[str, Any]] = []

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
        """Tüm resmi kaynakları sırayla tarar, sağlık raporu üretir ve haber listesi döner."""
        news_items: List[Dict[str, Any]] = []
        source_stats: List[Dict[str, Any]] = []

        sources = [
            ("ÖSYM Duyuruları", self.fetch_osym_duyurular),
            ("TOKİ Haber Portalı", self.fetch_toki_haberler),
            ("MEB Haber Portalı", self.fetch_meb_duyurular),
            ("İletişim Başkanlığı", self.fetch_iletisim_baskanligi),
            ("Dezenformasyonla Mücadele Merkezi", self.fetch_dmm_dezenformasyon),
            ("ÇSGB Duyuruları", self.fetch_csgb_duyurular),
            ("Hazine ve Maliye Bakanlığı", self.fetch_hmb_duyurular),
            ("Aile ve Sosyal Hizmetler Bakanlığı", self.fetch_aile_duyurular),
            ("Mevzuat Bilgi Sistemi", self.fetch_mevzuat_updates),
            ("Kamu Gündem Akışı", self.fetch_memurlernet_rss),
            ("Anadolu Ajansı", self.fetch_aa_egitim_kariyer),
            ("TRT Haber Türkiye", self.fetch_trt_turkiye),
            ("TRT Haber Ekonomi", self.fetch_trt_ekonomi),
            ("TRT Haber Eğitim", self.fetch_trt_egitim),
            ("TRT Haber Gündem", self.fetch_trt_gundem),
            ("SGK Duyuruları", self.fetch_sgk_duyurular),
        ]

        for src_label, fetcher in sources:
            stat = {
                "source_name": src_label,
                "status": "empty",
                "found": 0,
                "saved": 0,
                "error": "",
            }
            try:
                items = fetcher()
                for it in items:
                    it.setdefault("_health_source", src_label)
                news_items.extend(items)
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

            source_stats.append(stat)

        self._last_source_stats = source_stats
        self._write_health_report()
        return news_items

    def fetch_osym_duyurular(self) -> List[Dict[str, Any]]:
        """ÖSYM Başkanlığı güncel sınav, kılavuz ve yerleştirme duyurularını çeker."""
        results = []
        url = "https://www.osym.gov.tr/"
        generic_labels = {"başvuru kılavuzu", "sınav takvimi", "sonuçları", "duyurular", "devamı", "kılavuz"}
        resp = self.session.get(url, timeout=12)
        if resp.status_code == 200:
            page_text = decode_response_text(resp)
            soup = BeautifulSoup(page_text, "html.parser")
            seen_titles = set()
            for a in soup.find_all("a", href=True):
                title = clean_text(a.get_text())
                href = a.get("href", "").strip()
                lower_t = tr_lower(title)
                if len(title) < 24 or lower_t in generic_labels or title in seen_titles:
                    continue
                if any(k in lower_t for k in ["kpss", "başvuru kılavuzu", "kılavuz", "yerleştirme", "atama", "sınav takvimi", "sonuçları"]):
                    seen_titles.add(title)
                    full_url = href if href.startswith("http") else f"https://www.osym.gov.tr/{href.lstrip('/')}"
                    parent_txt = clean_text(a.parent.get_text(" ")) if a.parent else ""
                    pub_date = _parse_news_date(parent_txt, title, allow_fallback_today=True)
                    results.append({
                        "title": f"🎯 {title}",
                        "institution": "T.C. Ölçme, Seçme ve Yerleştirme Merkezi (ÖSYM)",
                        "category": "ATAMA_KADRO",
                        "summary": f"ÖSYM Başkanlığı resmi duyurusu yayımlandı: {title}. Kılavuz ve başvuru ekranı erişime açılmıştır.",
                        "content": f"Ölçme, Seçme ve Yerleştirme Merkezi (ÖSYM) tarafından yayımlanan resmi duyuru metni: {title}. Adaylar AİS (ais.osym.gov.tr) üzerinden işlemlerini gerçekleştirebilirler.",
                        "source_name": "ÖSYM Resmi Duyurular",
                        "source_url": full_url,
                        "publish_date": pub_date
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
        """Sentetik/örnek mevzuat haberleri devre dışı bırakıldı (yalnızca gerçek resmi duyurular alınır)."""
        return []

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
        """14 günden eski haberleri veritabanından ve havuzdan kalıcı olarak temizler."""
        purged = 0
        cutoff_date = datetime.utcnow() - timedelta(days=14)
        try:
            with get_db() as db:
                deleted_rows = db.query(OfficialNews).filter(OfficialNews.publish_date < cutoff_date).delete(synchronize_session=False)
                db.commit()
                purged = deleted_rows or 0
                if purged > 0:
                    logger.info(f"🧹 [OTOMATİK TEMİZLİK] 14 günden eski {purged} adet haber sistem havuzundan silindi.")
        except Exception as e:
            logger.warning(f"Eski haber temizleme hatası: {e}")
        return purged

    def save_to_db(self, items: List[Dict[str, Any]]) -> int:
        """Akıllı filtre kalkanından geçen ve mükerrer olmayan haberleri veritabanına kaydeder."""
        # Öncelikle 14 günden eski haberleri temizle (content_hygiene 21 gün ve AdSense >=6 haber kapısıyla uyumlu)
        self.purge_expired_news()

        cutoff_date = datetime.utcnow() - timedelta(days=14)
        saved_count = 0
        filtered_out_count = 0
        saved_by_source: Dict[str, int] = {}

        with get_db() as db:
            for item in items:
                # 0. Tarih doğrulaması: tarihi olmayan veya 14 günden eski haberleri kabul etme
                pub_date = item.get("publish_date")
                if pub_date is None:
                    pub_date = _parse_news_date(None, item.get("title", ""), allow_fallback_today=False)
                if pub_date is None:
                    logger.debug(f"⏳ [TARİH EKSİK ELENDİ] Tarihsiz haber atlandı: {str(item.get('title', ''))[:40]}")
                    continue
                if getattr(pub_date, "tzinfo", None) is not None:
                    pub_date = pub_date.astimezone(timezone.utc).replace(tzinfo=None)
                if pub_date < cutoff_date:
                    logger.debug(f"⏳ [ZAMAN AŞIMI ELENDİ] 14 günden eski haber atlandı: {item.get('title', '')[:40]}")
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
        Anadolu Ajansı — Eğitim, Ekonomi ve Güncel resmi haber RSS akışları.
        KPSS, öğretmen ataması, maaş/ekonomi ve kamu yönetimi haberlerini toplar.
        """
        from modules.content_hygiene import infer_public_institution_from_title

        results = []
        seen_urls = set()
        feeds = [
            ("https://www.aa.com.tr/tr/rss/default?cat=egitim", "RESMI_HABER", "Anadolu Ajansı — Eğitim & Kariyer"),
            ("https://www.aa.com.tr/tr/rss/default?cat=ekonomi", "OZLUK_MAAS", "Anadolu Ajansı — Ekonomi & Maliye"),
            ("https://www.aa.com.tr/tr/rss/default?cat=guncel", "RESMI_HABER", "Anadolu Ajansı — Güncel"),
        ]
        for rss_url, default_cat, src_label in feeds:
            try:
                resp = self.session.get(rss_url, timeout=15)
                if resp.status_code != 200:
                    continue
                xml_bytes = resp.content.lstrip(b"\xef\xbb\xbf")
                root = ET.fromstring(xml_bytes)
                for item in root.findall(".//item")[:20]:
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

    def _fetch_trt_rss(self, rss_url: str, default_cat: str, src_label: str, limit: int = 30) -> List[Dict[str, Any]]:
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
        return self._fetch_trt_rss("https://www.trthaber.com/turkiye_articles.rss", "RESMI_HABER", "TRT Haber — Türkiye", limit=35)

    def fetch_trt_ekonomi(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/ekonomi_articles.rss", "OZLUK_MAAS", "TRT Haber — Ekonomi & Maliye", limit=35)

    def fetch_trt_egitim(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/egitim_articles.rss", "ATAMA_KADRO", "TRT Haber — Eğitim", limit=35)

    def fetch_trt_gundem(self) -> List[Dict[str, Any]]:
        return self._fetch_trt_rss("https://www.trthaber.com/gundem_articles.rss", "RESMI_HABER", "TRT Haber — Gündem", limit=35)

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


def run_news_scraper() -> int:
    """Tek fonksiyonla taramayı çalıştırıp yeni haber sayısını döner."""
    logger.info("Resmi kamu haberleri taraması başlatılıyor...")
    scraper = OfficialNewsScraper()
    items = scraper.fetch_all()
    count = scraper.save_to_db(items)
    logger.info(f"Kamu haberleri taraması tamamlandı: {count} yeni haber eklendi.")
    return count


if __name__ == "__main__":
    count = run_news_scraper()
    print(f"Toplam {count} yeni resmi haber kaydedildi.")
