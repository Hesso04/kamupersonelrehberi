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

import json
import re
import shutil
import subprocess
import sys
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

    # Profil A: Yüksek Puanlı Lisans Mühendis (6225 yok -> VHKİ'ler kıl payı kaçmalı)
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
    # Lisans mezunu KPSS'li alt öğrenim kadrosuna (P93/P94) uygun olmamalı (üst öğrenim kısıtı);
    # ancak "en az lise" KPSS'siz İŞKUR sürekli işçi kuralarına başvurabilir.
    assert all(
        h["education_level"] == "lisans" or h["score_type"] == "KPSS_SIZ"
        for h in res_a["historical_matches"]
    ), "Üst öğrenim kısıtı ihlali!"
    assert not any(h["score_type"] in ("P93", "P94") for h in res_a["historical_matches"]), "P93/P94 sızıntısı!"
    assert any("6225" in nm.get("missing_certs", []) for nm in res_a["near_misses"]), "6225 kıl payı fırsatı yakalanamadı!"

    # 6225 eklendiğinde VHKİ kıl payından çıkıp uygun kadroya dönüşmeli
    nm_before = len(res_a["near_misses"])
    prof_a_with_cert = dict(prof_a, cert_osym_codes=["6225"])
    res_a2 = evaluate_profile_matches(prof_a_with_cert, jobs_list, HISTORICAL_PLACEMENTS)
    assert len(res_a2["historical_matches"]) > len(res_a["historical_matches"])
    assert len(res_a2["near_misses"]) < nm_before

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

    # Profil D: Lisans Öğrencisi -> Ön Lisans/alt öğrenime yönelmeli
    prof_d = {
        "education_level": "lisans",
        "graduation_status": "ogrenci",
        "department_text": "İşletme",
        "kpss_scores": {"P93": 80.2},
        "kpss_exam_date": recent_date,
        "cert_osym_codes": ["6519"],
    }
    res_d = evaluate_profile_matches(prof_d, jobs_list, HISTORICAL_PLACEMENTS)
    assert res_d["effective_education"] == "onlisans" and res_d["education_note"] is not None
    print("✅ 4 aday profili, üst öğrenim kuralı, kıl payı geçişi ve yol haritası doğrulandı.")

    print("\n=== 4. POSTGRESQL RLS & SİTE PARİTE / GÜVENLİK KONTROLÜ ===")
    with engine.connect() as conn:
        tbls = conn.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename IN ('candidate_profiles','osym_qualification_codes','historical_placements')"
        )).fetchall()
        assert len(tbls) == 3, f"Eksik DB tablosu: {tbls}"
        rls = conn.execute(text(
            "SELECT count(*) FROM pg_policies WHERE schemaname = 'public' AND tablename = 'candidate_profiles'"
        )).scalar()
        assert rls >= 4, f"candidate_profiles RLS politikaları eksik: {rls}"

    for rel in [
        "kariyer-robotu/index.html",
        "assets/css/career-robot.css",
        "assets/js/career_engine.js",
        "assets/js/career_robot_app.js",
        "index.html",
        "sitemap.xml",
    ]:
        w = (ROOT_DIR / "website" / rel).read_text(encoding="utf-8")
        d = (ROOT_DIR / "docs" / rel).read_text(encoding="utf-8")
        assert w == d, f"Parite hatası: {rel}"

    sm = (ROOT_DIR / "docs/sitemap.xml").read_text(encoding="utf-8")
    assert "https://kamupersonelrehberiniz.me/kariyer-robotu/" in sm, "Sitemap içinde /kariyer-robotu/ eksik!"

    secret_pat = re.compile(r"(nvapi-[A-Za-z0-9_-]{10,}|sb_secret_[A-Za-z0-9_-]{10,}|BedirXaaN|ghp_[A-Za-z0-9]{20,})")
    for folder in ["website", "docs"]:
        for p in (ROOT_DIR / folder).rglob("*"):
            if p.is_file() and p.suffix in {".html", ".js", ".css", ".json"}:
                assert not secret_pat.search(p.read_text(encoding="utf-8", errors="ignore")), f"Sızıntı: {p}"

    if shutil.which("node"):
        node_test = """
        const eng = require('./docs/assets/js/career_engine.js');
        const fs = require('fs');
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
        console.log('Node JS engine OK -> active:', res.active_matches.length, 'near_miss:', res.near_misses.length);
        """
        cp = subprocess.run(["node", "-e", node_test], cwd=str(ROOT_DIR), capture_output=True, text=True)
        assert cp.returncode == 0, f"Node test başarısız: {cp.stderr}"
        print("✅", cp.stdout.strip())

    print("🎉 TÜM KONTROLLER VE E2E TESTLER BAŞARIYLA GEÇTİ!")


if __name__ == "__main__":
    main()
