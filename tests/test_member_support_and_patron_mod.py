"""
Üye Mesaj Kutusu, Canlı Destek ve Patron Moderasyon Merkezi Doğrulama Testleri
=============================================================================
1. scripts/upgrade_career_saas_v2_2.py <-> scripts/sql/upgrade_career_saas_v2_2.sql tam parite
2. PostgreSQL / Supabase RLS, FORCE RLS, REVOKE, FK index, anti-abuse, KVKK silme ve audit kuralları
3. scripts/notify_patron_support.py XSS kaçışı, token maskeleme ve eksik tablo güvenliği
4. .github/workflows/apply_db_migration.yml ve career_alerts.yml yapısal kontrolleri
5. JS sözdizimi (node --check) ve website/ <-> docs/ birebir dosya paritesi
"""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts import notify_patron_support, upgrade_career_saas_v2_2


class TestSupabaseV22MigrationSecurity(unittest.TestCase):
    def setUp(self) -> None:
        self.sql_path = ROOT_DIR / "scripts" / "sql" / "upgrade_career_saas_v2_2.sql"
        self.sql_text = self.sql_path.read_text(encoding="utf-8")

    def test_python_and_sql_bundle_exact_parity(self) -> None:
        self.assertEqual(
            upgrade_career_saas_v2_2.build_sql_bundle(),
            self.sql_text,
            "upgrade_career_saas_v2_2.sql is out of sync with upgrade_career_saas_v2_2.py",
        )

    def test_no_invalid_add_constraint_if_not_exists(self) -> None:
        self.assertIsNone(
            re.search(r"ADD\s+CONSTRAINT\s+IF\s+NOT\s+EXISTS", self.sql_text, re.I),
            "PostgreSQL does not support ADD CONSTRAINT IF NOT EXISTS",
        )

    def test_no_pyformat_percent_placeholders_and_raw_cursor_ddl(self) -> None:
        for idx, stmt in enumerate(upgrade_career_saas_v2_2.MIGRATION_STATEMENTS):
            self.assertNotIn(
                "%",
                stmt,
                f"MIGRATION_STATEMENTS[{idx}] contains '%' which psycopg3 pyformat may rewrite to $1",
            )
        self.assertNotIn(
            "%",
            self.sql_text,
            "SQL bundle contains '%' which psycopg3 pyformat may rewrite to $1",
        )

        calls = []
        closed = {"count": 0}

        class _FakeCursor:
            def execute(self, *args, **kwargs):
                calls.append((args, kwargs))

            def close(self):
                closed["count"] += 1

        class _FakeDBAPIConn:
            def cursor(self):
                return _FakeCursor()

        class _FakeConn:
            connection = _FakeDBAPIConn()

        upgrade_career_saas_v2_2._exec_raw_ddl(_FakeConn(), "SELECT 1;")
        self.assertEqual(calls, [(("SELECT 1;",), {})])
        self.assertEqual(closed["count"], 1)

    def test_rls_force_rls_and_revoke_all_on_new_tables(self) -> None:
        for tbl in (
            "public.member_support_threads",
            "public.member_support_messages",
            "public.patron_moderation_logs",
        ):
            self.assertIn(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;", self.sql_text)
            self.assertIn(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;", self.sql_text)
            self.assertIn(f"REVOKE ALL ON TABLE {tbl} FROM anon, authenticated, PUBLIC;", self.sql_text)

    def test_indexes_and_privacy_guards(self) -> None:
        self.assertIn("idx_support_messages_thread_created", self.sql_text)
        self.assertIn("idx_support_threads_unread_patron", self.sql_text)
        self.assertIn("idx_support_threads_unread_member", self.sql_text)
        self.assertIn("to_jsonb(m) - 'admin_notes'", self.sql_text)
        self.assertIn("to_jsonb(career_members.*) - 'admin_notes'", self.sql_text)
        self.assertIn("is_internal_note = false", self.sql_text)

    def test_kvkk_cascade_and_anti_abuse_codes(self) -> None:
        self.assertGreaterEqual(
            self.sql_text.count("DELETE FROM public.member_support_threads WHERE firebase_uid ="),
            2,
            "Both member self-delete and patron delete must purge member_support_threads",
        )
        for code in (
            "RATE_LIMIT_OPEN_THREADS",
            "RATE_LIMIT_DAILY",
            "RATE_LIMIT_COOLDOWN",
            "RATE_LIMIT_REPLY",
            "MESSAGING_MUTED",
            "ACCOUNT_BLOCKED",
        ):
            self.assertIn(code, self.sql_text, f"Missing guard code: {code}")

    def test_transition_based_audit_action_detection(self) -> None:
        self.assertIn("IS DISTINCT FROM v_prev_blocked", self.sql_text)
        self.assertIn("IS DISTINCT FROM v_prev_muted", self.sql_text)
        self.assertIn("IS DISTINCT FROM v_prev_tier", self.sql_text)
        self.assertIn("IS DISTINCT FROM v_prev_notes", self.sql_text)

    def test_explicit_rpc_grants(self) -> None:
        required_sigs = [
            "public.rpc_member_get_self(TEXT, TEXT)",
            "public.rpc_member_upsert_self(TEXT, TEXT, JSONB)",
            "public.rpc_member_delete_self(TEXT, TEXT)",
            "public.rpc_member_inbox_list(TEXT, TEXT)",
            "public.rpc_member_create_thread(TEXT, TEXT, TEXT, TEXT, TEXT)",
            "public.rpc_member_reply_thread(TEXT, TEXT, BIGINT, TEXT)",
            "public.rpc_member_mark_thread_read(TEXT, TEXT, BIGINT)",
            "public.rpc_patron_list_members(TEXT, TEXT)",
            "public.rpc_patron_update_member(TEXT, TEXT, TEXT, JSONB)",
            "public.rpc_patron_delete_member(TEXT, TEXT, TEXT)",
            "public.rpc_patron_inbox_list(TEXT, TEXT, TEXT, TEXT, INT)",
            "public.rpc_patron_thread_messages(TEXT, TEXT, BIGINT)",
            "public.rpc_patron_reply_thread(TEXT, TEXT, BIGINT, TEXT, TEXT, BOOLEAN)",
            "public.rpc_patron_update_thread(TEXT, TEXT, BIGINT, TEXT, TEXT)",
            "public.rpc_patron_send_member_message(TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, BOOLEAN)",
            "public.rpc_patron_broadcast_message(TEXT, TEXT, TEXT, TEXT, TEXT)",
            "public.rpc_patron_list_moderation_logs(TEXT, TEXT, INT)",
        ]
        for sig in required_sigs:
            self.assertIn(f"REVOKE ALL ON FUNCTION {sig} FROM PUBLIC;", self.sql_text)
            self.assertIn(f"GRANT EXECUTE ON FUNCTION {sig} TO anon, authenticated;", self.sql_text)


class TestNotifyPatronSupport(unittest.TestCase):
    def test_html_escaping_prevents_xss_or_broken_markup(self) -> None:
        out = notify_patron_support.format_support_alert_html([
            {
                "id": 1,
                "category": "sikayet",
                "priority": "high",
                "member_name": "Ali <script>alert(1)</script>",
                "member_email": "ali@example.com",
                "subject": "Tarih & <b>Hata</b>",
                "last_message_preview": "Mesaj <a href='x'>link</a>",
            }
        ])
        self.assertNotIn("<script>", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertIn("Tarih &amp; &lt;b&gt;Hata&lt;/b&gt;", out)
        self.assertIn("tab=robot&sub=inbox", out)

    def test_safe_err_redacts_secrets(self) -> None:
        ex = RuntimeError("fail bot123456:ABCDEF_ghijklm postgresql://user:pass@host/db mysecret")
        cleaned = notify_patron_support.safe_err(ex, secret="mysecret")
        self.assertNotIn("ABCDEF_ghijklm", cleaned)
        self.assertNotIn("user:pass", cleaned)
        self.assertNotIn("mysecret", cleaned)
        self.assertIn("bot***", cleaned)
        self.assertIn("postgresql://***", cleaned)

    def test_fetch_pending_threads_handles_missing_table(self) -> None:
        class _FakeResult:
            def scalar(self):
                return False

        class _FakeConn:
            def execute(self, *_args, **_kwargs):
                return _FakeResult()

        exists, rows = notify_patron_support.fetch_pending_threads(_FakeConn())
        self.assertFalse(exists)
        self.assertEqual(rows, [])


class TestWorkflowsAndFrontendParity(unittest.TestCase):
    def test_migration_and_alert_workflows(self) -> None:
        wf_dir = ROOT_DIR / ".github" / "workflows"
        mig_wf = (wf_dir / "apply_db_migration.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", mig_wf)
        self.assertNotIn("\n  schedule:", mig_wf)
        self.assertNotIn("\n  push:", mig_wf)
        self.assertNotIn("\n  pull_request:", mig_wf)
        self.assertNotIn("\t", mig_wf)
        self.assertIn("actions/checkout@v6", mig_wf)
        self.assertIn("actions/setup-python@v6", mig_wf)
        self.assertIn("upgrade_career_saas_v2_2.py", mig_wf)

        alert_wf = (wf_dir / "career_alerts.yml").read_text(encoding="utf-8")
        self.assertIn("TELEGRAM_ADMIN_CHAT_ID", alert_wf)
        self.assertIn("notify_patron_support.py", alert_wf)
        self.assertNotIn("\t", alert_wf)

    def test_js_syntax_and_website_docs_parity(self) -> None:
        rel_paths = [
            "assets/js/firebase_client.js",
            "assets/js/member_auth.js",
            "assets/css/member-auth.css",
            "patron/index.html",
            "index.html",
            "kariyer-robotu/index.html",
            "sw.js",
        ]
        for rel in rel_paths:
            w_file = ROOT_DIR / "website" / rel
            d_file = ROOT_DIR / "docs" / rel
            self.assertTrue(w_file.exists(), f"Missing {w_file}")
            self.assertTrue(d_file.exists(), f"Missing {d_file}")
            self.assertEqual(w_file.read_bytes(), d_file.read_bytes(), f"website/docs mismatch: {rel}")

        for js_rel in ("assets/js/firebase_client.js", "assets/js/member_auth.js"):
            p = ROOT_DIR / "website" / js_rel
            proc = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, f"node --check failed for {js_rel}: {proc.stderr}")

        patron_html = (ROOT_DIR / "website" / "patron" / "index.html").read_text(encoding="utf-8")
        self.assertIn(".replace(/'/g,'&#39;')", patron_html)
        inline_scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", patron_html, re.S)
        self.assertGreaterEqual(len(inline_scripts), 1)
        for idx, code in enumerate(inline_scripts):
            proc = subprocess.run(["node", "--check"], input=code, text=True, capture_output=True)
            self.assertEqual(proc.returncode, 0, f"Patron inline script {idx} syntax error: {proc.stderr}")

    def test_frontend_inbox_and_patron_resilience_guards(self) -> None:
        fb_js = (ROOT_DIR / "website" / "assets" / "js" / "firebase_client.js").read_text(encoding="utf-8")
        self.assertIn("var RPC_TIMEOUT_MS = 15000;", fb_js)
        self.assertIn('"FORBIDDEN_ADMIN":', fb_js)
        self.assertIn('"ADMIN_AUTH_REQUIRED":', fb_js)
        patron_rpc_match = re.search(r"async function patronCallRpc\b.*?^  \}", fb_js, re.S | re.M)
        self.assertIsNotNone(patron_rpc_match, "patronCallRpc function not found")
        self.assertIn("getIdToken(false, user)", patron_rpc_match.group(0))
        self.assertNotIn("getIdToken(true, user)", patron_rpc_match.group(0))

        mem_js = (ROOT_DIR / "website" / "assets" / "js" / "member_auth.js").read_text(encoding="utf-8")
        self.assertIn("async function waitForAuthReady(", mem_js)
        self.assertIn("firebase_client.js?v=6.4.1", mem_js)
        inbox_fn_match = re.search(r"async function fetchMemberInboxData\b.*?^  \}", mem_js, re.S | re.M)
        self.assertIsNotNone(inbox_fn_match, "fetchMemberInboxData function not found")
        self.assertNotIn("openAccountModal(", inbox_fn_match.group(0))
        self.assertIn("waitForAuthReady(", inbox_fn_match.group(0))

        patron_html = (ROOT_DIR / "website" / "patron" / "index.html").read_text(encoding="utf-8")
        self.assertIn("firebase_client.js?v=6.4.1", patron_html)
        self.assertIn("ROBOT_ADMIN.inboxErr", patron_html)
        self.assertIn("ROBOT_ADMIN.auditErr", patron_html)
        self.assertIn("ROBOT_ADMIN.adminErrRaw", patron_html)
        self.assertIn("patron-fb-switch-btn", patron_html)
        self.assertIn("patronReconnectFirebaseAdmin", patron_html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
