import time
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from loguru import logger

from scrapers.manager import ScraperManager
from ai.processor import AIProcessor
from publishers.manager import PublisherManager
from core.database import get_db, get_system_setting, set_system_setting
from core.models import JobAnnouncement, JobStatus
from config.settings import settings


AUTOPILOT_PACE_PRESETS = {
    "SMART_PEAK": {
        "name": "🔥 Türkiye Pik Saatleri Modu (09:00, 13:00, 19:00, 21:30 - Maksimum Keşfet & Kaydetme)",
        "short_name": "Pik Saatler (Günde 4 İlan)",
        "desc": "Yalnızca Türkiye'de KPSS ve memur adaylarının en aktif olduğu 4 altın pik penceresinde paylaşır. Spam riski sıfırdır, algoritma puanını zirveye çıkarır.",
        "interval_seconds": 3600,
    },
    "1_PER_HOUR": {
        "name": "Saatte 1 Paylaşım (Anti-Spam / En Güvenli)",
        "short_name": "Saatte 1 İlan",
        "desc": "Her 60 dakikada 1 ilan yayınlar. Sosyal medya algoritmaları için ideal ve risksizdir.",
        "interval_seconds": 3600,
    },
    "3_PER_2HOURS": {
        "name": "2 Saatte 3 Paylaşım (Dengeli Akış)",
        "short_name": "2 Saatte 3 İlan",
        "desc": "Her 40 dakikada 1 ilan yayınlar (2 saatte 3 ilan). Yüksek etkileşim sağlar.",
        "interval_seconds": 2400,
    },
    "5_PER_2HOURS": {
        "name": "2 Saatte 5 Paylaşım (Hızlı İlan Akışı)",
        "short_name": "2 Saatte 5 İlan",
        "desc": "Her 24 dakikada 1 ilan yayınlar (2 saatte 5 ilan). Yoğun ilan dönemleri için uygundur.",
        "interval_seconds": 1440,
    },
    "2_PER_HOUR": {
        "name": "Saatte 2 Paylaşım (30 dk ara)",
        "short_name": "Saatte 2 İlan",
        "desc": "Her 30 dakikada 1 ilan yayınlar.",
        "interval_seconds": 1800,
    },
    "1_PER_2HOURS": {
        "name": "2 Saatte 1 Paylaşım (Sakin Akış - 120 dk ara)",
        "short_name": "2 Saatte 1 İlan",
        "desc": "Her 2 saatte 1 ilan yayınlar.",
        "interval_seconds": 7200,
    },
    "TEST_FAST": {
        "name": "Hızlı Test Modu (3 dk ara)",
        "short_name": "Test (3 dk)",
        "desc": "Sistemi ve kanalları hızlıca test etmek için her 3 dakikada bir paylaşır.",
        "interval_seconds": 180,
    },
}


