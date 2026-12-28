"""
Kamu Personel Rehberi — Bakanlık Personel Portalları & ÖSYM Merkezi Atama Kazıyıcıları
=======================================================================================
SBB, Resmi Gazete, İlan.gov.tr, Kariyer Kapısı, İŞKUR ve ÇSB portallarına ek olarak
7. ve 8. resmi kaynakları doğrudan tarar:
  7. BakanlıkPersonelScraper (pertem.msb.gov.tr, vatandas.jandarma.gov.tr, pgm.adalet.gov.tr, yhgm.saglik.gov.tr)
  8. OsymMerkeziAtamaScraper (osym.gov.tr KPSS / EKPSS / yerleştirme tercih kılavuzları)
"""

import re
from datetime import datetime, timedelta
from typing import List
from bs4 import BeautifulSoup
from loguru import logger

from .base import BaseScraper, ScrapedJob, clean_scraped_text


HIRING_KEYWORDS = (
    "alım ilanı", "alım duyurusu", "personel alım", "memur alım", "işçi alım",
    "alınacaktır", "alacaktır", "alımı", "alimi", "sözleşmeli personel",
    "başvuruları", "basvurulari", "ek yerleştirme", "tercih kılavuzu",
    "atama kılavuzu", "subay temin", "astsubay temin", "uzman erbaş", "kura ilanı",
)

RESULT_EXCLUDE_KEYWORDS = (
    "sınav sonuç", "sinav sonuc", "nihai sonuç", "kazananlar", "mülakat sonuç",
    "mulakat sonuc", "iptal ilanı", "iptal ilani", "cevap kağıt", "cevap kâğıt",
    "branş bazında sıralama", "brans bazinda siralama", "etik ilke", "kimlik kart",
    "emekli personel", "personel genel müdürlüğü", "yönetim hizmetleri", "hakkımızda",
    "sınav merkezleri", "sinav merkezleri",
)


class BakanlikPersonelScraper(BaseScraper):
    """MSB Pertem, Jandarma PTM, Adalet PGM ve Sağlık YHGM resmi duyurularını tarar."""

    PORTALS = [
        ("Millî Savunma Bakanlığı", "https://personeltemin.msb.gov.tr/", "https://personeltemin.msb.gov.tr"),
        ("Jandarma Genel Komutanlığı", "https://vatandas.jandarma.gov.tr/PTM/Giris", "https://vatandas.jandarma.gov.tr"),
        ("T.C. Adalet Bakanlığı (PGM)", "https://pgm.adalet.gov.tr/", "https://pgm.adalet.gov.tr"),
        ("T.C. Sağlık Bakanlığı (YHGM)", "https://yhgm.saglik.gov.tr/", "https://yhgm.saglik.gov.tr"),
    ]

    def __init__(self):
        super().__init__(source_name="Bakanlık Personel Portalları", timeout=(6, 10), max_retries=1)

    def fetch_jobs(self) -> List[ScrapedJob]:
        jobs: List[ScrapedJob] = []
        seen_titles = set()
        now = datetime.utcnow()

        for inst_name, url, base_url in self.PORTALS:
            try:
                resp = self.session.get(url, timeout=self.timeout, verify=False)
                if resp.status_code != 200:
                    continue
                soup = BeautifulSoup(resp.text, "html.parser")
                portal_count = 0
                for a in soup.find_all("a", href=True):
                    txt = clean_scraped_text(a.get_text(" ", strip=True))
                    if len(txt) < 26 or len(txt) > 260:
                        continue
                    low = txt.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")
                    if not any(kw in low for kw in HIRING_KEYWORDS):
                        continue
                    if any(bad in low for bad in RESULT_EXCLUDE_KEYWORDS):
                        continue
                    if low in seen_titles:
                        continue
                    seen_titles.add(low)

                    href = (a.get("href") or "").strip()
                    if href.startswith("http"):
                        full_url = href
                    elif href.startswith("/"):
                        full_url = base_url.rstrip("/") + href
                    else:
                        full_url = base_url.rstrip("/") + "/" + href.lstrip("/")

                    if not self.is_official_source(full_url):
                        full_url = url

                    raw_content = f"Kurum: {inst_name}\nResmi Duyuru: {txt}\nKaynak: {full_url}"
                    from core.quota_validator import extract_verified_quota
                    quota_info = extract_verified_quota(txt, raw_content)

                    jobs.append(ScrapedJob(
                        title=clean_scraped_text(f"{inst_name} — {txt[:220]}"),
                        source_name=self.source_name,
                        source_url=full_url,
                        institution=clean_scraped_text(inst_name),
                        position="Sözleşmeli / Kadrolu Personel",
                        total_positions=quota_info["quota"],
                        raw_content=raw_content,
                        publish_date=now,
                        application_start_date=None,
                        application_end_date=None,
                        is_verified=True,
                        dates_verified=False,
                    ))
                    portal_count += 1
                    if portal_count >= 5:
                        break
            except Exception as exc:
                logger.warning(f"Bakanlık portal tarama uyarısı ({inst_name}): {exc}")

        return jobs


class OsymMerkeziAtamaScraper(BaseScraper):
    """ÖSYM Başkanlığı aktif KPSS / EKPSS / merkezi yerleştirme tercih duyurularını tarar."""

    OSYM_HIRING_HINTS = ("tercih", "yerleştirme", "yerlestirme", "atama", "tercih kılavuz", "yerleştirme kılavuz")

    def __init__(self):
        super().__init__(source_name="ÖSYM Merkezi Atama", timeout=(6, 10), max_retries=1)

    def fetch_jobs(self) -> List[ScrapedJob]:
        jobs: List[ScrapedJob] = []
        url = "https://www.osym.gov.tr/"
        now = datetime.utcnow()
        try:
            resp = self.session.get(url, timeout=self.timeout)
            if resp.status_code != 200:
                return jobs
            soup = BeautifulSoup(resp.text, "html.parser")
            seen = set()
            for a in soup.find_all("a", href=True):
                txt = clean_scraped_text(a.get_text(" ", strip=True))
                if len(txt) < 24 or len(txt) > 240:
                    continue
                low = txt.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")
                if not any(kw in low for kw in self.OSYM_HIRING_HINTS):
                    continue
                if any(bad in low for bad in RESULT_EXCLUDE_KEYWORDS):
                    continue
                if low in seen:
                    continue
                seen.add(low)

                href = (a.get("href") or "").strip()
                full_url = href if href.startswith("http") else f"https://www.osym.gov.tr/{href.lstrip('/')}"
                if not self.is_official_source(full_url):
                    full_url = url

                raw_content = f"ÖSYM Merkezi Atama & Tercih Duyurusu: {txt}\nKaynak: {full_url}"
                from core.quota_validator import extract_verified_quota
                quota_info = extract_verified_quota(txt, raw_content)

                jobs.append(ScrapedJob(
                    title=txt[:280],
                    source_name=self.source_name,
                    source_url=full_url,
                    institution="ÖSYM Başkanlığı",
                    position="Merkezi Yerleştirme / Tercih Kılavuzu",
                    total_positions=quota_info["quota"],
                    raw_content=raw_content,
                    publish_date=now,
                    application_start_date=None,
                    application_end_date=None,
                    is_verified=True,
                    dates_verified=False,
                ))
                if len(jobs) >= 8:
                    break
        except Exception as exc:
            logger.warning(f"ÖSYM Merkezi Atama tarama uyarısı: {exc}")
        return jobs
