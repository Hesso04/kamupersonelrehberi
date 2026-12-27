from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, List, Optional
from datetime import datetime
from urllib.parse import urlparse
import os
import re
import unicodedata
import requests
from requests.adapters import HTTPAdapter
import urllib3
from urllib3.util.retry import Retry
from loguru import logger

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

INSTITUTION_SUFFIXES = (
    "BELEDİYE BAŞKANLIĞI",
    "BELEDİYESİ",
    "ÜNİVERSİTESİ REKTÖRLÜĞÜ",
    "ÜNİVERSİTESİ",
    "İL ÖZEL İDARESİ",
    "ÖZEL İDARESİ",
    "GENEL MÜDÜRLÜĞÜ",
    "BAKANLIĞI",
    "KOMUTANLIĞI",
    "BAŞKANLIĞI",
    "KALKINMA AJANSI",
    "ENSTİTÜSÜ",
    "İDARESİ",
    "KURUMU",
    "MÜDÜRLÜĞÜ",
)

KNOWN_INSTITUTION_ACRONYMS = (
    "AFAD", "TÜBİTAK", "ÖSYM", "SGK", "İŞKUR", "TCDD", "EÜAŞ", "TEİAŞ",
    "BOTAŞ", "DSİ", "TOKİ", "DHMİ", "KGM", "OGM", "RTÜK", "BDDK", "SPK",
    "EPDK", "KVKK", "BTK", "TÜİK", "TİKA", "YTB", "MSB", "MEB", "YÖK",
)


def _tr_lower_aligned(text: str) -> str:
    """Türkçe büyük/küçük harf dönüşümü (İ->i, I->ı, birleşik nokta temizliği)."""
    s = unicodedata.normalize("NFC", text)
    return s.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")