class BackgroundScheduler:
    """
    Kamu Personel Rehberi - Arka Plan Otomasyon ve Tarayıcı Servisi.
    Belirlenen aralıklarla resmi kaynakları otomatik tarar,
    yeni gelen ilanları AI ile zenginleştirir.
    
    OTOPİLOT ÖZELLİĞİ:
    Eğer 'MANUAL_APPROVAL_REQUIRED' ayarı kapalıysa (False),
    resmi (.gov.tr) kaynaklardan doğrulanmış ve daha önce paylaşılmamış
    tüm ilanlar otomatik olarak görselleri ve PDF kılavuzlarıyla kanallara dağıtılır.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        # Python process-level global singleton (Streamlit reloadlarına karşı tam bağışıklık)
        import sys
        if hasattr(sys, "_kamu_background_scheduler") and sys._kamu_background_scheduler is not None:
            return sys._kamu_background_scheduler

        with cls._lock:
            if cls._instance is None:
                cls._instance = super(BackgroundScheduler, cls).__new__(cls)
                cls._instance._initialized = False
                sys._kamu_background_scheduler = cls._instance
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.is_running = False
        self.interval_minutes = 30
        self.last_run_time: Optional[datetime] = None
        self.last_autopilot_publish_time: Optional[datetime] = None
        self.last_kpss_quiz_time: Optional[datetime] = None
        self.last_website_sync_time: Optional[datetime] = None
        self.last_result: Dict[str, Any] = {}
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._autopilot_lock = threading.Lock()

    def run_autopilot_publish(self, limit: int = 1) -> int:
        """
        Manuel onay kapalıyken güvenilir kaynaklı ve
        daha önce paylaşılmamış ilanları otomatik olarak kanallara yayınlar.
        
        KRİTİK GÜVENLİK (Anti-Spam & Mükerrer Koruması):
        1. Thread lock (_autopilot_lock) ile UI thread ve worker thread'in aynı anda
           çalışması engellenir; mükerrer gönderim riski %100 sıfırlanır.
        2. İlanlar atomik olarak kilitlenir.
        """
        if not self._autopilot_lock.acquire(blocking=False):
            logger.info("[OTOPİLOT] Başka bir yayın işlemi halen yürütülüyor, çakışmayı önlemek için bu çağrı atlandı.")
            return 0
        try:
            return self._execute_autopilot_publish(limit=limit)
        finally:
            self._autopilot_lock.release()

    def _execute_autopilot_publish(self, limit: int = 1) -> int:
        import os as _os
        if _os.getenv("ENABLE_LEGACY_STREAMLIT", "").strip().lower() != "true":
            logger.warning("[OTOPİLOT KİLİDİ] Eski Streamlit otopilotu güvenlik politikasıyla kalıcı olarak kapalıdır.")
            return 0
        if get_system_setting("SOCIAL_AUTOPILOT_EMERGENCY_STOP", "false") == "true":
            logger.warning("[ACİL DURDURMA] Kill Switch aktif — eski otopilot iptal edildi.")
            return 0

        published_count = 0
        job_ids = []

        # 1. ADIM: Yayınlanacak ilanları bul ve ATOMIK olarak kilitle
        with get_db() as db:
            now = datetime.now()
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            from sqlalchemy import or_
            target_jobs = db.query(JobAnnouncement).filter(
                JobAnnouncement.is_verified == True,
                JobAnnouncement.status != JobStatus.PUBLISHED,
                JobAnnouncement.status != JobStatus.REJECTED,
                JobAnnouncement.status != JobStatus.FAILED,
                JobAnnouncement.published_at.is_(None),
                or_(
                    JobAnnouncement.application_end_date.is_(None),
                    JobAnnouncement.application_end_date >= today_start
                )
            ).order_by(JobAnnouncement.id.asc()).limit(limit).all()

            # KRİTİK: İlanları şu anda kilitle — published_at'ı set et ki tekrar seçilmesin
            for j in target_jobs:
                j.published_at = now  # Atomik kilit: bu ilan artık tekrar seçilemez
                job_ids.append(j.id)
            # Bu commit published_at'ı hemen yazar — scheduler tekrar döndüğünde bu ilanlar filtrelenir
            # get_db() context manager otomatik commit yapar

        if not job_ids:
            return 0

        logger.info(f"[OTOPİLOT] {len(job_ids)} adet doğrulanmış ilan kilitlendi ve yayına hazırlanıyor...")

        import importlib
        import publishers.manager as pub_mod
        try:
            importlib.reload(pub_mod)
        except Exception:
            pass
        publisher = pub_mod.PublisherManager()

        import ai.processor as ai_mod
        try:
            importlib.reload(ai_mod)
        except Exception:
            pass
        ai_processor = ai_mod.AIProcessor()

        for j_id in job_ids:
            try:
                # 1. AI ile zenginleştir (eğer henüz metin yoksa)
                with get_db() as db:
                    job = db.query(JobAnnouncement).filter(JobAnnouncement.id == j_id).first()
                    if job and not job.social_post_text:
                        ai_processor.process_job(job.id)

                # 2. Seçili aktif kanallarda yayınla
                raw_ap = get_system_setting("AUTOPILOT_CHANNELS", "TELEGRAM,INSTAGRAM,FACEBOOK")
                configured_channels = [c.strip().upper() for c in raw_ap.split(",") if c.strip()]

                target_channels = []
                if "TELEGRAM" in configured_channels:
                    target_channels.append("TELEGRAM")
                if "INSTAGRAM" in configured_channels and bool(getattr(publisher.instagram, "access_token", None) and getattr(publisher.instagram, "account_id", None)):
                    target_channels.append("INSTAGRAM")
                if "FACEBOOK" in configured_channels and bool(getattr(publisher.facebook, "raw_token", None) and getattr(publisher.facebook, "page_id", None)):
                    target_channels.append("FACEBOOK")
                if "WHATSAPP" in configured_channels and publisher.whatsapp.is_logged_in():
                    target_channels.append("WHATSAPP")

                if not target_channels:
                    target_channels = ["TELEGRAM"]

                default_theme = get_system_setting("DEFAULT_CARD_THEME", "OFFICIAL_NAVY")
                logger.info(f"[OTOPİLOT] İlan #{j_id} şu kanallara dağıtılıyor: {target_channels} (Tema: {default_theme})")
                results = publisher.publish_job(j_id, channels=target_channels, theme=default_theme)
                
                any_success = any(succ for succ, _ in results.values())
                if any_success:
                    published_count += 1
                    logger.info(f"[OTOPİLOT] İlan #{j_id} başarıyla otomatik yayınlandı: {results}")
                else:
                    # Hiçbir kanalda başarılı olmadıysa FAILED yap ama published_at kalır (tekrar seçilmesin)
                    with get_db() as db:
                        fail_job = db.query(JobAnnouncement).filter(JobAnnouncement.id == j_id).first()
                        if fail_job:
                            fail_job.status = JobStatus.FAILED
                            fail_job.admin_notes = f"[Otopilot Başarısız] Tüm kanallar hata verdi: {results}"
                    logger.warning(f"[OTOPİLOT] İlan #{j_id} yayınlanamadı, FAILED olarak işaretlendi: {results}")
            except Exception as ex:
                logger.error(f"[OTOPİLOT] İlan #{j_id} işleme hatası: {ex}")
                # Hata durumunda da FAILED yap ki sonsuz döngüye girmesin
                try:
                    with get_db() as db:
                        fail_job = db.query(JobAnnouncement).filter(JobAnnouncement.id == j_id).first()
                        if fail_job:
                            fail_job.status = JobStatus.FAILED
                            fail_job.admin_notes = f"[Otopilot Exception] {str(ex)[:200]}"
                except Exception:
                    pass

        return published_count

    def sync_missing_channels(self, limit: int = 5) -> Dict[str, Any]:
        """
        Daha önce Telegram'a gitmiş ancak Instagram veya Facebook'a ulaştırılamamış
        son yayınlanan ilanları tespit eder ve eksik kanalları tamamlar.
        """
        raw_ap = get_system_setting("AUTOPILOT_CHANNELS", "TELEGRAM,INSTAGRAM,FACEBOOK")
        configured_channels = [c.strip().upper() for c in raw_ap.split(",") if c.strip()]
        publisher = PublisherManager()
        default_theme = get_system_setting("DEFAULT_CARD_THEME", "OFFICIAL_NAVY")

        synced_count = 0
        details = []

        with get_db() as db:
            from sqlalchemy import or_
            now = datetime.now()
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            recent_published = db.query(JobAnnouncement).filter(
                JobAnnouncement.status == JobStatus.PUBLISHED,
                or_(
                    JobAnnouncement.application_end_date.is_(None),
                    JobAnnouncement.application_end_date >= today_start
                )
            ).order_by(JobAnnouncement.id.desc()).limit(20).all()

            target_jobs = []
            for j in recent_published:
                cur_pub = [c.strip().upper() for c in (j.published_channels or "").split(",") if c.strip()]
                missing = [c for c in configured_channels if c not in cur_pub]
                if missing:
                    target_jobs.append((j.id, missing))
                if len(target_jobs) >= limit:
                    break

        for j_id, missing in target_jobs:
            res = publisher.publish_missing_channels(j_id, target_channels=missing, theme=default_theme)
            any_succ = any(s for s, _ in res.values())
            if any_succ:
                synced_count += 1
            details.append({"job_id": j_id, "missing": missing, "results": res})

        return {"synced_count": synced_count, "details": details}

    def _worker(self):
        logger.info(f"Arka plan zamanlayıcı ve otopilot motoru başlatıldı. Tarama aralığı: {self.interval_minutes} dk.")
        now_init = datetime.now()
        last_scan_time = now_init  # Başlangıçta hemen loopa girmesin, interval_minutes süresini beklesin
        last_ig_comment_check = now_init

        while not self._stop_event.is_set():
            try:
                now = datetime.now()
                manual_mode = get_system_setting("MANUAL_APPROVAL_REQUIRED", "true") == "true"
                auto_scan = get_system_setting("AUTO_SCAN_ENABLED", "true") == "true"

                # 1. Periyodik Resmi Kaynak Taraması (Her interval_minutes dakikada bir)
                if auto_scan and (now - last_scan_time).total_seconds() >= self.interval_minutes * 60:
                    last_scan_time = now
                    self.last_run_time = now
                    logger.info("Resmi kaynak taraması çalışıyor...")
                    sm = ScraperManager()
                    scan_res = sm.run_all()
                    self.last_result = scan_res
                    # Yeni tarama bittiğinde web sitesini anında güncelle
                    try:
                        from scripts.export_website_data import sync_and_push
                        sync_and_push(auto_push=True)
                    except Exception as ws_err:
                        logger.warning(f"[WEB SİTESİ] Tarama sonrası web sitesi güncelleme uyarısı: {ws_err}")

                # 2. Otopilot Motoru (Sosyal Medya Stüdyosu v2.0 aktifse eski Streamlit otopilotu çift paylaşım yapmaz)
                v2_social_active = False
                try:
                    from sqlalchemy import text as _sqt
                    from core.database import engine as _eng
                    with _eng.connect() as _c:
                        _flag = _c.execute(_sqt("SELECT value FROM public.site_feature_flags WHERE key='social_studio'")).scalar()
                        if isinstance(_flag, dict) and _flag.get("enabled"):
                            v2_social_active = True
                except Exception:
                    pass

                if v2_social_active:
                    logger.debug("Yeni Sosyal Medya Stüdyosu v2.0 aktif olduğu için eski Streamlit otopilotu atlandı.")
                elif not manual_mode:
                    pace_key = get_system_setting("AUTOPILOT_PACE_PRESET", "1_PER_HOUR")
                    pace_cfg = AUTOPILOT_PACE_PRESETS.get(pace_key, AUTOPILOT_PACE_PRESETS["1_PER_HOUR"])
                    interval_sec = pace_cfg["interval_seconds"]

                    def _calc_elapsed(p_dt: datetime) -> float:
                        if not p_dt:
                            return 999999.0
                        n = datetime.now()
                        u = datetime.utcnow()
                        diff_l = (n - p_dt).total_seconds()
                        diff_u = (u - p_dt).total_seconds()
                        if 0 <= diff_u < diff_l and (diff_l - diff_u) >= 7000:
                            return max(0.0, diff_u)
                        return max(0.0, diff_l)

                    if pace_key == "SMART_PEAK":
                        # Türkiye yerel saati pik pencereleri:
                        # Sabah (08:30-10:00), Öğle (12:30-14:00), Akşam (18:30-20:00), Gece (21:00-23:00)
                        h_m = now.hour + now.minute / 60.0
                        in_peak = (8.5 <= h_m <= 10.0) or (12.5 <= h_m <= 14.0) or (18.5 <= h_m <= 20.0) or (21.0 <= h_m <= 23.0)
                        if self.last_autopilot_publish_time is None:
                            should_publish = in_peak
                        else:
                            elapsed = _calc_elapsed(self.last_autopilot_publish_time)
                            should_publish = in_peak and (elapsed >= 3600)
                    else:
                        if self.last_autopilot_publish_time is None:
                            should_publish = True
                        else:
                            elapsed = _calc_elapsed(self.last_autopilot_publish_time)
                            should_publish = elapsed >= interval_sec

                    if should_publish:
                        pub_count = self.run_autopilot_publish(limit=1)
                        if pub_count > 0:
                            # Sadece ilan gerçekten yayınlandıysa tempoyu başlat ve DB'ye yaz
                            self.last_autopilot_publish_time = now
                            try:
                                set_system_setting("LAST_AUTOPILOT_PUBLISH_TIME", now.isoformat())
                            except Exception:
                                pass
                            logger.info(f"[OTOPİLOT] 1 ilan başarıyla paylaşıldı. Belirlenen tempo ({pace_cfg['name']}) devrede.")
                        else:
                            # Havuzda uygun ilan kalmadıysa süreyi kilitleme; yeni ilan gelirse 30 sn sonra hemen denesin
                            self.last_autopilot_publish_time = now - timedelta(seconds=max(0, interval_sec - 30))

                # 3. Instagram Canlı Yorum ve DM Yanıtlayıcı (Her 60 saniyede bir yeni yorumları tara)
                if (now - last_ig_comment_check).total_seconds() >= 60:
                    last_ig_comment_check = now
                    try:
                        from modules.instagram_growth import InstagramGrowthManager
                        ig_mgr = InstagramGrowthManager()
                        ig_mgr.process_live_comments(limit_media=10)
                    except Exception as ige:
                        logger.debug(f"Otomatik Instagram yorum işleme hatası: {ige}")

                # 4. Otomatik KPSS Quiz Otopilotu (Kullanıcı panelden açıkça açmadıkça KESİNLİKLE KAPALIDIR)
                is_quiz_on = get_system_setting("AUTO_KPSS_QUIZ_ENABLED", "false").strip().lower() == "true"
                if is_quiz_on:
                    target_daily = int(get_system_setting("AUTO_KPSS_QUIZ_DAILY_TARGET", "10"))
                    default_interval = round(15.0 / max(1, target_daily), 2)
                    interval_hours = float(get_system_setting("AUTO_KPSS_QUIZ_INTERVAL_HOURS", str(default_interval)))
                    if self.last_kpss_quiz_time is None:
                        self.last_kpss_quiz_time = now  # İlk başlangıçta hemen tetiklenmesin, sürenin dolmasını beklesin
                    elif (now - self.last_kpss_quiz_time).total_seconds() >= interval_hours * 3600:
                        # Türkiye saatiyle 08:30 - 23:30 saatleri arasında gönder
                        if 8 <= now.hour <= 23:
                            self.last_kpss_quiz_time = now
                            try:
                                from modules.kpss_quiz_engine import KPSSQuizEngine
                                q_eng = KPSSQuizEngine()
                                succ, q_msg, q_item, card_path = q_eng.publish_automated_quiz(post_to_instagram=True)
                                if succ:
                                    logger.info(f"[OTOPİLOT QUIZ] Otomatik KPSS sorusu eşzamanlı yayınlandı: {q_msg}")
                                else:
                                    logger.warning(f"[OTOPİLOT QUIZ] Soru gönderilemedi: {q_msg}")
                            except Exception as q_err:
                                logger.error(f"[OTOPİLOT QUIZ] Otopilot soru hatası: {q_err}")

                # 5. Otomatik Web Sitesi Canlı İlan Senkronizasyonu (Her 2 saatte bir ve her taramadan sonra)
                sync_hours = float(get_system_setting("WEBSITE_SYNC_INTERVAL_HOURS", "2"))
                if self.last_website_sync_time is None or (now - self.last_website_sync_time).total_seconds() >= sync_hours * 3600:
                    self.last_website_sync_time = now
                    try:
                        from scripts.export_website_data import sync_and_push
                        sync_and_push(auto_push=True)
                        logger.info("[WEB SİTESİ] Güncel veritabanı ilanları siteye ve GitHub'a otomatik aktarıldı.")
                    except Exception as ws_err:
                        logger.warning(f"[WEB SİTESİ] Senkronizasyon uyarısı: {ws_err}")

            except Exception as e:
                logger.error(f"Zamanlayıcı / Otopilot döngü hatası: {e}")

            # 5 saniyelik hafif bekleme (kullanıcı ayar değiştirdiğinde anında tepki verir)
            if self._stop_event.wait(timeout=5):
                break

        logger.info("Arka plan zamanlayıcı durduruldu.")

    def get_autopilot_status(self) -> Dict[str, Any]:
        """Otopilotun güncel durumunu, seçili temposunu ve sonraki paylaşım geri sayımını döndürür."""
        pace_key = get_system_setting("AUTOPILOT_PACE_PRESET", "1_PER_HOUR")
        pace_cfg = AUTOPILOT_PACE_PRESETS.get(pace_key, AUTOPILOT_PACE_PRESETS["1_PER_HOUR"])
        interval_sec = pace_cfg["interval_seconds"]

        now = datetime.now()
        last_pub = self.last_autopilot_publish_time
        
        # 1. RAM'de yoksa veritabanından kalıcı zaman damgasını çek (Streamlit Cloud oturumları için kritik)
        if last_pub is None:
            raw_last = get_system_setting("LAST_AUTOPILOT_PUBLISH_TIME", "")
            if raw_last:
                try:
                    last_pub = datetime.fromisoformat(raw_last)
                except Exception:
                    pass

        # 2. Hala yoksa veritabanında son yayınlanan gerçek ilanın published_at tarihini al
        if last_pub is None:
            try:
                with get_db() as db:
                    latest_job = db.query(JobAnnouncement).filter(
                        JobAnnouncement.published_at.isnot(None),
                        JobAnnouncement.status == JobStatus.PUBLISHED
                    ).order_by(JobAnnouncement.published_at.desc()).first()
                    if latest_job and latest_job.published_at:
                        last_pub = latest_job.published_at
            except Exception:
                pass

        # 3. Havuzda bekleyen yayınlanabilir ilan sayısını kontrol et
        pool_count = 0
        try:
            with get_db() as db:
                today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                from sqlalchemy import or_
                pool_count = db.query(JobAnnouncement).filter(
                    JobAnnouncement.is_verified == True,
                    JobAnnouncement.status != JobStatus.PUBLISHED,
                    JobAnnouncement.status != JobStatus.REJECTED,
                    JobAnnouncement.status != JobStatus.FAILED,
                    JobAnnouncement.published_at.is_(None),
                    or_(
                        JobAnnouncement.application_end_date.is_(None),
                        JobAnnouncement.application_end_date >= today_start
                    )
                ).count()
        except Exception:
            pass

        if last_pub is not None:
            self.last_autopilot_publish_time = last_pub
            n = datetime.now()
            u = datetime.utcnow()
            diff_l = (n - last_pub).total_seconds()
            diff_u = (u - last_pub).total_seconds()
            if 0 <= diff_u < diff_l and (diff_l - diff_u) >= 7000:
                elapsed = max(0.0, diff_u)
            else:
                elapsed = max(0.0, diff_l)
            remaining = max(0, int(interval_sec - elapsed))
        else:
            remaining = interval_sec

        rem_min = remaining // 60
        rem_sec = remaining % 60

        if pool_count == 0:
            countdown_str = "Kuyruk Boş (Yeni Resmi İlan Bekleniyor)"
        elif remaining == 0:
            countdown_str = "Sıradaki ilan yayına alınıyor..."
        else:
            countdown_str = f"{rem_min} dk {rem_sec} sn" if rem_min > 0 else f"{rem_sec} sn"

        return {
            "pace_key": pace_key,
            "pace_name": pace_cfg["name"],
            "pace_short": pace_cfg["short_name"],
            "pace_desc": pace_cfg["desc"],
            "interval_seconds": interval_sec,
            "remaining_seconds": remaining,
            "countdown_str": countdown_str,
            "pool_count": pool_count,
            "last_publish_time": last_pub,
        }

    def trigger_autopilot_now(self, limit: int = 5) -> int:
        """Kullanıcı butona bastığında veya ayar değiştiğinde anında otopilot yayını yapar."""
        if not self.is_running:
            self.start()
        return self.run_autopilot_publish(limit=limit)

    def start(self, interval_minutes: int = 30) -> bool:
        """Zamanlayıcıyı başlatır."""
        if self.is_running and self._thread and self._thread.is_alive():
            return False

        self.interval_minutes = interval_minutes
        self._stop_event.clear()

        # Askıda kalmış veya geçmiş hata sebebiyle FAILED olup süresi dolmamış ilanları otopilot havuzuna kurtar
        try:
            with get_db() as db:
                from sqlalchemy import or_
                today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                
                # Hiçbir kanalda yayınlanmamış ama published_at kilitli kalmış veya FAILED düşmüş güncel ilanlar
                recoverable_jobs = db.query(JobAnnouncement).filter(
                    JobAnnouncement.status != JobStatus.PUBLISHED,
                    JobAnnouncement.status != JobStatus.REJECTED,
                    JobAnnouncement.published_channels.is_(None),
                    or_(
                        JobAnnouncement.application_end_date.is_(None),
                        JobAnnouncement.application_end_date >= today_start
                    )
                ).all()

                fixed_cnt = 0
                for rj in recoverable_jobs:
                    changed = False
                    if rj.published_at is not None:
                        rj.published_at = None
                        changed = True
                    if rj.status == JobStatus.FAILED:
                        rj.status = JobStatus.PENDING_APPROVAL
                        rj.admin_notes = "[Otopilot Kurtarma] Askıdan kurtarılarak yeniden kuyruğa alındı."
                        changed = True
                    if changed:
                        fixed_cnt += 1

                if fixed_cnt > 0:
                    logger.info(f"[OTOPİLOT KURTARMA] {fixed_cnt} adet askıda/hatada kalmış güncel ilan otopilot kuyruğuna geri kazandırıldı.")
        except Exception as cl_err:
            logger.debug(f"Askıda kalan ilan temizleme kontrolü uyarısı: {cl_err}")

        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()
        self.is_running = True
        set_system_setting("AUTO_SCAN_ENABLED", "true")
        logger.info("Arka plan otopilot servisi başlatıldı.")
        return True

    def stop(self) -> bool:
        """Zamanlayıcıyı güvenle durdurur."""
        if not self.is_running:
            return False

        self._stop_event.set()
        self.is_running = False
        set_system_setting("AUTO_SCAN_ENABLED", "false")
        return True

    def get_status(self) -> Dict[str, Any]:
        """Panel için zamanlayıcı durum raporunu döner."""
        return {
            "is_running": self.is_running,
            "interval_minutes": self.interval_minutes,
            "last_run_time": self.last_run_time,
            "last_result": self.last_result
        }


# Global Tekil Zamanlayıcı Nesnesi
scheduler = BackgroundScheduler()
