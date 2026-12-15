"""
Kamu Personel Rehberi — Telegram Atama & Bildirim Robotu (v2.5) Birim ve Entegrasyon Testleri
"""

from __future__ import annotations

import json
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
    CHANNEL_MEMBERSHIP_CACHE,
    _normalize_job_id,
    _split_evaluation_buckets,
    check_channel_membership,
    clamp_page,
    estimate_kpss_score,
    filter_job_items,
    format_historical_taban_html,
    format_job_detail_html,
    format_list_page_html,
    format_roadmap_html,
    login_by_code_or_email,
    parse_nets_input,
    parse_scores_input,
    search_osym_departments,
)
from scripts.notify_career_matches import (
    build_site_job_url,
    detect_member_alerts,
    format_telegram_digest_html,
    load_static_datasets,
)


def test_site_urls_and_digest_traffic_routing() -> None:
    u1 = build_site_job_url("1835", "/ilan/karayollari-1835/", utm_medium="bot_card")
    assert u1 == "https://kamupersonelrehberiniz.me/ilan/karayollari-1835/?utm_source=telegram_bot&utm_medium=bot_card"
    u2 = build_site_job_url("1958", "", utm_medium="digest")
    assert u2 == "https://kamupersonelrehberiniz.me/?ilan=1958&utm_source=telegram_bot&utm_medium=digest"

    jobs, osym_codes, historical = load_static_datasets()
    assert len(jobs) > 0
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

    assert len(alerts["new_pdf_matches"]) > 0
    assert len(alerts["review_needed_matches"]) > 0
    assert all(a["site_url"].startswith("https://kamupersonelrehberiniz.me") for a in alerts["new_pdf_matches"])

    digest_html = format_telegram_digest_html(
        full_name="Test Adayı",
        today_tsi=date(2026, 12, 16),
        alerts=alerts,
    )
    assert "İlanı Sitede İncele" in digest_html
    assert "kamupersonelrehberiniz.me" in digest_html
    assert "PDF'i Okunamayan / İncelenmesi Gereken İlanlar" in digest_html
    print("✅ Site URL yönlendirmesi & günlük bildirim özeti testi geçti.")


def test_channel_membership_gate() -> None:
    CHANNEL_MEMBERSHIP_CACHE.clear()

    # 1. Üye / Admin durumu
    with patch("modules.career_telegram_bot._tg_call", return_value={"ok": True, "result": {"status": "member"}}) as mock_call:
        r1 = check_channel_membership("tok", "555123", force=False)
        assert r1["verified"] is True and r1["status"] == "member" and r1["admin_error"] is False
        # Cache'den dönmeli (API tekrar çağrılmamalı)
        r2 = check_channel_membership("tok", "555123", force=False)
        assert r2["verified"] is True and r2["status"] == "cached"
        assert mock_call.call_count == 1
        # force=True API'yi tekrar çağırmalı
        r3 = check_channel_membership("tok", "555123", force=True)
        assert r3["verified"] is True and mock_call.call_count == 2

    # 2. Kanaldan ayrılmış kullanıcı
    CHANNEL_MEMBERSHIP_CACHE.clear()
    with patch("modules.career_telegram_bot._tg_call", return_value={"ok": True, "result": {"status": "left"}}):
        r_left = check_channel_membership("tok", "555123", force=True)
        assert r_left["verified"] is False and r_left["admin_error"] is False

    # 3. Bot kanalda yönetici değilse admin_error=True dönmeli
    with patch(
        "modules.career_telegram_bot._tg_call",
        return_value={"ok": False, "status_code": 400, "description": "Bad Request: member list is inaccessible"},
    ):
        r_err = check_channel_membership("tok", "555123", force=True)
        assert r_err["verified"] is False and r_err["admin_error"] is True

    print("✅ Zorunlu kanal üyelik kapısı & önbellek testi geçti.")


def test_login_jsonb_merge_and_anti_hijack() -> None:
    class _MockResult:
        def __init__(self, row):
            self._row = row

        def mappings(self):
            return self

        def first(self):
            return self._row

    executed_sqls = []
    executed_params = []

    class _MockConn:
        def __init__(self, row):
            self._row = row

        def execute(self, stmt, params=None):
            executed_sqls.append(str(stmt))
            executed_params.append(params or {})
            return _MockResult(self._row)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    # 1. Başarılı e-posta girişi (AmbiguousParameter yapan jsonb_build_object olmadan CAST(:np AS jsonb))
    web_row = {
        "firebase_uid": "LHvfFB123",
        "email": "yonetici@example.com",
        "full_name": "Yönetici Aday",
        "telegram_chat_id": "",
        "notification_preferences": {"email_enabled": True},
        "profile_json": {"education_level": "lisans"},
        "is_blocked": False,
    }
    with patch("modules.career_telegram_bot.engine.begin", return_value=_MockConn(web_row)), \
         patch("modules.career_telegram_bot.get_member_by_chat_id", return_value={**web_row, "telegram_chat_id": "575111"}):
        res_ok = login_by_code_or_email("575111", "yonetici@example.com")
        assert res_ok["ok"] is True
        assert "yo***@example.com" in res_ok["account_label"]
        assert not any("jsonb_build_object" in s for s in executed_sqls), "AmbiguousParameter riski taşıyan SQL tespit edildi!"
        update_params = executed_params[-1]
        assert json.loads(update_params["np"])["telegram_chat_id"] == "575111"
        assert json.loads(update_params["pj"])["notification_channels"]["telegram_enabled"] is True

    # 2. Başka Telegram hesabına bağlı web e-postasını korumalı reddetme
    hijacked_row = {
        "firebase_uid": "web_user_1",
        "email": "ornek@site.com",
        "telegram_chat_id": "999999999",
        "is_blocked": False,
    }
    with patch("modules.career_telegram_bot.engine.begin", return_value=_MockConn(hijacked_row)):
        res_block = login_by_code_or_email("111111111", "ornek@site.com")
        assert res_block == {"ok": False, "reason": "already_linked_other"}

    assert login_by_code_or_email("111111111", "tg_999999@telegram.local") == {"ok": False, "reason": "not_found"}
    print("✅ E-posta/kod JSONB birleştirme & hesap ele geçirme koruması testi geçti.")


