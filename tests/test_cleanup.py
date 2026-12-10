#!/usr/bin/env python3
"""Unit tests for claude-account-clean cleanup.py (uses isolated temp HOME only)."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import cleanup  # noqa: E402


class TestCleanup(unittest.TestCase):
    def _setup_fake_home(self, home: Path) -> None:
        # Protected assets
        (home / ".claude/skills/my-skill").mkdir(parents=True)
        (home / ".claude/skills/my-skill/SKILL.md").write_text("keep me", encoding="utf-8")
        (home / ".claude/projects/demo").mkdir(parents=True)
        (home / ".claude/projects/demo/chat.jsonl").write_text("keep history", encoding="utf-8")
        (home / ".claude/usage-data").mkdir(parents=True)
        (home / ".claude/usage-data/report.json").write_text("{}", encoding="utf-8")
        (home / ".claude/CLAUDE.md").write_text("# my rules", encoding="utf-8")
        (home / ".claude/settings.json").write_text('{"env": {"FOO": "1"}}', encoding="utf-8")

        # Safe targets
        (home / ".claude/cache").mkdir(parents=True)
        (home / ".claude/cache/a.bin").write_bytes(b"123")
        (home / ".claude/.credentials.json").write_text('{"token":"secret"}', encoding="utf-8")
        (home / ".claude/backups").mkdir(parents=True)

        claude_json = {
            "oauthAccount": {"emailAddress": "old@example.com"},
            "cachedGrowthBookFeatures": {"x": True},
            "userID": "a" * 64,
            "machineID": "11111111-1111-1111-1111-111111111111",
            "anonymousId": "anon_old",
            "firstStartTime": "2026-01-01",
            "projects": {"/tmp/repo": {"hasTrustDialogAccepted": True}},
        }
        (home / ".claude.json").write_text(json.dumps(claude_json), encoding="utf-8")
        (home / ".claude/backups/.claude.json.backup.1").write_text(json.dumps(claude_json), encoding="utf-8")

        # Desktop targets + protected files
        desk = home / "Library/Application Support/Claude"
        desk.mkdir(parents=True)
        (desk / "claude_desktop_config.json").write_text('{"mcpServers":{}}', encoding="utf-8")
        (desk / "claude-code-sessions").mkdir()
        (desk / "claude-code-sessions/s1.json").write_text("keep", encoding="utf-8")
        (desk / "Code Cache").mkdir()
        (desk / "Code Cache/c.js").write_text("cache", encoding="utf-8")
        (desk / "Cookies").write_bytes(b"cookie-db")
        (desk / "Local Storage").mkdir()
        (desk / "Local Storage/ls.ldb").write_bytes(b"ls")
        (desk / "ant-did").write_text("old-did", encoding="utf-8")
        (desk / "ant-device-registry.json").write_text('{"dev":1}', encoding="utf-8")
        (desk / "config.json").write_text('{"oauth:tokenCache": "x", "theme": "dark"}', encoding="utf-8")

        http_store = home / "Library/HTTPStorages/com.anthropic.claudefordesktop"
        http_store.mkdir(parents=True)
        (http_store / "httpstorages.sqlite").write_bytes(b"hs")

        # Shell env (name only check)
        (home / ".zshrc").write_text("# comment\nexport ANTHROPIC_API_KEY=sk-test-123\n", encoding="utf-8")

        # Fake Chrome profile with read-only cookies SQLite
        prof = home / "Library/Application Support/Google/Chrome/Profile 1"
        prof.mkdir(parents=True)
        conn = sqlite3.connect(prof / "Cookies")
        conn.execute("CREATE TABLE cookies (host_key TEXT, name TEXT, value TEXT)")
        conn.execute("INSERT INTO cookies VALUES ('.claude.ai', 'sessionKey', 'NEVER_PRINT_THIS')")
        conn.execute("INSERT INTO cookies VALUES ('.stripe.com', '__stripe_mid', 'NEVER_PRINT_THIS_2')")
        conn.execute("INSERT INTO cookies VALUES ('.github.com', 'logged_in', '1')")
        conn.commit()
        conn.close()

    def test_safe_scope_preserves_identity_and_desktop_cookies(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            self._setup_fake_home(home)
            report = cleanup.apply_plan(
                home,
                "safe",
                guard=lambda: None,
                keychain_deleter=lambda svcs: {"unexpected": len(svcs)},
            )
            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["keychain_deleted"], {})
            # Safe targets moved
            self.assertFalse((home / ".claude/cache").exists())
            self.assertFalse((home / ".claude/.credentials.json").exists())
            # Full-only targets kept
            self.assertTrue((home / "Library/Application Support/Claude/Cookies").exists())
            self.assertTrue((home / "Library/Application Support/Claude/ant-did").exists())
            # .claude.json dropped account keys but preserved userID/machineID/projects
            cj = json.loads((home / ".claude.json").read_text(encoding="utf-8"))
            self.assertNotIn("oauthAccount", cj)
            self.assertNotIn("cachedGrowthBookFeatures", cj)
            self.assertEqual(cj["userID"], "a" * 64)
            self.assertEqual(cj["machineID"], "11111111-1111-1111-1111-111111111111")
            self.assertIn("projects", cj)
            # Protected assets untouched
            self.assertTrue((home / ".claude/skills/my-skill/SKILL.md").exists())
            self.assertTrue((home / ".claude/projects/demo/chat.jsonl").exists())
            self.assertTrue((home / ".claude/usage-data/report.json").exists())

    def test_full_scope_cleans_desktop_rotates_ids_and_protects_mcp(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            self._setup_fake_home(home)
            deleted_kc: list[str] = []

            def fake_kc(svcs: list[str]) -> dict[str, int]:
                deleted_kc.extend(svcs)
                return {s: 1 for s in svcs}

            report = cleanup.apply_plan(home, "full", guard=lambda: None, keychain_deleter=fake_kc)
            self.assertEqual(report["status"], "complete")
            # Desktop cookies, ant-did, HTTPStorages moved
            desk = home / "Library/Application Support/Claude"
            self.assertFalse((desk / "Cookies").exists())
            self.assertFalse((desk / "Local Storage").exists())
            self.assertFalse((desk / "ant-did").exists())
            self.assertFalse((home / "Library/HTTPStorages/com.anthropic.claudefordesktop").exists())
            # MCP config and sessions preserved
            self.assertTrue((desk / "claude_desktop_config.json").exists())
            self.assertTrue((desk / "claude-code-sessions/s1.json").exists())
            # Desktop config.json dropped tokenCache but kept theme
            dcfg = json.loads((desk / "config.json").read_text(encoding="utf-8"))
            self.assertNotIn("oauth:tokenCache", dcfg)
            self.assertEqual(dcfg["theme"], "dark")
            # .claude.json and backup rotated identically
            cj = json.loads((home / ".claude.json").read_text(encoding="utf-8"))
            bk = json.loads((home / ".claude/backups/.claude.json.backup.1").read_text(encoding="utf-8"))
            self.assertNotEqual(cj["userID"], "a" * 64)
            self.assertEqual(cj["userID"], bk["userID"])
            self.assertEqual(cj["machineID"], bk["machineID"])
            self.assertEqual(cj["anonymousId"], bk["anonymousId"])
            self.assertNotIn("firstStartTime", cj)
            # Backup directory exists with hashes.json and report.json
            bdir = Path(report["backup_dir"])
            self.assertTrue((bdir / "hashes.json").is_file())
            self.assertTrue((bdir / "report.json").is_file())

    def test_audit_browser_and_env_never_leaks_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            self._setup_fake_home(home)
            audit = cleanup.run_audit(home, "full")
            serialized = json.dumps(audit, ensure_ascii=False)
            self.assertNotIn("NEVER_PRINT_THIS", serialized)
            self.assertNotIn("sk-test-123", serialized)
            self.assertIn("ANTHROPIC_API_KEY", serialized)
            chrome_entries = audit["browsers_readonly"]["chromium"]
            self.assertEqual(len(chrome_entries), 1)
            self.assertEqual(chrome_entries[0]["cookies"].get("claude.ai"), 1)
            self.assertEqual(chrome_entries[0]["cookies"].get("stripe.com"), 1)
            self.assertNotIn("github.com", chrome_entries[0]["cookies"])


if __name__ == "__main__":
    unittest.main()
