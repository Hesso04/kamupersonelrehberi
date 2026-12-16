"""
Patron Panel Ziyaretçi Analitiği & Haftalık/Aylık Grafik Uçtan Uca Testleri
=========================================================================
1. Canlı Supabase PostgREST RPC (`rpc_site_analytics_dashboard`) doğrulaması (p_days=7,30,90,0)
2. Gerçek Chromium tarayıcısı üzerinde `docs/patron/index.html` yüklemesi:
   - Sıfır JS `pageerror`
   - `#kpi-total` > 1000 (PostgREST 1000 satır sınırı aşılmış olmalı)
   - `#period-summary-strip` (Son 24 Saat, Haftalık, Aylık, Tüm Zamanlar gerçek sayıları)
   - Chart.js `#chart-trend`, `#chart-period-compare`, `#chart-referrers`, `#chart-hourly` çizimleri
   - `Haftalık`, `Aylık` ve `Tüm Zamanlar` butonlarının canlı etkileşimi
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
SUPA_URL = (os.getenv("SUPABASE_URL") or "https://lxffirosgbrfptnbjvdg.supabase.co").rstrip("/")
SUPA_KEY = os.getenv("SUPABASE_KEY") or "sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9"


def _parse_tr_int(text: str) -> int:
    digits = re.sub(r"[^\d]", "", str(text or ""))
    return int(digits) if digits else 0


def test_live_rpc_periods() -> None:
    for days in (7, 30, 90, 0):
        req = urllib.request.Request(
            f"{SUPA_URL}/rest/v1/rpc/rpc_site_analytics_dashboard",
            data=json.dumps({"p_days": days}).encode("utf-8"),
            method="POST",
            headers={
                "apikey": SUPA_KEY,
                "Authorization": f"Bearer {SUPA_KEY}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            assert resp.status == 200, f"HTTP {resp.status} beklenmiyordu"
            d = json.loads(resp.read().decode("utf-8"))
        assert d["meta"]["total_all_time"] > 40_000, f"Tüm zamanlar verisi beklenenden düşük: {d['meta']}"
        assert d["selected"]["total_events"] > 1_000, f"1000 sınırı aşılmamış! days={days}: {d['selected']}"
        assert len(d["daily_series"]) >= 7
        assert len(d["weekly_series"]) >= 4
        assert len(d["monthly_series"]) >= 2
        assert len(d["hourly_series"]) == 24
        assert len(d["recent_events"]) == 30
    print("[PASS] Canlı Supabase rpc_site_analytics_dashboard (7g / 30g / 90g / Tümü > 40.000 kayıt)")


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return


def test_playwright_patron_panel_analytics() -> None:
    from playwright.sync_api import sync_playwright

    handler = functools.partial(_QuietHandler, directory=str(DOCS_DIR))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(viewport={"width": 1440, "height": 900})
                context.add_init_script("sessionStorage.setItem('kpr_patron_auth', 'token_e2e_test');")
                page = context.new_page()
                page_errors = []
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(f"http://127.0.0.1:{port}/patron/", wait_until="domcontentloaded")
                page.wait_for_function(
                    """() => {
                        const el = document.getElementById('kpi-total');
                        if (!el) return false;
                        const n = parseInt((el.textContent || '').replace(/[^0-9]/g, ''), 10);
                        return Number.isFinite(n) && n > 1000;
                    }""",
                    timeout=20_000,
                )

                kpi_total_30 = _parse_tr_int(page.locator("#kpi-total").inner_text())
                kpi_visitors_30 = _parse_tr_int(page.locator("#kpi-visitors").inner_text())
                kpi_clicks_30 = _parse_tr_int(page.locator("#kpi-clicks").inner_text())
                strip_text = page.locator("#period-summary-strip").text_content() or ""
                assert "Haftalık" in strip_text and "Aylık" in strip_text and "Tüm Zamanlar" in strip_text, (
                    f"Özet şerit başlıkları eksik: {strip_text}"
                )
                assert kpi_total_30 > 1_000 and kpi_visitors_30 > 100 and kpi_clicks_30 > 1_000, (
                    f"30 günlük KPI değerleri geçersiz: total={kpi_total_30}, vis={kpi_visitors_30}, clicks={kpi_clicks_30}"
                )

                # Chart.js canvas'larının boyutlandırılıp çizildiğini doğrula
                charts_ok = page.evaluate(
                    """() => ['chart-trend', 'chart-period-compare', 'chart-referrers'].every(id => {
                        const c = document.getElementById(id);
                        return c && c.width > 100 && c.height > 100;
                    })"""
                )
                assert charts_ok, "Overview Chart.js canvas boyutları oluşmadı!"

                # Haftalık & Aylık görünüm butonlarını test et
                page.locator("#trend-granularity-tabs button[data-gran='weekly']").click()
                assert "Haftalık" in page.locator("#trend-card-title").inner_text()
                page.locator("#trend-granularity-tabs button[data-gran='monthly']").click()
                assert "Aylık" in page.locator("#trend-card-title").inner_text()

                page.locator("#compare-mode-tabs button[data-mode='weekly']").click()
                assert "Haftalık" in page.locator("#compare-card-title").inner_text()

                # Tüm Zamanlar filtresine geç ve > 40.000 olayı doğrula
                page.locator("#analytics-range-tabs button[data-days='0']").click()
                page.wait_for_function(
                    """() => {
                        const el = document.getElementById('kpi-total');
                        if (!el) return false;
                        const n = parseInt((el.textContent || '').replace(/[^0-9]/g, ''), 10);
                        return Number.isFinite(n) && n > 40000;
                    }""",
                    timeout=20_000,
                )
                kpi_total_all = _parse_tr_int(page.locator("#kpi-total").inner_text())

                # Trafik & Aramalar sekmesine geçip Saatlik yoğunluk grafiğini doğrula
                page.locator("button.nav-item", has_text="Trafik & Aramalar").click()
                page.wait_for_timeout(300)
                hourly_ok = page.evaluate(
                    "() => { const c = document.getElementById('chart-hourly'); return !!(c && c.width > 100 && c.height > 100); }"
                )
                assert hourly_ok, "Saatlik trafik Chart.js grafiği çizilmedi!"
                assert page.locator("#ref-tbody tr").count() >= 3
                assert page.locator("#live-stream-tbody tr").count() == 30

                assert not page_errors, f"Patron Panel JS hatası tespit edildi: {page_errors}"
                browser.close()
            print(
                f"[PASS] Playwright Chromium Patron Panel E2E: 30g={kpi_total_30:,} olay ({kpi_visitors_30:,} ziyaretçi, "
                f"{kpi_clicks_30:,} tıklama) | Tümü={kpi_total_all:,} olay | 4 Chart.js grafiği & 0 JS hatası"
            )
        finally:
            httpd.shutdown()


if __name__ == "__main__":
    test_live_rpc_periods()
    test_playwright_patron_panel_analytics()
    print("\nALL PATRON ANALYTICS TESTS PASSED!")
