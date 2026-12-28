"""
Resmi PDF tarih & bilgi doğrulama (zero-hallucination) hattı birim testleri.
Harici DB/loguru bağımlılığı olmadan doğrudan yerel PDF ve kod üzerinde çalışır.
"""
from __future__ import annotations

import ast
import re
import sys
import unittest
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modules import official_doc_verifier as odv

DOCS_DIR = ROOT_DIR / "docs" / "documents"


def _load_sbb_parse_turkish_date_range(fake_now: datetime):
    """scrapers/kamu_ilan_sbb.py içindeki gerçek parse_turkish_date_range fonksiyonunu loguru olmadan yükler."""
    src_path = ROOT_DIR / "scrapers" / "kamu_ilan_sbb.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=str(src_path))
    wanted_nodes = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "TURKISH_MONTHS":
                    wanted_nodes.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "parse_turkish_date_range":
            wanted_nodes.append(node)

    class _FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fake_now

    ns: Dict[str, Any] = {
        "re": re,
        "Optional": Optional,
        "Tuple": Tuple,
        "datetime": _FakeDatetime,
    }
    mod = ast.Module(body=wanted_nodes, type_ignores=[])
    exec(compile(mod, str(src_path), "exec"), ns)
    return ns["parse_turkish_date_range"]


class TestOfficialDocVerifierRealPdfs(unittest.TestCase):
    def _verify_pdf(self, filename: str, pub_date: Optional[date] = None) -> Dict[str, Any]:
        pdf_path = DOCS_DIR / filename
        self.assertTrue(pdf_path.exists(), f"Missing fixture PDF: {pdf_path}")
        meta = odv.extract_pdf_text_and_meta(pdf_path.read_bytes())
        dates = odv.extract_application_dates(meta["text"], publish_date=pub_date, today=date(2026, 12, 27))
        flags = odv.detect_document_flags(meta["text"])
        return {"meta": meta, "dates": dates, "flags": flags}

    def test_sbb_2337_rize_pazar(self) -> None:
        r = self._verify_pdf("sbb_2337.pdf", pub_date=date(2026, 12, 27))
        self.assertFalse(r["meta"]["is_scanned_pdf"])
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2027-02-15")
        self.assertEqual(r["dates"]["application_end_date"], "2027-02-17")
        self.assertEqual(r["dates"]["exam_date"], "2027-02-26")

    def test_sbb_2338_yozgat_saraykent(self) -> None:
        r = self._verify_pdf("sbb_2338.pdf", pub_date=date(2026, 12, 27))
        self.assertFalse(r["meta"]["is_scanned_pdf"])
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2027-02-01")
        self.assertEqual(r["dates"]["application_end_date"], "2027-02-03")
        self.assertEqual(r["dates"]["exam_date"], "2027-02-16")
        self.assertEqual(r["dates"]["application_method"], "Sadece Şahsen")

    def test_sbb_2336(self) -> None:
        r = self._verify_pdf("sbb_2336.pdf", pub_date=date(2026, 12, 26))
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2027-02-08")
        self.assertEqual(r["dates"]["application_end_date"], "2027-02-12")
        self.assertEqual(r["dates"]["exam_date"], "2027-03-05")

    def test_sbb_2332(self) -> None:
        r = self._verify_pdf("sbb_2332.pdf", pub_date=date(2026, 12, 26))
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2027-02-08")
        self.assertEqual(r["dates"]["application_end_date"], "2027-02-10")
        self.assertEqual(r["dates"]["exam_date"], "2027-02-25")

    def test_sbb_2335_scanned_pdf_detected(self) -> None:
        r = self._verify_pdf("sbb_2335.pdf", pub_date=date(2026, 12, 26))
        self.assertTrue(r["meta"]["is_scanned_pdf"])

    def test_sbb_2259_cancellation_detected(self) -> None:
        r = self._verify_pdf("sbb_2259.pdf", pub_date=date(2026, 12, 22))
        self.assertTrue(r["flags"]["is_cancellation_or_correction"])

    def test_sbb_1869(self) -> None:
        r = self._verify_pdf("sbb_1869.pdf")
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2026-12-25")
        self.assertEqual(r["dates"]["application_end_date"], "2027-01-11")

    def test_sbb_2151_time_suffix_range(self) -> None:
        r = self._verify_pdf("sbb_2151.pdf")
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2026-12-14")
        self.assertEqual(r["dates"]["application_end_date"], "2026-12-23")

    def test_sbb_2132_connector_range(self) -> None:
        r = self._verify_pdf("sbb_2132.pdf")
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2026-12-17")
        self.assertEqual(r["dates"]["application_end_date"], "2027-01-04")

    def test_sbb_2152_weekday_dan_connector(self) -> None:
        r = self._verify_pdf("sbb_2152.pdf")
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2026-12-28")
        self.assertEqual(r["dates"]["application_end_date"], "2027-01-08")
        self.assertEqual(r["dates"]["exam_date"], "2027-04-11")

    def test_sbb_2148_bracketed_range(self) -> None:
        r = self._verify_pdf("sbb_2148.pdf")
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2026-12-14")
        self.assertEqual(r["dates"]["application_end_date"], "2026-12-29")

    def test_sbb_1786_baslayip_comma_range(self) -> None:
        r = self._verify_pdf("sbb_1786.pdf")
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2026-12-14")
        self.assertEqual(r["dates"]["application_end_date"], "2026-12-18")

    def test_sbb_1876_noterlik_non_recruitment(self) -> None:
        r = self._verify_pdf("sbb_1876.pdf")
        self.assertTrue(r["flags"]["is_non_recruitment"])

    def test_sbb_2200_schedule_table_range(self) -> None:
        r = self._verify_pdf("sbb_2200.pdf")
        self.assertTrue(r["dates"]["date_verified"])
        self.assertEqual(r["dates"]["application_start_date"], "2026-12-09")
        self.assertEqual(r["dates"]["application_end_date"], "2026-12-23")


