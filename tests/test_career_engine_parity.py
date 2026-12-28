"""
Kamu Personel Rehberi — Atama Robotu v2.0 Python <-> Node.js %100 Parite & Domain Testi
========================================================================================
25 farklı Türk KPSS aday personası × 50 gerçek jobs.json kaydı (+92 geçmiş atama kaydı):
1. Python (modules/career_engine.py) ve Node.js (website/assets/js/career_engine.js)
   çıktılarının bucket, score, band, primary_blocker, blocker_category, roadmap.tier_code,
   urgency_summary, cert_impact_summary ve simulate_what_if açısından %100 özdeş olduğunu doğrular.
2. req_v2 silinmiş ham ilanlarda extract_job_requirements_v2 <-> extractJobRequirementsV2
   paritesini ayrıca doğrular.
3. Düz Lisans P3 ve Önlisans P93 adaylarında SIFIR Akademik / TUS / EKPSS / Opak yanlış pozitif
   olduğunu garanti eder.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from modules.career_engine import (
    evaluate_profile_matches,
    extract_job_requirements_v2,
    map_text_to_osym_codes,
    normalize_tr,
    simulate_what_if,
)
from modules.career_knowledge_base import HISTORICAL_PLACEMENTS, OSYM_CODES

REF_DATE = "2026-12-10"


def select_50_real_jobs() -> List[Dict[str, Any]]:
    """website/data/jobs.json içinden tüm kulvarları kapsayan deterministik 50 gerçek ilan seçer."""
    jobs_path = ROOT_DIR / "website" / "data" / "jobs.json"
    data = json.loads(jobs_path.read_text(encoding="utf-8"))
    all_jobs: List[Dict[str, Any]] = data["jobs"]

    selected: List[Dict[str, Any]] = []
    seen_ids = set()

    def pick(predicate, limit: int) -> None:
        cnt = 0
        for j in all_jobs:
            if j["id"] in seen_ids:
                continue
            if predicate(j):
                selected.append(j)
                seen_ids.add(j["id"])
                cnt += 1
                if cnt >= limit:
                    break

    # Kritik tüm kovaları garanti et
    pick(lambda j: j["req_v2"].get("is_tus_dus"), 2)
    pick(lambda j: j["req_v2"]["track"] == "EKPSS", 2)
    pick(lambda j: j["req_v2"]["track"] == "AKADEMIK_YOK" and not j["req_v2"].get("is_tus_dus"), 6)
    pick(lambda j: j["req_v2"]["track"] == "ASKERI_EMNIYET", 4)
    pick(lambda j: j["req_v2"]["track"] == "BILISIM_375", 4)
    pick(lambda j: j["req_v2"]["track"] == "ISKUR_4D_KURA", 5)
    pick(lambda j: j["req_v2"]["track"] == "KPSS_B_4B", 8)
    pick(lambda j: j["req_v2"]["track"] == "KPSS_A_KARIYER", 4)
    pick(lambda j: j["req_v2"]["track"] == "NON_RECRUITMENT" or j.get("is_cancellation"), 3)
    pick(lambda j: j["req_v2"]["confidence"] == "low", 6)
    pick(lambda j: j.get("is_upcoming"), 3)
    pick(lambda j: j.get("application_end_date") and j["application_end_date"] < REF_DATE, 4)
    pick(lambda j: j["req_v2"]["track"] == "KPSS_B_MERKEZI" and j["req_v2"]["confidence"] == "high", 6)
    pick(lambda j: True, max(0, 50 - len(selected)))

    return selected[:50]


def build_25_personas() -> List[Dict[str, Any]]:
    """25 farklı gerçekçi Türk KPSS aday personası."""
    return [
        # 1. Düz Lisans P3=86, Bilgisayar Müh, stale 4001 + department_text birleşimi + 6225 muafiyeti
        {
            "name": "P01_Lisans_BilgisayarMuh_86",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Bilgisayar Mühendisliği", "dept_osym_codes": ["4001"],
            "kpss_scores": {"P3": 86.4}, "kpss_exam_date": "2026-09-06",
            "yds_score": 72, "cert_osym_codes": [], "birth_year": 1999, "gender": "erkek",
            "preferred_cities": ["Ankara", "İstanbul"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 2. Düz Lisans P3=85, sınav tarihi YOK (ASSUMED_VALID_NO_DATE — yol haritasıyla sıfır çelişki!)
        {
            "name": "P02_Lisans_Tarihsiz_85",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "İşletme", "dept_osym_codes": ["4001"],
            "kpss_scores": {"P3": 85.2}, "kpss_exam_date": "",
            "yds_score": None, "cert_osym_codes": ["6225"], "birth_year": 1998, "gender": "kadin",
            "preferred_cities": ["İzmir"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 3. Süresi dolmuş KPSS (EXPIRED)
        {
            "name": "P03_Lisans_Expired_KPSS",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "İktisat", "dept_osym_codes": [],
            "kpss_scores": {"P3": 84.0}, "kpss_exam_date": "2022-07-31",
            "yds_score": 65, "cert_osym_codes": ["6225"], "birth_year": 1997, "gender": "erkek",
            "preferred_cities": ["Türkiye Geneli"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 4. Yakında dolacak KPSS (EXPIRING_SOON, 2025-01-15 + 730g = 2027-01-15 -> 36 gün kaldı)
        {
            "name": "P04_Lisans_ExpiringSoon",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Kamu Yönetimi", "dept_osym_codes": [],
            "kpss_scores": {"P3": 78.5}, "kpss_exam_date": "2025-01-15",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2000, "gender": "kadin",
            "preferred_cities": ["Bursa"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 5. Yasal baraj altı Lisans P3=58 (aktif 60/70 barajlı ilanlarda ELIMINATED olmalı!)
        {
            "name": "P05_Lisans_UnderBaraj_58",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Hukuk", "dept_osym_codes": [],
            "kpss_scores": {"P3": 58.0}, "kpss_exam_date": "2026-09-06",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2001, "gender": "erkek",
            "preferred_cities": ["Konya"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 6. Hemşirelik (4605) — Ebelik ile karışmamalı
        {
            "name": "P06_Lisans_Hemsire_4605",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Hemşirelik", "dept_osym_codes": [],
            "kpss_scores": {"P3": 73.5}, "kpss_exam_date": "2026-09-06",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2001, "gender": "kadin",
            "preferred_cities": ["İstanbul"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 7. Ebelik (4607) — Hemşirelik hp-021'e uymamalı
        {
            "name": "P07_Lisans_Ebelik_4607",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Ebelik", "dept_osym_codes": [],
            "kpss_scores": {"P3": 73.5}, "kpss_exam_date": "2026-09-06",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2000, "gender": "kadin",
            "preferred_cities": ["İstanbul"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 8. Beslenme ve Diyetetik (4747) vs Gıda Müh (4581)
        {
            "name": "P08_Lisans_Diyetisyen_4747",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Beslenme ve Diyetetik", "dept_osym_codes": [],
            "kpss_scores": {"P3": 84.5}, "kpss_exam_date": "2026-09-06",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 1999, "gender": "kadin",
            "preferred_cities": ["İzmir"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 9. Gıda Mühendisi (4581) — hp-022 Diyetisyen'e uymamalı, hp-011'e uymalı
        {
            "name": "P09_Lisans_GidaMuhendisi_4581",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Gıda Mühendisi", "dept_osym_codes": [],
            "kpss_scores": {"P3": 85.0}, "kpss_exam_date": "2026-09-06",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 1998, "gender": "erkek",
            "preferred_cities": ["Adana"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 10. Kimya Mühendisi (4571) — 4559 Kimya ile karışmamalı
        {
            "name": "P10_Lisans_KimyaMuhendisi_4571",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Kimya Mühendisi", "dept_osym_codes": [],
            "kpss_scores": {"P3": 82.0}, "kpss_exam_date": "2026-09-06",
            "yds_score": 60, "cert_osym_codes": [], "birth_year": 1997, "gender": "kadin",
            "preferred_cities": ["Ankara"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 11. Tıp Fakültesi (4729) — TUS ilanı için uygun!
        {
            "name": "P11_Lisans_Tip_4729",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Tıp Fakültesi", "dept_osym_codes": [],
            "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06",
            "yds_score": 75, "cert_osym_codes": [], "birth_year": 1996, "gender": "erkek",
            "preferred_cities": ["İstanbul"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 12. Uluslararası İlişkiler (4463) + YDS C (70)
        {
            "name": "P12_Lisans_UlusIliskiler_4463",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Uluslararası İlişkiler", "dept_osym_codes": [],
            "kpss_scores": {"P3": 83.2}, "kpss_exam_date": "2026-09-06",
            "yds_score": 74, "cert_osym_codes": [], "birth_year": 1999, "gender": "kadin",
            "preferred_cities": ["Mersin"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 13. YBS (4502) — 6225 muafiyetli!
        {
            "name": "P13_Lisans_YBS_4502",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Yönetim Bilişim Sistemleri", "dept_osym_codes": [],
            "kpss_scores": {"P3": 85.5}, "kpss_exam_date": "2026-09-06",
            "yds_score": 62, "cert_osym_codes": [], "birth_year": 2000, "gender": "erkek",
            "preferred_cities": ["İstanbul"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 14. Lisans Öğrenci (prior önlisans YOK) -> ortaogretim (P94)
        {
            "name": "P14_Lisans_Ogrenci_NoPrior",
            "education_level": "lisans", "graduation_status": "ogrenci",
            "has_prior_onlisans": False,
            "department_text": "Elektrik", "dept_osym_codes": ["4001"],
            "kpss_scores": {"P94": 77.5, "P3": 88.0}, "kpss_exam_date": "2026-10-25",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2004, "gender": "erkek",
            "preferred_cities": ["Sivas"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 15. Lisans Öğrenci (prior önlisans VAR) -> onlisans (P93)
        {
            "name": "P15_Lisans_Ogrenci_PriorOnlisans",
            "education_level": "lisans", "graduation_status": "ogrenci",
            "has_prior_onlisans": True,
            "department_text": "Muhasebe", "dept_osym_codes": ["4001"],
            "kpss_scores": {"P93": 83.2}, "kpss_exam_date": "2026-10-04",
            "yds_score": None, "cert_osym_codes": ["6225"], "birth_year": 2002, "gender": "kadin",
            "preferred_cities": ["Ankara"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 16. Önlisans Öğrenci -> ortaogretim (P94)
        {
            "name": "P16_Onlisans_Ogrenci",
            "education_level": "onlisans", "graduation_status": "ogrenci",
            "department_text": "Makine", "dept_osym_codes": [],
            "kpss_scores": {"P94": 76.8}, "kpss_exam_date": "2026-10-25",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2005, "gender": "erkek",
            "preferred_cities": ["Türkiye Geneli"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 17. Ortaöğretim Öğrenci -> ilkogretim (KPSS_SIZ)
        {
            "name": "P17_Lise_Ogrenci",
            "education_level": "ortaogretim", "graduation_status": "ogrenci",
            "department_text": "", "dept_osym_codes": [],
            "kpss_scores": {}, "kpss_exam_date": "",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2008, "gender": "erkek",
            "preferred_cities": ["Türkiye Geneli"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 18. Düz Önlisans P93=82, Muhasebe (soneksiz!) + Silahlı ÖGG (6218 -> 6217 DAG!)
        {
            "name": "P18_Onlisans_Muhasebe_SilahliOGG",
            "education_level": "onlisans", "graduation_status": "mezun",
            "department_text": "Muhasebe", "dept_osym_codes": ["3001"],
            "kpss_scores": {"P93": 82.1}, "kpss_exam_date": "2026-10-04",
            "yds_score": None, "certificates_text": "silahli guvenlik kimlik",
            "cert_osym_codes": [], "birth_year": 1998, "gender": "erkek",
            "preferred_cities": ["Antalya"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 19. Önlisans Fizyoterapi (3027) — bölünmüş sağlık teknikeri kodu
        {
            "name": "P19_Onlisans_Fizyoterapi_3027",
            "education_level": "onlisans", "graduation_status": "mezun",
            "department_text": "Fizyoterapi", "dept_osym_codes": [],
            "kpss_scores": {"P93": 83.0}, "kpss_exam_date": "2026-10-04",
            "yds_score": None, "cert_osym_codes": [], "birth_year": 2001, "gender": "kadin",
            "preferred_cities": ["Adana"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 20. Ortaöğretim Elektrik (soneksiz!) + a2 ehliyet (6519 OLMAMALI!) + C sınıfı (6551 -> 6519)
        {
            "name": "P20_Lise_Elektrik_A2_vs_C",
            "education_level": "ortaogretim", "graduation_status": "mezun",
            "department_text": "Elektrik", "dept_osym_codes": [],
            "kpss_scores": {"P94": 75.2}, "kpss_exam_date": "2026-10-25",
            "yds_score": None, "certificates_text": "a2 ehliyet ve c sinifi ehliyet",
            "cert_osym_codes": [], "birth_year": 1999, "gender": "erkek",
            "preferred_cities": ["Kocaeli"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 21. 4/B 1 Yıl İstifa Yasağı (G7 ban_4b)
        {
            "name": "P21_Lisans_4B_ResignedBan",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Çocuk Gelişimi", "dept_osym_codes": [],
            "kpss_scores": {"P3": 81.0}, "kpss_exam_date": "2026-09-06",
            "employment_4b_status": "resigned_lt_1y",
            "yds_score": None, "cert_osym_codes": ["6225"], "birth_year": 1998, "gender": "kadin",
            "preferred_cities": ["İstanbul"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 22. 34 Yaşında Erkek (30 yaş ve 27 yaş sınırını aşar — G6 age!)
        {
            "name": "P22_Lisans_Age34_Male",
            "education_level": "lisans", "graduation_status": "mezun",
            "department_text": "Ziraat Mühendisi", "dept_osym_codes": [],
            "kpss_scores": {"P3": 80.5}, "kpss_exam_date": "2026-09-06",
            "yds_score": None, "cert_osym_codes": ["6519"], "birth_year": 1992, "gender": "erkek",
            "preferred_cities": ["Şanlıurfa"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 23. Akademik Profil (Doktora, YDS=85) — AKADEMIK_YOK için uygun!
        {
            "name": "P23_Akademik_Doktora",
            "education_level": "lisans", "graduation_status": "mezun",
            "academic_level": "doktora",
            "department_text": "Elektrik Elektronik Mühendisi", "dept_osym_codes": [],
            "kpss_scores": {"P3": 84.0}, "kpss_exam_date": "2026-09-06",
            "yds_score": 85, "cert_osym_codes": [], "birth_year": 1994, "gender": "erkek",
            "preferred_cities": ["Ankara"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 24. EKPSS Adayı (disability_status="var") — EKPSS için uygun!
        {
            "name": "P24_EKPSS_Candidate",
            "education_level": "lisans", "graduation_status": "mezun",
            "disability_status": "var",
            "department_text": "Sosyoloji", "dept_osym_codes": [],
            "kpss_scores": {"P3": 78.0}, "kpss_exam_date": "2026-09-06",
            "yds_score": None, "cert_osym_codes": ["6225"], "birth_year": 1997, "gender": "kadin",
            "preferred_cities": ["Türkiye Geneli"], "open_to_4b": True, "open_to_iskur": True,
        },
        # 25. KPSS'siz + D Sınıfı Otobüs (6552->6519) + SRC (6555) + Psikoteknik (6556) + YDS E (55)
        {
            "name": "P25_NoKPSS_BusDriver_YDSE",
            "education_level": "ortaogretim", "graduation_status": "mezun",
            "department_text": "", "dept_osym_codes": [],
            "kpss_scores": {}, "kpss_exam_date": "",
            "yds_score": 55, "cert_osym_codes": ["6552", "6555", "6556"],
            "birth_year": 1995, "gender": "erkek",
            "preferred_cities": ["İstanbul"], "open_to_4b": True, "open_to_iskur": True,
        },
    ]


def _compact_eval(res: Dict[str, Any]) -> Dict[str, Any]:
    """Parite karşılaştırması için deterministik alan özeti (v4.0 PDF satırları + koçluk dahil)."""
    def _rec_map(lst: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [
            {
                "id": r.get("id"),
                "bucket": r.get("bucket"),
                "score": r.get("score"),
                "potential_score": r.get("potential_score"),
                "band": r.get("band"),
                "primary_blocker": r.get("primary_blocker"),
                "blocker_category": r.get("blocker_category"),
                "missing_certs": r.get("missing_certs"),
                "missing_dil": r.get("missing_dil"),
                "urgency_bucket": r.get("urgency_bucket"),
                "score_breakdown": r.get("score_breakdown"),
                "market_band": r.get("market_band"),
                "estimated_cutoff": r.get("estimated_cutoff"),
                "employment_regime": r.get("employment_regime"),
                "application_channel": r.get("application_channel"),
                "special_conditions": r.get("special_conditions"),
                "pdf_verified": bool(r.get("pdf_verified")),
                "verification_level": r.get("verification_level"),
                "manual_verify_items": r.get("manual_verify_items") or [],
                "needs_guide_verification": bool(r.get("needs_guide_verification")),
                "matched_positions": r.get("matched_positions") or [],
                "near_miss_positions": r.get("near_miss_positions") or [],
                "rejected_positions": r.get("rejected_positions") or [],
                "all_positions": r.get("all_positions") or [],
                "coaching": r.get("coaching"),
            }
            for r in lst
        ]

    return {
        "effective_education": res["effective_education"],
        "score_type": res["score_type"],
        "user_score": res["user_score"],
        "kpss_status_code": res["kpss_status"]["code"],
        "dept_osym_codes": res["dept_osym_codes"],
        "cert_osym_codes": res["cert_osym_codes"],
        "active_matches": _rec_map(res["active_matches"]),
        "verify_guide_jobs": _rec_map(res["verify_guide_jobs"]),
        "near_miss_jobs": _rec_map(res["near_miss_jobs"]),
        "eliminated_jobs": _rec_map(res["eliminated_jobs"]),
        "historical_matches": _rec_map(res["historical_matches"]),
        "cert_impact_summary": res["cert_impact_summary"],
        "urgency_summary": res["urgency_summary"],
        "roadmap_tier_code": res["roadmap"]["tier_code"],
        "profile_coaching": res["profile_coaching"],
    }


def run_node_batch(
    personas: List[Dict[str, Any]],
    jobs_with_req: List[Dict[str, Any]],
    jobs_raw: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Node.js üzerinden career_engine.js'yi tek batch'te çalıştırıp sonuçları JSON döner."""
    js_driver = r"""
const fs = require("fs");
const engine = require("./website/assets/js/career_engine.js");
const input = JSON.parse(fs.readFileSync(0, "utf8"));

function compactRecs(lst) {
  return lst.map(r => ({
    id: r.id,
    bucket: r.bucket,
    score: r.score,
    potential_score: r.potential_score,
    band: r.band,
    primary_blocker: r.primary_blocker,
    blocker_category: r.blocker_category,
    missing_certs: r.missing_certs,
    missing_dil: r.missing_dil || null,
    urgency_bucket: r.urgency_bucket || null,
    score_breakdown: r.score_breakdown,
    market_band: r.market_band,
    estimated_cutoff: r.estimated_cutoff === undefined ? null : r.estimated_cutoff,
    employment_regime: r.employment_regime,
    application_channel: r.application_channel,
    special_conditions: r.special_conditions || [],
    pdf_verified: Boolean(r.pdf_verified),
    verification_level: r.verification_level === undefined ? null : r.verification_level,
    manual_verify_items: r.manual_verify_items || [],
    needs_guide_verification: Boolean(r.needs_guide_verification),
    matched_positions: r.matched_positions || [],
    near_miss_positions: r.near_miss_positions || [],
    rejected_positions: r.rejected_positions || [],
    all_positions: r.all_positions || [],
    coaching: r.coaching === undefined ? null : r.coaching
  }));
}

function compactEval(res) {
  return {
    effective_education: res.effective_education,
    score_type: res.score_type,
    user_score: res.user_score,
    kpss_status_code: res.kpss_status.code,
    dept_osym_codes: res.dept_osym_codes,
    cert_osym_codes: res.cert_osym_codes,
    active_matches: compactRecs(res.active_matches),
    verify_guide_jobs: compactRecs(res.verify_guide_jobs),
    near_miss_jobs: compactRecs(res.near_miss_jobs),
    eliminated_jobs: compactRecs(res.eliminated_jobs),
    historical_matches: compactRecs(res.historical_matches),
    cert_impact_summary: res.cert_impact_summary,
    urgency_summary: res.urgency_summary,
    roadmap_tier_code: res.roadmap.tier_code,
    profile_coaching: res.profile_coaching
  };
}

const out = { with_req: {}, raw_fallback: {}, what_if: null };
for (const p of input.personas) {
  out.with_req[p.name] = compactEval(
    engine.evaluateAll(p, input.jobs_with_req, input.placements, input.osym_codes, { refDate: input.ref_date })
  );
  out.raw_fallback[p.name] = compactEval(
    engine.evaluateAll(p, input.jobs_raw, input.placements, input.osym_codes, { refDate: input.ref_date })
  );
}

const baseForWi = engine.evaluateAll(
  input.personas[1], input.jobs_with_req, input.placements, input.osym_codes, { refDate: input.ref_date }
);
const wi = engine.simulateWhatIf(
  input.personas[1], 3.0, ["6519", "7103"], input.jobs_with_req, input.placements, input.osym_codes, { refDate: input.ref_date }
);
const wiCached = engine.simulateWhatIf(
  input.personas[1], 3.0, ["6519", "7103"], input.jobs_with_req, input.placements, input.osym_codes, { refDate: input.ref_date, baseResult: baseForWi }
);
out.what_if = {
  baseline: wi.baseline,
  simulated: wi.simulated,
  delta: wi.delta,
  unlocked_active_ids: wi.newly_unlocked_active.map(x => x.id),
  unlocked_hist_ids: wi.newly_unlocked_historical.map(x => x.id)
};
out.what_if_cached = {
  baseline: wiCached.baseline,
  simulated: wiCached.simulated,
  delta: wiCached.delta,
  unlocked_active_ids: wiCached.newly_unlocked_active.map(x => x.id),
  unlocked_hist_ids: wiCached.newly_unlocked_historical.map(x => x.id)
};
out.v3_unit_checks = {
  norm_milli: engine.normalizeTr("Millî"),
  norm_circumflex: engine.normalizeTr("Kâğıt Âlim Sükûnet Û"),
  ilan_gov_non_acad: engine.extractJobRequirementsV2({
    institution: "MUCUR BELEDİYE BAŞKANLIĞI",
    title: "Kırşehir İli Mucur Belediye Başkanlığından Memur Alım İlanı",
    source_url: "https://www.ilan.gov.tr/ilan/2312483/kamu-akademik-personel-kamu-personel-alim-ve-sinavlari-kirsehir-ili-mucur-belediye-baskanligindan-memur-alim-ilani",
    source_name: "ilan.gov.tr (BİK)"
  }, input.osym_codes).req_v2,
  dhmi_kit: engine.extractJobRequirementsV2({
    institution: "Devlet Hava Meydanları İşletmesi Genel Müdürlüğü (DHMİ)",
    title: "DHMİ Memur Alım İlanı (KPSS P3 en az 70 puan)",
    source_url: "https://ais.osym.gov.tr/kpss-2026-2",
    source_name: "ÖSYM Merkezi Atama"
  }, input.osym_codes).req_v2,
  kariyer_4b: engine.extractJobRequirementsV2({
    institution: "T.C. İçişleri Bakanlığı",
    title: "1170 Sözleşmeli Büro Personeli (4/B) Alım İlanı (en az 60 puan, ikamet şartı, sözlü sınav)",
    source_url: "https://isealimkariyerkapisi.cbiko.gov.tr/",
    source_name: "Kariyer Kapısı (CBİKO)"
  }, input.osym_codes).req_v2
};
process.stdout.write(JSON.stringify(out));
"""
    payload = {
        "personas": personas,
        "jobs_with_req": jobs_with_req,
        "jobs_raw": jobs_raw,
        "placements": HISTORICAL_PLACEMENTS,
        "osym_codes": OSYM_CODES,
        "ref_date": REF_DATE,
    }
    proc = subprocess.run(
        ["node", "-e", js_driver],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT_DIR),
        check=True,
    )
    return json.loads(proc.stdout)