def test_bot_tools_filters_taban_roadmap_and_cards() -> None:
    jobs, osym_codes, historical = load_static_datasets()
    assert len(BOT_COMMANDS) == 13

    # Bölüm arama & puan ayrıştırma & KPSS net hesaplama
    hits_lis = search_osym_departments("hemşire", "lisans", osym_codes)
    assert any(h["code"] == "4605" for h in hits_lis)
    assert parse_scores_input("81,45", "lisans")["kpss_scores"]["P3"] == 81.45
    assert parse_scores_input("KPSS'siz kura", "ortaogretim")["is_kpss_free"] is True

    nets = parse_nets_input("42 38")
    assert nets == (42.0, 38.0)
    est = estimate_kpss_score(42.0, 38.0, "lisans")
    assert est["score_type"] == "P3" and est["score"] == round(48.2 + 42.0 * 0.455 + 38.0 * 0.415, 2)

    assert clamp_page(12, 99, page_size=5) == (2, 3)

    profile = {
        "education_level": "lisans",
        "dept_osym_codes": ["4001", "4431"],
        "kpss_scores": {"P3": 78.5, "P93": None, "P94": None},
        "kpss_exam_date": "2026-09-06",
        "birth_year": 1998,
        "gender": "erkek",
        "military_status": "yapildi",
        "preferred_cities": ["Türkiye Geneli"],
    }
    jobs_by_id = {str(j.get("id")): j for j in jobs if j.get("id") is not None}
    eval_res = evaluate_profile_matches(profile, jobs, historical_placements=historical, osym_codes=osym_codes, ref_date=date(2026, 12, 16))
    buckets = _split_evaluation_buckets(eval_res, jobs_by_id)

    # Hızlı filtre çipleri
    all_m = buckets["matches"]
    assert len(all_m) > 0
    assert all(m.get("is_kpss_free") for m in filter_job_items(all_m, "kpss_free"))
    assert all(m.get("is_4b") or m.get("employment_regime") == "4B_SOZLESMELI" for m in filter_job_items(all_m, "4b"))
    assert all(0 <= int(m["days_to_end"]) <= 3 for m in filter_job_items(all_m, "urgent"))

    # Liste & detay kartı website URL testi
    txt_m, kb_m = format_list_page_html("matches", all_m, 0, active_filter="all")
    assert any(btn["callback_data"].startswith("flt:matches:") for row in kb_m for btn in row if "callback_data" in btn)
    assert all(len(btn["callback_data"].encode("utf-8")) <= 64 for row in kb_m for btn in row if "callback_data" in btn)

    sample_id = _normalize_job_id(all_m[0].get("id"))
    det_txt, det_kb = format_job_detail_html(sample_id, all_m[0], jobs_by_id.get(sample_id), "matches", 0, False)
    assert "İlanı Sitemizde İncele" in det_kb[0][0]["text"]
    assert det_kb[0][0]["url"].startswith("https://kamupersonelrehberiniz.me/")
    assert "Başvuru Kanalı" in det_txt

    # Taban puanlar & Yol haritası görünümleri
    tab_txt, tab_kb = format_historical_taban_html(eval_res, profile, 0)
    assert "Geçmiş Taban Puanlar" in tab_txt
    road_txt, road_kb = format_roadmap_html(eval_res)
    assert "Kişisel Kariyer Yol Haritası" in road_txt and "Belge ROI" in road_txt
    print("✅ Filtre çipleri, KPSS hesaplayıcı, taban puanlar, yol haritası ve kart testleri geçti.")


if __name__ == "__main__":
    test_site_urls_and_digest_traffic_routing()
    test_channel_membership_gate()
    test_login_jsonb_merge_and_anti_hijack()
    test_bot_tools_filters_taban_roadmap_and_cards()
    print("🎉 TÜM v2.5 TELEGRAM ATAMA ROBOTU TESTLERİ BAŞARILI!")
