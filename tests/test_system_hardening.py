"""
Sistem Sertleştirme Doğrulama Testleri (Sadece Python stdlib + node)
==================================================================
1. `prune_orphan_documents` birim testleri (temp dizin: koruma, silme, min_jobs_guard, grace_hours, dry_run)
2. `portal.js` & `index.html` parite, `node --check` ve `SEARCH` telemetri kontrolleri
3. `.github/workflows/*.yml` sürüm, concurrency, retry ve deploy workflow kontrolleri
4. Canlı `docs/documents/` bütünlük testi (0 kırık PDF linki)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modules.content_hygiene import prune_orphan_documents


class TestOrphanPdfPruner(unittest.TestCase):
    def _setup_fixture(self, tmp_path: Path, job_count: int = 25) -> dict[str, Path]:
        (tmp_path / "website" / "data").mkdir(parents=True)
        (tmp_path / "docs" / "documents").mkdir(parents=True)
        (tmp_path / "docs" / "ilan" / "sample").mkdir(parents=True)

        jobs = [
            {"id": 1, "direct_pdf_url": "documents/sbb_1.pdf"},
            {"id": 2, "raw_content": "Detay: https://kamupersonelrehberiniz.me/documents/sbb_2.pdf"},
        ]
        for idx in range(3, job_count + 1):
            jobs.append({"id": idx, "title": f"Ilan {idx}"})

        (tmp_path / "website" / "data" / "jobs.json").write_text(
            json.dumps({"jobs": jobs}, ensure_ascii=False),
            encoding="utf-8",
        )
        (tmp_path / "docs" / "ilan" / "sample" / "index.html").write_text(
            '<a href="../../documents/sbb_html.pdf">Kilavuz</a>',
            encoding="utf-8",
        )

        old_ts = time.time() - 48 * 3600
        new_ts = time.time() - 60

        files = {
            "ref_direct": tmp_path / "docs" / "documents" / "sbb_1.pdf",
            "ref_blob": tmp_path / "docs" / "documents" / "sbb_2.pdf",
            "ref_html": tmp_path / "docs" / "documents" / "sbb_html.pdf",
            "orphan_old": tmp_path / "docs" / "documents" / "sbb_old_orphan.pdf",
            "orphan_new": tmp_path / "docs" / "documents" / "sbb_new_orphan.pdf",
        }
        for key, path in files.items():
            path.write_bytes(b"%PDF-1.4 sample content " + key.encode("utf-8"))
            ts = new_ts if key == "orphan_new" else old_ts
            os.utime(path, (ts, ts))

        return files

    def test_dry_run_and_apply_with_grace_window(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            files = self._setup_fixture(tmp_path, job_count=25)

            dry = prune_orphan_documents(root_dir=tmp_path, dry_run=True, grace_hours=24.0)
            self.assertFalse(dry["skipped"])
            self.assertEqual(dry["kept"], 3)
            self.assertEqual(dry["removed_count"], 1)
            self.assertEqual(dry["skipped_grace"], 1)
            for p in files.values():
                self.assertTrue(p.exists(), f"dry_run deleted {p}")

            applied = prune_orphan_documents(root_dir=tmp_path, dry_run=False, grace_hours=24.0)
            self.assertFalse(applied["skipped"])
            self.assertEqual(applied["kept"], 3)
            self.assertEqual(applied["removed_count"], 1)
            self.assertEqual(applied["skipped_grace"], 1)
            self.assertTrue(files["ref_direct"].exists())
            self.assertTrue(files["ref_blob"].exists())
            self.assertTrue(files["ref_html"].exists())
            self.assertTrue(files["orphan_new"].exists())
            self.assertFalse(files["orphan_old"].exists())

    def test_min_jobs_guard_blocks_deletion(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            files = self._setup_fixture(tmp_path, job_count=5)

            res = prune_orphan_documents(root_dir=tmp_path, dry_run=False, min_jobs_guard=20, grace_hours=0.0)
            self.assertTrue(res["skipped"])
            self.assertEqual(res["reason"], "insufficient_jobs")
            self.assertEqual(res["removed_count"], 0)
            for p in files.values():
                self.assertTrue(p.exists())


class TestPortalTelemetryAndParity(unittest.TestCase):
    def test_portal_js_syntax_parity_and_search_telemetry(self) -> None:
        w_js = ROOT_DIR / "website" / "assets" / "js" / "portal.js"
        d_js = ROOT_DIR / "docs" / "assets" / "js" / "portal.js"
        self.assertEqual(w_js.read_bytes(), d_js.read_bytes(), "website/docs portal.js mismatch")

        for js_path in (w_js, d_js):
            proc = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, f"node --check failed on {js_path}: {proc.stderr}")

        js_text = w_js.read_text(encoding="utf-8")
        self.assertIn("function scheduleSearchTrack(", js_text)
        self.assertIn('trackEvent("SEARCH"', js_text)
        self.assertIn("scheduleSearchTrack(SEARCH_QUERY, false)", js_text)
        self.assertIn("scheduleSearchTrack(searchIn.value, true)", js_text)
        self.assertIn("scheduleSearchTrack(SEARCH_QUERY, true)", js_text)

        w_html = ROOT_DIR / "website" / "index.html"
        d_html = ROOT_DIR / "docs" / "index.html"
        self.assertEqual(w_html.read_bytes(), d_html.read_bytes(), "website/docs index.html mismatch")
        self.assertIn("/assets/js/portal.js?v=9.0.0", w_html.read_text(encoding="utf-8"))


class TestWorkflowHardening(unittest.TestCase):
    def test_workflows_upgraded_and_safe(self) -> None:
        wf_dir = ROOT_DIR / ".github" / "workflows"
        wf_files = sorted(wf_dir.glob("*.yml"))
        self.assertGreaterEqual(len(wf_files), 4)

        for wf in wf_files:
            content = wf.read_text(encoding="utf-8")
            self.assertNotIn("\t", content, f"Tab character found in {wf.name}")
            self.assertNotIn("actions/checkout@v4", content, f"Deprecated checkout@v4 in {wf.name}")
            self.assertNotIn("actions/setup-python@v5", content, f"Deprecated setup-python@v5 in {wf.name}")

        auto_wf = (wf_dir / "auto_sync_jobs.yml").read_text(encoding="utf-8")
        self.assertIn("fetch-depth: 10", auto_wf)
        self.assertIn("TR_SCRAPER_PROXY", auto_wf)
        self.assertIn("- jobs_only", auto_wf)
        self.assertIn("- robot_sync", auto_wf)
        self.assertIn("- news_only", auto_wf)
        self.assertIn('elif [ "$RUN_MODE" = "robot_sync" ]; then', auto_wf)
        self.assertIn("for attempt in 1 2 3; do", auto_wf)

        # pdf_position_extractor.py yalnızca robot_sync bloğunda yer almalı
        m_full = re.search(r'if \[ "\$RUN_MODE" = "full_sync" \]; then(.*?)elif \[ "\$RUN_MODE" = "jobs_only" \]; then', auto_wf, re.S)
        m_jobs = re.search(r'elif \[ "\$RUN_MODE" = "jobs_only" \]; then(.*?)elif \[ "\$RUN_MODE" = "robot_sync" \]; then', auto_wf, re.S)
        m_robot = re.search(r'elif \[ "\$RUN_MODE" = "robot_sync" \]; then(.*?)elif \[ "\$RUN_MODE" = "news_only" \]; then', auto_wf, re.S)
        self.assertIsNotNone(m_full)
        self.assertIsNotNone(m_jobs)
        self.assertIsNotNone(m_robot)
        self.assertNotIn("pdf_position_extractor.py", m_full.group(1))
        self.assertNotIn("pdf_position_extractor.py", m_jobs.group(1))
        self.assertIn("pdf_position_extractor.py", m_robot.group(1))

        w_patron = ROOT_DIR / "website" / "patron" / "index.html"
        d_patron = ROOT_DIR / "docs" / "patron" / "index.html"
        self.assertEqual(w_patron.read_bytes(), d_patron.read_bytes(), "website/docs patron/index.html mismatch")
        p_txt = w_patron.read_text(encoding="utf-8")
        self.assertIn("triggerRobotSync('robot_sync')", p_txt)
        self.assertIn("rb-sync-status", p_txt)

        social_wf = (wf_dir / "social_studio_autopilot.yml").read_text(encoding="utf-8")
        self.assertIn("for attempt in 1 2 3; do", social_wf)

        alerts_wf = (wf_dir / "career_alerts.yml").read_text(encoding="utf-8")
        self.assertIn("group: kpr-career-alerts", alerts_wf)
        self.assertIn("for attempt in 1 2 3; do", alerts_wf)

        deploy_wf = (wf_dir / "deploy_supabase_functions.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", deploy_wf)
        self.assertNotIn("\n  schedule:", deploy_wf)
        self.assertNotIn("\n  push:", deploy_wf)
        self.assertNotIn("\n  pull_request:", deploy_wf)
        self.assertIn("supabase/setup-cli@v3", deploy_wf)
        self.assertIn("SUPABASE_ACCESS_TOKEN", deploy_wf)


class TestLiveDocumentsIntegrity(unittest.TestCase):
    def test_no_broken_pdf_links(self) -> None:
        jobs_payload = json.loads((ROOT_DIR / "website" / "data" / "jobs.json").read_text(encoding="utf-8"))
        jobs = jobs_payload.get("jobs", [])
        docs_dir = ROOT_DIR / "docs"
        missing_direct: list[str] = []
        for job in jobs:
            direct = job.get("direct_pdf_url")
            if direct:
                target = docs_dir / str(direct).lstrip("/")
                if not target.exists():
                    missing_direct.append(f"id={job.get('id')} -> {direct}")
        self.assertEqual(missing_direct, [], f"Broken direct_pdf_url entries: {missing_direct[:10]}")

        doc_ref_rx = re.compile(r"documents/([A-Za-z0-9._-]+)")
        missing_html: list[str] = []
        for html_file in docs_dir.rglob("*.html"):
            txt = html_file.read_text(encoding="utf-8", errors="ignore")
            for name in doc_ref_rx.findall(txt):
                if not (docs_dir / "documents" / name).exists():
                    missing_html.append(f"{html_file.relative_to(docs_dir)} -> documents/{name}")
        self.assertEqual(missing_html, [], f"Broken HTML PDF refs: {missing_html[:10]}")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