def test_unit_domain_rules() -> None:
    """Bilgi tabanı ayrıştırma, A2 ehliyet, soneksiz anahtar kelime ve hp düzeltme doğrulamaları."""
    assert "6519" not in map_text_to_osym_codes("a2 ehliyet", category="sertifika"), "a2 ehliyet 6519 olmamalı!"
    assert "6519" in map_text_to_osym_codes("b sinifi ehliyet", category="sertifika")
    assert "6217" in map_text_to_osym_codes("5188 guvenlik sertifikasi", category="sertifika")
    assert set(["6217", "6218"]).issubset(set(map_text_to_osym_codes("silahli guvenlik", category="sertifika")))
    assert set(["6551", "6519"]).issubset(set(map_text_to_osym_codes("c sinifi ehliyet", category="sertifika")))
    assert set(["6552", "6519"]).issubset(set(map_text_to_osym_codes("d sinifi ehliyet", category="sertifika")))
    assert "6556" in map_text_to_osym_codes("psikoteknik", category="sertifika")
    assert "7100" in map_text_to_osym_codes("yds 50", category="dil")

    # Soneksiz ortaöğretim/önlisans anahtar kelimeleri
    assert "2023" in map_text_to_osym_codes("Elektrik", "ortaogretim", "mezuniyet")
    assert "2055" in map_text_to_osym_codes("Makine", "ortaogretim", "mezuniyet")
    assert "2077" in map_text_to_osym_codes("Muhasebe", "ortaogretim", "mezuniyet")
    assert "3173" in map_text_to_osym_codes("Muhasebe", "onlisans", "mezuniyet")
    assert "3293" in map_text_to_osym_codes("Elektrik", "onlisans", "mezuniyet")
    assert "3319" in map_text_to_osym_codes("Makine", "onlisans", "mezuniyet")

    # Ayrıştırılmış Lisans kodları + -muhendisi/-muhendisligi formları
    assert "4605" in map_text_to_osym_codes("Hemşirelik", "lisans", "mezuniyet")
    assert "4607" not in map_text_to_osym_codes("Hemşirelik", "lisans", "mezuniyet")
    assert "4607" in map_text_to_osym_codes("Ebelik", "lisans", "mezuniyet")
    assert "4581" in map_text_to_osym_codes("Gıda Mühendisi", "lisans", "mezuniyet")
    assert "4747" in map_text_to_osym_codes("Beslenme ve Diyetetik", "lisans", "mezuniyet")
    assert "4571" in map_text_to_osym_codes("Kimya Mühendisi", "lisans", "mezuniyet")
    assert "4559" not in map_text_to_osym_codes("Kimya Mühendisi", "lisans", "mezuniyet")
    assert "4533" in map_text_to_osym_codes("Biyoloji", "lisans", "mezuniyet")
    assert "4463" in map_text_to_osym_codes("Uluslararası İlişkiler", "lisans", "mezuniyet")
    assert "4459" not in map_text_to_osym_codes("Uluslararası İlişkiler", "lisans", "mezuniyet")
    assert "4669" in map_text_to_osym_codes("Orman Mühendisi", "lisans", "mezuniyet")
    assert "4677" in map_text_to_osym_codes("Ziraat Mühendisi", "lisans", "mezuniyet")
    assert "4685" in map_text_to_osym_codes("Su Ürünleri Mühendisi", "lisans", "mezuniyet")
    assert "4148" in map_text_to_osym_codes("Çocuk Gelişimi", "lisans", "mezuniyet")
    assert "4502" in map_text_to_osym_codes("YBS", "lisans", "mezuniyet")
    assert "4529" in map_text_to_osym_codes("BÖTE", "lisans", "mezuniyet")
    assert "4602" in map_text_to_osym_codes("Acil Yardım ve Afet Yönetimi", "lisans", "mezuniyet")

    # Kurum adı kirliliği izolasyonu
    for bad_job in [
        {"institution": "Enerji ve Tabii Kaynaklar Bakanlığı Türkiye Kömür İşletmeleri Kurumu Genel Müdürlüğü",
         "title": "Enerji ve Tabii Kaynaklar Bakanlığı Türkiye Kömür İşletmeleri Kurumu Genel Müdürlüğünden"},
        {"institution": "Adalet Bakanlığı", "title": "Adalet Bakanlığından"},
        {"institution": "SAĞLIK BİLİMLERİ ÜNİVERSİTESİ REKTÖRLÜĞÜ",
         "title": "Sağlık Bilimleri Üniversitesi Rektörlüğünden Öğretim Üyesi Alım İlanı"},
        {"institution": "TOBB EKONOMİ VE TEKNOLOJİ ÜNİVERSİTESİ",
         "title": "TOBB Ekonomi ve Teknoloji Üniversitesi Rektörlüğü Öğretim Üyesi Alım İlanı"},
    ]:
        rv = extract_job_requirements_v2(bad_job)["req_v2"]
        for lvl, depts in rv["dept_by_edu"].items():
            assert depts == [], f"Kurum adı bölüm kodu sızdırdı: {bad_job['title']} -> {lvl}:{depts}"

    # v3.0: Şapkalı harf normalizasyonu (â/î/û)
    assert normalize_tr("Millî") == "milli", f"normalize_tr('Millî') != 'milli': {normalize_tr('Millî')}"
    assert normalize_tr("Kâğıt Âlim Sükûnet Û") == "kagit alim sukunet u"

    # v3.0: ilan.gov.tr non-academic URL bug fix
    rv_ilan = extract_job_requirements_v2({
        "institution": "MUCUR BELEDİYE BAŞKANLIĞI",
        "title": "Kırşehir İli Mucur Belediye Başkanlığından Memur Alım İlanı",
        "source_url": "https://www.ilan.gov.tr/ilan/2312483/kamu-akademik-personel-kamu-personel-alim-ve-sinavlari-kirsehir-ili-mucur-belediye-baskanligindan-memur-alim-ilani",
        "source_name": "ilan.gov.tr (BİK)",
    })["req_v2"]
    assert rv_ilan["track"] != "AKADEMIK_YOK", f"ilan.gov.tr memur ilanı AKADEMIK_YOK olmamalı! {rv_ilan['track']}"
    assert "kirsehir" in rv_ilan["cities"] and not rv_ilan["is_nationwide"]

    # v3.0: DHMİ -> KIT_399 & osym_ais
    rv_dhmi = extract_job_requirements_v2({
        "institution": "Devlet Hava Meydanları İşletmesi Genel Müdürlüğü (DHMİ)",
        "title": "DHMİ Memur Alım İlanı (KPSS P3 en az 70 puan)",
        "source_url": "https://ais.osym.gov.tr/kpss-2026-2",
        "source_name": "ÖSYM Merkezi Atama",
    })["req_v2"]
    assert rv_dhmi["employment_regime"] == "KIT_399", f"DHMİ KIT_399 olmalı: {rv_dhmi['employment_regime']}"
    assert rv_dhmi["application_channel"] == "osym_ais"

    # v3.0: Eğitim kilidi düzeltmeleri (MEB Ortaöğretim Gen. Müd., Uzman+Destek, Zabıta, Gaziosmanpaşa)
    rv_meb = extract_job_requirements_v2({
        "institution": "Milli Eğitim Bakanlığı",
        "title": "Milli Eğitim Bakanlığı Ortaöğretim Genel Müdürlüğünden",
    })["req_v2"]
    assert "lisans" in rv_meb["education_allowed"], f"MEB Ortaöğretim Gen. Müd. lisansı kilitlememeli: {rv_meb['education_allowed']}"

    rv_uzm = extract_job_requirements_v2({
        "institution": "ORTA ANADOLU KALKINMA AJANSI",
        "title": "ORTA ANADOLU KALKINMA AJANSI - 6 UZMAN, 1 DESTEK PERSONELİ ALACAK",
    })["req_v2"]
    assert "lisans" in rv_uzm["education_allowed"], f"Uzman + Destek lisansa açık olmalı: {rv_uzm['education_allowed']}"

    rv_zab = extract_job_requirements_v2({
        "institution": "Bursa Büyükşehir Belediyesi",
        "title": "Bursa Büyükşehir Belediyesi Zabıta Memuru Alım İlanı",
    })["req_v2"]
    assert set(["ortaogretim", "onlisans", "lisans"]).issubset(set(rv_zab["education_allowed"]))
    assert "boy_kilo" in rv_zab["special_conditions"] and "mulakat" in rv_zab["special_conditions"]

    rv_gop_uni = extract_job_requirements_v2({
        "institution": "TOKAT GAZİOSMANPAŞA ÜNİVERSİTESİ",
        "title": "Tokat Gaziosmanpaşa Üniversitesi 4/B Sözleşmeli Personel Alımı",
    })["req_v2"]
    assert rv_gop_uni["cities"] == ["tokat"], f"Tokat Gaziosmanpaşa Üni sadece tokat olmalı: {rv_gop_uni['cities']}"

    rv_gop_bld = extract_job_requirements_v2({
        "institution": "GAZİOSMANPAŞA BELEDİYE BAŞKANLIĞI",
        "title": "GAZİOSMANPAŞA BELEDİYE BAŞKANLIĞI - 36 ZABITA MEMURU ALACAK",
    })["req_v2"]
    assert rv_gop_bld["cities"] == ["istanbul"], f"Gaziosmanpaşa Bld istanbul olmalı: {rv_gop_bld['cities']}"