class TestOfficialDocVerifierLogic(unittest.TestCase):
    def test_relative_duration_with_apostrophe_space(self) -> None:
        text = (
            "BAŞVURU YERİ VE ŞEKLİ\n"
            "Adaylar başvurularını şahsen yapmalıdırlar. "
            "Başvurular ilanın Resmî Gazete ’de yayımlandığı tarihten itibaren 15 (on beş) gündür. "
            "Detaylı bilgi üniversitemiz web sitesindedir."
        )
        res = odv.extract_application_dates(text, publish_date=date(2026, 12, 21), today=date(2026, 12, 27))
        self.assertTrue(res["date_verified"])
        self.assertEqual(res["application_start_date"], "2026-12-21")
        self.assertEqual(res["application_end_date"], "2027-01-05")
        self.assertEqual(res["date_source"], "pdf_relative_duration")

    def test_disqualification_guards_reject_law_birth_gazette_and_exam_dates(self) -> None:
        text = (
            "GENEL ŞARTLAR\n"
            "13/10/1983 tarihli ve 2918 sayılı Karayolları Trafik Kanunu uyarınca sürücü belgesine sahip olmak.\n"
            "01/01/1996 tarihinden sonra doğmuş olmak gerekmektedir.\n"
            "06.11.2026 tarihli ve 33422 sayılı Resmî Gazete’de yayımlanan duyuru hatırlatılır.\n"
            "Sınav tarihi: 26/02/2027 günü saat 10:00'da yapılacaktır.\n"
            "Bu metinde hiçbir başvuru tarih aralığı verilmemiştir ve adaylar kılavuzu takip etmelidir."
        )
        res = odv.extract_application_dates(text, publish_date=date(2026, 12, 27), today=date(2026, 12, 27))
        self.assertFalse(res["date_verified"])
        self.assertEqual(res["application_start_date"], "")
        self.assertEqual(res["application_end_date"], "")

    def test_sbb_year_rollover_dec_to_feb(self) -> None:
        fn = _load_sbb_parse_turkish_date_range(datetime(2026, 12, 27, 12, 0))
        sd, ed = fn("15 Şubat - 17 Şubat")
        self.assertEqual(sd, datetime(2027, 2, 15))
        self.assertEqual(ed, datetime(2027, 2, 17))

        sd2, ed2 = fn("25 Aralık - 11 Ocak")
        self.assertEqual(sd2, datetime(2026, 12, 25))
        self.assertEqual(ed2, datetime(2027, 1, 11))

    def test_heal_institution_il_ozel_idaresi(self) -> None:
        healed = odv._heal_institution_name("Bilecik İl Özel", "Bilecik İl Özel İdaresinden: 1 Memur Alımı")
        self.assertEqual(healed, "Bilecik İl Özel İdaresi")

    def test_no_synthetic_deadline_fabrications_in_scrapers(self) -> None:
        scraper_files = [
            "scrapers/resmi_gazete.py",
            "scrapers/kariyer_kapisi.py",
            "scrapers/ilan_gov_tr.py",
            "scrapers/csb_yerel_yonetimler.py",
            "scrapers/iskur_kamu.py",
            "scrapers/ministry_portals.py",
            "scrapers/manager.py",
        ]
        bad_rx = re.compile(r"timedelta\s*\(\s*days\s*=\s*(?:15|12)\s*\)")
        for rel in scraper_files:
            content = (ROOT_DIR / rel).read_text(encoding="utf-8")
            self.assertIsNone(bad_rx.search(content), f"Found synthetic deadline timedelta in {rel}")

    def test_reconcile_verified_dates_rejects_ungrounded_llm_hallucination(self) -> None:
        doc_text = "Kurumumuzca personel alımı yapılacaktır. Başvuru şartları ekli kılavuzda yer almaktadır. Detaylar web sitemizde."
        det_empty = {
            "date_verified": False,
            "application_start_date": "",
            "application_end_date": "",
            "exam_date": None,
            "application_date_quote": "",
            "date_source": "none",
            "date_confidence": "low",
            "application_method": "",
        }
        llm_hallucinated = {
            "application_start_date": "2027-03-10",
            "application_end_date": "2027-03-25",
            "application_date_quote": "10 Mart 2027 - 25 Mart 2027",
        }
        out = odv.reconcile_verified_dates(det_empty, llm_hallucinated, doc_text)
        self.assertFalse(out["date_verified"])
        self.assertEqual(out["application_end_date"], "")

    def test_synthesize_neutralizes_synthetic_15d_and_fills_verified_fields(self) -> None:
        job_dict = {
            "source_name": "Resmi Gazete",
            "date_interval": "Son Başvuru: 11 Ocak 2027",
            "application_start_date": "2026-12-27",
            "application_end_date": "2027-01-11",
            "total_positions": 1,
            "is_exact_quota": False,
            "quota_display": "Resmi Kılavuzda",
            "education_level": "Resmi Kılavuzda Belirtilmiştir",
            "kpss_requirement": "Resmi İlanda Belirtilmiştir",
        }
        req_v2 = {
            "pdf_verified": True,
            "positions": [
                {"unvan": "Zabıta Memuru", "adet": 2, "education_level": "onlisans", "score_type": "P93", "min_kpss": 70},
                {"unvan": "Mühendis", "adet": 3, "education_level": "lisans", "score_type": "P3", "min_kpss": 75},
            ],
        }
        # 1. Doğrulanmamış +15g nötralize edilmeli, quota/kpss/edu doldurulmalı
        synth = odv.synthesize_verified_display_fields(job_dict, req_v2, doc_facts=None, today=date(2026, 12, 27))
        self.assertFalse(synth["date_verified"])
        self.assertEqual(synth["date_source"], "neutralized_synthetic")
        self.assertEqual(synth["application_end_date"], "")
        self.assertEqual(synth["date_interval"], "Resmi Kılavuzda")
        self.assertEqual(synth["total_positions"], 5)
        self.assertEqual(synth["quota_display"], "5 Kişi")
        self.assertNotIn("Belirtilmiştir", synth["education_level"])
        self.assertNotIn("Belirtilmiştir", synth["kpss_requirement"])

        # 2. Doğrulanmış gelecek tarihli PDF -> YAKINDA BAŞLIYOR
        facts = {
            "date_verified": True,
            "date_source": "pdf_explicit_range",
            "date_confidence": "high",
            "application_start_date": "2027-02-15",
            "application_end_date": "2027-02-17",
            "exam_date": "2027-02-26",
            "application_method": "Sadece Şahsen",
        }
        synth2 = odv.synthesize_verified_display_fields(job_dict, req_v2, doc_facts=facts, today=date(2026, 12, 27))
        self.assertTrue(synth2["date_verified"])
        self.assertTrue(synth2["is_upcoming"])
        self.assertEqual(synth2["status"], "YAKINDA BAŞLIYOR")
        self.assertEqual(synth2["date_interval"], "15 Şubat 2027 - 17 Şubat 2027")
        self.assertEqual(synth2["exam_date_str"], "26 Şubat 2027")
        self.assertEqual(synth2["application_method"], "Sadece Şahsen")

    def test_kariyer_kapisi_hyphenated_synthetic_15d_neutralized(self) -> None:
        kk_job = {
            "source_name": "Kariyer Kapısı (CBİKO)",
            "date_interval": "01 Şubat 2027 - 16 Şubat 2027",
            "application_start_date": "2027-02-01",
            "application_end_date": "2027-02-16",
        }
        synth = odv.synthesize_verified_display_fields(kk_job, {}, doc_facts=None, today=date(2026, 12, 27))
        self.assertFalse(synth["date_verified"])
        self.assertEqual(synth["date_source"], "neutralized_synthetic")
        self.assertEqual(synth["application_end_date"], "")

    def test_canonical_inst_key_deduplicates_variants(self) -> None:
        self.assertEqual(
            odv._canonical_inst_key_local("İstanbul İli Zeytinburnu Belediye Başkanlığı"),
            odv._canonical_inst_key_local("ZEYTİNBURNU BELEDİYE BAŞKANLIĞI"),
        )
        self.assertEqual(
            odv._canonical_inst_key_local("T.C. CUMHURBAŞKANLIĞI DİYANET İŞLERİ BAŞKANLIĞI"),
            odv._canonical_inst_key_local("DİYANET İŞLERİ BAŞKANLIĞI"),
        )
        self.assertEqual(
            odv._canonical_inst_key_local("ANKARA MALİYE BAKANLIĞI MUHASEBAT GENEL MÜDÜRLÜĞÜ"),
            odv._canonical_inst_key_local("HAZİNE VE MALİYE BAKANLIĞI"),
        )
        self.assertEqual(
            odv._canonical_inst_key_local("SAĞLIK BAKANLIĞI SAĞLIK BİLGİ SİSTEMLERİ GENEL MÜDÜRLÜĞÜ"),
            odv._canonical_inst_key_local("SAĞLIK BAKANLIĞI"),
        )
        self.assertEqual(
            odv._dedup_role_bucket_local({"title": "DHMİ ARFF Memuru Alımı"}),
            "arff",
        )
        self.assertNotEqual(
            odv._dedup_role_bucket_local({"title": "DHMİ ARFF Memuru Alımı"}),
            odv._dedup_role_bucket_local({"title": "Stajyer Hava Trafik Kontrolörü Alımı"}),
        )


