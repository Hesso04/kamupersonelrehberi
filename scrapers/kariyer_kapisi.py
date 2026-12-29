from typing import List
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
import requests
from loguru import logger

from .base import BaseScraper, ScrapedJob, clean_scraped_text, extract_institution_from_title


class KariyerKapisiScraper(BaseScraper):
    """
    Cumhurbaşkanlığı İnsan Kaynakları Ofisi - Kariyer Kapısı
    Kamu İşe Alım İlanları Kazıyıcısı.
    
    Yalnızca resmi ve doğrulanmış kamu ilanlarını çeker.
    Dışarıdan başvurulamaz kurum içi 'Görevde Yükselme' ilanlarını eler.
    """

    RSS_ENDPOINT = "https://kariyerkapisi.gov.tr/RSS/RssLinkiAl.t3kh3062ko.js"

    def __init__(self):
        super().__init__(source_name="Kariyer Kapısı (CBİKO)", timeout=15)

    def fetch_jobs(self) -> List[ScrapedJob]:
        jobs: List[ScrapedJob] = []

        try:
            r = self.session.get(self.RSS_ENDPOINT, timeout=self.timeout, verify=False)
            if r.status_code != 200:
                logger.warning(f"Kariyer Kapısı yanıt kodu ({r.status_code})")
                return jobs

            soup = BeautifulSoup(r.content, "xml")
            items = soup.find_all("item")
            logger.info(f"Kariyer Kapısı üzerinden toplam {len(items)} adet ham kayıt okundu.")

            api_consecutive_failures = 0
            api_circuit_open = False

            for it in items:
                raw_title = clean_scraped_text(it.find("title").text) if it.find("title") else ""
                link = clean_scraped_text(it.find("link").text) if it.find("link") else ""
                desc = clean_scraped_text(it.find("description").text) if it.find("description") else ""
                pub_date_str = clean_scraped_text(it.find("pubDate").text) if it.find("pubDate") else ""
                category = clean_scraped_text(it.find("category").text) if it.find("category") else ""

                if not raw_title or not link:
                    continue

                # Kurum içi 'Görevde Yükselme ve Unvan Değişikliği' ilanlarını ele (Adayları yanıltmamak için)
                cat_low = category.replace("İ", "i").replace("I", "ı").lower()
                if "görevde yükselme" in cat_low or "unvan değişikliği" in cat_low:
                    continue

                # Kurum ve pozisyon ayrıştırma (genellikle "KURUM ADI - KADRO DETAYI" şeklinde)
                institution = extract_institution_from_title(raw_title)
                position = raw_title
                if " - " in raw_title:
                    parts = raw_title.split(" - ", 1)
                    head_inst = clean_scraped_text(parts[0])
                    if head_inst:
                        institution = extract_institution_from_title(head_inst, fallback=head_inst)
                    position = clean_scraped_text(parts[1]) or raw_title

                pub_date = None
                if pub_date_str:
                    try:
                        parsed_dt = parsedate_to_datetime(pub_date_str)
                        if parsed_dt.tzinfo is not None:
                            parsed_dt = parsed_dt.astimezone(timezone.utc).replace(tzinfo=None)
                        pub_date = parsed_dt
                    except Exception:
                        pass

                raw_content = (
                    f"Kurum: {institution}\n"
                    f"Başlık: {raw_title}\n"
                    f"Açıklama: {desc}\n"
                    f"Kategori: {category}\n"
                    f"Resmi Bağlantı: {link}\n"
                    f"Portal: Kariyer Kapısı (CBİKO)"
                )

                from core.quota_validator import extract_verified_quota
                quota_info = extract_verified_quota(raw_title, raw_content)

                calc_pub_date = pub_date or datetime.utcnow()
                app_start_dt = None
                app_end_dt = None
                dates_verified = False

                # Kariyer Kapısı önizleme API'sinden gerçek başvuru tarihlerini dene (circuit breaker korumalı)
                if not api_circuit_open:
                    try:
                        import re as _re
                        m_guid = _re.search(r"[?&]i=([0-9a-fA-F-]+)", link)
                        if m_guid:
                            ar = requests.post(
                                "https://api.kariyerkapisi.gov.tr/api/ilan/GetIlanPreviewPublic",
                                json={"ilanGuid": m_guid.group(1)},
                                headers={
                                    "Accept": "application/json, text/plain, */*",
                                    "Origin": "https://kariyerkapisi.gov.tr",
                                    "Referer": "https://kariyerkapisi.gov.tr/",
                                    "User-Agent": self.session.headers.get("User-Agent", "Mozilla/5.0"),
                                },
                                verify=False,
                                timeout=(3, 5),
                            )
                            if ar.status_code == 200 and ar.text.strip():
                                api_consecutive_failures = 0
                                d_api = ar.json()
                                if isinstance(d_api, dict):
                                    for sk in ("basvuruBaslangicTarihi", "ilanBaslangicTarihi"):
                                        sv = d_api.get(sk)
                                        if sv:
                                            app_start_dt = datetime.fromisoformat(str(sv).replace("Z", "+00:00")).replace(tzinfo=None)
                                            break
                                    for ek in ("basvuruBitisTarihi", "ilanBitisTarihi"):
                                        ev = d_api.get(ek)
                                        if ev:
                                            app_end_dt = datetime.fromisoformat(str(ev).replace("Z", "+00:00")).replace(tzinfo=None)
                                            break
                                    if app_end_dt and (not app_start_dt or app_end_dt >= app_start_dt):
                                        dates_verified = True
                            else:
                                api_consecutive_failures += 1
                    except Exception:
                        api_consecutive_failures += 1

                    if api_consecutive_failures >= 3 and not api_circuit_open:
                        api_circuit_open = True
                        logger.warning(
                            "Kariyer Kapısı önizleme API'si erişilemez (3 ardışık hata); kalan ilanlarda hızlı moda geçildi."
                        )

                job = ScrapedJob(
                    title=raw_title[:340],
                    source_name=self.source_name,
                    source_url=link,
                    institution=institution[:240],
                    position=position[:290],
                    total_positions=quota_info["quota"],
                    official_doc_url=link,
                    raw_content=raw_content,
                    publish_date=calc_pub_date,
                    application_start_date=app_start_dt,
                    application_end_date=app_end_dt,
                    is_verified=True,
                    dates_verified=dates_verified,
                )
                jobs.append(job)

            logger.info(f"Kariyer Kapısı üzerinden {len(jobs)} adet aday başvurusuna açık kamu ilanı filtrelendi.")

        except Exception as e:
            logger.error(f"Kariyer Kapısı kazıma hatası: {e}")

        return jobs