def test_full_parity_and_invariants() -> None:
    jobs_with_req = select_50_real_jobs()
    assert len(jobs_with_req) == 50, f"50 gerçek ilan bekleniyordu, {len(jobs_with_req)} geldi"

    # req_v2 çıkarılmış ham kopya (JS extractJobRequirementsV2 paritesini de test eder!)
    jobs_raw = [{k: v for k, v in j.items() if k != "req_v2"} for j in jobs_with_req]
    personas = build_25_personas()
    assert len(personas) == 25

    node_out = run_node_batch(personas, jobs_with_req, jobs_raw)

    total_active_checks = 0
    total_raw_checks = 0
    for p in personas:
        pname = p["name"]
        py_res = evaluate_profile_matches(p, jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
        py_cmp = _compact_eval(py_res)
        js_cmp = node_out["with_req"][pname]

        if py_cmp != js_cmp:
            for k in py_cmp:
                if py_cmp[k] != js_cmp.get(k):
                    raise AssertionError(
                        f"PARITY DRIFT [with_req] persona={pname} key={k}\n"
                        f"PY={json.dumps(py_cmp[k], ensure_ascii=False)[:600]}\n"
                        f"JS={json.dumps(js_cmp.get(k), ensure_ascii=False)[:600]}"
                    )
        total_active_checks += len(jobs_with_req)

        # Raw fallback (extract_job_requirements_v2 vs extractJobRequirementsV2) paritesi
        py_raw = _compact_eval(evaluate_profile_matches(p, jobs_raw, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE))
        js_raw = node_out["raw_fallback"][pname]
        if py_raw != js_raw:
            for k in py_raw:
                if py_raw[k] != js_raw.get(k):
                    raise AssertionError(
                        f"PARITY DRIFT [raw_fallback] persona={pname} key={k}\n"
                        f"PY={json.dumps(py_raw[k], ensure_ascii=False)[:600]}\n"
                        f"JS={json.dumps(js_raw.get(k), ensure_ascii=False)[:600]}"
                    )
        total_raw_checks += len(jobs_raw)

        # --- Evrensel Domain Değişmezleri ---
        # 1. Düz Lisans P3 / Önlisans P93 adaylarında SIFIR Akademik / TUS / EKPSS / Opak / İptal yanlış pozitif!
        if pname in ("P01_Lisans_BilgisayarMuh_86", "P02_Lisans_Tarihsiz_85", "P18_Onlisans_Muhasebe_SilahliOGG", "P19_Onlisans_Fizyoterapi_3027"):
            for m in py_res["active_matches"]:
                assert m["track"] not in ("AKADEMIK_YOK", "EKPSS", "NON_RECRUITMENT"), (
                    f"YANLIŞ POZİTİF ({pname}): track={m['track']} title={m['title']}"
                )
                assert m["confidence"] != "low", (
                    f"OPAK İLAN active_matches İÇİNE SIZDI ({pname}): {m['title']}"
                )

        # 2. KPSS'siz / Kura ilanları ASLA 'Yüksek Uyum' bandı almamalı!
        for m in py_res["active_matches"] + py_res["historical_matches"]:
            if m.get("is_kpss_free") or m.get("track") == "ISKUR_4D_KURA" or m.get("score_type") == "KPSS_SIZ":
                assert m["band"] == "Kura / Şans Bazlı", f"KPSS'siz ilan yanlış bant aldı: {m['band']} ({m['title']})"

        # 3. Kıl Payı (NEAR_MISS) skoru ASLA potential_score'u geçemez (skor terslenmesi yok!)
        for nm in py_res["near_miss_jobs"]:
            assert nm["score"] < nm["potential_score"], f"Near-miss skor terslenmesi: {nm['score']} >= {nm['potential_score']}"
            g1_g7_fails = [c for c in nm["checks"] if c["gate"] != "G8" and c["state"] == "FAIL"]
            assert not g1_g7_fails, f"G1-G7 FAIL olan ilan NEAR_MISS olamaz: {g1_g7_fails}"

        # 4. VERIFY_GUIDE skoru ASLA 55'i geçemez!
        for vg in py_res["verify_guide_jobs"]:
            assert vg["score"] <= 55 and vg["band"] == "Kılavuz İncelenmeli"

        # 5. v2.5 Kulvar Tutarlılığı: KPSS_A_KARIYER <= 64, OZEL_SINAV <= 62 ve yeşil KPSS Barajı almaz!
        for m in py_res["active_matches"]:
            if m["track"] == "KPSS_A_KARIYER":
                assert m["score"] <= 64 and m["band"] == "KPSS A / Özel Sınav", f"KPSS A tavan ihlali: {m}"
                assert not any(c["gate"] == "G5" and c["state"] == "PASS" for c in m["checks"]), f"KPSS A yeşil G5 almamalı: {m['title']}"
            if m["track"] == "OZEL_SINAV":
                assert m["score"] <= 62 and m["band"] == "Özel Yarışma Sınavı", f"Özel Sınav tavan ihlali: {m}"
                assert not any(c["gate"] == "G5" and c["state"] == "PASS" for c in m["checks"]), f"Özel Sınav yeşil G5 almamalı: {m['title']}"

    # 6. v2.5 BILISIM_375: İşletme (4431) ASLA 375 KHK Bilişim'e eşleşmemeli; Bilgisayar Müh (4531) eşleşebilmeli!
    p_isletme = {
        "education_level": "lisans", "graduation_status": "mezun",
        "department_text": "İşletme", "dept_osym_codes": ["4431"],
        "kpss_scores": {"P3": 82.4}, "kpss_exam_date": "2026-09-06",
        "cert_osym_codes": ["6225"], "preferred_cities": ["Ankara"],
    }
    res_isl = evaluate_profile_matches(p_isletme, jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    assert all(m["track"] != "BILISIM_375" for m in res_isl["active_matches"]), "İşletme mezunu BILISIM_375'e eşleşti!"
    res_isl_net = evaluate_profile_matches({**p_isletme, "open_to_kpss_a": False, "strict_city_only": True}, jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    assert all(m["track"] not in ("KPSS_A_KARIYER", "OZEL_SINAV") for m in res_isl_net["active_matches"]), "open_to_kpss_a=False sızıntı!"
    for m in res_isl_net["active_matches"]:
        assert m["city_matched"] or "türkiye" in (m.get("city") or "").lower() or "belirtilen" in (m.get("city") or "").lower(), (
            f"strict_city_only=True dışı il geçti: {m['city']} ({m['title']})"
        )

    # Özel persona doğrulamaları
    p02 = evaluate_profile_matches(personas[1], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    assert p02["kpss_status"]["code"] == "ASSUMED_VALID_NO_DATE"
    assert p02["roadmap"]["tier_code"] == "HIGH_SCORE", "Tarihsiz 85.2 puanlı aday HIGH_SCORE olmalı (çelişki yok!)"

    p05 = evaluate_profile_matches(personas[4], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    # 58 puanlı aday 60+ barajlı Zabıta ilanında ELIMINATED (kpss_score) olmalı!
    for m in p05["active_matches"]:
        if m.get("score_delta") is not None:
            assert m["score_delta"] >= 0, f"Yasal baraj altı aktif ilan geçti: {m['title']} delta={m['score_delta']}"

    p14 = evaluate_profile_matches(personas[13], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    assert p14["effective_education"] == "ortaogretim" and p14["score_type"] == "P94"

    p15 = evaluate_profile_matches(personas[14], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    assert p15["effective_education"] == "onlisans" and p15["score_type"] == "P93"

    p17 = evaluate_profile_matches(personas[16], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    assert p17["effective_education"] == "ilkogretim" and p17["score_type"] == "KPSS_SIZ"

    p21 = evaluate_profile_matches(personas[20], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    assert all(not m["is_4b"] for m in p21["active_matches"]), "4/B istifa yasağı olan aday 4/B aktif ilana eşleşmemeli!"
    assert any(e["blocker_category"] == "ban_4b" for e in p21["eliminated_jobs"]), "ban_4b engeli raporlanmalı!"

    # What-If Simulator Paritesi
    py_wi = simulate_what_if(personas[1], 3.0, ["6519", "7103"], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    py_wi_cmp = {
        "baseline": py_wi["baseline"],
        "simulated": py_wi["simulated"],
        "delta": py_wi["delta"],
        "unlocked_active_ids": [x["id"] for x in py_wi["newly_unlocked_active"]],
        "unlocked_hist_ids": [x["id"] for x in py_wi["newly_unlocked_historical"]],
    }
    assert py_wi_cmp == node_out["what_if"], f"What-If parity drift!\nPY={py_wi_cmp}\nJS={node_out['what_if']}"
    assert node_out["what_if"] == node_out["what_if_cached"], "JS simulateWhatIf(baseResult) drift!"

    # v3.0 Python <-> JS birim doğrulamaları (normalize_tr, ilan.gov.tr, KIT_399, Kariyer Kapısı, market_band)
    v3_js = node_out["v3_unit_checks"]
    assert v3_js["norm_milli"] == normalize_tr("Millî") == "milli"
    assert v3_js["norm_circumflex"] == normalize_tr("Kâğıt Âlim Sükûnet Û") == "kagit alim sukunet u"
    py_ilan = extract_job_requirements_v2({
        "institution": "MUCUR BELEDİYE BAŞKANLIĞI",
        "title": "Kırşehir İli Mucur Belediye Başkanlığından Memur Alım İlanı",
        "source_url": "https://www.ilan.gov.tr/ilan/2312483/kamu-akademik-personel-kamu-personel-alim-ve-sinavlari-kirsehir-ili-mucur-belediye-baskanligindan-memur-alim-ilani",
        "source_name": "ilan.gov.tr (BİK)",
    }, OSYM_CODES)["req_v2"]
    assert py_ilan == v3_js["ilan_gov_non_acad"] and py_ilan["track"] != "AKADEMIK_YOK"

    py_dhmi = extract_job_requirements_v2({
        "institution": "Devlet Hava Meydanları İşletmesi Genel Müdürlüğü (DHMİ)",
        "title": "DHMİ Memur Alım İlanı (KPSS P3 en az 70 puan)",
        "source_url": "https://ais.osym.gov.tr/kpss-2026-2",
        "source_name": "ÖSYM Merkezi Atama",
    }, OSYM_CODES)["req_v2"]
    assert py_dhmi == v3_js["dhmi_kit"] and py_dhmi["employment_regime"] == "KIT_399" and py_dhmi["application_channel"] == "osym_ais"

    py_kb = extract_job_requirements_v2({
        "institution": "T.C. İçişleri Bakanlığı",
        "title": "1170 Sözleşmeli Büro Personeli (4/B) Alım İlanı (en az 60 puan, ikamet şartı, sözlü sınav)",
        "source_url": "https://isealimkariyerkapisi.cbiko.gov.tr/",
        "source_name": "Kariyer Kapısı (CBİKO)",
    }, OSYM_CODES)["req_v2"]
    assert py_kb == v3_js["kariyer_4b"]
    assert py_kb["application_channel"] == "kariyer_kapisi"
    assert "ikamet" in py_kb["special_conditions"] and "mulakat" in py_kb["special_conditions"]

    # market_band doğrulaması (aktif & geçmiş)
    p01_eval = evaluate_profile_matches(personas[0], jobs_with_req, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
    valid_market_bands = {"Güvenli", "Hedef", "Sürpriz", "Riskli", "Kura / Şans", "Özel Sınav", "Kılavuzda"}
    for rec in p01_eval["active_matches"] + p01_eval["historical_matches"]:
        assert rec.get("market_band") in valid_market_bands, f"Geçersiz market_band: {rec.get('market_band')}"
        assert rec.get("employment_regime"), f"Eksik employment_regime: {rec.get('id')}"
        assert rec.get("application_channel"), f"Eksik application_channel: {rec.get('id')}"

    print(
        f"✅ %100 PARİTE BAŞARILI! 25 persona × 50 gerçek ilan "
        f"({total_active_checks} with_req + {total_raw_checks} raw_fallback + {25 * len(HISTORICAL_PLACEMENTS)} geçmiş atama + What-If + v3.0) "
        f"Python <-> Node.js SIFIR SAPMA!"
    )


def test_v4_zero_hallucination_and_coaching_parity() -> None:
    """
    v4.0 Gerçek CV Regresyon + PDF Kadro Satırı + Altın Dürüstlük Kapısı +
    Kıl Payı Koçluk + Profil Koçluğu + Tüm Canlı jobs.json Python <-> JS %100 Parite Testi.
    """
    jobs_path = ROOT_DIR / "website" / "data" / "jobs.json"
    all_live_jobs: List[Dict[str, Any]] = json.loads(jobs_path.read_text(encoding="utf-8"))["jobs"]
    assert len(all_live_jobs) > 100, f"Canlı jobs.json yetersiz: {len(all_live_jobs)}"

    # Süresi dolup canlı jobs.json'dan düşen veya SÜRESİ DOLDU işaretlenen referans ilanlar için kalıcı PDF-doğrulamalı regresyon fikstürleri
    live_active_by_id = {
        j.get("id"): j for j in all_live_jobs
        if j.get("status") != "SÜRESİ DOLDU" and not j.get("is_cancellation")
    }
    canonical_fixtures = [
        {
            "id": 1190,
            "institution": "GAZİOSMANPAŞA BELEDİYE BAŞKANLIĞI",
            "title": "GAZİOSMANPAŞA BELEDİYE BAŞKANLIĞI - 36 ZABITA MEMURU ALACAK",
            "status": "BAŞVURUYA AÇIK",
            "city": "İstanbul",
            "application_end_date": "2026-12-11",
            "pdf_verified": True,
            "req_v2": {
                "track": "KPSS_B_MERKEZI",
                "confidence": "high",
                "pdf_verified": True,
                "pdf_summary": "Gaziosmanpaşa Belediyesi 36 zabıta memuru (18+5 Lisans P3>=65, 13 Ön Lisans P93>=65, B ehliyet, 30 yaş).",
                "education_allowed": ["onlisans", "lisans"],
                "score_by_edu": {
                    "lisans": {"score_type": "P3", "min_score": 65, "is_kpss_free": False},
                    "onlisans": {"score_type": "P93", "min_score": 65, "is_kpss_free": False},
                },
                "positions": [
                    {
                        "sira": 1, "unvan": "Zabıta Memuru", "adet": 18, "education_level": "lisans",
                        "accepts_any_department": False,
                        "departments": ["Kamu Yönetimi", "Yerel Yönetimler", "İşletme", "Siyaset Bilimi ve Kamu Yönetimi"],
                        "osym_codes": ["4459", "4469", "4431"], "score_type": "P3", "min_kpss": 65,
                        "cert_codes": ["6519"], "cert_notes": ["En az (B) sınıfı sürücü belgesi"], "max_age": 30,
                    },
                    {
                        "sira": 2, "unvan": "Zabıta Memuru", "adet": 5, "education_level": "lisans",
                        "accepts_any_department": False,
                        "departments": ["İnşaat Mühendisliği", "Çevre Mühendisliği", "Veteriner", "Gıda Mühendisliği"],
                        "osym_codes": ["4661", "4575", "4617", "4581"], "score_type": "P3", "min_kpss": 65,
                        "cert_codes": ["6519"], "cert_notes": ["En az (B) sınıfı sürücü belgesi"], "max_age": 30,
                    },
                    {
                        "sira": 3, "unvan": "Zabıta Memuru", "adet": 13, "education_level": "onlisans",
                        "accepts_any_department": False,
                        "departments": ["Mahalli İdareler", "Mahalli İdareler (Zabıta)", "Yerel Yönetimler", "Halkla İlişkiler", "Adalet", "Acil Durum ve Afet Yönetimi", "İlk ve Acil Yardım"],
                        "osym_codes": ["3207", "3167", "3003", "3005", "3011"], "score_type": "P93", "min_kpss": 65,
                        "cert_codes": ["6519"], "cert_notes": ["En az (B) sınıfı sürücü belgesi"], "max_age": 30,
                    },
                ],
            },
        },
        {
            "id": 1567,
            "institution": "ULA BELEDİYE BAŞKANLIĞI",
            "title": "ULA BELEDİYE BAŞKANLIĞI - 4 ZABITA MEMURU ALACAK",
            "status": "BAŞVURUYA AÇIK",
            "city": "Muğla",
            "application_end_date": "2026-12-18",
            "pdf_verified": True,
            "req_v2": {
                "track": "KPSS_B_MERKEZI",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["onlisans"],
                "score_by_edu": {"onlisans": {"score_type": "P93", "min_score": 70, "is_kpss_free": False}},
                "positions": [
                    {
                        "sira": 1, "unvan": "Zabıta Memuru", "adet": 4, "education_level": "onlisans",
                        "accepts_any_department": True, "departments": [], "osym_codes": ["3001"],
                        "score_type": "P93", "min_kpss": 70, "cert_codes": ["6519"], "max_age": 30,
                    }
                ],
            },
        },
        {
            "id": 1869,
            "institution": "ANKARA KALKINMA AJANSI",
            "title": "Ankara Kalkınma Ajansı Uzman Personel Alım İlanı",
            "status": "BAŞVURUYA AÇIK",
            "city": "Ankara",
            "application_end_date": "2026-12-25",
            "pdf_verified": True,
            "req_v2": {
                "track": "KPSS_B_4B",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "P3", "min_score": 80, "is_kpss_free": False}},
                "positions": [
                    {
                        "sira": 1, "unvan": "Uzman", "adet": 4, "education_level": "lisans",
                        "accepts_any_department": False, "departments": ["İstatistik"], "osym_codes": ["4409"],
                        "score_type": "P3", "min_kpss": 80, "yds_min_score": 70, "cert_codes": [],
                    }
                ],
            },
        },
    ]
    for fx in canonical_fixtures:
        if fx["id"] not in live_active_by_id:
            all_live_jobs = [j for j in all_live_jobs if j.get("id") != fx["id"]]
            all_live_jobs.append(fx)

    v4_profiles = [
        {
            "name": "V4_RealCV_UygIngCevirmenlik_675",
            "education_level": "onlisans",
            "graduation_status": "mezun",
            "department_text": "Uygulamalı İngilizce ve Çevirmenlik",
            "dept_osym_codes": [],
            "kpss_scores": {"P93": 67.5},
            "kpss_exam_date": "2026-10-04",
            "yds_score": None,
            "cert_osym_codes": [],
            "birth_year": 1999,
            "gender": "belirtilmedi",
            "preferred_cities": ["Türkiye Geneli"],
            "open_to_4b": True,
            "open_to_iskur": True,
        },
        {
            "name": "V4_Adalet3003_WithB6519_675",
            "education_level": "onlisans",
            "graduation_status": "mezun",
            "department_text": "Adalet",
            "dept_osym_codes": ["3003"],
            "kpss_scores": {"P93": 67.5},
            "kpss_exam_date": "2026-10-04",
            "yds_score": None,
            "cert_osym_codes": ["6519"],
            "birth_year": 1999,
            "gender": "belirtilmedi",
            "preferred_cities": ["İstanbul"],
            "open_to_4b": True,
            "open_to_iskur": True,
        },
        {
            "name": "V4_Adalet3003_NoCert_675",
            "education_level": "onlisans",
            "graduation_status": "mezun",
            "department_text": "Adalet",
            "dept_osym_codes": ["3003"],
            "kpss_scores": {"P93": 67.5},
            "kpss_exam_date": "2026-10-04",
            "yds_score": None,
            "cert_osym_codes": [],
            "birth_year": 1999,
            "gender": "belirtilmedi",
            "preferred_cities": ["İstanbul"],
            "open_to_4b": True,
            "open_to_iskur": True,
        },
        {
            "name": "V4_Adalet3003_WithC6551_DAG",
            "education_level": "onlisans",
            "graduation_status": "mezun",
            "department_text": "Adalet",
            "dept_osym_codes": ["3003"],
            "kpss_scores": {"P93": 67.5},
            "kpss_exam_date": "2026-10-04",
            "yds_score": None,
            "cert_osym_codes": ["6551"],
            "birth_year": 1999,
            "gender": "erkek",
            "preferred_cities": ["Türkiye Geneli"],
            "open_to_4b": True,
            "open_to_iskur": True,
        },
        {
            "name": "V4_Lisans_YDSGap_Check",
            "education_level": "lisans",
            "graduation_status": "mezun",
            "department_text": "İstatistik",
            "dept_osym_codes": ["4409"],
            "kpss_scores": {"P3": 85.0},
            "kpss_exam_date": "2026-09-06",
            "yds_score": 55,
            "cert_osym_codes": ["6225"],
            "birth_year": 1998,
            "gender": "kadin",
            "preferred_cities": ["Ankara"],
            "open_to_4b": True,
            "open_to_iskur": True,
        },
    ]

    # Node.js üzerinde TÜM canlı jobs.json ile çalıştır
    js_v4_driver = r"""
const fs = require("fs");
const engine = require("./website/assets/js/career_engine.js");
const input = JSON.parse(fs.readFileSync(0, "utf8"));

function compactRecs(lst) {
  return lst.map(r => ({
    id: r.id,
    bucket: r.bucket,
    score: r.score,
    potential_score: r.potential_score,
    band: r.band,
    primary_blocker: r.primary_blocker,
    blocker_category: r.blocker_category,
    missing_certs: r.missing_certs,
    missing_dil: r.missing_dil || null,
    urgency_bucket: r.urgency_bucket || null,
    score_breakdown: r.score_breakdown,
    market_band: r.market_band,
    estimated_cutoff: r.estimated_cutoff === undefined ? null : r.estimated_cutoff,
    employment_regime: r.employment_regime,
    application_channel: r.application_channel,
    special_conditions: r.special_conditions || [],
    pdf_verified: Boolean(r.pdf_verified),
    verification_level: r.verification_level === undefined ? null : r.verification_level,
    manual_verify_items: r.manual_verify_items || [],
    needs_guide_verification: Boolean(r.needs_guide_verification),
    matched_positions: r.matched_positions || [],
    near_miss_positions: r.near_miss_positions || [],
    rejected_positions: r.rejected_positions || [],
    all_positions: r.all_positions || [],
    coaching: r.coaching === undefined ? null : r.coaching
  }));
}

function compactEval(res) {
  return {
    effective_education: res.effective_education,
    score_type: res.score_type,
    user_score: res.user_score,
    kpss_status_code: res.kpss_status.code,
    dept_osym_codes: res.dept_osym_codes,
    cert_osym_codes: res.cert_osym_codes,
    active_matches: compactRecs(res.active_matches),
    verify_guide_jobs: compactRecs(res.verify_guide_jobs),
    near_miss_jobs: compactRecs(res.near_miss_jobs),
    eliminated_jobs: compactRecs(res.eliminated_jobs),
    historical_matches: compactRecs(res.historical_matches),
    cert_impact_summary: res.cert_impact_summary,
    urgency_summary: res.urgency_summary,
    roadmap_tier_code: res.roadmap.tier_code,
    profile_coaching: res.profile_coaching
  };
}

const out = {};
for (const p of input.profiles) {
  const res = engine.evaluateProfile(p, input.jobs, input.placements, input.osym_codes, { refDate: input.ref_date });
  out[p.name] = compactEval(res);
}
process.stdout.write(JSON.stringify(out));
"""
    proc = subprocess.run(
        ["node", "-e", js_v4_driver],
        input=json.dumps(
            {
                "profiles": v4_profiles,
                "jobs": all_live_jobs,
                "placements": HISTORICAL_PLACEMENTS,
                "osym_codes": OSYM_CODES,
                "ref_date": REF_DATE,
            },
            ensure_ascii=False,
        ),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT_DIR),
        check=True,
    )
    js_v4 = json.loads(proc.stdout)

    py_results: Dict[str, Dict[str, Any]] = {}
    for p in v4_profiles:
        pname = p["name"]
        py_res = evaluate_profile_matches(p, all_live_jobs, HISTORICAL_PLACEMENTS, OSYM_CODES, ref_date=REF_DATE)
        py_results[pname] = py_res
        py_cmp = _compact_eval(py_res)
        js_cmp = js_v4[pname]
        if py_cmp != js_cmp:
            for k in py_cmp:
                if py_cmp[k] != js_cmp.get(k):
                    raise AssertionError(
                        f"v4.0 PARITY DRIFT [ALL LIVE JOBS] persona={pname} key={k}\n"
                        f"PY={json.dumps(py_cmp[k], ensure_ascii=False)[:800]}\n"
                        f"JS={json.dumps(js_cmp.get(k), ensure_ascii=False)[:800]}"
                    )

    # --- 1. Real User CV: Ön Lisans, P93 67.5, Uygulamalı İngilizce ve Çevirmenlik ---
    r1 = py_results["V4_RealCV_UygIngCevirmenlik_675"]
    assert "3163" in r1["dept_osym_codes"], f"Uygulamalı İngilizce ve Çevirmenlik -> 3163 çözülmeli: {r1['dept_osym_codes']}"
    assert r1["eligible_jobs"] == r1["active_matches"], "eligible_jobs alias active_matches ile aynı olmalı!"

    e1190 = next((e for e in r1["eliminated_jobs"] if e.get("id") == 1190), None)
    assert e1190 is not None, "ID 1190 (Gaziosmanpaşa) eliminated_jobs içinde bulunmalı!"
    assert e1190["blocker_category"] == "department", f"ID 1190 blocker_category department olmalı: {e1190['blocker_category']}"
    assert e1190["pdf_verified"] is True, "ID 1190 pdf_verified=True olmalı!"
    assert len(e1190["all_positions"]) == 3, f"ID 1190 len(all_positions)==3 olmalı: {len(e1190['all_positions'])}"
    blk1190_norm = normalize_tr(e1190["primary_blocker"] or "")
    assert "mahalli idareler" in blk1190_norm and "adalet" in blk1190_norm and "halkla iliskiler" in blk1190_norm, (
        f"ID 1190 açıklaması Sıra 3 Ön Lisans bölümlerini referans vermeli: {e1190['primary_blocker']}"
    )

    e1567 = next((e for e in r1["eliminated_jobs"] if e.get("id") == 1567), None)
    assert e1567 is not None, "ID 1567 (Ula) eliminated_jobs içinde bulunmalı!"
    assert e1567["blocker_category"] == "kpss_score", f"ID 1567 67.5<70 -> kpss_score olmalı: {e1567['blocker_category']}"

    # score_by_edu.min_score üzerinden de (positions=[] iken!) 67.5 < 70 ELIMINATED (kpss_score) olmalı!
    ula_live = next(j for j in all_live_jobs if j["id"] == 1567)
    ula_no_pos = {**ula_live, "req_v2": {**ula_live["req_v2"], "positions": []}}
    r_ula_fb = evaluate_profile_matches(v4_profiles[0], [ula_no_pos], [], OSYM_CODES, ref_date=REF_DATE)
    assert len(r_ula_fb["eligible_jobs"]) == 0 and len(r_ula_fb["eliminated_jobs"]) == 1
    assert r_ula_fb["eliminated_jobs"][0]["blocker_category"] == "kpss_score", (
        f"score_by_edu.min_score fallback 67.5<70 -> kpss_score olmalı: {r_ula_fb['eliminated_jobs'][0]}"
    )

    # Altın Sıfır-Halüsinasyon Kapısı: Doğrulanmamış KPSS_B_MERKEZI / KPSS_B_4B (bölüm belirsiz) ASLA eligible_jobs içinde olmamalı!
    live_by_id = {j["id"]: j for j in all_live_jobs}
    for m in r1["eligible_jobs"]:
        if m["track"] in ("KPSS_B_MERKEZI", "KPSS_B_4B") and not m["pdf_verified"]:
            orig_rv = live_by_id[m["id"]].get("req_v2") or {}
            dept_lvl = (orig_rv.get("dept_by_edu") or {}).get("onlisans") or []
            assert len(dept_lvl) > 0, f"Doğrulanmamış bölüm-belirsiz KPSS_B ilan eligible_jobs içine sızdı: {m['id']} {m['title']}"

    assert len(r1["verify_guide_jobs"]) >= 5, f"Doğrulanmamış KPSS_B ilanları verify_guide_jobs'a gitmeli: {len(r1['verify_guide_jobs'])}"
    for vg in r1["verify_guide_jobs"]:
        assert vg["score"] <= 55 and vg["band"] == "Kılavuz İncelenmeli" and vg["needs_guide_verification"] is True

    pc1 = r1["profile_coaching"]
    assert pc1["language_advantage"] and "3163" in pc1["language_advantage"], f"language_advantage boş/eksik: {pc1}"
    assert "67.50" in pc1["score_diagnosis"] and "82" in pc1["score_diagnosis"], f"score_diagnosis dürüst band içermeli: {pc1['score_diagnosis']}"
    assert len(pc1["tactical_pillars"]) == 3, f"tactical_pillars tam 3 öğe olmalı: {len(pc1['tactical_pillars'])}"
    assert pc1["verified_count"] == len(r1["eligible_jobs"])
    assert pc1["verify_guide_count"] == len(r1["verify_guide_jobs"])
    assert pc1["near_miss_count"] == len(r1["near_miss_jobs"])

    # --- 2. Matched Row Test: Ön Lisans Adalet (3003) + B Ehliyet (6519) -> ID 1190 ELIGIBLE Sıra 3 (adet=13) ---
    r2 = py_results["V4_Adalet3003_WithB6519_675"]
    m1190 = next((m for m in r2["eligible_jobs"] if m.get("id") == 1190), None)
    assert m1190 is not None, "Adalet (3003) + 6519 adayı ID 1190'a ELIGIBLE olmalı!"
    assert m1190["pdf_verified"] is True
    assert any(p["sira"] == 3 and p["adet"] == 13 for p in m1190["matched_positions"]), (
        f"ID 1190 matched_positions sira==3 (adet==13) içermeli: {m1190['matched_positions']}"
    )

    # C sınıfı ehliyet (6551 -> 6519 DAG) da ID 1190'ı açmalı!
    r_dag = py_results["V4_Adalet3003_WithC6551_DAG"]
    assert any(m.get("id") == 1190 for m in r_dag["eligible_jobs"]), "6551 (C ehliyet) DAG ile 6519 (B ehliyet) şartını karşılamalı!"

    # --- 3. Near-Miss Coaching Test: Ön Lisans Adalet (3003) + certs=[] -> ID 1190 NEAR_MISS ---
    r3 = py_results["V4_Adalet3003_NoCert_675"]
    nm1190 = next((m for m in r3["near_miss_jobs"] if m.get("job_id") == 1190), None)
    assert nm1190 is not None, "Adalet (3003) + ehliyetsiz aday ID 1190'da NEAR_MISS olmalı!"
    assert "6519" in nm1190["missing_certs"], f"ID 1190 missing_certs 6519 içermeli: {nm1190['missing_certs']}"
    c1190 = nm1190.get("coaching")
    assert isinstance(c1190, dict), "NEAR_MISS kaydında coaching nesnesi olmalı!"
    assert c1190["acquire_weeks"] == 8, f"6519 acquire_weeks 8 olmalı: {c1190['acquire_weeks']}"
    assert any(g["code"] == "6519" and len(g["steps"]) >= 3 for g in c1190["guides"]), f"coaching.guides 6519 içermeli: {c1190['guides']}"
    assert c1190["urgency_badge"], "coaching.urgency_badge boş olmamalı!"
    assert c1190["unlock_90d_count"] >= 1, f"coaching.unlock_90d_count >= 1 olmalı: {c1190['unlock_90d_count']}"
    assert c1190["can_make_deadline"] is False, f"1 gün kala 8 haftalık ehliyet yetişmez (False): {c1190}"

    # --- 4. YDS gap > 10 kuralı: P3=85, İstatistik (4409), YDS=55 -> ID 1869 (YDS 70 şartlı) ELIMINATED (yds) ---
    r_yds = py_results["V4_Lisans_YDSGap_Check"]
    e1869 = next((e for e in r_yds["eliminated_jobs"] if e.get("id") == 1869), None)
    assert e1869 is not None and e1869["blocker_category"] == "yds", (
        f"Girilen YDS 55 vs baraj 70 (fark 15 > 10) -> ELIMINATED (yds) olmalı: {e1869}"
    )

    # --- 5. v4.1 Puan Türü Kilidi (karma + P3/P94 sızıntı engeli) ---
    # Ön Lisans (P93) adayı education_level="karma", score_type="P3" satırıyla ASLA eşleşmemeli!
    if 1659 in live_by_id:
        assert not any(m.get("id") == 1659 for m in r1["eligible_jobs"]), (
            "ID 1659 (karma + P3 satırı) Ön Lisans P93 (3163) adayı için eligible_jobs içine sızmamalı!"
        )
    karma_lock_job = {
        "id": 9991659,
        "institution": "Test Bakanlığı",
        "title": "Test 4/B Büro Personeli",
        "city": "Türkiye Geneli",
        "application_end_date": "2026-12-25",
        "req_v2": {
            "track": "KPSS_B_4B",
            "confidence": "high",
            "pdf_verified": True,
            "education_allowed": ["ortaogretim", "onlisans", "lisans"],
            "positions": [
                {
                    "sira": 1,
                    "unvan": "Büro Personeli",
                    "adet": 10,
                    "education_level": "karma",
                    "accepts_any_department": True,
                    "departments": [],
                    "osym_codes": [],
                    "score_type": "P3",
                    "min_kpss": 60,
                    "cert_codes": [],
                }
            ],
        },
    }
    py_kl = evaluate_profile_matches(v4_profiles[0], [karma_lock_job], [], OSYM_CODES, ref_date=REF_DATE)
    assert len(py_kl["eligible_jobs"]) == 0 and len(py_kl["eliminated_jobs"]) == 1, (
        f"karma+P3 satırı P93 adayını elemeli: {py_kl}"
    )
    assert py_kl["eliminated_jobs"][0]["blocker_category"] == "education"
    assert "P3" in (py_kl["eliminated_jobs"][0]["primary_blocker"] or ""), (
        f"Eleme gerekçesi Lisans (P3) belirtmeli: {py_kl['eliminated_jobs'][0]['primary_blocker']}"
    )

    print(
        f"✅ v4.0 SIFIR-HALÜSİNASYON + KOÇLUK + TAM PARİTE BAŞARILI! "
        f"({len(v4_profiles)} v4.0 profil × {len(all_live_jobs)} tüm canlı ilan Python <-> Node.js %100 BİT-EXACT!)"
    )


def test_p0_p1_rules_parity() -> None:
    """Faz 0 (P0) & Faz 1 (P1) yeni kurallarının Python <-> Node.js %100 bit-exact paritesini doğrular."""
    synth_jobs = [
        {
            "id": 9101,
            "institution": "Emniyet Genel Müdürlüğü",
            "title": "Sözleşmeli Pilot (Uçak) Alım İlanı",
            "position": "Sözleşmeli Pilot (Uçak)",
            "city": "Türkiye Geneli",
            "application_end_date": "2026-12-28",
        },
        {
            "id": 9102,
            "institution": "Sahil Güvenlik Komutanlığı",
            "title": "Uzman Erbaş ve Askeri Personel Alımı",
            "position": "Uzman Erbaş — Askerliğini Yapmış veya Muaf Olmak Şartıyla",
            "city": "Türkiye Geneli",
            "application_end_date": "2026-12-28",
        },
        {
            "id": 9103,
            "institution": "Et ve Süt Kurumu",
            "title": "İlköğretim Mezunu Sürekli İşçi Kura Alımı (İŞKUR)",
            "position": "Temizlik Görevlisi (İlköğretim)",
            "city": "Ankara",
            "application_end_date": "2026-12-28",
        },
        {
            "id": 9104,
            "institution": "Aile ve Sosyal Hizmetler Bakanlığı",
            "title": "EKPSS Engelli Memur Yerleştirmesi (Taban 75 Puan)",
            "position": "Memur — EKPSS En Az 75 Puan",
            "city": "Türkiye Geneli",
            "application_end_date": "2026-12-28",
            "req_v2": {
                "track": "EKPSS",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "EKPSS", "min_score": 75, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": ["4001"]},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": None, "min_age": None},
                "is_nationwide": True,
            },
        },
        {
            "id": 9105,
            "institution": "Gazi Üniversitesi Rektörlüğü",
            "title": "Öğretim Üyesi ve Araştırma Görevlisi Alımı",
            "position": "Araştırma Görevlisi",
            "city": "Türkiye Geneli / İlanda Belirtilen İller",
            "application_end_date": "2026-12-28",
        },
        {
            "id": 9106,
            "institution": "Zeytinburnu Belediye Başkanlığı",
            "title": "Büro Personeli Alımı (4001)",
            "position": "Büro Personeli (KPSS P3 En Az 70)",
            "city": "Türkiye Geneli / İlanda Belirtilen İller",
            "application_end_date": "2026-12-28",
        },
        {
            "id": 9107,
            "institution": "Hazine ve Maliye Bakanlığı",
            "title": "Stajyer Muhasebat Kontrolörü Giriş Sınavı (KPSS P48 En Az 80)",
            "position": "Stajyer Muhasebat Kontrolörü",
            "city": "Ankara",
            "application_end_date": "2026-12-28",
            "req_v2": {
                "track": "KPSS_A_KARIYER",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "KPSS_A", "min_score": 80, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": ["4421"]},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": 35, "min_age": None},
                "is_nationwide": True,
            },
        },
    ]

    cases = [
        ("Pilot_NoLicense", {"education_level": "lisans", "graduation_status": "mezun", "department_text": "İşletme", "kpss_scores": {"P3": 85.0}, "kpss_exam_date": "2026-09-06", "open_to_askeri": True}),
        ("Pilot_WithLicense", {"education_level": "lisans", "graduation_status": "mezun", "department_text": "İşletme", "kpss_scores": {"P3": 85.0}, "kpss_exam_date": "2026-09-06", "certificates_text": "SHGM CPL Pilot Lisansı", "open_to_askeri": True}),
        ("Mil_Tecilli", {"education_level": "ortaogretim", "graduation_status": "mezun", "kpss_scores": {"P94": 70.0}, "kpss_exam_date": "2026-10-25", "gender": "erkek", "military_status": "tecilli", "open_to_askeri": True}),
        ("Mil_Completed", {"education_level": "ortaogretim", "graduation_status": "mezun", "kpss_scores": {"P94": 70.0}, "kpss_exam_date": "2026-10-25", "gender": "erkek", "military_status": "yapildi", "open_to_askeri": True}),
        ("Ilkogretim_Kura", {"education_level": "ilkogretim", "graduation_status": "mezun", "open_to_iskur": True}),
        ("EKPSS_4Y_Valid", {"education_level": "lisans", "graduation_status": "mezun", "disability_status": "var", "ekpss_score": 80.0, "ekpss_exam_date": "2024-04-28"}),
        ("EKPSS_4Y_Expired", {"education_level": "lisans", "graduation_status": "mezun", "disability_status": "var", "ekpss_score": 80.0, "ekpss_exam_date": "2021-04-28"}),
        ("Acad_Disabled", {"education_level": "lisans", "graduation_status": "mezun", "academic_level": "doktora", "open_to_academic": False, "department_text": "İşletme", "kpss_scores": {"P3": 82.0}, "kpss_exam_date": "2026-09-06", "preferred_cities": ["Ankara"], "strict_city_only": True}),
        ("Acad_LowAles", {"education_level": "lisans", "graduation_status": "mezun", "academic_level": "doktora", "ales_score": 65.0, "open_to_academic": True, "department_text": "İşletme", "kpss_scores": {"P3": 82.0}, "kpss_exam_date": "2026-09-06", "preferred_cities": ["Ankara"], "strict_city_only": True}),
        ("KpssA_High", {"education_level": "lisans", "graduation_status": "mezun", "department_text": "İktisat", "kpss_scores": {"P3": 70.0}, "kpss_a_score": 84.5, "kpss_exam_date": "2026-09-06", "birth_year": 1998, "open_to_kpss_a": True}),
        ("KpssA_Low", {"education_level": "lisans", "graduation_status": "mezun", "department_text": "İktisat", "kpss_scores": {"P3": 85.0}, "kpss_a_score": 74.0, "kpss_exam_date": "2026-09-06", "birth_year": 1998, "open_to_kpss_a": True}),
    ]

    py_out: Dict[str, Any] = {}
    for cname, prof in cases:
        res = evaluate_profile_matches(prof, synth_jobs, [], OSYM_CODES, ref_date=REF_DATE)
        py_out[cname] = {
            "active_ids": sorted(m["id"] for m in res["active_matches"]),
            "elim": {e["id"]: (e["blocker_category"], e["primary_blocker"]) for e in res["eliminated_jobs"]},
            "checks": {m["id"]: [(c["gate"], c["state"], c["label"]) for c in m["checks"]] for m in res["active_matches"]},
        }

    js_driver = r"""
const fs = require("fs");
const engine = require("./website/assets/js/career_engine.js");
const inp = JSON.parse(fs.readFileSync(0, "utf8"));
const out = {};
for (const [cname, prof] of inp.cases) {
  const res = engine.evaluateAll(prof, inp.jobs, [], inp.osym_codes, { refDate: inp.ref_date });
  const elim = {};
  for (const e of res.eliminated_jobs) elim[e.id] = [e.blocker_category, e.primary_blocker];
  const checks = {};
  for (const m of res.active_matches) checks[m.id] = (m.checks || []).map(c => [c.gate, c.state, c.label]);
  out[cname] = {
    active_ids: res.active_matches.map(m => m.id).sort((a, b) => a - b),
    elim,
    checks
  };
}
process.stdout.write(JSON.stringify(out));
"""
    proc = subprocess.run(
        ["node", "-e", js_driver],
        input=json.dumps({"cases": cases, "jobs": synth_jobs, "osym_codes": OSYM_CODES, "ref_date": str(REF_DATE)}, ensure_ascii=False),
        text=True, encoding="utf-8", capture_output=True, check=True, cwd=str(ROOT_DIR),
    )
    js_out = json.loads(proc.stdout)

    for cname, _ in cases:
        py_c = py_out[cname]
        js_c = js_out[cname]
        assert py_c["active_ids"] == js_c["active_ids"], f"{cname} active_ids mismatch: PY={py_c['active_ids']} vs JS={js_c['active_ids']}"
        assert {str(k): list(v) for k, v in py_c["elim"].items()} == {str(k): list(v) for k, v in js_c["elim"].items()}, (
            f"{cname} elim mismatch: PY={py_c['elim']} vs JS={js_c['elim']}"
        )
        assert {str(k): [list(x) for x in v] for k, v in py_c["checks"].items()} == {str(k): v for k, v in js_c["checks"].items()}, (
            f"{cname} checks mismatch"
        )

    assert 9101 not in py_out["Pilot_NoLicense"]["active_ids"] and py_out["Pilot_NoLicense"]["elim"][9101][0] == "special_license"
    assert 9101 in py_out["Pilot_WithLicense"]["active_ids"]
    assert 9102 not in py_out["Mil_Tecilli"]["active_ids"] and py_out["Mil_Tecilli"]["elim"][9102][0] == "military"
    assert 9102 in py_out["Mil_Completed"]["active_ids"]
    assert 9103 in py_out["Ilkogretim_Kura"]["active_ids"]
    assert 9104 in py_out["EKPSS_4Y_Valid"]["active_ids"]
    assert 9104 not in py_out["EKPSS_4Y_Expired"]["active_ids"] and py_out["EKPSS_4Y_Expired"]["elim"][9104][0] == "kpss_expired"
    assert 9105 not in py_out["Acad_Disabled"]["active_ids"] and py_out["Acad_Disabled"]["elim"][9105][0] == "track"
    assert 9105 in py_out["Acad_LowAles"]["active_ids"] and any(c[1] == "WARN" and "ALES" in c[2] for c in py_out["Acad_LowAles"]["checks"][9105])
    assert 9106 not in py_out["Acad_LowAles"]["active_ids"] and py_out["Acad_LowAles"]["elim"][9106][0] == "city"
    assert 9107 in py_out["KpssA_High"]["active_ids"] and any(c[1] == "PASS" and "KPSS A" in c[2] for c in py_out["KpssA_High"]["checks"][9107])
    assert 9107 not in py_out["KpssA_Low"]["active_ids"] and py_out["KpssA_Low"]["elim"][9107][0] == "kpss_score"
    print("✅ P0+P1 Yeni Kural Parite Süiti (%100 Python <-> Node.js bit-exact) BAŞARILI!")


def test_v42_personal_conditions_and_pdf_verification_parity() -> None:
    """v4.2 kişisel şartlar (boy/kilo, tecrübe=0, tam doğum tarihi, KPSS yılı, satır-bazlı askerlik, ikamet) ve 3 kademeli doğrulama paritesi."""
    synth_jobs = [
        {
            "id": 9201,
            "institution": "Örnek Belediye Başkanlığı",
            "title": "Zabıta Memuru Alımı (Boy/Kilo + KPSS 2026)",
            "position": "Zabıta Memuru",
            "city": "Ankara",
            "application_end_date": "2026-12-28",
            "exam_date": "2027-02-15",
            "date_verified": True,
            "req_v2": {
                "track": "KPSS_B_MERKEZI",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "P3", "min_score": 60, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": ["4001"]},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": 30, "min_age": None, "basis": "exam_date"},
                "is_nationwide": True,
                "positions": [
                    {
                        "sira": 1,
                        "unvan": "Zabıta Memuru",
                        "adet": 2,
                        "education_level": "lisans",
                        "accepts_any_department": True,
                        "osym_codes": ["4001"],
                        "score_type": "P3",
                        "min_kpss": 60,
                        "max_age": 30,
                        "age_basis": "exam_date",
                        "height_min_male_cm": 167,
                        "height_min_female_cm": 160,
                        "weight_tolerance_kg": 10,
                        "kpss_years": [2026],
                    }
                ],
            },
        },
        {
            "id": 9202,
            "institution": "Örnek Üniversite Rektörlüğü",
            "title": "4/B Bilgisayar Mühendisi ve Koruma Görevlisi Alımı",
            "position": "Çoklu Kadro",
            "city": "Ankara",
            "application_end_date": "2026-12-28",
            "date_verified": True,
            "req_v2": {
                "track": "KPSS_B_4B",
                "confidence": "high",
                "pdf_verified": True,
                "is_4b": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "P3", "min_score": None, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": ["4001"]},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": None, "min_age": None},
                "is_nationwide": True,
                "positions": [
                    {
                        "sira": 1,
                        "unvan": "Bilgisayar Mühendisi",
                        "adet": 1,
                        "education_level": "lisans",
                        "accepts_any_department": True,
                        "osym_codes": ["4001"],
                        "score_type": "P3",
                        "min_experience_years": 3,
                    },
                    {
                        "sira": 2,
                        "unvan": "Koruma ve Güvenlik Görevlisi",
                        "adet": 1,
                        "education_level": "lisans",
                        "accepts_any_department": True,
                        "osym_codes": ["4001"],
                        "score_type": "P3",
                        "requires_military_completed": True,
                        "residence_city": "Ankara",
                        "min_birth_date": "1992-01-01",
                    },
                ],
            },
        },
        {
            "id": 9203,
            "institution": "Örnek Bakanlık",
            "title": "Tarih Doğrulanmamış Genel Memur Alımı",
            "position": "Memur",
            "city": "Türkiye Geneli",
            "application_end_date": "2026-12-28",
            "date_verified": False,
            "req_v2": {
                "track": "KPSS_B_MERKEZI",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "P3", "min_score": 60, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": ["4001"]},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": None, "min_age": None},
                "is_nationwide": True,
                "positions": [
                    {
                        "sira": 1,
                        "unvan": "Büro Personeli",
                        "adet": 1,
                        "education_level": "lisans",
                        "accepts_any_department": True,
                        "osym_codes": ["4001"],
                        "score_type": "P3",
                        "min_kpss": 60,
                    }
                ],
            },
        },
        {
            "id": 9204,
            "institution": "Örnek Belediye (Taranmış PDF)",
            "title": "Memur Alım İlanı",
            "position": "Memur",
            "city": "Türkiye Geneli",
            "application_end_date": "2026-12-28",
            "date_verified": False,
            "req_v2": {
                "track": "KPSS_B_MERKEZI",
                "confidence": "medium",
                "pdf_verified": False,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "P3", "min_score": None, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": []},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": None, "min_age": None},
                "is_nationwide": True,
                "positions": [],
            },
        },
        {
            "id": 9205,
            "institution": "Örnek Bakanlık (KPSS A)",
            "title": "Müfettiş Yardımcısı Giriş Sınavı",
            "position": "Müfettiş Yardımcısı",
            "city": "Ankara",
            "application_end_date": "2026-12-28",
            "date_verified": True,
            "req_v2": {
                "track": "KPSS_A_KARIYER",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "KPSS_A", "min_score": 80, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": ["4001"]},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": 35, "min_age": None, "basis": "jan1"},
                "is_nationwide": True,
                "positions": [
                    {
                        "sira": 1,
                        "unvan": "Müfettiş Yardımcısı",
                        "adet": 5,
                        "education_level": "lisans",
                        "accepts_any_department": True,
                        "osym_codes": ["4001"],
                        "score_type": "KPSS_A",
                        "kpss_score_types": ["P48"],
                        "min_kpss": 80,
                        "max_age": 35,
                        "age_basis": "jan1",
                    }
                ],
            },
        },
        {
            "id": 9206,
            "institution": "Örnek Kurum (Özel Sınav)",
            "title": "Özel Yarışma Sınavı ile Personel Alımı",
            "position": "Uzman",
            "city": "Ankara",
            "application_end_date": "2026-12-28",
            "date_verified": True,
            "req_v2": {
                "track": "BILISIM_375",
                "confidence": "high",
                "pdf_verified": True,
                "education_allowed": ["lisans"],
                "score_by_edu": {"lisans": {"score_type": "OZEL", "min_score": None, "is_kpss_free": False}},
                "dept_by_edu": {"lisans": ["4001"]},
                "certs_required": [],
                "yds": {"required": False, "min_level": None, "min_score": None},
                "age_rule": {"max_age": None, "min_age": None},
                "is_nationwide": True,
                "positions": [
                    {
                        "sira": 1,
                        "unvan": "Kıdemli Uzman",
                        "adet": 2,
                        "education_level": "lisans",
                        "accepts_any_department": True,
                        "osym_codes": ["4001"],
                        "score_type": "OZEL",
                        "min_kpss": None,
                    }
                ],
            },
        },
    ]

    cases = [
        ("FullPass", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1998, "birth_date": "1998-06-15", "height_cm": 175, "weight_kg": 75, "experience_years": 4, "military_status": "yapildi", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
        ("KpssA_Explicit", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 75.0}, "kpss_a_score": 84.0, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1998, "birth_date": "1998-06-15", "height_cm": 175, "weight_kg": 75, "experience_years": 4, "military_status": "yapildi", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
        ("ShortMale", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1998, "height_cm": 162, "weight_kg": 62, "experience_years": 0, "military_status": "yapildi", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
        ("OverWeight", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1998, "height_cm": 175, "weight_kg": 92, "experience_years": 0, "military_status": "yapildi", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
        ("OmitHW_Partial", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1998, "experience_years": 0, "military_status": "yapildi", "preferred_cities": ["Türkiye Geneli"]}),
        ("OldKpss2025", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2025-09-07", "gender": "erkek", "birth_year": 1998, "height_cm": 175, "weight_kg": 75, "experience_years": 0, "military_status": "yapildi", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
        ("TecilliMale_Exp0", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1998, "height_cm": 175, "weight_kg": 75, "experience_years": 0, "military_status": "tecilli", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
        ("DiffResidence", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1998, "height_cm": 175, "weight_kg": 75, "experience_years": 0, "military_status": "yapildi", "residence_city": "İzmir", "preferred_cities": ["Türkiye Geneli"]}),
        ("AgeCutoffExact", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1996, "birth_date": "1996-02-01", "height_cm": 175, "weight_kg": 75, "experience_years": 0, "military_status": "yapildi", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
        ("BirthCutoff1991", {"education_level": "lisans", "graduation_status": "mezun", "dept_osym_codes": ["4001"], "kpss_scores": {"P3": 80.0}, "kpss_exam_date": "2026-09-06", "gender": "erkek", "birth_year": 1991, "birth_date": "1991-12-31", "height_cm": 175, "weight_kg": 75, "experience_years": 4, "military_status": "yapildi", "residence_city": "Ankara", "preferred_cities": ["Türkiye Geneli"]}),
    ]

    def _pack(res: Dict[str, Any]) -> Dict[str, Any]:
        by_id: Dict[str, Any] = {}
        for bk in ("active_matches", "verify_guide_jobs", "near_miss_jobs", "eliminated_jobs"):
            for r in res[bk]:
                by_id[str(r["id"])] = {
                    "bucket": r["bucket"],
                    "verification_level": r.get("verification_level"),
                    "manual_verify_items": r.get("manual_verify_items") or [],
                    "blocker_category": r.get("blocker_category"),
                    "primary_blocker": r.get("primary_blocker"),
                    "rows": [(p.get("sira"), p.get("row_status"), p.get("reason") or "") for p in (r.get("all_positions") or [])],
                }
        return by_id

    py_out = {cname: _pack(evaluate_profile_matches(prof, synth_jobs, [], OSYM_CODES, ref_date=REF_DATE)) for cname, prof in cases}

    js_driver = r"""
const fs = require("fs");
const engine = require("./website/assets/js/career_engine.js");
const inp = JSON.parse(fs.readFileSync(0, "utf8"));
const out = {};
for (const [cname, prof] of inp.cases) {
  const res = engine.evaluateAll(prof, inp.jobs, [], inp.osym_codes, { refDate: inp.ref_date });
  const byId = {};
  for (const bk of ["active_matches", "verify_guide_jobs", "near_miss_jobs", "eliminated_jobs"]) {
    for (const r of res[bk]) {
      byId[String(r.id)] = {
        bucket: r.bucket,
        verification_level: r.verification_level === undefined ? null : r.verification_level,
        manual_verify_items: r.manual_verify_items || [],
        blocker_category: r.blocker_category || null,
        primary_blocker: r.primary_blocker || null,
        rows: (r.all_positions || []).map(p => [p.sira, p.row_status, p.reason || ""])
      };
    }
  }
  out[cname] = byId;
}
process.stdout.write(JSON.stringify(out));
"""
    proc = subprocess.run(
        ["node", "-e", js_driver],
        input=json.dumps({"cases": cases, "jobs": synth_jobs, "osym_codes": OSYM_CODES, "ref_date": str(REF_DATE)}, ensure_ascii=False),
        text=True, encoding="utf-8", capture_output=True, check=True, cwd=str(ROOT_DIR),
    )
    js_out = json.loads(proc.stdout)

    for cname, _ in cases:
        for jid in ("9201", "9202", "9203", "9204", "9205", "9206"):
            py_j = py_out[cname][jid]
            js_j = js_out[cname][jid]
            # Convert tuples to lists for JSON comparison
            py_norm = {**py_j, "rows": [list(x) for x in py_j["rows"]]}
            assert py_norm == js_j, f"v4.2 parity mismatch [{cname} #{jid}]: PY={py_norm} vs JS={js_j}"

    def _rstat(cname: str, jid: str):
        return [(x[0], x[1]) for x in py_out[cname][jid]["rows"]]

    # Domain assertions
    assert py_out["FullPass"]["9201"]["bucket"] == "ELIGIBLE" and py_out["FullPass"]["9201"]["verification_level"] == "PDF_FULL"
    assert py_out["FullPass"]["9202"]["bucket"] == "ELIGIBLE" and _rstat("FullPass", "9202") == [(1, "eligible"), (2, "eligible")]
    assert py_out["FullPass"]["9203"]["verification_level"] == "PDF_PARTIAL" and any("tarih" in x.lower() for x in py_out["FullPass"]["9203"]["manual_verify_items"])
    assert py_out["FullPass"]["9204"]["bucket"] == "VERIFY_GUIDE" and py_out["FullPass"]["9204"]["verification_level"] == "GUIDE_REQUIRED"
    assert py_out["FullPass"]["9205"]["verification_level"] == "PDF_PARTIAL" and any("P48" in x and "P3" in x for x in py_out["FullPass"]["9205"]["manual_verify_items"])
    assert py_out["KpssA_Explicit"]["9205"]["verification_level"] == "PDF_PARTIAL" and any("P48" in x and "ÖSYM" in x for x in py_out["KpssA_Explicit"]["9205"]["manual_verify_items"])
    assert py_out["FullPass"]["9206"]["verification_level"] == "PDF_PARTIAL" and any("özel" in x.lower() for x in py_out["FullPass"]["9206"]["manual_verify_items"])

    assert py_out["ShortMale"]["9201"]["bucket"] == "ELIMINATED" and py_out["ShortMale"]["9201"]["blocker_category"] == "height_weight"
    assert py_out["ShortMale"]["9201"]["manual_verify_items"] == []
    assert py_out["OverWeight"]["9201"]["bucket"] == "ELIMINATED" and py_out["OverWeight"]["9201"]["blocker_category"] == "height_weight"
    assert py_out["OmitHW_Partial"]["9201"]["bucket"] == "ELIGIBLE" and py_out["OmitHW_Partial"]["9201"]["verification_level"] == "PDF_PARTIAL"
    assert _rstat("OmitHW_Partial", "9202") == [(1, "eliminated"), (2, "eligible")]
    assert py_out["OmitHW_Partial"]["9202"]["verification_level"] == "PDF_PARTIAL"

    assert py_out["OldKpss2025"]["9201"]["bucket"] == "ELIMINATED" and py_out["OldKpss2025"]["9201"]["blocker_category"] == "kpss_year"
    assert py_out["TecilliMale_Exp0"]["9202"]["bucket"] == "ELIMINATED"
    assert _rstat("TecilliMale_Exp0", "9202") == [(1, "eliminated"), (2, "eliminated")]
    assert "askerlik" in py_out["TecilliMale_Exp0"]["9202"]["rows"][1][2].lower()
    assert py_out["DiffResidence"]["9202"]["bucket"] == "ELIMINATED"
    assert _rstat("DiffResidence", "9202") == [(1, "eliminated"), (2, "eliminated")]
    assert py_out["DiffResidence"]["9202"]["blocker_category"] == "experience"
    assert "ikamet" in py_out["DiffResidence"]["9202"]["rows"][1][2].lower()

    # 1996-02-01 on exam_date=2027-02-15 -> exact age 31 (> 30) -> ELIMINATED
    assert py_out["AgeCutoffExact"]["9201"]["bucket"] == "ELIMINATED" and py_out["AgeCutoffExact"]["9201"]["blocker_category"] == "age"
    # 1991-12-31 on min_birth_date=1992-01-01 -> s2 eliminated, s1 (exp=4>=3) eligible!
    assert py_out["BirthCutoff1991"]["9202"]["bucket"] == "ELIGIBLE"
    assert _rstat("BirthCutoff1991", "9202") == [(1, "eligible"), (2, "eliminated")]

    print("✅ v4.2 Kişisel Şartlar + 3 Kademeli Doğrulama Parite Süiti (%100 Python <-> Node.js bit-exact) BAŞARILI!")


if __name__ == "__main__":
    test_unit_domain_rules()
    test_full_parity_and_invariants()
    test_v4_zero_hallucination_and_coaching_parity()
    test_p0_p1_rules_parity()
    test_v42_personal_conditions_and_pdf_verification_parity()