def clean_scraped_text(text: Optional[str]) -> str:
    """Kazınan metindeki \\xa0 ve fazla boşlukları temizler."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text)).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def _strip_tr_ablative(institution: str) -> str:
    """Kurum adının sonundaki Türkçe yönelme/ayrılma eklerini (-ndan, -nden, -dan, -den, :) temizler."""
    inst = clean_scraped_text(institution).strip(" -:,")
    if not inst:
        return ""
    # Örn: "Bakanlığından" -> "Bakanlığı", "Rektörlüğünden" -> "Rektörlüğü",
    # "Kurumundan" -> "Kurumu", "Ajansından" -> "Ajansı", "AFAD'dan" -> "AFAD"
    inst = re.sub(
        r"(?:(?<=[ığüşöçaeıiouü])nd[ae]n|['’](?:nd[ae]n|t[ae]n|d[ae]n))$",
        "",
        inst,
        flags=re.IGNORECASE,
    )
    return inst.strip(" -:,")


def extract_institution_from_title(title: str, fallback: str = "T.C. Kamu Kurumu") -> str:
    """İlan başlığından kamu kurumu adını çıkarır ve Türkçe -ndan/-nden eklerini temizler."""
    cleaned = clean_scraped_text(title)
    if not cleaned:
        return fallback

    low_title = _tr_lower_aligned(cleaned)

    # 1. Bilinen kurum soneklerini kelime sınırında öncelik sırasına göre ara
    # Not: "Cumhurbaşkanlığı" kelimesinin içindeki "başkanlığı" ekine yakalanmamak için (?:^|\s) gerekir.
    for suffix in INSTITUTION_SUFFIXES:
        suffix_low = _tr_lower_aligned(suffix)
        m = re.search(rf"(?:^|\s)({re.escape(suffix_low)}(?:nd[ae]n)?)(?=$|[\s:,/\-])", low_title)
        if m:
            end_idx = m.end(1)
            candidate = cleaned[:end_idx] if len(low_title) == len(cleaned) else cleaned
            candidate = _strip_tr_ablative(candidate)
            if len(candidate) >= 3:
                return candidate

    # 2. Tek başına "Rektörlüğü(nden)", "Valiliği(nden)" veya "Cumhurbaşkanlığı(ndan)" gibi sonekler
    m_extra = re.search(
        r"^(.*?(?:rektörlüğü|valiliği|kaymakamlığı|dairesi|cumhurbaşkanlığı))(?:nd[ae]n)?\b",
        low_title,
    )
    if m_extra:
        end_idx = m_extra.end(1)
        candidate = cleaned[:end_idx] if len(low_title) == len(cleaned) else m_extra.group(1)
        candidate = _strip_tr_ablative(candidate)
        if len(candidate) >= 3:
            return candidate

    # 3. Başta bilinen kurum kısaltması varsa (örn: "AFAD 100 Personel...", "AFAD'dan...")
    for acr in KNOWN_INSTITUTION_ACRONYMS:
        if re.match(rf"^{re.escape(_tr_lower_aligned(acr))}(?:\b|['’])", low_title):
            return acr

    # 4. Tire veya iki nokta üst üste ayracı varsa ilk parçayı kontrol et
    for sep in (" - ", " — ", ":"):
        if sep in cleaned:
            head = _strip_tr_ablative(cleaned.split(sep, 1)[0])
            head_low = _tr_lower_aligned(head)
            if 2 <= len(head) <= 85 and not re.match(r"^(\d+|ilan|duyuru|personel)\b", head_low):
                return head

    stripped = _strip_tr_ablative(cleaned)
    if len(stripped) <= 60 and any(s_low in _tr_lower_aligned(stripped) for s_low in ("bakanlığı", "başkanlığı", "müdürlüğü", "komutanlığı", "rektörlüğü", "kurumu", "ajansı", "belediyesi", "üniversitesi")):
        return stripped

    return fallback


@dataclass
class ScrapedJob:
    """Kazıyıcı tarafından elde edilen ham ve doğrulanmış ilan verisi"""
    title: str
    source_name: str
    source_url: str
    institution: Optional[str] = None
    position: Optional[str] = None
    total_positions: Optional[int] = 1
    official_doc_url: Optional[str] = None
    pdf_path: Optional[str] = None
    raw_content: Optional[str] = None
    publish_date: Optional[datetime] = None
    application_start_date: Optional[datetime] = None
    application_end_date: Optional[datetime] = None
    is_verified: bool = False
    dates_verified: bool = False


class BaseScraper(ABC):
    """Tüm resmi kaynak kazıyıcıları için temel soyut sınıf"""

    OFFICIAL_DOMAINS = [
        "resmigazete.gov.tr",
        "kamuilan.sbb.gov.tr",
        "iskur.gov.tr",
        "kariyerkapisi.cbiko.gov.tr",
        "osym.gov.tr",
        "yok.gov.tr"
    ]

    def __init__(
        self,
        source_name: str,
        timeout: Any = 15,
        use_tr_proxy: bool = False,
        max_retries: int = 3,
    ):
        self.source_name = source_name
        self.timeout = timeout
        self.session = requests.Session()
        adapter = HTTPAdapter(
            max_retries=Retry(
                total=max_retries,
                connect=max_retries,
                backoff_factor=0.6,
                status_forcelist=[429, 500, 502, 503, 504],
            )
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36 (KamuPersonelRehberi Bot)"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        })
        if use_tr_proxy:
            proxy_url = self._resolve_tr_proxy()
            if proxy_url:
                self.session.proxies.update({"http": proxy_url, "https": proxy_url})
                parsed_proxy = urlparse(proxy_url)
                host_label = parsed_proxy.hostname or "configured-proxy"
                if parsed_proxy.port:
                    host_label = f"{host_label}:{parsed_proxy.port}"
                logger.info(f"[{self.source_name}] TR proxy etkinleştirildi: {host_label}")

    @staticmethod
    def _resolve_tr_proxy() -> str:
        """Ortam değişkeni veya (varsa) Supabase system_settings üzerinden TR proxy URL çözer."""
        proxy = (os.getenv("TR_SCRAPER_PROXY") or os.getenv("SCRAPER_PROXY_URL") or "").strip()
        if proxy:
            return proxy
        try:
            from core.database import get_system_setting
            return (get_system_setting("TR_SCRAPER_PROXY") or "").strip()
        except Exception:
            return ""

    def is_official_source(self, url: str) -> bool:
        """
        URL'nin resmi bir devlet kurumuna (.gov.tr) veya
        güvenli resmi portala ait olup olmadığını sıkı denetler.
        """
        if not url:
            return False
        try:
            parsed = urlparse(url)
            hostname = parsed.netloc.lower()
            if hostname.startswith("www."):
                hostname = hostname[4:]

            # .gov.tr uzantılı tüm resmi kurumlar doğrudan geçer
            if hostname.endswith(".gov.tr") or hostname == "gov.tr":
                return True

            # Tanımlı resmi portallar
            for domain in self.OFFICIAL_DOMAINS:
                if hostname == domain or hostname.endswith("." + domain):
                    return True

            return False
        except Exception as e:
            logger.warning(f"URL doğrulama hatası ({url}): {e}")
            return False

    @abstractmethod
    def fetch_jobs(self) -> List[ScrapedJob]:
        """Kaynak siteden son ilanları çeker ve döner."""
        pass
