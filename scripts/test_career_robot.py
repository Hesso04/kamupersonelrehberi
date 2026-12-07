"""
Kamu Atama ve Kariyer Rehber Robotu — Uçtan Uca Otomatik Doğrulama Paketi
==========================================================================
1. ÖSYM kod eşleme doğruluğu (serbest metin -> kod)
2. 2 yıllık KPSS geçerlilik denetimi
3. ÖSYM üst öğrenim kısıtı & öğrenci alt düzey kuralı
4. 4 farklı aday profiliyle aktif ilan + geçmiş atama + Kıl Payı Fırsat testleri
5. JS motoru / HTML / CSS / JSON bütünlük ve gizli anahtar sızıntısı kontrolü
6. PostgreSQL SaaS tabloları ve RLS doğrulaması
"""

import base64
import hashlib
import hmac
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import text
from core.database import engine
from modules.career_engine import (
    evaluate_kpss_validity,
    evaluate_profile_matches,
    map_text_to_osym_codes,
)
from modules.career_knowledge_base import HISTORICAL_PLACEMENTS, OSYM_CODES
from modules.content_hygiene import validate_job_record, validate_news_record
from modules.payment_webhook import verify_paytr_hash, verify_shopier_signature


def main() -> None:
    print("=== 1. BİLGİ TABANI & JSON KONTROLÜ ===")
    assert len(OSYM_CODES) >= 95, f"En az 95 ÖSYM kodu bekleniyordu, bulunan: {len(OSYM_CODES)}"
    assert len(HISTORICAL_PLACEMENTS) >= 90, f"En az 90 geçmiş atama bekleniyordu, bulunan: {len(HISTORICAL_PLACEMENTS)}"

    for d in ["website/data", "docs/data"]:
        oc = json.loads((ROOT_DIR / d / "osym_codes.json").read_text(encoding="utf-8"))
        hp = json.loads((ROOT_DIR / d / "historical_placements.json").read_text(encoding="utf-8"))
        assert len(oc["codes"]) == len(OSYM_CODES)
        assert len(hp["placements"]) == len(HISTORICAL_PLACEMENTS)

    jobs_doc = json.loads((ROOT_DIR / "docs/data/jobs.json").read_text(encoding="utf-8"))
    jobs_list = jobs_doc.get("jobs", [])
    assert len(jobs_list) > 0, "jobs.json boş!"
    enriched_cnt = sum(1 for j in jobs_list if "inferred_education" in j)
    assert enriched_cnt == len(jobs_list), f"Zenginleştirme eksik: {enriched_cnt}/{len(jobs_list)}"
    print(f"✅ Bilgi tabanı tamam: {len(OSYM_CODES)} ÖSYM kodu, {len(HISTORICAL_PLACEMENTS)} geçmiş atama, {enriched_cnt} zenginleştirilmiş ilan.")

    print("\n=== 2. ÖSYM KOD EŞLEME & KPSS GEÇERLİLİK TESTLERİ ===")
    eng_codes = map_text_to_osym_codes("Bilgisayar Mühendisliği", "lisans", "mezuniyet")
    assert "4531" in eng_codes and "4001" in eng_codes, f"Beklenen 4531+4001, çıkan: {eng_codes}"

    cert_codes = map_text_to_osym_codes("MEB bilgisayar işletmenliği ve B sınıfı ehliyet", category="sertifika")
    assert "6225" in cert_codes and "6519" in cert_codes, f"Beklenen 6225+6519, çıkan: {cert_codes}"

    valid_res = evaluate_kpss_validity((date.today() - timedelta(days=120)).isoformat())
    expired_res = evaluate_kpss_validity((date.today() - timedelta(days=800)).isoformat())
    assert valid_res["is_valid"] is True and valid_res["status"] == "valid"
    assert expired_res["is_valid"] is False and expired_res["status"] == "expired"
    print("✅ ÖSYM kod eşleme ve 2 yıllık KPSS geçerlilik mantığı doğrulandı.")

    print("\n=== 3. 4 FARKLI ADAY PROFİLİYLE EŞLEŞTİRME & KIL PAYI TESTİ ===")
    recent_date = (date.today() - timedelta(days=180)).isoformat()

    # Profil A: Yüksek Puanlı Lisans Mühendis (4531 -> 6225 resmi bilişim muafiyeti otomatik çalışmalı!)
    prof_a = {
        "education_level": "lisans",
        "graduation_status": "mezun",
        "department_text": "Bilgisayar Mühendisliği",
        "kpss_scores": {"P3": 87.5},
        "kpss_exam_date": recent_date,
        "yds_score": 72,
        "cert_osym_codes": [],
        "birth_year": 1998,
        "preferred_cities": ["Ankara", "İstanbul"],
    }
    res_a = evaluate_profile_matches(prof_a, jobs_list, HISTORICAL_PLACEMENTS)
    assert res_a["effective_education"] == "lisans"
    assert all(
        h["education_level"] == "lisans" or h["score_type"] == "KPSS_SIZ"
        for h in res_a["historical_matches"]
    ), "Üst öğrenim kısıtı ihlali!"
    assert not any(h["score_type"] in ("P93", "P94") for h in res_a["historical_matches"]), "P93/P94 sızıntısı!"
    assert not any("6225" in nm.get("missing_certs", []) for nm in res_a["near_misses"]), "4531 Bilgisayar Mühendisi 6225'ten muaf olmalı!"

    # Profil A2: Bilişim dışı Lisans (İşletme, 6225 yok -> VHKİ'ler kıl payı kaçmalı, 6225 eklenince açılmalı)
    prof_a_iibf = dict(prof_a, department_text="İşletme", has_6225_transcript_exemption=False)
    res_iibf = evaluate_profile_matches(prof_a_iibf, jobs_list, HISTORICAL_PLACEMENTS)
    assert any("6225" in nm.get("missing_certs", []) for nm in res_iibf["near_misses"]), "6225 kıl payı fırsatı yakalanamadı!"
    nm_before = len(res_iibf["near_misses"])
    prof_iibf_with_cert = dict(prof_a_iibf, cert_osym_codes=["6225"])
    res_iibf2 = evaluate_profile_matches(prof_iibf_with_cert, jobs_list, HISTORICAL_PLACEMENTS)
    assert len(res_iibf2["historical_matches"]) > len(res_iibf["historical_matches"])
    assert len(res_iibf2["near_misses"]) < nm_before

    # Profil B: Sınırda Ön Lisans (6225 & 6217 yok)
    prof_b = {
        "education_level": "onlisans",
        "graduation_status": "mezun",
        "department_text": "Büro Yönetimi",
        "kpss_scores": {"P93": 78.5},
        "kpss_exam_date": recent_date,
        "cert_osym_codes": [],
        "birth_year": 1997,
        "preferred_cities": ["Türkiye Geneli"],
    }
    res_b = evaluate_profile_matches(prof_b, jobs_list, HISTORICAL_PLACEMENTS)
    assert len(res_b["near_misses"]) > 0 and len(res_b["cert_impact_summary"]) > 0
    assert len(res_b["roadmap"]["steps_30d"]) >= 2

    # Profil C: KPSS'siz Lise Adayı
    prof_c = {
        "education_level": "ortaogretim",
        "graduation_status": "mezun",
        "department_text": "Lise",
        "kpss_scores": {},
        "kpss_exam_date": "",
        "cert_osym_codes": [],
        "birth_year": 1995,
    }
    res_c = evaluate_profile_matches(prof_c, jobs_list, HISTORICAL_PLACEMENTS)
    assert any(h["score_type"] == "KPSS_SIZ" for h in res_c["historical_matches"]), "KPSS'siz kura kadroları bulunamadı!"

    # Profil D: Lisans Öğrencisi -> Önceki MYO yoksa ortaöğretim (P94), varsa ön lisans (P93)
    prof_d = {
        "education_level": "lisans",
        "graduation_status": "ogrenci",
        "department_text": "İşletme",
        "kpss_scores": {"P94": 80.2, "P93": 80.2},
        "kpss_exam_date": recent_date,
        "cert_osym_codes": ["6519"],
    }
    res_d = evaluate_profile_matches(prof_d, jobs_list, HISTORICAL_PLACEMENTS)
    assert res_d["effective_education"] == "ortaogretim" and res_d["education_note"] is not None
    res_d_myo = evaluate_profile_matches(dict(prof_d, has_prior_onlisans=True), jobs_list, HISTORICAL_PLACEMENTS)
    assert res_d_myo["effective_education"] == "onlisans" and res_d_myo["education_note"] is not None
    print("✅ 4 aday profili, üst öğrenim kuralı, kıl payı geçişi ve yol haritası doğrulandı.")

    print("\n=== 4. POSTGRESQL RLS, SAAS GÜVENLİK & SİTE PARİTE KONTROLÜ ===")
    with engine.connect() as conn:
        tbls = conn.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename IN ("
            "'candidate_profiles','osym_qualification_codes','historical_placements',"
            "'career_members','admin_users','payment_events','match_feedback','social_publish_queue')"
        )).fetchall()
        assert len(tbls) == 8, f"Eksik DB tablosu (8 bekleniyordu): {tbls}"
        rls = conn.execute(text(
            "SELECT count(*) FROM pg_policies WHERE schemaname = 'public' AND tablename = 'candidate_profiles'"
        )).scalar()
        assert rls >= 4, f"candidate_profiles RLS politikaları eksik: {rls}"

        cm_pol = conn.execute(text(
            "SELECT count(*) FROM pg_policies WHERE schemaname = 'public' AND tablename = 'career_members'"
        )).scalar()
        assert cm_pol == 0, f"career_members üzerinde açık anon politikası kalmış: {cm_pol}"

        sq_pol = conn.execute(text(
            "SELECT count(*) FROM pg_policies WHERE schemaname = 'public' AND tablename = 'social_publish_queue'"
        )).scalar()
        assert sq_pol == 0, f"social_publish_queue üzerinde açık anon politikası kalmış: {sq_pol}"

        sys_pol = conn.execute(text(
            "SELECT count(*) FROM pg_policies WHERE schemaname = 'public' AND tablename = 'system_settings'"
        )).scalar()
        assert sys_pol == 0, f"system_settings üzerinde açık anon politikası kalmış: {sys_pol}"

        sens_grants = conn.execute(text(
            "SELECT count(*) FROM information_schema.role_table_grants "
            "WHERE table_schema = 'public' "
            "AND table_name IN ('system_settings','admin_users','career_members','payment_events','social_publish_queue','candidate_shortlist','match_feedback') "
            "AND grantee IN ('anon','authenticated','PUBLIC')"
        )).scalar()
        assert sens_grants == 0, f"Hassas tablolarda doğrudan anon/authenticated GRANT kalmış: {sens_grants}"

        flag_rows = conn.execute(text("SELECT row_to_json(s) FROM public.site_feature_flags s")).scalars().all()
        robot_flags = [r for r in flag_rows if isinstance(r, dict) and "career_robot" in r.values()]
        assert robot_flags, "site_feature_flags içinde career_robot kaydı bulunamadı!"
        rf_str = json.dumps(robot_flags[0], ensure_ascii=False)
        for key_name in ("is_enabled", "enabled", "paywall_enabled"):
            def _find_vals(obj, k):
                found = []
                if isinstance(obj, dict):
                    if k in obj:
                        found.append(obj[k])
                    for v in obj.values():
                        found.extend(_find_vals(v, k))
                return found
            for val in _find_vals(robot_flags[0], key_name):
                assert val is False, f"career_robot.{key_name} False olmalı, bulunan: {val} ({rf_str})"

    # Canlı Supabase PostgREST güvenlik doğrulaması (anon okuma/yazma ve sahte Patron token reddi)
    supa_url = (os.getenv("SUPABASE_URL") or "https://lxffirosgbrfptnbjvdg.supabase.co").rstrip("/")
    supa_key = os.getenv("SUPABASE_KEY") or "sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9"

    def _http_req(method: str, path: str, body: dict | None = None) -> tuple[int, str]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            f"{supa_url}{path}",
            data=data,
            method=method,
            headers={
                "apikey": supa_key,
                "Authorization": f"Bearer {supa_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, resp.read().decode("utf-8", errors="ignore")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8", errors="ignore")

    st_get, body_get = _http_req("GET", "/rest/v1/career_members?select=firebase_uid")
    assert st_get in (401, 403) or (st_get == 200 and body_get.strip() == "[]"), f"Anon career_members sızıntısı: HTTP {st_get} {body_get[:120]}"

    st_post, body_post = _http_req("POST", "/rest/v1/site_feature_flags", {"key": "hack_test", "value": {"enabled": True}})
    assert st_post in (401, 403), f"Anon site_feature_flags yazma engeli beklenen 401/403 yerine: {st_post} {body_post[:120]}"

    st_rpc, body_rpc = _http_req("POST", "/rest/v1/rpc/rpc_patron_list_members", {"p_id_token": "fake.jwt.token", "p_admin_uid": "fake"})
    assert st_rpc >= 400, f"Sahte Patron RPC token reddedilmedi: HTTP {st_rpc} {body_rpc[:120]}"

    sq_get, sq_body = _http_req("GET", "/rest/v1/social_publish_queue?select=id")
    assert sq_get in (401, 403) or (sq_get == 200 and sq_body.strip() == "[]"), f"Anon social_publish_queue sızıntısı: HTTP {sq_get} {sq_body[:120]}"

    sq_rpc, sq_rbody = _http_req("POST", "/rest/v1/rpc/rpc_patron_social_list", {"p_id_token": "fake.jwt.token", "p_admin_uid": "fake"})
    assert sq_rpc >= 400, f"Sahte Social Patron RPC reddedilmedi: HTTP {sq_rpc} {sq_rbody[:120]}"

    sy_get, sy_body = _http_req("GET", "/rest/v1/system_settings?select=key")
    assert sy_get in (401, 403), f"Anon system_settings doğrudan 401/403 ile reddedilmeli: HTTP {sy_get} {sy_body[:120]}"

    sy_rpc, _ = _http_req("POST", "/rest/v1/rpc/rpc_patron_settings_status", {"p_id_token": "fake.jwt.token", "p_admin_uid": "fake"})
    assert sy_rpc >= 400, f"Sahte settings RPC reddedilmedi: HTTP {sy_rpc}"

    mj_rpc, _ = _http_req("POST", "/rest/v1/rpc/rpc_patron_add_manual_job", {"p_id_token": "fake.jwt.token", "p_admin_uid": "fake", "p_job": {}})
    assert mj_rpc >= 400, f"Sahte manual job RPC reddedilmedi: HTTP {mj_rpc}"

    # v2.1 Güvenlik Regresyonları: rpc_public_get_career_robot_flag, social_studio gizliliği, candidate_shortlist & webhook kilidi
    rf_rpc, rf_body = _http_req("POST", "/rest/v1/rpc/rpc_public_get_career_robot_flag", {})
    assert rf_rpc == 200 and '"enabled"' in rf_body, f"rpc_public_get_career_robot_flag HTTP 200 dönmeli: {rf_rpc} {rf_body[:120]}"

    ff_get, ff_body = _http_req("GET", "/rest/v1/site_feature_flags?select=key")
    assert ff_get == 200 and "social_studio" not in ff_body, f"site_feature_flags social_studio sızdırıyor: {ff_body[:160]}"

    sl_get, _ = _http_req("GET", "/rest/v1/candidate_shortlist?select=id")
    assert sl_get in (401, 403), f"Anon candidate_shortlist 401/403 dönmeli: HTTP {sl_get}"

    wh_rpc, _ = _http_req("POST", "/rest/v1/rpc/rpc_apply_payment_webhook", {})
    assert wh_rpc in (401, 403, 404), f"Anon rpc_apply_payment_webhook 401/403/404 dönmeli: HTTP {wh_rpc}"
    print("✅ PostgreSQL RLS & Supabase anon/RPC güvenlik kontrolleri geçti")

    # Ödeme webhook imza testleri
    shopier_payload = '{"order_id":"SPR-101","status":"success"}'
    shopier_secret = "test_shopier_secret"
    shopier_sig = hmac.new(shopier_secret.encode("utf-8"), shopier_payload.encode("utf-8"), hashlib.sha256).hexdigest()
    assert verify_shopier_signature(shopier_payload, shopier_sig, shopier_secret) is True
    assert verify_shopier_signature(shopier_payload, "invalid_sig", shopier_secret) is False

    paytr_hash = base64.b64encode(
        hmac.new(b"test_key", b"OID123test_saltsuccess19900", hashlib.sha256).digest()
    ).decode("utf-8")
    assert verify_paytr_hash("OID123", "success", "19900", "test_salt", "test_key", paytr_hash) is True
    assert verify_paytr_hash("OID123", "success", "19900", "test_salt", "test_key", "bad_hash") is False
    print("✅ Ödeme webhook (Shopier & PayTR) imza testleri geçti")

    # İçerik Hijyeni Kalkanı birim testleri (sahte/eski/protokol reddi)
    ok_fake, _ = validate_job_record(
        title="Sağlık Bakanlığı 38 bin personel alımı",
        institution="Sağlık Bakanlığı",
        source_url="Cumhurbaşkanı Resmi Açıklama",
    )
    assert ok_fake is False, "Geçersiz URL'li sahte ilan reddedilmeli!"
    ok_old, _ = validate_job_record(
        title="Örnek Bakanlık Memur Alımı",
        institution="X Bakanlığı",
        source_url="https://kamuilan.sbb.gov.tr/ilan/1",
        end_date=date.today() - timedelta(days=20),
    )
    assert ok_old is False, "Süresi 20 gün geçmiş ilan reddedilmeli!"
    ok_proto, _ = validate_news_record(
        title="BAKAN TEKİN, SIFIR ATIK VAKFINI ZİYARET ETTİ",
        source_url="https://www.meb.gov.tr/haber/1",
    )
    assert ok_proto is False, "Türkçe İ harfli protokol/ziyaret haberi reddedilmeli!"
    ok_real_news, _ = validate_news_record(
        title="2026-KPSS Din Hizmetleri Alan Bilgisi (DHBT) Sınavı Sonuçları Açıklandı",
        source_url="https://www.osym.gov.tr/TR,123/duyuru.html",
    )
    assert ok_real_news is True, "Geçerli ÖSYM KPSS sınav sonucu haberi kabul edilmeli!"
    ok_memurlar_news, _ = validate_news_record(
        title="2026 KPSS memur atama kontenjan dağılımı resmi duyurusu yayımlandı",
        source_url="https://www.memurlar.net/haber/12345/detay.html",
    )
    assert ok_memurlar_news is True, "Geçerli memurlar.net haberi haber filtresinden geçebilmeli!"
    ok_memurlar_job, _ = validate_job_record(
        title="X Bakanlığı Sözleşmeli Personel Alım İlanı",
        institution="X Bakanlığı",
        source_url="https://www.memurlar.net/ilan/12345",
    )
    assert ok_memurlar_job is False, "Haber portalı URL'si ilan olarak kabul edilmemeli!"
    from scrapers.manager import ScraperManager
    assert len(ScraperManager().scrapers) == 8, "ScraperManager 8 resmi kaynak içermeli!"
    print("✅ İçerik hijyeni + 8 resmi ilan kaynağı kontrolleri geçti")

    # Daily Opportunity Radar & Gizlilik Politikası içerik kontrolü
    radar_raw = (ROOT_DIR / "docs/data/daily_radar_stats.json").read_text(encoding="utf-8")
    assert "@" not in radar_raw and "firebase_uid" not in radar_raw, "daily_radar_stats.json içinde PII sızıntısı!"
    radar_obj = json.loads(radar_raw)
    assert radar_obj.get("total_open_jobs", 0) > 0, f"daily_radar_stats total_open_jobs boş: {radar_obj}"
    assert "score_band_distribution" in radar_obj, "daily_radar_stats.json içinde score_band_distribution eksik!"

    priv_html = (ROOT_DIR / "docs/gizlilik-politikasi/index.html").read_text(encoding="utf-8")
    for required_phrase in ["Firebase Authentication", "Shopier / PayTR", "Hesabımı ve Verilerimi Kalıcı Olarak Sil"]:
        assert required_phrase in priv_html, f"Gizlilik politikasında beklenen ifade eksik: {required_phrase}"

    patron_cfg = json.loads((ROOT_DIR / "docs/data/patron_config.json").read_text(encoding="utf-8"))
    cr_cfg = patron_cfg.get("career_robot", {})
    assert cr_cfg.get("enabled") is False and cr_cfg.get("paywall_enabled") is False, f"patron_config career_robot bayrakları False olmalı: {patron_cfg}"

    for rel in [
        "kariyer-robotu/index.html",
        "assets/css/career-robot.css",
        "assets/js/career_engine.js",
        "assets/js/career_robot_app.js",
        "assets/js/firebase_client.js",
        "assets/js/career_entitlements.js",
        "assets/js/portal.js",
        "assets/js/social_studio_ui.js",
        "assets/js/app.js",
        "patron/index.html",
        "gizlilik-politikasi/index.html",
        "data/career_rules_v2.json",
        "data/daily_radar_stats.json",
        "data/institution_logos.json",
        "data/patron_config.json",
        "index.html",
        "sitemap.xml",
    ]:
        w = (ROOT_DIR / "website" / rel).read_text(encoding="utf-8")
        d = (ROOT_DIR / "docs" / rel).read_text(encoding="utf-8")
        assert w == d, f"Parite hatası: {rel}"

    # Kurum logosu kütüphanesi & 1080x1350 örnek görsel doğrulaması
    logos_obj = json.loads((ROOT_DIR / "docs/data/institution_logos.json").read_text(encoding="utf-8"))
    assert len(logos_obj.get("institutions", [])) >= 40, "En az 40 kurum logosu profili bekleniyordu!"
    from PIL import Image
    for smp in [
        "sample_1_kurumsal_gorselsiz.jpg",
        "sample_2_kurumsal_gorselli.jpg",
        "sample_3_coklu_kadro.jpg",
        "sample_4_son_dakika.jpg",
    ]:
        wp = ROOT_DIR / "website/assets/img/social_samples" / smp
        dp = ROOT_DIR / "docs/assets/img/social_samples" / smp
        assert wp.exists() and dp.exists() and wp.read_bytes() == dp.read_bytes(), f"Örnek görsel eksik/parite hatası: {smp}"
        with Image.open(dp) as im:
            assert im.size == (1080, 1350), f"Örnek görsel 1080x1350 olmalı ({smp}): {im.size}"
    import yaml
    yaml.safe_load((ROOT_DIR / ".github/workflows/social_studio_autopilot.yml").read_text(encoding="utf-8"))
    auto_wf = yaml.safe_load((ROOT_DIR / ".github/workflows/auto_sync_jobs.yml").read_text(encoding="utf-8"))
    wf_opts = auto_wf.get(True, auto_wf.get("on", {})).get("workflow_dispatch", {}).get("inputs", {}).get("mode", {}).get("options", [])
    assert "jobs_only" in wf_opts and "news_only" in wf_opts, f"auto_sync_jobs.yml içinde jobs_only/news_only eksik: {wf_opts}"
    print("✅ Sosyal Medya Stüdyosu (44 kurum logosu, 4x 1080x1350 örnek ve workflow YAML) doğrulandı")

    sm = (ROOT_DIR / "docs/sitemap.xml").read_text(encoding="utf-8")
    assert "https://kamupersonelrehberiniz.me/araclar/kpss-puan-hesaplama/" in sm, "Sitemap içinde /araclar/kpss-puan-hesaplama/ eksik!"
    from scripts.ssg_builder import is_career_robot_enabled, load_patron_config
    robot_enabled_live = bool(is_career_robot_enabled(load_patron_config()))
    if robot_enabled_live:
        assert "https://kamupersonelrehberiniz.me/kariyer-robotu/" in sm, "Robot aktifken sitemap içinde /kariyer-robotu/ eksik!"
    else:
        assert "https://kamupersonelrehberiniz.me/kariyer-robotu/" not in sm, "Robot pasifken /kariyer-robotu/ sitemap'te olmamalı!"

    secret_pat = re.compile(
        r"(postgresql://postgres\.[^:\s]+:[^@\s]+@|nvapi-[A-Za-z0-9_-]{10,}|sb_secret_[A-Za-z0-9_-]{10,}|gsk_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|"
        r"\b[0-9]{8,11}:AA[A-Za-z0-9_-]{30,}\b|EAA[A-Za-z0-9]{40,}|"
        + "Bedir"
        + "XaaN)"
    )
    tracked_files = subprocess.check_output(["git", "ls-files"], cwd=str(ROOT_DIR), text=True).splitlines()
    for rel_file in tracked_files:
        p = ROOT_DIR / rel_file
        if p.is_file() and p.suffix.lower() in {".html", ".js", ".css", ".json", ".py", ".yml", ".yaml", ".ts", ".sql", ".rules"}:
            assert not secret_pat.search(p.read_text(encoding="utf-8", errors="ignore")), f"Gizli anahtar/parola sızıntısı: {rel_file}"

    if shutil.which("node"):
        for js_rel in [
            "docs/assets/js/firebase_client.js",
            "docs/assets/js/career_entitlements.js",
            "docs/assets/js/calendar_export.js",
            "docs/assets/js/career_engine.js",
            "docs/assets/js/career_robot_app.js",
            "docs/assets/js/social_studio_ui.js",
            "docs/assets/js/app.js",
        ]:
            cp_chk = subprocess.run(["node", "-c", js_rel], cwd=str(ROOT_DIR), capture_output=True, text=True)
            assert cp_chk.returncode == 0, f"JS sözdizimi hatası ({js_rel}): {cp_chk.stderr}"

        node_test = """
        const eng = require('./docs/assets/js/career_engine.js');
        const fs = require('fs');
        const vm = require('vm');
        const codes = JSON.parse(fs.readFileSync('./docs/data/osym_codes.json','utf8')).codes;
        const hp = JSON.parse(fs.readFileSync('./docs/data/historical_placements.json','utf8')).placements;
        const jobs = JSON.parse(fs.readFileSync('./docs/data/jobs.json','utf8')).jobs;
        const res = eng.evaluateAll({
          education_level: 'lisans', graduation_status: 'mezun',
          department_text: 'Bilgisayar Mühendisliği',
          kpss_scores: { P3: 86.4 }, kpss_exam_date: new Date().toISOString().slice(0,10),
          cert_osym_codes: []
        }, jobs, hp, codes);
        if (!res.near_misses.length || !res.roadmap.steps_30d.length) process.exit(2);

        const ctx = { window: {}, Date, Number, Boolean, String, Math };
        ctx.window = ctx;
        vm.runInNewContext(fs.readFileSync('./docs/assets/js/career_entitlements.js', 'utf8'), ctx);
        const ent = ctx.KPREntitlements;
        const freeOff = ent.canAccess('near_miss_details', { plan_tier: 'free' }, { paywall_enabled: false });
        const freeOn = ent.canAccess('near_miss_details', { plan_tier: 'free' }, { paywall_enabled: true });
        const proOn = ent.canAccess('near_miss_details', { plan_tier: 'pro', plan_expires_at: new Date(Date.now() + 86400000).toISOString() }, { paywall_enabled: true });
        if (!freeOff.allowed || freeOn.allowed || !proOn.allowed) process.exit(3);

        console.log('Node JS engine + KPREntitlements OK -> active:', res.active_matches.length, 'near_miss:', res.near_misses.length);
        """
        cp = subprocess.run(["node", "-e", node_test], cwd=str(ROOT_DIR), capture_output=True, text=True)
        assert cp.returncode == 0, f"Node test başarısız: {cp.stderr}"
        print("✅", cp.stdout.strip())

    print("🎉 TÜM KONTROLLER VE E2E TESTLER BAŞARIYLA GEÇTİ!")


if __name__ == "__main__":
    main()
