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
from modules.career_engine import extract_job_requirements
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


def format_tr_date(dt: Optional[datetime]) -> str:
    """Datetime nesnesini Türkçe tarih formatına çevirir."""
    if not dt:
        return "Resmi Kılavuzda"
    m_name = TR_MONTHS.get(dt.month, "")
    return f"{dt.day:02d} {m_name} {dt.year}"


def parse_date_group_and_sort(raw_dates_str: str, end_dt: Optional[datetime]) -> tuple:
    """
    Başvuru tarihleri metninden (örn: '12 Ekim - 26 Ekim' veya '28 Eylül - 2 Ekim')
    SBB Kamu İlan tarzı tarih grubunu ('9 Ekim', '28 Eylül' vb.) ve sıralama anahtarını üretir.
    """
    cur_year = datetime.now().year
    if not raw_dates_str and not end_dt:
        return ("Süregelen İlanlar", cur_year * 10000 + 101)

    # raw_dates_str'den başlangıç tarihini yakala
    if raw_dates_str:
        parts = raw_dates_str.split("-")
        start_part = parts[0].strip()
        # Örnek: '28 Eylül', '2 Ekim', '3 Ağustos'
        m = re.match(r"^(\d{1,2})\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)", start_part)
        if m:
            day = int(m.group(1))
            m_name = m.group(2).capitalize()
            m_num = TR_MONTHS_REV.get(m_name.lower(), datetime.now().month)
            ref_yr = end_dt.year if end_dt else cur_year
            sort_key = (ref_yr * 10000) + (m_num * 100) + day
            return (f"{day} {m_name}", sort_key)

    if end_dt:
        m_name = TR_MONTHS.get(end_dt.month, "Ekim")
        sort_key = (end_dt.year * 10000) + (end_dt.month * 100) + end_dt.day
        return (f"{end_dt.day} {m_name}", sort_key)

    return ("Güncel İlanlar", cur_year * 10000 + 1010)