class TestOfficialDocVerifierV42Conditions(unittest.TestCase):
    def _load_pdf_text(self, filename: str) -> str:
        pdf_path = DOCS_DIR / filename
        self.assertTrue(pdf_path.exists(), f"Missing fixture PDF: {pdf_path}")
        meta = odv.extract_pdf_text_and_meta(pdf_path.read_bytes())
        return meta["text"]

    def test_657_dmk_military_safety_guard(self) -> None:
        safe_cases = [
            "Erkek adaylar için askerlik durumu itibarıyla; askerlikle ilgisi bulunmamak, askerlik çağına gelmemiş bulunmak, veya askerlik hizmetini yapmış yahut ertelenmiş veya yedek sınıfa geçirilmiş olmak.",
            "Erkek adaylar için askerliğini yapmış, muaf veya tecilli olmak.",
            "Askerlik durumu bakımından ilişiği bulunmamak.",
        ]
        for txt in safe_cases:
            pc = odv.extract_personal_conditions_from_text(txt)
            self.assertFalse(pc["requires_military_completed"], f"False positive on: {txt}")

        strict_txt = "Erkek adaylar için fiilen askerlik hizmetini yapmış veya muaf olmak şartı aranmaktadır."
        pc_strict = odv.extract_personal_conditions_from_text(strict_txt)
        self.assertTrue(pc_strict["requires_military_completed"])

    def test_zabita_itfaiye_height_weight_and_mimar_scoping_guard(self) -> None:
        txt_2220 = self._load_pdf_text("sbb_2220.pdf")
        pc_2220 = odv.extract_personal_conditions_from_text(txt_2220)
        self.assertEqual(pc_2220["height_min_male_cm"], 167)
        self.assertEqual(pc_2220["height_min_female_cm"], 160)
        self.assertEqual(pc_2220["weight_tolerance_kg"], 10)
        self.assertEqual(pc_2220["max_age"], 30)
        self.assertEqual(pc_2220["kpss_years"], [2026])

        txt_2337 = self._load_pdf_text("sbb_2337.pdf")
        rows_2337 = [
            {"sira": 1, "unvan": "Mimar", "education_level": "lisans", "osym_codes": ["4503"], "cert_codes": ["6519"]},
            {"sira": 2, "unvan": "Zabıta Memuru", "education_level": "lisans", "gender": "kadin", "osym_codes": ["4431"], "cert_codes": ["6519"]},
            {"sira": 3, "unvan": "Zabıta Memuru", "education_level": "lisans", "gender": "erkek", "osym_codes": ["4431"], "cert_codes": ["6519"]},
        ]
        enriched, _ = odv.enrich_positions_with_pdf_conditions(rows_2337, doc_text=txt_2337)
        self.assertIsNone(enriched[0].get("height_min_male_cm"))
        self.assertIsNone(enriched[0].get("height_min_female_cm"))
        self.assertIsNone(enriched[0].get("max_age"))
        self.assertEqual(enriched[1].get("height_min_female_cm"), 160)
        self.assertIsNone(enriched[1].get("height_min_male_cm"))
        self.assertEqual(enriched[2].get("height_min_male_cm"), 167)
        self.assertIsNone(enriched[2].get("height_min_female_cm"))

    def test_dual_license_ogg_and_hygiene_cert_fixes(self) -> None:
        # #2103 Mersin İtfaiye: dual ['6552','6551'] -> ['6551']
        row_2103 = [{"sira": 1, "unvan": "İtfaiye Eri", "cert_codes": ["6552", "6551"], "special_notes": ["En az (C) sınıfı sürücü belgesine sahip olmak"]}]
        en_2103, _ = odv.enrich_positions_with_pdf_conditions(row_2103, doc_text=self._load_pdf_text("sbb_2103.pdf"))
        self.assertEqual(en_2103[0]["cert_codes"], ["6551"])

        # #2180 Konya İtfaiye s1: dual ['6552','6551'] -> ['6551']
        row_2180 = [{"sira": 1, "unvan": "İtfaiye Eri", "cert_codes": ["6552", "6551"], "special_notes": ["En az (C) sınıfı sürücü belgesi"]}]
        en_2180, _ = odv.enrich_positions_with_pdf_conditions(row_2180, doc_text=self._load_pdf_text("sbb_2180.pdf"))
        self.assertEqual(en_2180[0]["cert_codes"], ["6551"])

        # #2280 Balıkesir Üni. (yerel PDF yok, önbellek/not metni): silahlı/silahsız ÖGG ['6218'] -> ['6217']
        row_2280 = [{"sira": 1, "unvan": "Koruma ve Güvenlik Görevlisi", "cert_codes": ["6218"], "special_notes": ["Silahlı/silahsız özel güvenlik görevlisi kimlik kartı"]}]
        en_2280, _ = odv.enrich_positions_with_pdf_conditions(row_2280, doc_text="Silahlı/silahsız özel güvenlik görevlisi kimlik kartına sahip olmak.")
        self.assertEqual(en_2280[0]["cert_codes"], ["6217"])

        # #2145 Tespihçi: bogus hygiene 6229 stripped
        row_2145 = [{"sira": 2, "unvan": "Destek Personeli (Tespihçi)", "cert_codes": ["6229"], "special_notes": ["En az 3 yıl mesleki tecrübe"]}]
        en_2145, _ = odv.enrich_positions_with_pdf_conditions(row_2145, doc_text=self._load_pdf_text("sbb_2145.pdf"))
        self.assertNotIn("6229", en_2145[0]["cert_codes"])

    def test_2148_multirow_scoping_guard(self) -> None:
        txt_2148 = self._load_pdf_text("sbb_2148.pdf")
        rows_2148 = [
            {"sira": 1, "unvan": "Destek Personeli (Hastane Temizlik Hizmetleri)", "education_level": "ortaogretim", "osym_codes": ["2001"], "special_notes": ["01.01.1991 ve sonrası doğumlu olmak"]},
            {"sira": 2, "unvan": "Destek Personeli (Temizlik Hizmetleri)", "education_level": "ortaogretim", "osym_codes": ["2001"], "special_notes": ["01.01.1991 ve sonrası doğumlu olmak"]},
            {"sira": 4, "unvan": "Mühendis (Bilgisayar)", "education_level": "lisans", "osym_codes": ["4531"], "special_notes": []},
            {"sira": 5, "unvan": "Koruma ve Güvenlik Görevlisi", "education_level": "onlisans", "osym_codes": ["3389"], "cert_codes": ["6217"], "special_notes": ["En az 175 cm boy", "Askerliğini yapmış veya muaf olmak"]},
        ]
        en, _ = odv.enrich_positions_with_pdf_conditions(rows_2148, doc_text=txt_2148)
        self.assertEqual(en[0].get("min_birth_date"), "1991-01-01")
        self.assertEqual(en[1].get("min_birth_date"), "1991-01-01")
        # Mühendis (Bilgisayar) must stay clean (only kpss_years=[2026])
        self.assertIsNone(en[2].get("min_birth_date"))
        self.assertIsNone(en[2].get("height_min_male_cm"))
        self.assertFalse(bool(en[2].get("requires_military_completed")))
        self.assertEqual(en[2].get("kpss_years"), [2026])
        # Koruma ve Güvenlik Görevlisi keeps strict rules
        self.assertEqual(en[3].get("height_min_male_cm"), 175)
        self.assertTrue(bool(en[3].get("requires_military_completed")))
        self.assertEqual(en[3].get("cert_codes"), ["6217"])

    def test_2152_birth_cutoff_and_2144_dual_experience(self) -> None:
        pc_2152 = odv.extract_personal_conditions_from_text(self._load_pdf_text("sbb_2152.pdf"))
        self.assertEqual(pc_2152["min_birth_date"], "1992-01-01")
        self.assertEqual(pc_2152["max_age"], 35)
        self.assertEqual(pc_2152["age_basis"], "jan1")

        txt_2144 = self._load_pdf_text("sbb_2144.pdf")
        pc_2144 = odv.extract_personal_conditions_from_text(txt_2144)
        self.assertEqual(pc_2144["min_experience_years"], 3)
        rows_2144 = [
            {"sira": 1, "unvan": "Kıdemli Yazılım Geliştirme Uzmanı (Java)", "special_notes": ["En az 5 yıl mesleki tecrübe"]},
            {"sira": 2, "unvan": "Frontend Yazılım Geliştirme Uzmanı", "special_notes": ["En az 3 yıl mesleki tecrübe"]},
            {"sira": 3, "unvan": "Sistem Uzmanı", "special_notes": ["En az 3 yıl mesleki tecrübe"]},
        ]
        en_2144, _ = odv.enrich_positions_with_pdf_conditions(rows_2144, doc_text=txt_2144)
        self.assertEqual(en_2144[0]["min_experience_years"], 5)
        self.assertEqual(en_2144[1]["min_experience_years"], 3)
        self.assertEqual(en_2144[2]["min_experience_years"], 3)

    def test_2152_p48_autofix_and_2167_row_split(self) -> None:
        # #2152: PDF exclusively uses KPSSP48 -> P3 auto-corrected to KPSS_A + ["P48"]
        rows_2152 = [{"sira": 1, "unvan": "Stajyer Muhasebat Kontrolörü", "score_type": "P3", "min_kpss": 80, "departments": ["İktisat"]}]
        en_2152, meta_2152 = odv.enrich_positions_with_pdf_conditions(rows_2152, doc_text=self._load_pdf_text("sbb_2152.pdf"))
        self.assertEqual(en_2152[0]["score_type"], "KPSS_A")
        self.assertEqual(en_2152[0]["kpss_score_types"], ["P48"])
        self.assertEqual(meta_2152["kpss_score_types"], ["P48"])

        # #2167: s1 İİBF -> P48, s2 Hukuk -> P4
        rows_2167 = [
            {"sira": 1, "unvan": "Müfettiş Yardımcısı", "score_type": "KPSS_A", "min_kpss": 80, "departments": ["İktisadi ve İdari Bilimler", "Siyasal Bilgiler", "İktisat"]},
            {"sira": 2, "unvan": "Müfettiş Yardımcısı", "score_type": "KPSS_A", "min_kpss": 80, "departments": ["Hukuk"]},
        ]
        en_2167, meta_2167 = odv.enrich_positions_with_pdf_conditions(rows_2167, doc_text=self._load_pdf_text("sbb_2167.pdf"))
        self.assertEqual(en_2167[0]["kpss_score_types"], ["P48"])
        self.assertEqual(en_2167[1]["kpss_score_types"], ["P4"])
        self.assertEqual(meta_2167["kpss_score_types"], ["P4", "P48"])

    def test_resolve_official_doc_url_and_telegram_digest(self) -> None:
        import html as html_mod
        from typing import List

        src_path = ROOT_DIR / "scripts" / "notify_career_matches.py"
        tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=str(src_path))
        want_fns = {
            "_safe_https_url",
            "resolve_official_doc_url",
            "build_site_job_url",
            "_shortlist_badge_tr",
            "format_telegram_digest_html",
        }
        nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want_fns]
        ns: Dict[str, Any] = {
            "re": re,
            "html": html_mod,
            "date": date,
            "Any": Any,
            "Dict": Dict,
            "List": List,
            "MAX_TELEGRAM_CHARS": 3900,
        }
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(src_path), "exec"), ns)
        resolve_official_doc_url = ns["resolve_official_doc_url"]
        format_telegram_digest_html = ns["format_telegram_digest_html"]

        self.assertEqual(
            resolve_official_doc_url("documents/sbb_2220.pdf", "https://kamuilan.sbb.gov.tr/"),
            "https://kamupersonelrehberiniz.me/documents/sbb_2220.pdf",
        )
        self.assertEqual(
            resolve_official_doc_url("documents/../secret.pdf", "https://kamuilan.sbb.gov.tr/"),
            "https://kamuilan.sbb.gov.tr/",
        )
        msg = format_telegram_digest_html(
            full_name="Test Aday",
            today_tsi=date(2026, 12, 27),
            alerts={
                "new_pdf_matches": [
                    {
                        "job_id": "2152",
                        "institution": "Hazine ve Maliye Bakanlığı",
                        "title": "Stajyer Muhasebat Kontrolörü",
                        "city": "Ankara",
                        "score": 82,
                        "verification_level": "PDF_PARTIAL",
                        "end_date_str": "08 Ocak 2027",
                        "source_url": "https://kamupersonelrehberiniz.me/documents/sbb_2152.pdf",
                        "matched_rows": [{"unvan": "Stajyer Muhasebat Kontrolörü", "score_label": "KPSS A (P48) ≥ 80", "codes_label": "Kod: 4421"}],
                        "manual_verify_items": ["İlan KPSS A (P48) puan türü ister; kendi P48 puanınızı teyit edin."],
                    }
                ],
                "review_needed_matches": [],
                "deadline_urgent": [],
                "applied_expired": [],
            },
        )
        self.assertIn("KPSS A (P48) ≥ 80", msg)
        self.assertIn("Kod: 4421", msg)
        self.assertIn("https://kamupersonelrehberiniz.me/documents/sbb_2152.pdf", msg)
        self.assertIn("PDF • Kontrol", msg)
        self.assertIn("Resmi PDF", msg)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
