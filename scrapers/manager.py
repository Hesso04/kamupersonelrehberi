import os
import re
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from core.database import get_db
from core.models import JobAnnouncement, JobStatus
from modules.content_hygiene import make_job_fingerprint, make_institution_quota_key, tr_lower
from scrapers.base import BaseScraper, ScrapedJob, clean_scraped_text
from scrapers.kamu_ilan_sbb import SBBKamuIlanScraper
from scrapers.resmi_gazete import ResmiGazeteScraper
from scrapers.ilan_gov_tr import IlanGovTrScraper
from scrapers.kariyer_kapisi import KariyerKapisiScraper
from scrapers.iskur_kamu import IskurKamuScraper
from scrapers.csb_yerel_yonetimler import CSBYerelYonetimlerScraper
from scrapers.ministry_portals import BakanlikPersonelScraper, OsymMerkeziAtamaScraper


class ScraperManager:
    """
    Tüm resmi kazıyıcıları yöneten, mükerrer kayıtları (deduplication)
    engelleyen ve veritabanı senkronizasyonunu sağlayan merkezi servis.
    Tüm kaynaklar resmi, yasal ve teyitli kamu alım portallarıdır.
    """

    def __init__(self, only_sources: Optional[List[str]] = None):
        all_scrapers: List[BaseScraper] = [
            SBBKamuIlanScraper(),
            ResmiGazeteScraper(),
            IlanGovTrScraper(),
            KariyerKapisiScraper(),
            IskurKamuScraper(),
            CSBYerelYonetimlerScraper(),
            BakanlikPersonelScraper(),
            OsymMerkeziAtamaScraper(),
        ]
        if only_sources:
            wanted = {s.strip() for s in only_sources if s and s.strip()}
            self.scrapers = [sc for sc in all_scrapers if sc.source_name in wanted]
        else:
            self.scrapers = all_scrapers

    def run_all(self, update_health_report: bool = True) -> Dict[str, Any]:
        """
        Tüm aktif (veya only_sources ile seçilen) resmi kazıyıcıları sırayla çalıştırır,
        yeni ilanları veritabanına ekler ve istenirse scraper_health.json raporunu kaydeder.
        """
        import json
        from pathlib import Path

        total_found = 0
        new_added = 0
        duplicates = 0
        errors = []
        source_stats = []

        logger.info("8 resmi kaynak tarama işlemi başlatıldı...")

        for scraper in self.scrapers:
            src_found = 0
            src_added = 0
            src_dups = 0
            src_err = ""
            try:
                logger.info(f"{scraper.source_name} taranıyor...")
                jobs = scraper.fetch_jobs()
                src_found = len(jobs)
                total_found += src_found

                with get_db() as db:
                    from sqlalchemy import or_
                    from sqlalchemy.orm import defer
                    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
                    active_candidates = db.query(JobAnnouncement).options(
                        defer(JobAnnouncement.raw_content),
                        defer(JobAnnouncement.social_post_text),
                        defer(JobAnnouncement.ai_summary),
                        defer(JobAnnouncement.image_path)
                    ).filter(
                        or_(
                            JobAnnouncement.application_end_date.is_(None),
                            JobAnnouncement.application_end_date >= today_start
                        )
                    ).all()

                    for job in jobs:
                        # 1. URL'nin resmi kurum alan adı olup olmadığını doğrula
                        if not scraper.is_official_source(job.source_url):
                            logger.warning(f"Resmi olmayan şüpheli kaynak atlandı: {job.source_url}")
                            continue

                        # 1b. Kalıcı İçerik Hijyeni Kalkanı (süresi geçmiş, sahte, çelişkili veya sonuç ilanı elenir)
                        from modules.content_hygiene import validate_job_record
                        hygiene_ok, hygiene_reason = validate_job_record(
                            title=job.title,
                            institution=job.institution,
                            source_url=job.source_url,
                            source_name=scraper.source_name,
                            start_date=getattr(job, "application_start_date", None) or getattr(job, "publish_date", None),
                            end_date=getattr(job, "application_end_date", None),
                            created_at=datetime.utcnow(),
                            max_expired_days=0,
                            max_undated_age_days=21,
                        )
                        if not hygiene_ok:
                            logger.info(f"🧹 [HİJYEN RED] '{(job.title or '')[:55]}' -> {hygiene_reason}")
                            continue

                        # 2. Mükerrer kontrolü: Çok Katmanlı Güçlü Deduplication
                        existing = None
                        if job.official_doc_url:
                            existing = db.query(JobAnnouncement).filter(JobAnnouncement.official_doc_url == job.official_doc_url).first()

                        if not existing:
                            existing = db.query(JobAnnouncement).filter(JobAnnouncement.title == job.title).first()

                        # Akıllı Parmak İzi & Kurum-Kontenjan Kontrolü (Kaynaklar arası mükerrerliği yakalar)
                        if not existing:
                            fp_new = make_job_fingerprint(job.institution, job.title)
                            iq_new = make_institution_quota_key(job.institution, job.total_positions, job.title)

                            for cand in active_candidates:
                                fp_cand = make_job_fingerprint(cand.institution, cand.title)
                                if fp_cand and fp_new and fp_cand == fp_new and len(fp_new) >= 8:
                                    existing = cand
                                    break
                                iq_cand = make_institution_quota_key(cand.institution, cand.total_positions, cand.title)
                                if iq_new and iq_cand and iq_new == iq_cand:
                                    existing = cand
                                    break
                                # Veya aynı kurum ve aynı pozisyon eşleşmesi
                                inst_new_low = tr_lower(job.institution)
                                inst_cand_low = tr_lower(cand.institution)
                                pos_new_low = tr_lower(job.position)
                                pos_cand_low = tr_lower(cand.position)
                                if (
                                    inst_new_low and inst_new_low not in ("kamu kurumu", "t.c. kamu kurumu") and
                                    inst_cand_low and inst_cand_low not in ("kamu kurumu", "t.c. kamu kurumu") and
                                    inst_cand_low.strip() == inst_new_low.strip() and
                                    pos_new_low and pos_cand_low and
                                    pos_cand_low.strip() == pos_new_low.strip()
                                ):
                                    existing = cand
                                    break

                        if existing:
                            duplicates += 1
                            src_dups += 1
                            continue

                        # 2b. Tarih doğrulanmadıysa resmi belgeyi (PDF / HTML) indirip deterministik olarak doğrula
                        pdf_path = job.pdf_path
                        start_dt = getattr(job, "application_start_date", None)
                        end_dt = getattr(job, "application_end_date", None)
                        if start_dt and getattr(start_dt, "tzinfo", None) is not None:
                            start_dt = start_dt.replace(tzinfo=None)
                        if end_dt and getattr(end_dt, "tzinfo", None) is not None:
                            end_dt = end_dt.replace(tzinfo=None)

                        if not getattr(job, "dates_verified", False):
                            try:
                                from modules.official_doc_verifier import enrich_scraped_job, parse_iso_date
                                enriched = enrich_scraped_job(job, scraper=scraper)
                                if enriched.get("pdf_path"):
                                    pdf_path = enriched["pdf_path"]
                                flg = enriched.get("flags") or {}
                                if flg.get("is_cancellation_or_correction") or flg.get("is_non_recruitment"):
                                    logger.info(f"🧹 [BELGE RED] '{(job.title or '')[:55]}' -> iptal/alım-dışı belge")
                                    continue
                                dt_info = enriched.get("dates") or {}
                                if dt_info.get("date_verified"):
                                    sd_v = parse_iso_date(dt_info.get("application_start_date"))
                                    ed_v = parse_iso_date(dt_info.get("application_end_date"))
                                    if sd_v:
                                        start_dt = datetime(sd_v.year, sd_v.month, sd_v.day)
                                    if ed_v:
                                        end_dt = datetime(ed_v.year, ed_v.month, ed_v.day)
                                        if ed_v < today_start.date():
                                            logger.info(f"🧹 [SÜRESİ DOLDU] '{(job.title or '')[:55]}' -> PDF bitiş: {ed_v.isoformat()}")
                                            continue
                            except Exception as enr_err:
                                logger.debug(f"Belge ön doğrulama uyarısı: {enr_err}")
                        elif not pdf_path and hasattr(scraper, "download_pdf") and job.official_doc_url:
                            try:
                                dl_path, _ = scraper.download_pdf(job.official_doc_url)
                                if dl_path:
                                    pdf_path = str(dl_path)
                            except Exception:
                                pass

                        # 3. Yeni ilanı veritabanına ekle (Onay Bekliyor statüsünde)
                        # KRİTİK: Doğrulanamayan tarihler için ASLA sabit +15 gün uydurulmaz (None bırakılır).
                        clean_title = clean_scraped_text(job.title)
                        clean_inst = clean_scraped_text(job.institution) or "Kamu Kurumu"
                        clean_pos = clean_scraped_text(job.position)

                        new_announcement = JobAnnouncement(
                            title=clean_title[:340],
                            institution=clean_inst[:240],
                            position=clean_pos[:290] if clean_pos else None,
                            total_positions=job.total_positions or 1,
                            source_name=job.source_name,
                            source_url=job.source_url,
                            official_doc_url=job.official_doc_url,
                            pdf_path=pdf_path,
                            is_verified=job.is_verified,
                            raw_content=job.raw_content,
                            application_start_date=start_dt,
                            application_end_date=end_dt,
                            status=JobStatus.PENDING_APPROVAL,
                            created_at=datetime.utcnow()
                        )
                        db.add(new_announcement)
                        active_candidates.append(new_announcement)
                        new_added += 1
                        src_added += 1

            except Exception as e:
                err_msg = f"{scraper.source_name} taramasında hata: {str(e)}"
                logger.error(err_msg)
                errors.append(err_msg)
                src_err = str(e)[:180]

            source_stats.append({
                "source_name": scraper.source_name,
                "status": "error" if src_err else ("empty" if src_found == 0 else "ok"),
                "found": src_found,
                "added": src_added,
                "duplicates": src_dups,
                "error": src_err or ("Kaynak 0 ilan döndürdü (IP kısıtı veya boş liste)" if src_found == 0 else ""),
            })

        if update_health_report:
            health_payload = {
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "total_sources": len(self.scrapers),
                "sources": source_stats,
            }
            root_dir = Path(__file__).resolve().parent.parent
            for rel_out in ["website/data/scraper_health.json", "docs/data/scraper_health.json"]:
                try:
                    p_out = root_dir / rel_out
                    p_out.parent.mkdir(parents=True, exist_ok=True)
                    p_out.write_text(json.dumps(health_payload, ensure_ascii=False, indent=2), encoding="utf-8")
                except Exception:
                    pass

        summary = {
            "total_found": total_found,
            "new_added": new_added,
            "duplicates": duplicates,
            "errors": errors,
            "source_stats": source_stats,
            "timestamp": datetime.utcnow()
        }
        logger.info(
            f"Tarama tamamlandı: {total_found} bulundu, "
            f"{new_added} yeni eklendi, {duplicates} mükerrer atlandı."
        )
        return summary


if __name__ == "__main__":
    mgr = ScraperManager()
    res = mgr.run_all()
    print(
        f"✅ 8 Resmi Kaynak Taraması Tamamlandı: "
        f"{res['total_found']} bulundu | {res['new_added']} yeni eklendi | "
        f"{res['duplicates']} mükerrer | {len(res['errors'])} kaynak uyarısı"
    )
    for st in res.get("source_stats", []):
        icon = "✅" if st["status"] == "ok" else "⚠️"
        print(f"   {icon} {st['source_name']}: bulundu={st['found']} yeni={st['added']} mukerrer={st['duplicates']} {st['error']}")
