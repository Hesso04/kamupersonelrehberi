"""
YouTube Shorts Entegrasyon Doğrulama Testleri (Sadece Python stdlib + node)
==========================================================================
1. `YouTubeShortsPublisher.build_shorts_metadata` (100 char sınırı, #Shorts, `<`/`>`, link, haber/ilan etiketi)
2. Mock HTTP ile `refresh_access_token` (başarılı + invalid_grant + secret maskeleme)
3. Mock HTTP ile `test_connection` (kanal adı + kanal ID)
4. Mock HTTP ile `upload_short` 2 aşamalı resumable yükleme akışı
5. Patron UI (`social_studio_ui.js` & `patron/index.html`) parite, `node --check` ve YouTube kontrolleri
6. `.github/workflows/social_studio_autopilot.yml` YouTube secret ve `test_youtube` kontrolleri
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from publishers.youtube import YouTubeShortsPublisher


class TestYouTubeShortsMetadata(unittest.TestCase):
    def test_title_limit_shorts_tag_and_sanitization(self) -> None:
        long_title = (
            "Sağlık Bakanlığı <2026> Yılı Sözleşmeli Personel ve Sürekli İşçi Alımı Başvuru "
            "Kılavuzu Yayımlandı Hemen İnceleyin ve Başvurun"
        )
        meta = YouTubeShortsPublisher.build_shorts_metadata(
            title=long_title,
            caption="Detaylı bilgi aşağıda <test>.",
            portal_link="https://kamupersonelrehberiniz.me/?ilan=2270",
            is_news=False,
        )
        self.assertLessEqual(len(meta["title"]), 100)
        self.assertTrue(meta["title"].endswith("#Shorts"))
        self.assertNotIn("<", meta["title"])
        self.assertNotIn(">", meta["title"])
        self.assertNotIn("<", meta["description"])
        self.assertIn("https://kamupersonelrehberiniz.me/?ilan=2270", meta["description"])
        self.assertIn("#KamuPersonelAlımı", meta["description"])
        self.assertIn("KPSS", meta["tags"])

    def test_news_tags_and_no_duplicate_link(self) -> None:
        link = "https://kamupersonelrehberiniz.me/haber/test-haber/"
        meta = YouTubeShortsPublisher.build_shorts_metadata(
            title="Yeni Asgari Ücret Belli Oldu #shorts",
            caption=f"Resmi açıklama: {link}",
            portal_link=link,
            is_news=True,
        )
        self.assertEqual(meta["title"].lower().count("#shorts"), 1)
        self.assertEqual(meta["description"].count(link), 1)
        self.assertIn("#KamuHaberleri", meta["description"])
        self.assertIn("Kamu Haberleri", meta["tags"])


class TestYouTubeShortsHttpFlows(unittest.TestCase):
    def _make_pub(self) -> YouTubeShortsPublisher:
        return YouTubeShortsPublisher(
            client_id="cid-123456",
            client_secret="sec-super-secret-value",
            refresh_token="ref-super-refresh-token",
            privacy_status="public",
        )

    def test_refresh_token_success_and_invalid_grant_masked(self) -> None:
        pub = self._make_pub()
        with mock.patch("publishers.youtube._http_request") as m_http:
            m_http.return_value = (200, {}, json.dumps({"access_token": "tok-abc-123456"}))
            ok, tok = pub.refresh_access_token()
            self.assertTrue(ok)
            self.assertEqual(tok, "tok-abc-123456")

        with mock.patch("publishers.youtube._http_request") as m_http:
            m_http.return_value = (
                400,
                {},
                json.dumps({"error": "invalid_grant", "error_description": "Token expired"}),
            )
            ok, err = pub.refresh_access_token()
            self.assertFalse(ok)
            self.assertIn("In Production", err)
            self.assertIn("setup_youtube_oauth.py", err)

        with mock.patch("publishers.youtube._http_request") as m_http:
            m_http.side_effect = RuntimeError("fail with sec-super-secret-value and ref-super-refresh-token")
            ok, err = pub.refresh_access_token()
            self.assertFalse(ok)
            self.assertNotIn("sec-super-secret-value", err)
            self.assertNotIn("ref-super-refresh-token", err)

    def test_test_connection_returns_channel_info(self) -> None:
        pub = self._make_pub()
        with mock.patch("publishers.youtube._http_request") as m_http:
            m_http.side_effect = [
                (200, {}, json.dumps({"access_token": "tok-ok-999"})),
                (200, {}, json.dumps({"items": [{"id": "UC123", "snippet": {"title": "Kamu Rehberi TV"}}]})),
            ]
            ok, msg = pub.test_connection()
            self.assertTrue(ok)
            self.assertIn("Kamu Rehberi TV", msg)
            self.assertIn("UC123", msg)

    def test_resumable_upload_short_two_step(self) -> None:
        pub = self._make_pub()
        with tempfile.TemporaryDirectory() as td:
            mp4 = Path(td) / "short.mp4"
            mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"A" * 2048)

            calls: list[tuple[str, str]] = []

            def fake_http(method: str, url: str, **kwargs):
                calls.append((method, url))
                if "oauth2.googleapis.com/token" in url:
                    return 200, {}, json.dumps({"access_token": "tok-upload-123"})
                if "uploadType=resumable" in url:
                    self.assertEqual(kwargs["json_data"]["status"]["privacyStatus"], "public")
                    self.assertFalse(kwargs["json_data"]["status"]["selfDeclaredMadeForKids"])
                    return 200, {"location": "https://upload.example/session/xyz"}, ""
                if url == "https://upload.example/session/xyz":
                    self.assertEqual(method, "PUT")
                    self.assertEqual(kwargs["data"], mp4.read_bytes())
                    return 200, {}, json.dumps({"id": "vidXYZ987"})
                raise AssertionError(f"Unexpected call: {method} {url}")

            with mock.patch("publishers.youtube._http_request", side_effect=fake_http):
                res = pub.upload_short(
                    video_path=mp4,
                    title="Test Duyuru",
                    description="Test açıklama",
                    tags=["Shorts", "KPSS"],
                )
            self.assertTrue(res["ok"])
            self.assertEqual(res["id"], "vidXYZ987")
            self.assertEqual(res["url"], "https://youtube.com/shorts/vidXYZ987")
            self.assertEqual(len(calls), 3)


class TestPatronUiAndWorkflowParity(unittest.TestCase):
    def test_ui_parity_syntax_and_youtube_controls(self) -> None:
        w_js = ROOT_DIR / "website" / "assets" / "js" / "social_studio_ui.js"
        d_js = ROOT_DIR / "docs" / "assets" / "js" / "social_studio_ui.js"
        w_mux = ROOT_DIR / "website" / "assets" / "js" / "vendor" / "mp4-muxer.min.js"
        d_mux = ROOT_DIR / "docs" / "assets" / "js" / "vendor" / "mp4-muxer.min.js"
        w_exp = ROOT_DIR / "website" / "assets" / "js" / "mp4_webcodecs_exporter.js"
        d_exp = ROOT_DIR / "docs" / "assets" / "js" / "mp4_webcodecs_exporter.js"
        w_reels = ROOT_DIR / "website" / "assets" / "js" / "reels_motion_canvas.js"
        d_reels = ROOT_DIR / "docs" / "assets" / "js" / "reels_motion_canvas.js"
        w_shorts = ROOT_DIR / "website" / "assets" / "js" / "yt_shorts_motion_canvas.js"
        d_shorts = ROOT_DIR / "docs" / "assets" / "js" / "yt_shorts_motion_canvas.js"
        w_html = ROOT_DIR / "website" / "patron" / "index.html"
        d_html = ROOT_DIR / "docs" / "patron" / "index.html"

        self.assertEqual(w_js.read_bytes(), d_js.read_bytes(), "social_studio_ui.js parity mismatch")
        self.assertEqual(w_mux.read_bytes(), d_mux.read_bytes(), "mp4-muxer.min.js parity mismatch")
        self.assertEqual(w_exp.read_bytes(), d_exp.read_bytes(), "mp4_webcodecs_exporter.js parity mismatch")
        self.assertEqual(w_reels.read_bytes(), d_reels.read_bytes(), "reels_motion_canvas.js parity mismatch")
        self.assertEqual(w_shorts.read_bytes(), d_shorts.read_bytes(), "yt_shorts_motion_canvas.js parity mismatch")
        self.assertEqual(w_html.read_bytes(), d_html.read_bytes(), "patron/index.html parity mismatch")

        for p in (w_js, d_js, w_mux, d_mux, w_exp, d_exp, w_reels, d_reels, w_shorts, d_shorts):
            proc = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, f"node --check failed for {p}: {proc.stderr}")

        js_txt = w_js.read_text(encoding="utf-8")
        exp_txt = w_exp.read_text(encoding="utf-8")
        reels_txt = w_reels.read_text(encoding="utf-8")
        shorts_txt = w_shorts.read_text(encoding="utf-8")
        html_txt = w_html.read_text(encoding="utf-8")

        self.assertIn("youtube_shorts_publish", js_txt)
        self.assertIn("quickToggleYouTubeChannel", js_txt)
        self.assertIn("KPRMp4Exporter", exp_txt)
        self.assertIn("fastStart", exp_txt)
        self.assertIn("KPRShortsCanvas", shorts_txt)
        self.assertIn("scheduleSfxTimeline", shorts_txt)
        self.assertIn("probeVideoBlob", reels_txt)
        self.assertIn("truncated_duration", reels_txt)
        self.assertIn("truncated_duration", shorts_txt)
        self.assertIn('id="ss-cfg-yt-shorts"', html_txt)
        self.assertIn("triggerCloudStudio('test_youtube', true)", html_txt)
        self.assertIn('data-ss-pmode="shorts"', html_txt)
        for token in (
            'id="ss-yt-shorts-kit"',
            'id="ss-yt-title-inp"',
            'id="ss-yt-desc-inp"',
            'id="ss-yt-tags-inp"',
            'id="ss-yt-pin-inp"',
            'id="ss-export-ready-box"',
            'id="ss-shorts-sfx-sel"',
            'id="ss-reels-sfx-sel"',
            'id="ss-shorts-theme-sel"',
            'id="ss-shorts-cam-sel"',
            'id="ss-reels-cam-sel"',
            'id="ss-bg-video-file"',
            'value="gold_prestige"',
            'value="breaking_crimson"',
            'value="midnight_navy"',
            'value="gimbal_orbit"',
            'cycleReelsVoiceHook',
            "/assets/js/vendor/mp4-muxer.min.js?v=5.2.2",
            "/assets/js/mp4_webcodecs_exporter.js?v=1.1.0",
            "/assets/js/reels_motion_canvas.js?v=3.1.0",
            "/assets/js/yt_shorts_motion_canvas.js?v=2.1.0",
            "/assets/js/social_studio_ui.js?v=5.4.0",
        ):
            self.assertIn(token, html_txt, f"Missing {token} in patron/index.html")
        for removed in ('value="soft_pearl"', 'value="aurora_mist"', 'value="emerald_civic"', 'value="warm_sand"'):
            self.assertNotIn(removed, html_txt, f"Legacy theme {removed} should be removed from patron/index.html")

    def test_workflow_contains_youtube_secrets_and_action(self) -> None:
        wf_txt = (ROOT_DIR / ".github" / "workflows" / "social_studio_autopilot.yml").read_text(encoding="utf-8")
        for token in (
            "- test_youtube",
            'elif [ "$MODE" = "test_youtube" ]; then',
            "python modules/social_studio_agent.py --mode test-youtube",
            "YOUTUBE_CLIENT_ID:",
            "YOUTUBE_CLIENT_SECRET:",
            "YOUTUBE_REFRESH_TOKEN:",
            "YOUTUBE_PRIVACY_STATUS:",
        ):
            self.assertIn(token, wf_txt, f"Missing {token} in social_studio_autopilot.yml")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
