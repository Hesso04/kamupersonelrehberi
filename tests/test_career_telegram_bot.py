"""
Kamu Personel Rehberi — Telegram Atama & Bildirim Robotu Birim ve Entegrasyon Testleri
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modules.career_engine import evaluate_profile_matches
from modules.career_telegram_bot import (
    BOT_COMMANDS,
    _normalize_job_id,
    _split_evaluation_buckets,
    clamp_page,
    format_job_detail_html,
    format_list_page_html,
    login_by_code_or_email,
    parse_scores_input,
    search_osym_departments,
)
from scripts.notify_career_matches import (
    detect_member_alerts,
    format_telegram_digest_html,
    load_static_datasets,
)


def test_review_needed_alerts_and_digest() -> None:
    jobs, osym_codes, historical = load_static_datasets()
    assert len(jobs) > 0, "jobs.json yüklenemedi"
    profile = {
        "education_level": "lisans",
        "graduation_status": "mezun",
        "dept_osym_codes": ["4001", "4431"],
        "department_text": "İşletme",
        "kpss_scores": {"P3": 78.0, "P93": None, "P94": None},
        "kpss_exam_date": "2026-09-06",
        "yds_score": 60,
        "cert_osym_codes": ["6225"],
        "birth_year": 1998,
        "gender": "erkek",
        "military_status": "yapildi",
        "preferred_cities": ["Türkiye Geneli"],
        "open_to_4b": True,
        "open_to_iskur": True,
        "open_to_askeri": False,
        "open_to_academic": False,
    }
    channels = {
        "telegram_enabled": True,
        "telegram_chat_id": "123456",
        "alert_new_match": True,
        "alert_review_needed": True,
        "alert_deadline_3d": True,
        "alert_applied_expiry": True,
    }
    jobs_by_id = {str(j.get("id")): j for j in jobs if j.get("id") is not None}

    alerts = detect_member_alerts(
        uid="test_uid_1",
        profile=profile,
        channels=channels,
        shortlist_items=[],
        active_jobs=jobs,
        jobs_by_id=jobs_by_id,
        historical_placements=historical,
        osym_codes=osym_codes,
        state={"sent_keys": {}, "notified_ever": {}},
        today_tsi=date(2026, 12, 16),
    )

    assert "review_needed_matches" in alerts
    assert len(alerts["new_pdf_matches"]) > 0, "En az 1 PDF-doğrulanmış eşleşme bekleniyordu"
    assert len(alerts["review_needed_matches"]) > 0, "En az 1 PDF incelemesi gereken ilan bekleniyordu"
    for r in alerts["review_needed_matches"]:
        assert r["alert_type"] == "new_review_needed"
        assert "PDF metni" in r["review_reason"]

    digest_html = format_telegram_digest_html(
        full_name="Test Adayı",
        today_tsi=date(2026, 12, 16),
        alerts=alerts,
    )
    assert "Yeni PDF-Doğrulanmış Uyumlu İlanlar" in digest_html
    assert "PDF'i Okunamayan / İncelenmesi Gereken İlanlar" in digest_html
    print(
        f"✅ Bildirim testi geçti: new_pdf={len(alerts['new_pdf_matches'])}, "
        f"review_needed={len(alerts['review_needed_matches'])}"
    )


def test_bot_helpers_and_rendering() -> None:
    jobs, osym_codes, historical = load_static_datasets()
    assert len(BOT_COMMANDS) == 11

    # Bölüm arama testi
    hits_lis = search_osym_departments("hemşire", "lisans", osym_codes)
    assert any(h["code"] == "4605" for h in hits_lis), f"4605 Hemşirelik bulunamadı: {hits_lis}"

    hits_onl = search_osym_departments("adalet", "onlisans", osym_codes)
    assert any(h["code"].startswith("3") for h in hits_onl), f"Önlisans adalet bulunamadı: {hits_onl}"

    # Puan ayrıştırıcı testleri
    p1 = parse_scores_input("81,45", "lisans")
    assert p1 and abs(p1["kpss_scores"]["P3"] - 81.45) < 1e-6

    p2 = parse_scores_input("P3:82.5 YDS:70 EKPSS:78 ALES:74", "lisans")
    assert p2 and p2["kpss_scores"]["P3"] == 82.5 and p2["yds_score"] == 70 and p2["ekpss_score"] == 78 and p2["ales_score"] == 74

    p3 = parse_scores_input("KPSS'siz kura", "ortaogretim")
    assert p3 and p3["is_kpss_free"] is True

    assert parse_scores_input("geçersiz metin xyz", "lisans") is None

    # Sayfalama sınır testi
    assert clamp_page(0, 5) == (0, 1)
    assert clamp_page(12, 99, page_size=5) == (2, 3)
    assert clamp_page(12, -2, page_size=5) == (0, 3)

    # Liste & detay kartı render testi (PDF doğrulamalı vs inceleme gereken)
    profile = {
        "education_level": "lisans",
        "dept_osym_codes": ["4001", "4431"],
        "kpss_scores": {"P3": 75.0, "P93": None, "P94": None},
        "kpss_exam_date": "2026-09-06",
        "birth_year": 1998,
        "gender": "erkek",
        "military_status": "yapildi",
        "preferred_cities": ["Türkiye Geneli"],
    }
    jobs_by_id = {str(j.get("id")): j for j in jobs if j.get("id") is not None}
    eval_res = evaluate_profile_matches(profile, jobs, historical_placements=historical, osym_codes=osym_codes, ref_date=date(2026, 12, 16))
    buckets = _split_evaluation_buckets(eval_res, jobs_by_id)
    assert len(buckets["matches"]) > 0
    assert len(buckets["review"]) > 0

    txt_m, kb_m = format_list_page_html("matches", buckets["matches"], 0)
    assert "PDF-Doğrulanmış Uygun İlanlar" in txt_m
    assert any(btn["callback_data"].startswith("job:matches:0:") for row in kb_m for btn in row)

    txt_r, kb_r = format_list_page_html("review", buckets["review"], 0)
    assert "PDF'i Okunamayan / İncelenmesi Gerekenler" in txt_r
    assert all(len(btn["callback_data"].encode("utf-8")) <= 64 for row in kb_r for btn in row)

    sample_rev = buckets["review"][0]
    rev_id = _normalize_job_id(sample_rev.get("id"))
    det_txt, det_kb = format_job_detail_html(rev_id, sample_rev, jobs_by_id.get(rev_id), "review", 0, False)
    assert "PDF okunamadı / İncelenmesi Gereken İlan" in det_txt
    assert all(len(btn["callback_data"].encode("utf-8")) <= 64 for row in det_kb for btn in row if "callback_data" in btn)

    print("✅ Bot yardımcıları, arama, puan ayrıştırma, sayfalama ve kart render testleri geçti.")


def test_email_hijack_protection() -> None:
    class _MockResult:
        def __init__(self, row):
            self._row = row

        def mappings(self):
            return self

        def first(self):
            return self._row

    class _MockConn:
        def execute(self, *_args, **_kwargs):
            return _MockResult({
                "firebase_uid": "web_user_1",
                "email": "ornek@site.com",
                "telegram_chat_id": "999999999",
                "is_blocked": False,
            })

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    with patch("modules.career_telegram_bot.engine.begin", return_value=_MockConn()):
        res = login_by_code_or_email("111111111", "ornek@site.com")
        assert res == {"ok": False, "reason": "already_linked_other"}, f"Beklenen engelleme olmadı: {res}"

    res_local = login_by_code_or_email("111111111", "tg_999999@telegram.local")
    assert res_local == {"ok": False, "reason": "not_found"}
    print("✅ E-posta hesap ele geçirme koruması testi geçti.")


if __name__ == "__main__":
    test_review_needed_alerts_and_digest()
    test_bot_helpers_and_rendering()
    test_email_hijack_protection()
    print("🎉 TÜM TELEGRAM ATAMA ROBOTU TESTLERİ BAŞARILI!")