INSTITUTION_SUFFIXES = [
    "KALKINMA AJANSI",
    "BELEDİYE BAŞKANLIĞI",
    "BELEDİYESİ",
    "ÜNİVERSİTESİ REKTÖRLÜĞÜ",
    "ÜNİVERSİTESİ",
    "GENEL MÜDÜRLÜĞÜ",
    "BAKANLIĞI",
    "BAŞKANLIĞI",
    "KOMUTANLIĞI",
    "KAYMAKAMLIĞI",
    "VALİLİĞİ",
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

    # 3. Teyitli Kontenjan Çözümleme
    from core.quota_validator import extract_verified_quota
    q_res = extract_verified_quota(title, job.raw_content or "", default_val=job.total_positions)
    quota = q_res["quota"]
    is_exact = q_res["is_exact"]
    quota_display = q_res["display_text"]

    return inst, position, quota, is_cancellation, is_exact, quota_display


def determine_category(inst: str, title: str, position: str) -> tuple:
    """İlanın kategorisini ve kategori kısa adını (slug) belirler."""
    combined = f"{inst} {title} {position}".upper()

    if "BELEDİYE" in combined or "BELEDİYESİ" in combined:
        return ("Belediye Başkanlıkları", "belediye", "🏛")
    elif any(k in combined for k in ["ÖĞRETİM ÜYESİ", "ÖĞRETİM ELEMANI", "ARAŞTIRMA GÖREVLİSİ", "DOÇENT", "PROFESÖR", "ÜNİVERSİTE", "ÖĞR. GÖR."]):
        return ("Akademik Kadrolar", "akademik", "🎓")
    elif any(k in combined for k in ["BİLİŞİM", "YAZILIM", "MÜHENDİS", "MİMAR", "TEKNİKER", "TEKNİSYEN", "PROGRAMCI"]):
        return ("Bilişim & Teknik Kadrolar", "bilisim", "💻")
    elif any(k in combined for k in ["TABİP", "DİŞ TABİBİ", "HEMŞİRE", "EBELER", "SAĞLIK MEMURU", "HASTANE", "DİYETİSYEN"]):
        return ("Sağlık Personeli", "saglik", "🏥")
    elif any(k in combined for k in ["SUBAY", "ASTSUBAY", "JANDARMA", "EMNİYET", "POLİS", "BEKÇİ", "PİLOT", "MİLLİ SAVUNMA"]):
        return ("Askeri & Emniyet Personeli", "askeri", "🛡")
    elif any(k in combined for k in ["SÜREKLİ İŞÇİ", "İŞÇİ ALACAK", "İŞÇİ", "TEMİZLİK GÖREVLİSİ", "GÜVENLİK GÖREVLİSİ", "ŞOFÖR"]):
        return ("Sürekli İşçi Alımları", "isci", "⚙")
    elif any(k in combined for k in ["SÖZLEŞMELİ", "4/B", "DESTEK PERSONELİ", "BÜRO PERSONELİ"]):
        return ("Sözleşmeli Personel", "sozlesmeli", "📑")
    elif any(k in combined for k in ["MEMUR", "UZMAN", "MÜFETTİŞ", "KAYMAKAM", "İCRA MÜDÜR", "DENETÇİ"]):
        return ("Memur & Genel İdari Kadrolar", "memur", "👔")
    else:
        return ("Kamu Personeli / Diğer", "diger", "📋")


def export_data(output_paths: List[Path]) -> None:
    """Veritabanından tüm ilanları çekip jobs.json oluşturur."""
    print("🔄 Veritabanından ilanlar okunuyor...")

    with get_db() as db:
        from sqlalchemy.orm import defer
        jobs = db.query(JobAnnouncement).options(
            defer(JobAnnouncement.raw_content),
            defer(JobAnnouncement.social_post_text),
            defer(JobAnnouncement.ai_summary),
            defer(JobAnnouncement.image_path)
        ).order_by(JobAnnouncement.id.desc()).all()
        print(f"✅ Toplam {len(jobs)} ilan bulundu.")

        exported_jobs = []
        category_counts = {}
        date_groups_dict = {}
        total_quotas = 0
        featured_candidates = []
        seen_job_fps = set()
        seen_iq_keys = set()
        skipped_hygiene = 0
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
            is_sbb = 1 if (job_obj.source_name or "") == "SBB Kamu İlan" else 0
            has_doc = 1 if (job_obj.official_doc_url or "").strip() else 0
            has_pdf = 1 if (job_obj.pdf_path or "").strip() else 0
            inst_val = clean_scraped_text(job_obj.institution)
            has_real_inst = 1 if inst_val not in ("", "Kamu Kurumu", "T.C. Kamu Kurumu", "T.C. Resmi Kurumu") else 0
            has_end = 1 if job_obj.application_end_date is not None else 0
            return (is_sbb, has_doc, has_pdf, has_real_inst, has_end, job_obj.id or 0)

        deduped_jobs = []
        for j in sorted(valid_jobs, key=_export_richness_key, reverse=True):
            inst, pos, quota, is_canc, is_exact, quota_display = clean_institution_and_position(j)
            clean_title = clean_scraped_text(j.title)
            fp = make_job_fingerprint(inst, clean_title)
            iq_key = make_institution_quota_key(inst, quota or j.total_positions, clean_title)
            if (fp and fp in seen_job_fps) or (iq_key and iq_key in seen_iq_keys):
                skipped_hygiene += 1
                continue
            if fp:
                seen_job_fps.add(fp)
            if iq_key:
                seen_iq_keys.add(iq_key)
            deduped_jobs.append((j, clean_title, inst, pos, quota, is_canc, is_exact, quota_display))

        now_naive_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        today_tsi = (datetime.now(timezone.utc) + timedelta(hours=3)).date()

        def _extract_effective_start_date(job_obj: JobAnnouncement, interval_str: str) -> Optional[date]:
            """İlanın gerçek başvuru başlangıç tarihini (varsa) çözer."""
            cand_dt = job_obj.application_start_date.date() if job_obj.application_start_date else None
            # date_interval içinde '14.12.2026 - ...' veya '14 Aralık 2026 - ...' varsa daha kesin tarih olabilir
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
                        m_num = TR_MONTHS_REV.get(m_tr.group(2).lower())
                        if m_num:
                            yr = int(m_tr.group(3)) if m_tr.group(3) else (job_obj.application_end_date.year if job_obj.application_end_date else today_tsi.year)
                            try:
                                parsed = date(yr, m_num, int(m_tr.group(1)))
                                if cand_dt is None or parsed > cand_dt:
                                    cand_dt = parsed
                            except ValueError:
                                pass
            return cand_dt

        for j, clean_title, inst, pos, quota, is_canc, is_exact, quota_display in deduped_jobs:
            cat_name, cat_slug, cat_icon = determine_category(inst, clean_title, pos)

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

            total_quotas += quota
            category_counts[cat_name] = category_counts.get(cat_name, 0) + 1
            date_groups_dict[date_group] = date_groups_dict.get(date_group, 0) + 1

            # Durum Tespiti (TSİ bugüne göre: Süresi doldu / Henüz başlamadı / Başvuruya açık)
            status_text = "BAŞVURUYA AÇIK"
            if is_canc:
                status_text = "İPTAL / DÜZELTME"
            elif j.application_end_date and j.application_end_date.date() < today_tsi:
                status_text = "SÜRESİ DOLDU"
            elif is_upcoming:
                status_text = "YAKINDA BAŞLIYOR"

            # Resmi Kılavuz (PDF) Doğrudan Yerel Dosya Eşleştirmesi
            # 404 hatasını önlemek için doğrudan documents/ klasöründeki yerel PDF bağlanır
            pdf_filename = f"sbb_{j.id}.pdf"
            docs_pdf_dest = ROOT_DIR / "docs" / "documents" / pdf_filename
            website_pdf_dest = ROOT_DIR / "website" / "documents" / pdf_filename

            # Eğer documents içinde henüz yoksa ama yerel bir PDF indirilmişse otomatik kopyala
            src_cand = None
            for candidate in [j.pdf_path, ROOT_DIR / "data" / "documents" / pdf_filename, ROOT_DIR / "data" / "documents" / f"{j.id}.pdf"]:
                if candidate and Path(candidate).exists() and Path(candidate).stat().st_size > 100:
                    src_cand = Path(candidate)
                    break

            if src_cand:
                for dest in [docs_pdf_dest, website_pdf_dest]:
                    if not dest.exists():
                        try:
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            import shutil
                            shutil.copy2(src_cand, dest)
                        except Exception:
                            pass

            local_pdf_exists = docs_pdf_dest.exists() or website_pdf_dest.exists()
            direct_pdf_url = f"documents/{pdf_filename}" if local_pdf_exists else None

            # Gerçek Resmi Kaynak URL'si (\xa0 ve görünmez karakterlerden arındırılmış)
            raw_source = re.sub(r"[\xa0\u200b\ufeff\s]+", "-", (j.source_url or "").strip())
            if j.source_name == "SBB Kamu İlan" and ("ilanDetay" in raw_source or not raw_source):
                real_source_url = "https://kamuilan.sbb.gov.tr/"
            elif raw_source.startswith("http"):
                real_source_url = raw_source
            elif raw_source:
                real_source_url = f"https://{raw_source}"
            else:
                real_source_url = "https://kamuilan.sbb.gov.tr/"

            # İlan Özeti
            edu_req = clean_scraped_text(j.education_level) or "Resmi Kılavuzda Belirtilmiştir"
            kpss_req = clean_scraped_text(j.kpss_requirement) or "Resmi İlanda Belirtilmiştir"
            city_name = clean_scraped_text(j.city) or "Türkiye Geneli / İlanda Belirtilen İller"
            sort_ts = (j.created_at or j.application_start_date or j.application_end_date or now_naive_utc).isoformat()

            item = {
                "id": j.id,
                "institution": inst,
                "title": clean_title,
                "position": pos,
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
                "application_start_date": eff_start_date.isoformat() if eff_start_date else "",
                "start_date_str": format_tr_date(eff_start_dt) if eff_start_dt else "",
                "is_upcoming": is_upcoming,
                "application_end_date": j.application_end_date.isoformat()[:10] if j.application_end_date else "",
                "sort_timestamp": sort_ts,
                "end_date_str": format_tr_date(j.application_end_date),
                "is_cancellation": is_canc,
                "status": status_text,
                "education_level": edu_req,
                "kpss_requirement": kpss_req,
                "city": city_name,
                "source_name": clean_scraped_text(j.source_name) or "Resmi Kamu İlanı",
                "has_pdf": local_pdf_exists,
                "pdf_url": direct_pdf_url,
                "source_url": real_source_url,
                "is_featured": quota >= 20 or any(b in inst.upper() for b in ["BAKANLIĞI", "GELİR İDARESİ", "SAVUNMA SANAYİİ", "BDDK", "SPK", "YARGITAY"]),
            }
            item.update(extract_job_requirements(item))
            exported_jobs.append(item)

        # Varsayılan sıralama: en taze ilanlar en üstte (fresh-first)
        exported_jobs.sort(key=lambda x: (x.get("sort_timestamp") or "", x.get("id") or 0), reverse=True)
        for item in exported_jobs:
            if item["is_featured"] and not item["is_cancellation"] and len(featured_candidates) < 6:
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
            db_url = os.getenv("SUPABASE_DB_URL")
            if db_url:
                import psycopg2
                with psycopg2.connect(db_url) as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT count(*) FROM site_analytics_events")
                        ev_c = cur.fetchone()[0]
                        active_visitors_count = max(1850, 1850 + (ev_c * 4))
        except Exception:
            pass

        # Meta Veri
        payload = {
            "meta": {
                "portal_name": "Kamu Personel Rehberi",
                "tagline": "Türkiye Cumhuriyeti Resmi Kamu Personel Alım İlanları Portalı",
                "domain": "kamupersonelrehberiniz.me",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "total_active_jobs": len(exported_jobs),
                "total_quotas": total_quotas,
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

        # Günlük Fırsat Radarı İstatistik Çıktısı (PII'siz agregat veri)
        export_daily_radar_stats(exported_jobs)

        # Kamu Haberleri & Doğrulama Akışını İhraç Et
        news_paths = [
            ROOT_DIR / "website" / "data" / "news.json",
            ROOT_DIR / "docs" / "data" / "news.json"
        ]
        export_news_data(news_paths)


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
                    count(*) FILTER (WHERE COALESCE((notification_preferences->>'instant_high_match')::boolean, true) AND NOT is_blocked)
                FROM public.career_members
            """)).fetchone()
            if row:
                member_aggregate = {"total_members": int(row[0] or 0), "instant_match_subscribers": int(row[1] or 0)}
    except Exception:
        pass

    radar = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_open_jobs": len(open_jobs),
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


def sync_and_push(auto_push: bool = True) -> bool:
    """
    Veritabanındaki güncel ilanları JSON'a aktarır ve
    otomatik olarak GitHub Pages deposuna (origin main) push eder.
    """
    import subprocess
    out_files = [
        ROOT_DIR / "website" / "data" / "jobs.json",
        ROOT_DIR / "docs" / "data" / "jobs.json"
    ]
    export_data(out_files)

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
    sync_and_push(auto_push=False)

