import ast
import base64
from contextlib import redirect_stdout
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from gemini_agy_bridge import cli, clipboard, redactor  # noqa: E402


class BridgeCLITests(unittest.TestCase):
    @staticmethod
    def _init_git(target: Path) -> None:
        subprocess.run(["git", "init"], cwd=target, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=target, check=True, capture_output=True)

    def test_zero_external_dependencies(self) -> None:
        py_files = list((REPO_ROOT / "gemini_agy_bridge").rglob("*.py")) + [
            REPO_ROOT / "scripts" / "bridge.py"
        ]
        allowed = sys.stdlib_module_names | {"gemini_agy_bridge"}
        for path in py_files:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imported: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    imported.add(node.module.split(".")[0])

            non_stdlib = imported - allowed
            self.assertEqual(
                non_stdlib,
                set(),
                f"Unexpected non-stdlib imports in {path.name}: {non_stdlib}",
            )

    def test_gemini_architect_skill_frontmatter(self) -> None:
        skill_path = REPO_ROOT / "gemini-skill" / "agy-architect" / "SKILL.md"
        self.assertTrue(skill_path.is_file())
        content = skill_path.read_text(encoding="utf-8")
        self.assertTrue(content.startswith("---\n"))
        self.assertIn("name: agy-architect", content)
        self.assertIn("description:", content)
        self.assertIn("EXECUTION_BRIEF.md", content)
        self.assertIn("FIX_BLUEPRINT.md", content)

    def test_cache_guard_rule_under_25_lines(self) -> None:
        for rule_path in (
            REPO_ROOT / ".agents" / "rules" / "bridge-cache-guard.md",
            REPO_ROOT / "gemini_agy_bridge" / "assets" / "agents" / "agy" / "bridge-cache-guard.md",
        ):
            lines = rule_path.read_text(encoding="utf-8").splitlines()
            self.assertLess(len(lines), 25, f"Rule too long: {rule_path}")
            content = "\n".join(lines)
            self.assertIn("GEMINI.md", content)
            self.assertIn("@filename", content)
            self.assertIn("/btw", content)

    def test_init_multi_agent_all_creates_runner_and_gitignore_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            rc = cli.main(["init", "--target", str(target), "--agent", "all"])
            self.assertEqual(rc, 0)

            expected_files = (
                ".agents/skills/agy-bridge/SKILL.md",
                ".agents/rules/bridge-cache-guard.md",
                ".agents/skills/bridge-context/SKILL.md",
                ".agents/skills/bridge-exec/SKILL.md",
                ".agents/skills/bridge-fix/SKILL.md",
                ".claude/commands/bridge-context.md",
                ".claude/commands/bridge-exec.md",
                ".claude/commands/bridge-fix.md",
                ".claude/rules/bridge-cache-guard.md",
                ".cursor/rules/agy-bridge.mdc",
                ".bridge/exchange/EXECUTION_BRIEF.md",
                ".bridge/exchange/STATE.md",
                ".bridge/exchange/ERROR_PACKET.md",
                ".bridge/exchange/FIX_BLUEPRINT.md",
                ".bridge/run.py",
            )
            for rel in expected_files:
                self.assertTrue((target / rel).is_file(), f"Missing {rel}")
            self.assertTrue((target / ".bridge" / "internal").is_dir())
            self.assertFalse((target / ".bridge" / "EXECUTION_BRIEF.md").exists())

            # Verify local launcher works standalone from target directory
            runner_proc = subprocess.run(
                [sys.executable, str(target / ".bridge" / "run.py"), "--help"],
                cwd=target,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(runner_proc.returncode, 0)
            self.assertIn("agy-looper", runner_proc.stdout)

            gitignore = target / ".gitignore"
            self.assertTrue(gitignore.is_file())
            gitignore_lines = [line.strip() for line in gitignore.read_text(encoding="utf-8").splitlines()]
            for entry in cli.BRIDGE_GITIGNORE_ENTRIES:
                self.assertEqual(gitignore_lines.count(entry), 1, f"Expected 1 entry for {entry}")

            # Second init does not duplicate .gitignore, .geminiignore, or .antigravityignore entries
            rc2 = cli.main(["init", "--target", str(target), "--agent", "agy"])
            self.assertEqual(rc2, 0)
            gitignore_lines_2 = [line.strip() for line in gitignore.read_text(encoding="utf-8").splitlines()]
            for entry in cli.BRIDGE_GITIGNORE_ENTRIES:
                self.assertEqual(gitignore_lines_2.count(entry), 1)

            geminiignore = target / ".geminiignore"
            self.assertTrue(geminiignore.is_file())
            g_lines = [line.strip() for line in geminiignore.read_text(encoding="utf-8").splitlines()]
            for entry in cli.GEMINIIGNORE_ENTRIES:
                self.assertEqual(g_lines.count(entry), 1, f"Expected 1 .geminiignore entry for {entry}")

            agyignore = target / ".antigravityignore"
            self.assertTrue(agyignore.is_file())
            a_lines = [line.strip() for line in agyignore.read_text(encoding="utf-8").splitlines()]
            for entry in cli.ANTIGRAVITYIGNORE_ENTRIES:
                self.assertEqual(a_lines.count(entry), 1, f"Expected 1 .antigravityignore entry for {entry}")

            rc_bad = cli.main(["init", "--target", str(target), "--agent", "unknown_ide"])
            self.assertEqual(rc_bad, 1)

    def test_init_migrates_legacy_agy_workflows_to_modern_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            legacy_dir = target / ".agents" / "workflows"
            legacy_dir.mkdir(parents=True)
            (legacy_dir / "bridge-exec.md").write_text("legacy exec", encoding="utf-8")

            rc = cli.main(["init", "--target", str(target), "--agent", "agy"])
            self.assertEqual(rc, 0)
            self.assertFalse((legacy_dir / "bridge-exec.md").exists())
            self.assertTrue((legacy_dir / "bridge-exec.md.bak").is_file())
            for skill_name in ("agy-bridge", "bridge-context", "bridge-exec", "bridge-fix"):
                skill_file = target / ".agents" / "skills" / skill_name / "SKILL.md"
                self.assertTrue(skill_file.is_file(), f"Missing {skill_file}")
                text = skill_file.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\nname: "), f"Missing frontmatter in {skill_file}")
                self.assertIn("\ndescription:", text)

    def test_secret_redactor(self) -> None:
        fake_google = "AIza" + "1234567890abcdefGHIJKLMNOpqrstuvwxyz"[:35]
        fake_gh = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1L2"
        fake_sk = "sk-proj-" + "AbCdEfGhIjKlMnOpQrStUvWxYz123456"
        sample = (
            f"GOOGLE_KEY={fake_google}\n"
            f"token: {fake_gh}\n"
            f"Authorization: Bearer supersecrettokenvalue123456\n"
            f"url=postgres://admin:s3cr3tp4ss@db.example.com/prod\n"
            f"openai={fake_sk}\n"
            "MIDTRANS_SERVER_KEY=SB-Mid-server-1234567890abcdef\n"
            "WEBHOOK_SIGNING_KEY=whsec_9876543210abcdef\n"
            "DATA_ENCRYPTION_KEY=enc_key_123456789\n"
            "SAFE_PLACEHOLDER=<your_token>\n"
        )
        redacted, count = redactor.redact_secrets(sample)
        self.assertGreaterEqual(count, 8)
        self.assertNotIn(fake_google, redacted)
        self.assertNotIn(fake_gh, redacted)
        self.assertNotIn("supersecrettokenvalue123456", redacted)
        self.assertNotIn("s3cr3tp4ss", redacted)
        self.assertNotIn(fake_sk, redacted)
        self.assertNotIn("SB-Mid-server-1234567890abcdef", redacted)
        self.assertNotIn("whsec_9876543210abcdef", redacted)
        self.assertNotIn("enc_key_123456789", redacted)
        self.assertIn("<your_token>", redacted)

        for secret_path in (".env", ".env.local", "certs/server.key", "ca.pem", "config/google-credentials.json"):
            self.assertTrue(redactor.is_sensitive_path(secret_path), f"Expected sensitive: {secret_path}")
        self.assertFalse(redactor.is_sensitive_path("src/app.py"))

    def test_pack_context_auto_discovers_entry_points_and_redacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            (target / "src").mkdir()
            (target / "node_modules").mkdir()
            (target / "node_modules" / "junk.js").write_text("ignore me", encoding="utf-8")
            fake_gh = "ghp_" + "Z9y8X7w6V5u4T3s2R1q0P9o8"
            (target / "app.py").write_text(
                f"GITHUB_TOKEN={fake_gh}\ndef hello():\n    return 'world'\n",
                encoding="utf-8",
            )

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                # Call without --files to verify entry point auto-discovery
                rc = cli.main(["pack-context", "--target", str(target), "--max-chars", "4000"])

            self.assertEqual(rc, 0)
            self.assertEqual(len(captured), 1)
            packet = captured[0]
            self.assertLessEqual(len(packet), 4000)
            self.assertIn("app.py", packet)
            self.assertIn("def hello():", packet)
            self.assertNotIn("node_modules/junk.js", packet)
            self.assertNotIn(fake_gh, packet)
            self.assertIn("[REDACTED", packet)

    def test_pack_context_hard_excludes_sensitive_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            (target / ".env").write_text("MIDTRANS_SERVER_KEY=SB-Mid-server-secret123\n", encoding="utf-8")
            (target / "app.py").write_text("def ok():\n    return 1\n", encoding="utf-8")

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc = cli.main(["pack-context", "--target", str(target), "--files", ".env", "app.py"])

            self.assertEqual(rc, 0)
            packet = captured[0]
            self.assertNotIn("SB-Mid-server-secret123", packet)
            self.assertNotIn("MIDTRANS_SERVER_KEY", packet)
            self.assertIn("def ok():", packet)

    def test_pack_error_reads_nested_untracked_dir_and_excludes_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            (target / ".env").write_text("MIDTRANS_SERVER_KEY=SB-Mid-server-1234567890abcdef\n", encoding="utf-8")
            (target / "credentials.json").write_text('{"private_key": "topsecret"}\n', encoding="utf-8")
            (target / "src").mkdir()
            (target / "src" / "app.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
            (target / "test_app.py").write_text("from src.app import add\nassert add(2, 3) == 5\n", encoding="utf-8")

            log_file = target / "last_run.log"
            log_file.write_text(
                'File "src/app.py", line 2, in add\nAssertionError: -1 != 5\n',
                encoding="utf-8",
            )

            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                rc = cli.main(
                    ["pack-error", "--target", str(target), "--log", str(log_file), "--cmd", "pytest"]
                )

            self.assertEqual(rc, 0)
            packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("src/app.py", packet)
            self.assertIn("return a - b", packet)
            self.assertNotIn("SB-Mid-server-1234567890abcdef", packet)
            self.assertNotIn("MIDTRANS_SERVER_KEY", packet)
            self.assertNotIn("topsecret", packet)

    def test_pack_error_omits_staged_env_diff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)

            (target / ".env").write_text("CUSTOM_WEBHOOK=https://hooks.example.com/111\n", encoding="utf-8")
            (target / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
            subprocess.run(["git", "add", ".env", "app.py"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=target, check=True)

            # Modify & stage both .env and app.py
            (target / ".env").write_text("CUSTOM_WEBHOOK=https://hooks.example.com/222-secret\n", encoding="utf-8")
            (target / "app.py").write_text("def run():\n    return 2\n", encoding="utf-8")
            subprocess.run(["git", "add", ".env", "app.py"], cwd=target, check=True)

            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                rc = cli.main(["pack-error", "--target", str(target), "--cmd", "pytest"])

            self.assertEqual(rc, 0)
            packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("[OMITTED: sensitive file diff]", packet)
            self.assertNotIn("222-secret", packet)
            self.assertIn("return 2", packet)

    def test_doctor_reports_readiness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target), "--agent", "agy"])
            (target / ".env").write_text("API_KEY=secret\n", encoding="utf-8")
            buf = []
            with mock.patch("builtins.print", side_effect=lambda *a, **k: buf.append(" ".join(str(x) for x in a))):
                rc = cli.main(["doctor", "--target", str(target)])
            self.assertEqual(rc, 0)
            out = "\n".join(buf)
            self.assertIn("[OK] Python:", out)
            self.assertIn("[OK] .bridge/exchange/ contract + local runner", out)
            self.assertIn("[OK] IDE agent profiles: agy", out)
            self.assertIn("[OK] .gitignore bridge exclusions: complete", out)
            self.assertIn("[OK] .geminiignore secret/data exclusions: complete", out)
            self.assertIn("[OK] .antigravityignore internal/packet exclusions: complete", out)
            self.assertIn("attach ONLY the `.bridge/exchange/` subfolder", out)

    def test_pack_error_captures_staged_and_untracked_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)

            (target / "base.py").write_text("x = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "base.py"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=target, check=True)

            # Staged change to base.py + brand new untracked file referenced in log
            (target / "base.py").write_text("x = 2\n", encoding="utf-8")
            subprocess.run(["git", "add", "base.py"], cwd=target, check=True)
            (target / "broken_new.py").write_text("def crash():\n    raise ValueError('bad')\n", encoding="utf-8")

            log_file = target / "err.log"
            log_file.write_text("File \"broken_new.py\", line 2, in crash\nValueError: bad\n", encoding="utf-8")

            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                rc = cli.main(
                    [
                        "pack-error",
                        "--target",
                        str(target),
                        "--log",
                        str(log_file),
                        "--cmd",
                        "pytest -q",
                    ]
                )

            self.assertEqual(rc, 0)
            packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("x = 2", packet)  # staged diff included via git diff HEAD
            self.assertIn("broken_new.py", packet)
            self.assertIn("raise ValueError('bad')", packet)

    def test_pack_error_cmd_timeout_handled_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            slow_cmd = f'"{sys.executable}" -c "import time; print(\'started\', flush=True); time.sleep(5)"'
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(False, "headless")):
                rc = cli.main(
                    [
                        "pack-error",
                        "--target",
                        str(target),
                        "--cmd",
                        slow_cmd,
                        "--timeout",
                        "1",
                    ]
                )

            self.assertEqual(rc, 0)
            packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("timed out after 1s", packet)

    def test_pack_error_from_log_tails_60_lines_redacts_and_caps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            (target / ".bridge" / "exchange" / "STATE.md").write_text(
                "# STATE\n\n## Completed\n- Built parser\n", encoding="utf-8"
            )

            log_file = target / "run.log"
            fake_sk = "sk-" + "XyZ1234567890AbCdEfGhIjKlMnOp"
            log_lines = [f"line {i}: some output padding {'x' * 50}" for i in range(1, 100)]
            log_lines.append(f"line 100: failed auth with {fake_sk}")
            log_file.write_text("\n".join(log_lines), encoding="utf-8")

            captured_clipboard: list[str] = []

            def fake_copy(text: str, **_kwargs) -> tuple[bool, str]:
                captured_clipboard.append(text)
                return True, "mock-clipboard"

            with mock.patch.object(cli, "copy_to_clipboard", side_effect=fake_copy):
                rc = cli.main(
                    [
                        "pack-error",
                        "--target",
                        str(target),
                        "--log",
                        str(log_file),
                        "--cmd",
                        "pytest -q",
                        "--max-chars",
                        "1200",
                    ]
                )

            self.assertEqual(rc, 0)
            packet_path = target / ".bridge" / "exchange" / "ERROR_PACKET.md"
            packet = packet_path.read_text(encoding="utf-8")
            self.assertLessEqual(len(packet), 1200)
            self.assertIn("pytest -q", packet)
            self.assertIn("line 100:", packet)
            self.assertNotIn("line 1:", packet)
            self.assertNotIn(fake_sk, packet)
            self.assertIn("[REDACTED:API_KEY]", packet)
            self.assertEqual(captured_clipboard, [packet])

    def test_pack_error_runs_cmd_and_survives_clipboard_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])

            failing_cmd = (
                f'"{sys.executable}" -c "import sys; print(\'boom_out\'); '
                "sys.stderr.write('boom_err\\n'); sys.exit(2)\""
            )
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(False, "headless")):
                rc = cli.main(
                    [
                        "pack-error",
                        "--target",
                        str(target),
                        "--cmd",
                        failing_cmd,
                        "--max-chars",
                        "6000",
                    ]
                )

            self.assertEqual(rc, 0)
            packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(packet), 6000)
            self.assertIn("boom_out", packet)
            self.assertIn("boom_err", packet)
            self.assertIn("exit 2", packet)

    def test_pack_state_includes_state_and_git_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            (target / ".bridge" / "exchange" / "STATE.md").write_text("# STATE\n- Step 1 done\n", encoding="utf-8")

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ), mock.patch.object(cli, "_is_git_repo", return_value=True), mock.patch.object(
                cli, "_run_git", return_value=(True, " M app.py")
            ):
                rc = cli.main(["pack-state", "--target", str(target)])

            self.assertEqual(rc, 0)
            self.assertEqual(len(captured), 1)
            self.assertIn("Step 1 done", captured[0])
            self.assertIn("M app.py", captured[0])

    def test_pack_state_review_includes_diff_stat_and_redacts_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)
            cli.main(["init", "--target", str(target)])
            (target / "ui.py").write_text("def render_header():\n    return 'v1'\n", encoding="utf-8")
            subprocess.run(["git", "add", "ui.py", ".gitignore"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=target, check=True)

            (target / ".bridge" / "exchange" / "STATE.md").write_text("# STATE\n- Built header\n", encoding="utf-8")
            (target / "ui.py").write_text(
                "API_KEY=supersecretvalue123\ndef render_header():\n    return 'v2'\n",
                encoding="utf-8",
            )
            (target / ".env").write_text("SERVER_KEY=never_show_me\n", encoding="utf-8")

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc = cli.main(["pack-state", "--target", str(target), "--review"])

            self.assertEqual(rc, 0)
            packet = captured[0]
            self.assertIn("# BRIDGE_REVIEW_PACKET", packet)
            self.assertIn("Built header", packet)
            self.assertIn("## Diff Stat", packet)
            self.assertIn("ui.py", packet)
            self.assertNotIn("supersecretvalue123", packet)
            self.assertNotIn("never_show_me", packet)
            self.assertTrue((target / ".bridge" / "exchange" / "REVIEW_PACKET.md").is_file())

    def test_folder_mode_direct_disk_brief_and_fix_without_clipboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            (target / "app.py").write_text("x = 1\n", encoding="utf-8")

            # pack-context also persists .bridge/exchange/PROJECT_CONTEXT.md for Gemini Task Folder Mode
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                rc_ctx = cli.main(["pack-context", "--target", str(target)])
            self.assertEqual(rc_ctx, 0)
            self.assertTrue((target / ".bridge" / "exchange" / "PROJECT_CONTEXT.md").is_file())

            # Simulate Gemini Desktop Task Mode writing EXECUTION_BRIEF.md directly to exchange/
            disk_brief = "# EXECUTION_BRIEF\n\n## Goal\nBuild directly via Folder Mode.\n\n## Target Files\n- `app.py`\n\n## Verification Command\n```bash\npytest\n```\n"
            (target / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").write_text(disk_brief, encoding="utf-8")

            # Even with unrelated URL on clipboard (or headless failure), pull-brief accepts Folder Mode disk brief
            with mock.patch.object(cli, "read_from_clipboard", return_value=(True, "https://unrelated.example")):
                rc_pull = cli.main(["pull-brief", "--target", str(target)])
            self.assertEqual(rc_pull, 0)
            self.assertEqual(
                (target / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").read_text(encoding="utf-8").strip(),
                disk_brief.strip(),
            )

            # Now on Task #2 (user copies a new brief to clipboard while disk unchanged since Task #1), clipboard wins
            clip_brief = "# EXECUTION_BRIEF\n\n## Goal\nTask 2 from clipboard.\n\n## Target Files\n- `app.py`\n"
            with mock.patch.object(cli, "read_from_clipboard", return_value=(True, clip_brief)):
                rc_pull2 = cli.main(["pull-brief", "--target", str(target)])
            self.assertEqual(rc_pull2, 0)
            self.assertIn(
                "Task 2 from clipboard.",
                (target / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").read_text(encoding="utf-8"),
            )

            # Verify --disk flag on pull-fix works even when clipboard is unavailable
            disk_fix = "# FIX_BLUEPRINT\n\n## Root Cause\nTypo.\n\n## Target Files\n- `app.py`\n"
            (target / ".bridge" / "exchange" / "FIX_BLUEPRINT.md").write_text(disk_fix, encoding="utf-8")
            with mock.patch.object(cli, "read_from_clipboard", return_value=(False, "headless")):
                rc_fix = cli.main(["pull-fix", "--target", str(target), "--disk"])
            self.assertEqual(rc_fix, 0)

    def test_rollback_env_prefix_and_prisma_skeleton(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            (target / "mod.py").write_text("VALUE = 'original'\n", encoding="utf-8")
            brief = (
                "# EXECUTION_BRIEF\n\n"
                "## Goal\nTest rollback and Unix env prefix on Windows/Linux.\n\n"
                "## Target Files\n- `mod.py`\n\n"
                "## Verification Command\n```bash\n"
                f'MY_BRIDGE_FLAG=hello_env "{sys.executable}" -c "import os; assert os.environ[\'MY_BRIDGE_FLAG\'] == \'hello_env\'"\n'
                "```\n"
            )
            brief_file = target / "in_brief.md"
            brief_file.write_text(brief, encoding="utf-8")
            self.assertEqual(cli.main(["pull-brief", "--target", str(target), "--file", str(brief_file)]), 0)

            # Edit mod.py, verify env-prefix command works even on Windows cmd.exe, then rollback
            (target / "mod.py").write_text("VALUE = 'broken_by_agent'\n", encoding="utf-8")
            self.assertEqual(cli.main(["verify", "--target", str(target)]), 0)
            self.assertEqual(cli.main(["rollback", "--target", str(target)]), 0)
            self.assertEqual((target / "mod.py").read_text(encoding="utf-8"), "VALUE = 'original'\n")

            # Verify Prisma schema skeleton extraction
            prisma = "\n".join(
                ["model User {", "  id Int @id", *[f"  field_{i} String" for i in range(32)], "}"]
            )
            (target / "schema.prisma").write_text(prisma, encoding="utf-8")
            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                self.assertEqual(
                    cli.main(["pack-context", "--target", str(target), "--skeleton", "--files", "schema.prisma"]),
                    0,
                )
            self.assertIn("model User", captured[0])
            self.assertNotIn("field_25", captured[0])

    def test_pull_unwraps_tagged_plain_and_nested_fences(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])

            gemini_chatter_brief = (
                "Here is your brief:\n\n"
                "```markdown\n"
                "# EXECUTION_BRIEF\n\n"
                "## Goal\nShip it.\n\n"
                "## Verification Command\n"
                "```bash\n"
                "pytest -q\n"
                "```\n"
                "```\n\n"
                "Good luck!"
            )
            brief_src = target / "incoming_brief.md"
            brief_src.write_text(gemini_chatter_brief, encoding="utf-8")

            rc_brief = cli.main(["pull-brief", "--target", str(target), "--file", str(brief_src)])
            self.assertEqual(rc_brief, 0)
            written_brief = (target / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").read_text(encoding="utf-8")
            self.assertTrue(written_brief.startswith("# EXECUTION_BRIEF"))
            self.assertIn("```bash\npytest -q\n```", written_brief)
            self.assertNotIn("Here is your brief:", written_brief)
            self.assertNotIn("Good luck!", written_brief)

            # Plain untagged ``` outer fence
            plain_fence_fix = (
                "Try this fix:\n\n"
                "```\n"
                "# FIX_BLUEPRINT\n\n"
                "## Root Cause\nOff-by-one.\n\n"
                "## Verification Command\n"
                "```bash\npython -m unittest\n```\n"
                "```\n"
            )
            with mock.patch.object(cli, "read_from_clipboard", return_value=(True, plain_fence_fix)):
                rc_fix = cli.main(["pull-fix", "--target", str(target)])
            self.assertEqual(rc_fix, 0)
            written_fix = (target / ".bridge" / "exchange" / "FIX_BLUEPRINT.md").read_text(encoding="utf-8")
            self.assertTrue(written_fix.startswith("# FIX_BLUEPRINT"))
            self.assertIn("Off-by-one.", written_fix)
            self.assertIn("```bash\npython -m unittest\n```", written_fix)

            # Garbage clipboard rejected unless --force
            with mock.patch.object(
                cli, "read_from_clipboard", return_value=(True, "https://example.com/random-url")
            ):
                rc_bad = cli.main(["pull-brief", "--target", str(target)])
                self.assertEqual(rc_bad, 1)

                rc_forced = cli.main(["pull-brief", "--target", str(target), "--force"])
                self.assertEqual(rc_forced, 0)

    def test_pull_rejects_empty_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])

            empty_file = target / "empty.md"
            empty_file.write_text("   \n\t\n", encoding="utf-8")
            rc = cli.main(["pull-brief", "--target", str(target), "--file", str(empty_file)])
            self.assertEqual(rc, 1)

            with mock.patch.object(cli, "read_from_clipboard", return_value=(True, "   ")):
                rc2 = cli.main(["pull-fix", "--target", str(target)])
            self.assertEqual(rc2, 1)

    def test_osc52_encoding(self) -> None:
        text = "hello bridge"
        b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
        self.assertEqual(clipboard.encode_osc52(text, in_tmux=False), f"\x1b]52;c;{b64}\x07")
        self.assertEqual(
            clipboard.encode_osc52(text, in_tmux=True),
            f"\x1bPtmux;\x1b\x1b]52;c;{b64}\x07\x1b\\",
        )

    def test_pack_error_handles_utf16_powershell_log_and_non_git_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            (target / "app.py").write_text("def main():\n    return 1 / 0\n", encoding="utf-8")
            (target / ".env").write_text("SECRET_KEY=should_never_leak\n", encoding="utf-8")

            # Simulate Windows PowerShell UTF-16LE redirection log inside internal/
            log_file = target / ".bridge" / "internal" / "last_run.log"
            log_file.write_bytes(
                'File "app.py", line 2, in main\r\nZeroDivisionError: division by zero\r\n'.encode("utf-16")
            )

            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                rc = cli.main(["pack-error", "--target", str(target), "--log", str(log_file), "--cmd", "python app.py"])

            self.assertEqual(rc, 0)
            packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("ZeroDivisionError: division by zero", packet)
            self.assertIn("## Referenced Source Files", packet)
            self.assertIn("app.py", packet)
            self.assertIn("return 1 / 0", packet)
            self.assertNotIn("should_never_leak", packet)

    def test_pack_error_extracts_committed_traceback_file_window(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)

            lines = [f"# padding line {i}" for i in range(1, 51)]
            lines[39] = "def helper(): return 1 / 0  # boom line 40"
            (target / "src").mkdir()
            (target / "src" / "helper.py").write_text("\n".join(lines) + "\n", encoding="utf-8")
            subprocess.run(["git", "add", "src/helper.py"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "commit helper"], cwd=target, check=True)

            log_file = target / "trace.log"
            log_file.write_text('File "src/helper.py", line 40, in helper\nZeroDivisionError\n', encoding="utf-8")

            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                rc = cli.main(["pack-error", "--target", str(target), "--log", str(log_file), "--cmd", "pytest"])

            self.assertEqual(rc, 0)
            packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("src/helper.py", packet)
            self.assertIn("around line 40", packet)
            self.assertIn("boom Line 40" if False else "boom line 40", packet)

    def test_bundled_gemini_skill_matches_source_and_skill_cmd(self) -> None:
        source_skill = (REPO_ROOT / "gemini-skill" / "agy-architect" / "SKILL.md").read_text(encoding="utf-8")
        bundled_skill = (
            REPO_ROOT / "gemini_agy_bridge" / "assets" / "gemini" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertEqual(source_skill, bundled_skill)

        captured: list[str] = []
        with mock.patch.object(
            cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
        ):
            rc = cli.main(["skill"])
        self.assertEqual(rc, 0)
        self.assertEqual(captured[0], source_skill)

    def test_pack_context_skeleton_compresses_python_and_ts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            cli.main(["init", "--target", str(target)])
            py_body = "\n".join(
                ["import os", "", "def calculate_tax(amount: float, rate: float = 0.1) -> float:"]
                + ['    """Compute tax."""']
                + [f"    step_{i} = amount * rate" for i in range(35)]
                + ["    return step_0", ""]
            )
            ts_body = "\n".join(
                ['import { useState } from "react";', "", "export function BillingCard(props: Props) {"]
                + [f"  const line_{i} = {i};" for i in range(35)]
                + ["  return null;", "}", ""]
            )
            (target / "billing.py").write_text(py_body, encoding="utf-8")
            (target / "card.tsx").write_text(ts_body, encoding="utf-8")

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc = cli.main(
                    ["pack-context", "--target", str(target), "--skeleton", "--files", "billing.py", "card.tsx"]
                )

            self.assertEqual(rc, 0)
            packet = captured[0]
            self.assertIn("(skeleton)", packet)
            self.assertIn("def calculate_tax(amount: float, rate: float) -> float:", packet)
            self.assertNotIn("step_30 = amount * rate", packet)
            self.assertIn("export function BillingCard(props: Props)", packet)
            self.assertNotIn("const line_30 = 30;", packet)

    def test_verify_mechanical_two_strike_breaker_drift_and_stats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)
            cli.main(["init", "--target", str(target)])
            subprocess.run(["git", "add", ".gitignore", ".agents", ".bridge"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=target, check=True)

            (target / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
            (target / "stray.py").write_text("# unplanned edit\n", encoding="utf-8")
            brief = (
                "# EXECUTION_BRIEF\n\n"
                "## Goal\nFix add function.\n\n"
                "## Target Files\n- `calc.py` — implementation.\n\n"
                "## Verification Command\n```bash\n"
                f'"{sys.executable}" -c "from calc import add; assert add(2, 3) == 5"\n'
                "```\n"
            )
            (target / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").write_text(brief, encoding="utf-8")

            # Strike 1: fails without triggering ERROR_PACKET
            rc1 = cli.main(["verify", "--target", str(target)])
            self.assertNotEqual(rc1, 0)
            self.assertNotEqual(rc1, 2)
            self.assertIn(
                "AssertionError",
                (target / ".bridge" / "internal" / "last_run.log").read_text(encoding="utf-8"),
            )

            # Strike 2: exits 2 and automatically generates + copies ERROR_PACKET.md
            copied: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (copied.append(t) or True, "mock")
            ):
                rc2 = cli.main(["verify", "--target", str(target)])
            self.assertEqual(rc2, 2)
            self.assertEqual(len(copied), 1)
            self.assertIn("# ERROR_PACKET", copied[0])
            self.assertIn("return a - b", copied[0])

            # Fix calc.py -> verify passes, resets strikes, warns about stray.py scope drift
            (target / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
            prints: list[str] = []
            with mock.patch("builtins.print", side_effect=lambda *a, **k: prints.append(" ".join(str(x) for x in a))):
                rc3 = cli.main(["verify", "--target", str(target)])
                rc_stats = cli.main(["stats", "--target", str(target), "--json"])
            self.assertEqual(rc3, 0)
            self.assertEqual(rc_stats, 0)
            joined = "\n".join(prints)
            self.assertIn("[PASS]", joined)
            self.assertIn("outside ## Target Files: stray.py", joined)
            self.assertIn('"breakers_triggered": 1', joined)
            self.assertIn('"verifications_passed": 1', joined)

    def test_init_migrates_legacy_flat_bridge_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            legacy_bridge = target / ".bridge"
            legacy_snaps = legacy_bridge / "snapshots" / "latest"
            legacy_snaps.mkdir(parents=True)
            (legacy_bridge / "STATE.md").write_text("# STATE\n- Legacy step\n", encoding="utf-8")
            (legacy_bridge / "last_run.log").write_text("old log\n", encoding="utf-8")
            (legacy_bridge / "strikes.json").write_text('{"count": 1}\n', encoding="utf-8")
            (legacy_snaps / "manifest.json").write_text('{"files": []}\n', encoding="utf-8")

            rc = cli.main(["init", "--target", str(target)])
            self.assertEqual(rc, 0)
            self.assertFalse((legacy_bridge / "STATE.md").exists())
            self.assertFalse((legacy_bridge / "last_run.log").exists())
            self.assertFalse((legacy_bridge / "snapshots").exists())
            self.assertIn(
                "Legacy step",
                (target / ".bridge" / "exchange" / "STATE.md").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                (target / ".bridge" / "internal" / "last_run.log").read_text(encoding="utf-8"),
                "old log\n",
            )
            self.assertTrue((target / ".bridge" / "internal" / "snapshots" / "latest" / "manifest.json").is_file())
            self.assertTrue((target / ".bridge" / "run.py").is_file())

    def test_redactor_masks_os_paths_pii_and_avoids_false_positives(self) -> None:
        sample = (
            r'File "C:\Users\adamf\projects\app.py", line 12' "\n"
            'Traceback: C:/Users/adamf/work/main.py:8\n'
            'Home path: /home/budi/repo/server.py and /Users/clara/dev/index.ts\n'
            'Safe sys path: C:\\Users\\Public\\shared.txt and /Users/Shared/lib.py\n'
            'Real email: budi.santoso@company.co.id\n'
            'Placeholder email: test@example.com\n'
            'Phones: 0812-3456-7890, +62 813 9999 8888, +1 (415) 555-2671\n'
            'NIK: 3201123456789012 and Card: 4111-1111-1111-1111\n'
            'Keep timestamp: 1797860198621 and version 1.2.3 and port 8080\n'
        )
        redacted, count = redactor.redact_secrets(sample)
        self.assertGreaterEqual(count, 9)
        self.assertNotIn("adamf", redacted)
        self.assertNotIn("/home/budi/", redacted)
        self.assertNotIn("/Users/clara/", redacted)
        self.assertIn(r"C:\Users\<USER>\projects\app.py", redacted)
        self.assertIn("C:/Users/<USER>/work/main.py:8", redacted)
        self.assertIn("/home/<USER>/repo/server.py", redacted)
        self.assertIn("/Users/<USER>/dev/index.ts", redacted)
        self.assertIn(r"C:\Users\Public\shared.txt", redacted)
        self.assertNotIn("budi.santoso@company.co.id", redacted)
        self.assertIn("test@example.com", redacted)
        self.assertNotIn("0812-3456-7890", redacted)
        self.assertNotIn("+62 813 9999 8888", redacted)
        self.assertNotIn("3201123456789012", redacted)
        self.assertNotIn("4111-1111-1111-1111", redacted)
        self.assertIn("1797860198621", redacted)
        self.assertIn("1.2.3", redacted)
        self.assertIn("8080", redacted)

    def test_local_data_files_excluded_from_packets_and_diffs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            cli.main(["init", "--target", str(target)])
            (target / "customers.csv").write_text("name,email\nBudi,budi@realcorp.id\n", encoding="utf-8")
            (target / "prod.sqlite3").write_text("fake sqlite content", encoding="utf-8")
            (target / "report.pdf").write_text("fake pdf", encoding="utf-8")
            (target / "app.py").write_text("def main():\n    return 'ok'\n", encoding="utf-8")

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc_ctx = cli.main(
                    ["pack-context", "--target", str(target), "--files", "customers.csv", "prod.sqlite3", "app.py"]
                )
                rc_err = cli.main(["pack-error", "--target", str(target), "--cmd", "pytest"])

            self.assertEqual(rc_ctx, 0)
            self.assertEqual(rc_err, 0)
            self.assertNotIn("budi@realcorp.id", captured[0])
            self.assertNotIn("fake sqlite content", captured[0])
            self.assertIn("return 'ok'", captured[0])
            err_packet = (target / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
            self.assertNotIn("budi@realcorp.id", err_packet)
            self.assertNotIn("fake sqlite content", err_packet)

            diff_with_csv = (
                "diff --git a/customers.csv b/customers.csv\n"
                "--- a/customers.csv\n+++ b/customers.csv\n+Secret,Row\n"
                "diff --git a/app.py b/app.py\n"
                "--- a/app.py\n+++ b/app.py\n+x = 1\n"
            )
            filtered, omitted = redactor.filter_sensitive_diff(diff_with_csv)
            self.assertEqual(omitted, 1)
            self.assertIn("[OMITTED: sensitive file diff]", filtered)
            self.assertNotIn("Secret,Row", filtered)
            self.assertIn("+x = 1", filtered)

    def test_checklist_profiles_toggle_and_pack_context_active_phase(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            rc_init = cli.main(["init", "--target", str(target), "--profile", "web-fullstack"])
            self.assertEqual(rc_init, 0)
            roadmap_path = target / ".bridge" / "exchange" / "ROADMAP.md"
            self.assertTrue(roadmap_path.is_file())

            # Toggle item and verify --status and --active output
            prints: list[str] = []
            with mock.patch("builtins.print", side_effect=lambda *a, **k: prints.append(" ".join(str(x) for x in a))):
                self.assertEqual(cli.main(["checklist", "--target", str(target), "--check", "P0.1"]), 0)
                self.assertEqual(cli.main(["checklist", "--target", str(target), "--active"]), 0)
                self.assertEqual(cli.main(["checklist", "--list-profiles"]), 0)

            out = "\n".join(prints)
            self.assertIn("Marked [P0.1] as done.", out)
            self.assertIn("### Phase 0: Discovery & Scope", out)
            self.assertIn("- [x] [P0.1]", out)
            self.assertNotIn("### Phase 6: Deployment & Operability", out)
            self.assertIn("landing-static:", out)

            # Active phase appears inside PROJECT_CONTEXT.md without dumping later phases
            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                self.assertEqual(cli.main(["pack-context", "--target", str(target)]), 0)
            self.assertIn("## Active Roadmap Phase (.bridge/exchange/ROADMAP.md)", captured[0])
            self.assertIn("Phase 0: Discovery & Scope", captured[0])
            self.assertNotIn("Phase 7: Launch, Docs & Handover", captured[0])

            # Static profile stays lean (no Phase 7 DB/handover)
            self.assertEqual(
                cli.main(["checklist", "--target", str(target), "--profile", "landing-static", "--force"]),
                0,
            )
            static_text = roadmap_path.read_text(encoding="utf-8")
            self.assertIn("# PROJECT_ROADMAP (landing-static)", static_text)
            self.assertNotIn("IDOR", static_text)

    def test_handoff_creates_redacted_checkpoint_and_resume(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(target), "--profile", "cli-script"]), 0)
            state_path = target / ".bridge" / "exchange" / "STATE.md"
            state_path.write_text(
                "# STATE\nUsing key sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456\n",
                encoding="utf-8",
            )
            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc = cli.main([
                    "handoff",
                    "--target", str(target),
                    "--note", "Keep zero pip dependencies",
                    "--next", "Finish parser tests",
                ])
                self.assertEqual(rc, 0)
                handoff_path = target / ".bridge" / "exchange" / "HANDOFF_LATEST.md"
                self.assertTrue(handoff_path.exists())
                content = handoff_path.read_text(encoding="utf-8")
                self.assertIn("Keep zero pip dependencies", content)
                self.assertIn("Finish parser tests", content)
                self.assertIn("Consecutive strikes: 0/2", content)
                self.assertIn("Prompt Siap Tempel untuk Chat Baru", content)
                self.assertNotIn("sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456", content)
                self.assertNotIn("7. Antigravity", content)

                # Resume loads the exact redacted checkpoint
                rc_res = cli.main(["handoff", "--target", str(target), "--resume"])
                self.assertEqual(rc_res, 0)
                self.assertIn("Finish parser tests", captured[-1])

    def test_audit_detects_client_exposed_secret_env(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".env").write_text(
                "NEXT_PUBLIC_SUPABASE_ANON_KEY=public-anon-value\n"
                "NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY=super-secret-role-value\n"
                "SUPABASE_KEY=sb_secret_1234567890abcdef1234\n",
                encoding="utf-8",
            )
            res = security.audit_project(target)
            sec001 = [f for f in res.findings if f.rule_id == "SEC-001"]
            self.assertEqual(len(sec001), 2)
            self.assertTrue(all(f.severity == "CRITICAL" for f in sec001))
            rendered = security.format_audit_text(res)
            self.assertNotIn("super-secret-role-value", rendered)
            self.assertNotIn("sb_secret_1234567890abcdef1234", rendered)
            self.assertNotIn("NEXT_PUBLIC_SUPABASE_ANON_KEY", rendered)

    def test_audit_detects_tracked_env_file(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._init_git(target)
            (target / ".env").write_text("APP_MODE=dev\n", encoding="utf-8")
            (target / ".env.example").write_text("APP_MODE=\n", encoding="utf-8")
            subprocess.run(["git", "add", ".env", ".env.example"], cwd=target, check=True)

            res = security.audit_project(target)
            sec002 = [f for f in res.findings if f.rule_id == "SEC-002"]
            self.assertEqual(len(sec002), 1)
            self.assertEqual(sec002[0].path, ".env")
            self.assertEqual(sec002[0].severity, "CRITICAL")

    def test_audit_detects_sql_missing_rls_and_permissive_policy(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            supa_dir = target / "supabase" / "migrations"
            supa_dir.mkdir(parents=True)
            (supa_dir / "001_init.sql").write_text(
                "CREATE TABLE profiles (id uuid primary key);\n"
                "CREATE TABLE catalog (id uuid primary key); -- agy-audit: ignore\n"
                "CREATE TABLE notes (id uuid primary key, user_id uuid);\n"
                "ALTER TABLE notes ENABLE ROW LEVEL SECURITY;\n"
                "CREATE POLICY open_notes ON notes FOR SELECT USING (true);\n"
                "CREATE POLICY open_catalog ON catalog FOR SELECT USING (true); -- public-intentionally\n",
                encoding="utf-8",
            )
            res = security.audit_project(target)
            sec003 = [f for f in res.findings if f.rule_id == "SEC-003"]
            msgs = "\n".join(f.message for f in sec003)
            self.assertIn("profiles", msgs)
            self.assertNotIn("catalog", msgs)
            self.assertTrue(any("USING (true)" in f.message for f in sec003))
            self.assertEqual(len([f for f in sec003 if f.severity == "CRITICAL"]), 2)

            # Plain non-Supabase local SQLite schema should NOT scream CRITICAL missing RLS
            with tempfile.TemporaryDirectory() as tmp2:
                local_db = Path(tmp2)
                (local_db / "schema.sql").write_text(
                    "CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT);\n",
                    encoding="utf-8",
                )
                res_local = security.audit_project(local_db)
                self.assertFalse(res_local.supabase_detected)
                self.assertEqual(res_local.counts()["CRITICAL"], 0)

    def test_audit_detects_hardcoded_secret_without_leaking_value(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            fake_key = "sk-proj-" + ("A" * 24)
            (target / "config.py").write_text(f'OPENAI_KEY = "{fake_key}"\n', encoding="utf-8")
            (target / "tests").mkdir()
            (target / "tests" / "test_cfg.py").write_text(f'KEY = "{fake_key}"\n', encoding="utf-8")

            res = security.audit_project(target)
            sec004 = [f for f in res.findings if f.rule_id == "SEC-004"]
            self.assertEqual(len(sec004), 1)
            self.assertEqual(sec004[0].path, "config.py")
            self.assertNotIn(fake_key, security.format_audit_text(res))

    def test_audit_detects_dangerous_code_patterns_and_cors(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "app.py").write_text(
                "import subprocess\n"
                "DEBUG = True\n"
                "subprocess.run('echo hi', shell=True)\n"
                "app.add_middleware(\n"
                "    allow_origins=['*'],\n"
                "    allow_credentials=True,\n"
                ")\n",
                encoding="utf-8",
            )
            (target / "view.tsx").write_text(
                "export const X = () => <div dangerouslySetInnerHTML={{ __html: html }} />;\n",
                encoding="utf-8",
            )
            (target / "safe.py").write_text(
                "import subprocess\n"
                "subprocess.run('echo ok', shell=True)  # agy-audit: ignore\n",
                encoding="utf-8",
            )
            res = security.audit_project(target)
            rules = {(f.rule_id, f.path) for f in res.findings}
            self.assertIn(("SEC-005", "app.py"), rules)
            self.assertIn(("SEC-005", "view.tsx"), rules)
            self.assertNotIn(("SEC-005", "safe.py"), rules)
            sec006_app = [f for f in res.findings if f.rule_id == "SEC-006" and f.path == "app.py"]
            self.assertEqual(len(sec006_app), 2)

    def test_audit_detects_new_dependency_diff(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._init_git(target)
            req = target / "requirements.txt"
            req.write_text("requests==2.32.0\n", encoding="utf-8")
            subprocess.run(["git", "add", "requirements.txt"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=target, check=True, capture_output=True)
            req.write_text("requests==2.32.0\nsome-new-pkg==1.0.0\n", encoding="utf-8")

            res = security.audit_project(target)
            sec008 = [f for f in res.findings if f.rule_id == "SEC-008"]
            self.assertEqual(len(sec008), 1)
            self.assertIn("some-new-pkg", sec008[0].message)

    def test_audit_exit_codes_json_and_write_packet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # No .git -> MEDIUM only (SEC-007)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_normal = cli.main(["audit", "--target", str(target)])
            self.assertEqual(rc_normal, 0)

            buf_strict = io.StringIO()
            with redirect_stdout(buf_strict):
                rc_strict = cli.main(["audit", "--target", str(target), "--strict"])
            self.assertEqual(rc_strict, 1)

            fake_secret = "sb_secret_" + ("Z" * 20)
            (target / ".env").write_text(f"MY_KEY={fake_secret}\n", encoding="utf-8")
            buf_json = io.StringIO()
            with redirect_stdout(buf_json):
                rc_crit = cli.main(["audit", "--target", str(target), "--json", "--write"])
            self.assertEqual(rc_crit, 1)
            payload = json.loads(buf_json.getvalue())
            self.assertGreaterEqual(payload["counts"]["CRITICAL"], 1)
            self.assertNotIn(fake_secret, buf_json.getvalue())
            packet = target / ".bridge" / "exchange" / "AUDIT_PACKET.md"
            self.assertTrue(packet.is_file())
            self.assertNotIn(fake_secret, packet.read_text(encoding="utf-8"))

    def test_pack_state_review_embeds_security_audit_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(target)]), 0)
            (target / "app.py").write_text("DEBUG = True\n", encoding="utf-8")
            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc = cli.main(["pack-state", "--target", str(target), "--review"])
            self.assertEqual(rc, 0)
            review_file = target / ".bridge" / "exchange" / "REVIEW_PACKET.md"
            text = review_file.read_text(encoding="utf-8")
            self.assertIn("## Automated Security Audit", text)
            self.assertIn("SEC-006", text)

    def test_skill_assets_sync_role_boundary_and_roadmap_gates(self) -> None:
        from gemini_agy_bridge import roadmap, security

        repo_root = Path(__file__).resolve().parent.parent
        pairs = (
            ("gemini-skill/agy-architect/SKILL.md", "gemini_agy_bridge/assets/gemini/SKILL.md"),
            (".agents/skills/agy-bridge/SKILL.md", "gemini_agy_bridge/assets/agents/agy/SKILL.md"),
            (".agents/rules/bridge-cache-guard.md", "gemini_agy_bridge/assets/agents/agy/bridge-cache-guard.md"),
        )
        for src_rel, dst_rel in pairs:
            src_bytes = (repo_root / src_rel).read_bytes()
            dst_bytes = (repo_root / dst_rel).read_bytes()
            self.assertEqual(src_bytes, dst_bytes, f"Out of sync: {src_rel} != {dst_rel}")

        arch_text = (repo_root / "gemini-skill/agy-architect/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Strict Role Boundary", arch_text)
        self.assertIn("VERDICT: APPROVED", arch_text)
        self.assertIn("VERDICT: CHANGES_REQUESTED", arch_text)
        self.assertIn("report audit verdicts right in chat", arch_text)

        bridge_text = (repo_root / ".agents/skills/agy-bridge/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Fast-Lane Security Exclusion", bridge_text)
        self.assertIn("Anti-Slopsquatting", bridge_text)
        self.assertIn("agy-looper audit", bridge_text)

        web_rm = roadmap.render_roadmap("web-fullstack")
        api_rm = roadmap.render_roadmap("api-backend")
        self.assertIn("RLS", web_rm)
        self.assertIn("agy-looper audit", web_rm)
        self.assertIn("Cloudflare", web_rm)
        self.assertIn("agy-looper audit", api_rm)

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "next.config.ts").write_text("export default {};\n", encoding="utf-8")
            (t / "supabase").mkdir()
            self.assertEqual(security.detect_project_profile(t), "web-fullstack")
            self.assertEqual(cli.main(["checklist", "--target", str(t), "--profile", "auto"]), 0)
            self.assertIn("PROJECT_ROADMAP (web-fullstack)", (t / ".bridge/exchange/ROADMAP.md").read_text(encoding="utf-8"))

    def test_audit_staged_only_scans_staged_files_and_catches_staged_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._init_git(target)
            # Commit a clean baseline
            (target / "README.md").write_text("# Demo\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=target, check=True, capture_output=True)

            # Unstaged dirty file should be ignored by --staged
            (target / "dirty.py").write_text("DEBUG = True\n", encoding="utf-8")
            buf_empty = io.StringIO()
            with redirect_stdout(buf_empty):
                rc_empty = cli.main(["audit", "--target", str(target), "--staged"])
            self.assertEqual(rc_empty, 0)
            self.assertIn("No staged files", buf_empty.getvalue())

            # Stage a .env file -> SEC-002 CRITICAL
            (target / ".env").write_text("NEXT_PUBLIC_SERVICE_ROLE_KEY=secretval\n", encoding="utf-8")
            subprocess.run(["git", "add", "-f", ".env"], cwd=target, check=True)
            buf_env = io.StringIO()
            with redirect_stdout(buf_env):
                rc_env = cli.main(["audit", "--target", str(target), "--staged"])
            self.assertEqual(rc_env, 1)
            out = buf_env.getvalue()
            self.assertIn("SEC-002", out)
            self.assertIn("SEC-001", out)
            self.assertNotIn("secretval", out)
            self.assertNotIn("dirty.py", out)

    def test_hook_install_status_and_uninstall_preserves_existing_hook(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._init_git(target)
            hook_path = target / ".git" / "hooks" / "pre-commit"
            hook_path.parent.mkdir(parents=True, exist_ok=True)
            hook_path.write_text("#!/bin/sh\necho user-custom-hook\n", encoding="utf-8")

            self.assertEqual(cli.main(["hook", "install", "--target", str(target)]), 0)
            content = hook_path.read_text(encoding="utf-8")
            self.assertIn("echo user-custom-hook", content)
            self.assertIn(cli.HOOK_START, content)
            self.assertIn(cli.HOOK_END, content)
            # Ensure no double-run `||` retry bug on audit --staged
            self.assertNotIn("audit --staged ||", content)

            # Idempotent reinstall
            self.assertEqual(cli.main(["hook", "install", "--target", str(target), "--strict"]), 0)
            content2 = hook_path.read_text(encoding="utf-8")
            self.assertEqual(content2.count(cli.HOOK_START), 1)
            self.assertIn("--strict", content2)

            buf_st = io.StringIO()
            with redirect_stdout(buf_st):
                self.assertEqual(cli.main(["hook", "status", "--target", str(target)]), 0)
            self.assertIn("installed", buf_st.getvalue())
            self.assertIn("strict", buf_st.getvalue())

            # Uninstall preserves user's custom hook line
            self.assertEqual(cli.main(["hook", "uninstall", "--target", str(target)]), 0)
            after = hook_path.read_text(encoding="utf-8")
            self.assertIn("echo user-custom-hook", after)
            self.assertNotIn(cli.HOOK_START, after)

    def test_pack_context_around_resolves_forward_imports_and_reverse_callers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(target)]), 0)
            (target / "src").mkdir()
            (target / "src" / "helper.py").write_text("def calc_tax(x: int) -> int:\n    return x * 2\n", encoding="utf-8")
            (target / "src" / "service.py").write_text(
                "from src.helper import calc_tax\n\ndef compute(n: int) -> int:\n    return calc_tax(n)\n",
                encoding="utf-8",
            )
            (target / "src" / "caller.py").write_text(
                "from src.service import compute\n\ndef run():\n    return compute(5)\n",
                encoding="utf-8",
            )
            (target / ".env").write_text("API_KEY=should_never_leak\n", encoding="utf-8")

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc = cli.main(["pack-context", "--target", str(target), "--around", "src/service.py", "--skeleton"])
            self.assertEqual(rc, 0)
            packet = captured[-1]
            self.assertIn("## 1-Hop Neighborhood (Imports & Callers)", packet)
            self.assertIn("src/helper.py", packet)
            self.assertIn("src/caller.py", packet)
            self.assertNotIn("should_never_leak", packet)

    def test_pack_context_changed_includes_modified_git_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._init_git(target)
            (target / "README.md").write_text("# Default Readme\n", encoding="utf-8")
            (target / "feature.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md", "feature.py"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=target, check=True, capture_output=True)
            (target / "feature.py").write_text("def hello():\n    return 42\n", encoding="utf-8")

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                rc = cli.main(["pack-context", "--target", str(target), "--changed"])
            self.assertEqual(rc, 0)
            pkt = captured[-1]
            self.assertIn("feature.py", pkt)
            self.assertNotIn("### `README.md`", pkt)

    def test_branch_mismatch_guard_warns_and_strict_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._init_git(target)
            (target / "README.md").write_text("# Init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=target, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=target, check=True, capture_output=True)
            subprocess.run(["git", "checkout", "-b", "feat/alpha"], cwd=target, check=True, capture_output=True)
            self.assertEqual(cli.main(["init", "--target", str(target)]), 0)

            state_path = target / ".bridge" / "exchange" / "STATE.md"
            self.assertIn("Branch: feat/alpha", state_path.read_text(encoding="utf-8"))

            subprocess.run(["git", "checkout", "-b", "feat/beta"], cwd=target, check=True, capture_output=True)
            buf_warn = io.StringIO()
            with redirect_stdout(buf_warn):
                rc_warn = cli.main(["verify", "--target", str(target), "--cmd", f'"{sys.executable}" -c "pass"'])
            self.assertEqual(rc_warn, 0)
            self.assertIn("Branch mismatch", buf_warn.getvalue())
            # Must NOT silently overwrite STATE.md Branch on mismatch
            self.assertIn("Branch: feat/alpha", state_path.read_text(encoding="utf-8"))

            rc_strict = cli.main([
                "verify", "--target", str(target), "--strict-branch",
                "--cmd", f'"{sys.executable}" -c "pass"',
            ])
            self.assertEqual(rc_strict, 3)

    def test_upgrade_updates_agent_files_without_overwriting_stateful_exchange(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(target), "--profile", "web-fullstack"]), 0)
            exchange = target / ".bridge" / "exchange"
            sentinel_state = "# STATE\nBranch: main\n- KEEP_ME_STATE\n"
            sentinel_tokens = "# DESIGN_TOKENS\n- Primary: #F08787\n"
            sentinel_brief = "# EXECUTION_BRIEF\n## Goal\nKEEP_ME_BRIEF\n"
            (exchange / "STATE.md").write_text(sentinel_state, encoding="utf-8")
            (exchange / "DESIGN_TOKENS.md").write_text(sentinel_tokens, encoding="utf-8")
            (exchange / "EXECUTION_BRIEF.md").write_text(sentinel_brief, encoding="utf-8")

            # Tamper agent rule to simulate an older version
            rule_path = target / ".agents" / "rules" / "bridge-cache-guard.md"
            rule_path.write_text("# Old Rule\n", encoding="utf-8")

            self.assertEqual(cli.main(["upgrade", "--target", str(target), "--agent", "auto"]), 0)
            self.assertIn("DESIGN_TOKENS.md", rule_path.read_text(encoding="utf-8"))
            self.assertEqual((exchange / "STATE.md").read_text(encoding="utf-8"), sentinel_state)
            self.assertEqual((exchange / "DESIGN_TOKENS.md").read_text(encoding="utf-8"), sentinel_tokens)
            self.assertEqual((exchange / "EXECUTION_BRIEF.md").read_text(encoding="utf-8"), sentinel_brief)

    def test_design_tokens_created_only_for_ui_profiles_and_under_40_lines(self) -> None:
        for ui_profile in ("web-fullstack", "mobile-app", "landing-static"):
            with tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp)
                self.assertEqual(cli.main(["init", "--target", str(t), "--profile", ui_profile]), 0)
                dt = t / ".bridge" / "exchange" / "DESIGN_TOKENS.md"
                self.assertTrue(dt.is_file(), f"Missing DESIGN_TOKENS.md for {ui_profile}")
                self.assertLessEqual(len(dt.read_text(encoding="utf-8").splitlines()), 40)

        for non_ui_profile in ("cli-script", "api-backend", "data-ai"):
            with tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp)
                self.assertEqual(cli.main(["init", "--target", str(t), "--profile", non_ui_profile]), 0)
                dt = t / ".bridge" / "exchange" / "DESIGN_TOKENS.md"
                self.assertFalse(dt.exists(), f"Should not create DESIGN_TOKENS.md for {non_ui_profile}")

    def test_skill_assets_sync_v060_and_cache_guard_under_25_lines(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        pairs = (
            ("gemini-skill/agy-architect/SKILL.md", "gemini_agy_bridge/assets/gemini/SKILL.md"),
            (".agents/skills/agy-bridge/SKILL.md", "gemini_agy_bridge/assets/agents/agy/SKILL.md"),
            (".agents/rules/bridge-cache-guard.md", "gemini_agy_bridge/assets/agents/agy/bridge-cache-guard.md"),
        )
        for src_rel, dst_rel in pairs:
            self.assertEqual(
                (repo_root / src_rel).read_bytes(),
                (repo_root / dst_rel).read_bytes(),
                f"Asset mismatch: {src_rel}",
            )
        rule_lines = (repo_root / ".agents/rules/bridge-cache-guard.md").read_text(encoding="utf-8").splitlines()
        self.assertLess(len(rule_lines), 25)
        self.assertIn("DESIGN_TOKENS.md", "\n".join(rule_lines))
        arch_text = (repo_root / "gemini-skill/agy-architect/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Schema Source", arch_text)
        self.assertIn("DESIGN_TOKENS.md", arch_text)

    def test_cli_subcommand_count_is_17_and_help_works(self) -> None:
        parser = cli.build_parser()
        sub_actions = [a for a in parser._actions if hasattr(a, "choices") and isinstance(a.choices, dict)]
        self.assertTrue(sub_actions)
        cmds = set(sub_actions[0].choices.keys())
        expected = {
            "init", "upgrade", "pack-context", "pack-error", "pack-state",
            "handoff", "pull-brief", "pull-fix", "verify", "rollback",
            "stats", "skill", "checklist", "audit", "hook", "doctor", "watch",
        }
        self.assertEqual(cmds, expected)
        self.assertEqual(len(cmds), 17)

    def test_mandatory_next_prompt_handoff_rules_present_and_synced(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        pairs = (
            ("gemini-skill/agy-architect/SKILL.md", "gemini_agy_bridge/assets/gemini/SKILL.md"),
            (".agents/skills/agy-bridge/SKILL.md", "gemini_agy_bridge/assets/agents/agy/SKILL.md"),
            (".agents/skills/bridge-context/SKILL.md", "gemini_agy_bridge/assets/agents/agy/skill-bridge-context.md"),
            (".agents/skills/bridge-exec/SKILL.md", "gemini_agy_bridge/assets/agents/agy/skill-bridge-exec.md"),
            (".agents/skills/bridge-fix/SKILL.md", "gemini_agy_bridge/assets/agents/agy/skill-bridge-fix.md"),
            (".agents/rules/bridge-cache-guard.md", "gemini_agy_bridge/assets/agents/agy/bridge-cache-guard.md"),
        )
        for src_rel, dst_rel in pairs:
            self.assertEqual(
                (repo_root / src_rel).read_bytes(),
                (repo_root / dst_rel).read_bytes(),
                f"Asset mismatch: {src_rel} != {dst_rel}",
            )

        arch = (repo_root / "gemini-skill/agy-architect/SKILL.md").read_text(encoding="utf-8")
        bridge = (repo_root / ".agents/skills/agy-bridge/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("State-Driven Next-Prompt Handoff", arch)
        self.assertIn("git init", arch)
        self.assertIn("State-Driven Next-Prompt Handoff", bridge)
        self.assertIn("audit --write", bridge)
        self.assertIn("@agy-architect", arch)
        self.assertNotIn("/agy-architect", arch)
        self.assertNotIn("/agy-architect", bridge)
        self.assertIn("G->A", arch)
        self.assertIn("A->G", bridge)
        rule_lines = (repo_root / ".agents/rules/bridge-cache-guard.md").read_text(encoding="utf-8").splitlines()
        self.assertLess(len(rule_lines), 25)

    def test_state_loop_counter_and_directional_handoff_tags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(target)]), 0)
            state_path = target / ".bridge" / "exchange" / "STATE.md"
            self.assertIn("Loop: #00", state_path.read_text(encoding="utf-8"))

            captured: list[str] = []
            with mock.patch.object(
                cli, "copy_to_clipboard", side_effect=lambda t, **_: (captured.append(t) or True, "mock")
            ):
                # 1. pack-context -> [#01 A->G | CTX]
                buf1 = io.StringIO()
                with redirect_stdout(buf1):
                    self.assertEqual(cli.main(["pack-context", "--target", str(target)]), 0)
                self.assertIn("[#01 A->G | CTX]", buf1.getvalue())
                self.assertIn("[#01 A->G | CTX]", captured[-1])
                self.assertIn("Loop: #01", state_path.read_text(encoding="utf-8"))

                # 2. pull-brief -> [#02 G->A | BRIEF]
                brief_file = target / "brief.md"
                brief_file.write_text("# EXECUTION_BRIEF\n## Goal\nTest\n## Verification Command\n```bash\necho ok\n```\n", encoding="utf-8")
                buf2 = io.StringIO()
                with redirect_stdout(buf2):
                    self.assertEqual(cli.main(["pull-brief", "--target", str(target), "--file", str(brief_file)]), 0)
                self.assertIn("[#02 G->A | BRIEF]", buf2.getvalue())
                self.assertIn("Loop: #02", state_path.read_text(encoding="utf-8"))

                # 3. pack-state --review -> [#03 A->G | REV]
                buf3 = io.StringIO()
                with redirect_stdout(buf3):
                    self.assertEqual(cli.main(["pack-state", "--target", str(target), "--review"]), 0)
                self.assertIn("[#03 A->G | REV]", buf3.getvalue())
                self.assertIn("[#03 A->G | REV]", captured[-1])

                # 4. pack-error -> [#04 A->G | ERR]
                log_file = target / "err.log"
                log_file.write_text("Boom\n", encoding="utf-8")
                buf4 = io.StringIO()
                with redirect_stdout(buf4):
                    self.assertEqual(cli.main(["pack-error", "--target", str(target), "--log", str(log_file)]), 0)
                self.assertIn("[#04 A->G | ERR]", buf4.getvalue())
                self.assertIn("[#04 A->G | ERR]", captured[-1])

                # 5. handoff -> [#05 A->G | HO]
                buf5 = io.StringIO()
                with redirect_stdout(buf5):
                    self.assertEqual(cli.main(["handoff", "--target", str(target), "--next", "Continue"]), 0)
                self.assertIn("[#05 A->G | HO]", buf5.getvalue())
                ho_text = (target / ".bridge" / "exchange" / "HANDOFF_LATEST.md").read_text(encoding="utf-8")
                self.assertIn("> [#05 A->G | HO] Resume", ho_text)

                # 6. audit --write with CRITICAL -> [#06 A->G | AUD]
                (target / ".env").write_text("NEXT_PUBLIC_SECRET=verysecret123\n", encoding="utf-8")
                buf6 = io.StringIO()
                with redirect_stdout(buf6):
                    self.assertEqual(cli.main(["audit", "--target", str(target), "--write"]), 1)
                self.assertIn("[#06 A->G | AUD]", buf6.getvalue())
                self.assertIn("[#06 A->G | AUD]", (target / ".bridge" / "exchange" / "AUDIT_PACKET.md").read_text(encoding="utf-8"))

            # Legacy STATE.md without Loop: line still initializes cleanly to #01
            state_path.write_text("# STATE\nBranch: main\n", encoding="utf-8")
            self.assertEqual(cli._bump_state_loop(state_path), 1)
            self.assertIn("Loop: #01", state_path.read_text(encoding="utf-8"))

    def test_design_tokens_populated_detection_and_mode0_sync_v070(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "web-fullstack"]), 0)
            dt = t / ".bridge" / "exchange" / "DESIGN_TOKENS.md"
            raw_default = dt.read_text(encoding="utf-8")
            self.assertLessEqual(len(raw_default.splitlines()), 40)
            self.assertFalse(cli._is_design_tokens_populated(raw_default))

            # Placeholder strings must not trigger injection
            self.assertFalse(cli._is_design_tokens_populated("- Design Spec Source: `<path/to/design.md>`"))
            self.assertFalse(cli._is_design_tokens_populated("- Dial: ENERGY `<1-3>` / RHYTHM `<1-3>` / MOTION `<1-3>`"))
            self.assertFalse(cli._is_design_tokens_populated("- Design Read: `<page kind>` for `<audience>`, `<visual language>`"))

            # Real Design Spec Source, Dial, or Design Read must trigger injection
            self.assertTrue(cli._is_design_tokens_populated("- Design Spec Source: `docs/design.md`"))
            self.assertTrue(cli._is_design_tokens_populated("- Dial: ENERGY 2 / RHYTHM 3 / MOTION 1"))
            self.assertTrue(cli._is_design_tokens_populated("- Design Read: Finance dashboard for retail investors, dense editorial"))

            # pack-context injects DESIGN_TOKENS.md when Design Spec Source is populated
            dt.write_text(raw_default.replace("`<path/to/design.md>`", "`docs/design.md`"), encoding="utf-8")
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                self.assertEqual(cli.main(["pack-context", "--target", str(t)]), 0)
            ctx_text = (t / ".bridge" / "exchange" / "PROJECT_CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("docs/design.md", ctx_text)
            self.assertIn("## Design Tokens (.bridge/exchange/DESIGN_TOKENS.md)", ctx_text)

        repo_root = Path(__file__).resolve().parent.parent
        arch = (repo_root / "gemini-skill/agy-architect/SKILL.md").read_text(encoding="utf-8")
        bridge = (repo_root / ".agents/skills/agy-bridge/SKILL.md").read_text(encoding="utf-8")
        for marker in ("Mode 0: Product Discovery & Sparring", "Product Lock", "antislop-pixel", "Design Spec Source"):
            self.assertIn(marker, arch)
        self.assertIn("antislop-pixel", bridge)
        self.assertIn("Design Spec Source", bridge)
        self.assertNotIn("—", arch)
        self.assertNotIn("—", bridge)

    def test_handoff_preserves_gemini_notes_and_fresh_clears_v071(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(target), "--profile", "cli-script"]), 0)
            ho = target / ".bridge" / "exchange" / "HANDOFF_LATEST.md"
            ho.write_text(
                "# Session Handoff\n\n"
                "## Locked Session Notes\n- Use SQLite WAL mode for local CLI cache\n\n"
                "## Dead Ends / Already Tried\n- Async pool hit lock errors; tried key sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456\n\n"
                "## Non-Goals\n- No cloud sync in v1\n\n"
                "## Next Step\n- Implement WAL retry wrapper\n",
                encoding="utf-8",
            )
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(cli.main(["handoff", "--target", str(target)]), 0)
                self.assertIn("Preserved existing session notes", buf.getvalue())
                merged = ho.read_text(encoding="utf-8")
                self.assertIn("Use SQLite WAL mode", merged)
                self.assertIn("Async pool hit lock errors", merged)
                self.assertIn("No cloud sync in v1", merged)
                self.assertIn("Implement WAL retry wrapper", merged)
                self.assertIn("Consecutive strikes: 0/2", merged)
                self.assertNotIn("sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456", merged)

                # --fresh clears carried-over Gemini session sections
                self.assertEqual(cli.main(["handoff", "--target", str(target), "--fresh"]), 0)
                cleared = ho.read_text(encoding="utf-8")
                self.assertNotIn("Use SQLite WAL mode", cleared)
                self.assertNotIn("Async pool hit lock errors", cleared)
                self.assertNotIn("No cloud sync in v1", cleared)
                self.assertNotIn("Implement WAL retry wrapper", cleared)

        repo_root = Path(__file__).resolve().parent.parent
        arch = (repo_root / "gemini-skill/agy-architect/SKILL.md").read_text(encoding="utf-8")
        bridge = (repo_root / ".agents/skills/agy-bridge/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Dead Ends / Already Tried", arch)
        self.assertIn("`HANDOFF_LATEST.md`", arch)
        self.assertIn("--fresh", bridge)
        self.assertNotIn("—", arch)
        self.assertNotIn("—", bridge)

    def test_audit_sec009_env_drift_and_no_secret_leak_v080(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / ".env.example").write_text("DATABASE_URL=\n", encoding="utf-8")
            (t / ".env").write_text("DATABASE_URL=pg://local\nMISSING_API_KEY=super-secret-val-999\n", encoding="utf-8")
            (t / "src").mkdir()
            (t / "src" / "app.ts").write_text(
                "const a = process.env.STRIPE_SECRET_KEY;\nconst m = process.env.NODE_ENV;\n",
                encoding="utf-8",
            )
            (t / "tests").mkdir()
            (t / "tests" / "mock.test.ts").write_text("process.env.ONLY_TEST_KEY;\n", encoding="utf-8")
            res = security.audit_project(t, only_rules={"SEC-009"})
            msgs = "\n".join(f.message for f in res.findings)
            self.assertIn("MISSING_API_KEY", msgs)
            self.assertIn("STRIPE_SECRET_KEY", msgs)
            self.assertNotIn("NODE_ENV", msgs)
            self.assertNotIn("ONLY_TEST_KEY", msgs)
            self.assertNotIn("super-secret-val-999", security.format_audit_text(res))

    def test_audit_sec010_silent_failure_and_ignore_comments_v080(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "app.py").write_text(
                "def bad():\n    try:\n        return 1\n    except Exception:\n        pass\n"
                "def ok():\n    try:\n        return 1\n    except ValueError:  # agy-audit: ignore\n        pass\n",
                encoding="utf-8",
            )
            (t / "app.js").write_text(
                "try { a(); } catch (e) {}\n"
                "fetch('/x').catch(() => {});\n"
                "try { b(); } catch (e) { console.error(e); }\n",
                encoding="utf-8",
            )
            res = security.audit_project(t, only_rules={"SEC-010"})
            self.assertEqual(len(res.findings), 3)
            self.assertTrue(all(f.severity == "MEDIUM" for f in res.findings))

    def test_audit_sec011_hardcoded_localhost_and_safe_fallbacks_v080(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "src").mkdir()
            (t / "src" / "client.ts").write_text(
                'fetch("http://localhost:3000/api/items");\n'
                'const safe = process.env.API_URL || "http://localhost:3000";\n',
                encoding="utf-8",
            )
            (t / "vite.config.ts").write_text('export default { server: { origin: "http://localhost:5173" } };\n', encoding="utf-8")
            (t / "tests").mkdir()
            (t / "tests" / "api.test.ts").write_text('fetch("http://127.0.0.1:8000/ping");\n', encoding="utf-8")
            res = security.audit_project(t, only_rules={"SEC-011"})
            self.assertEqual(len(res.findings), 1)
            self.assertEqual(res.findings[0].path, "src/client.ts")

    def test_audit_release_scorecard_hints_and_caller_warning_v080(self) -> None:
        self.assertIn("Port is already in use", cli._diagnose_common_error("Error: listen EADDRINUSE: address already in use :::3000"))
        self.assertIn("CORS", cli._diagnose_common_error("blocked by CORS policy: No 'Access-Control-Allow-Origin'"))
        self.assertIn("RLS", cli._diagnose_common_error("new row violates row-level security policy"))
        self.assertEqual(cli._diagnose_common_error("all good ok"), "")

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self._init_git(t)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "cli-script"]), 0)
            (t / ".env.example").write_text("APP_MODE=\n", encoding="utf-8")
            (t / "helper.py").write_text("def greet():\n    return 'hi'\n", encoding="utf-8")
            (t / "caller.py").write_text("from helper import greet\n\ndef run():\n    return greet()\n", encoding="utf-8")
            (t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").write_text(
                "# EXECUTION_BRIEF\n\n## Goal\nUpdate helper\n\n"
                "## Target Files\n- `helper.py`\n\n"
                "## Verification Command\n```bash\npython -c \"import helper; assert helper.greet() == 'hi'\"\n```\n",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli.main(["verify", "--target", str(t)])
            self.assertEqual(rc, 0)
            self.assertIn("caller.py", buf.getvalue())
            self.assertIn("1-hop caller", buf.getvalue())

            # audit --release --json emits YELLOW before hook is installed, GREEN after hook + clean repo
            out_y = io.StringIO()
            with redirect_stdout(out_y):
                rc_y = cli.main(["audit", "--target", str(t), "--release", "--json"])
            self.assertEqual(rc_y, 0)
            data_y = json.loads(out_y.getvalue())
            self.assertEqual(data_y["release"]["release_status"], "YELLOW")

            self.assertEqual(cli.main(["hook", "install", "--target", str(t)]), 0)
            roadmap_p = t / ".bridge" / "exchange" / "ROADMAP.md"
            if roadmap_p.exists():
                roadmap_p.write_text(roadmap_p.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
            out_g = io.StringIO()
            with redirect_stdout(out_g):
                rc_g = cli.main(["audit", "--target", str(t), "--release", "--json"])
            self.assertEqual(rc_g, 0)
            data_g = json.loads(out_g.getvalue())
            self.assertEqual(data_g["release"]["release_status"], "GREEN")

            # ERROR_PACKET includes deterministic Quick Hint when a known failure occurs
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                log_f = t / "fail.log"
                log_f.write_text("Error: listen EADDRINUSE: address already in use :::3000\n", encoding="utf-8")
                self.assertEqual(cli.main(["pack-error", "--target", str(t), "--log", str(log_f)]), 0)
                err_md = (t / ".bridge" / "exchange" / "ERROR_PACKET.md").read_text(encoding="utf-8")
                self.assertIn("## Quick Hint (Deterministic)", err_md)
                self.assertIn("Port is already in use", err_md)

    def test_watch_notify_only_pulls_and_copies_prompt_v090(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "cli-script"]), 0)
            (t / "app.py").write_text("x = 1\n", encoding="utf-8")
            brief_path = t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md"
            brief_path.write_text(
                "# EXECUTION_BRIEF\n\n## Goal\nUpdate x\n\n## Target Files\n- `app.py`\n\n"
                "## Verification Command\n```bash\npython -c \"assert True\"\n```\n",
                encoding="utf-8",
            )
            captured: list[str] = []
            with mock.patch.object(cli, "copy_to_clipboard", side_effect=lambda txt, **_: (captured.append(txt) or True, "mock")):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(["watch", "--target", str(t), "--once", "--debounce", "0", "--interval", "0.05", "--no-bell"])
            self.assertEqual(rc, 0)
            self.assertIn("[READY]", buf.getvalue())
            self.assertTrue(captured and "Execute brief" in captured[-1])
            self.assertIn("Mode: watch", (t / ".bridge" / "exchange" / "STATE.md").read_text(encoding="utf-8"))
            self.assertTrue((t / ".bridge" / "internal" / "snapshots" / "latest" / "files" / "app.py").is_file())

    def test_watch_exec_agy_argv_safe_and_sensitive_guard_v090(self) -> None:
        argv, use_shell = cli._build_watch_exec_argv(
            "agy", None, "[#02 G->A | BRIEF] Execute brief",
            model="Gemini Helium", effort="low", timeout_sec=120,
        )
        self.assertFalse(use_shell)
        self.assertIn("--sandbox", argv)
        self.assertIn("--mode", argv)
        self.assertIn("accept-edits", argv)
        self.assertNotIn("--dangerously-skip-permissions", argv)
        self.assertIn("--model", argv)
        self.assertIn("Gemini Helium", argv)

        hits = cli._detect_sensitive_contract("Enable Supabase RLS policies and Stripe webhook verification")
        self.assertIn("rls", hits)
        self.assertIn("webhook", hits)

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "web-fullstack"]), 0)
            (t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").write_text(
                "# EXECUTION_BRIEF\n\n## Goal\nAdd RLS auth policy\n\n## Target Files\n- `auth.py`\n\n"
                "## Verification Command\n```bash\necho ok\n```\n",
                encoding="utf-8",
            )
            with mock.patch.object(cli.shutil, "which", return_value="/usr/bin/agy"), \
                 mock.patch.object(cli.subprocess, "run") as mock_run:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(["watch", "--target", str(t), "--exec", "agy", "--once", "--debounce", "0", "--interval", "0.05", "--no-bell"])
            self.assertEqual(rc, 0)
            self.assertIn("[GUARD]", buf.getvalue())
            mock_run.assert_not_called()

    def test_watch_max_runs_pause_switch_to_manual_v090(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "cli-script"]), 0)
            (t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").write_text(
                "# EXECUTION_BRIEF\n\n## Goal\nSimple edit\n\n## Target Files\n- `a.py`\n\n"
                "## Verification Command\n```bash\necho ok\n```\n",
                encoding="utf-8",
            )
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")), \
                 mock.patch("sys.stdin.isatty", return_value=True), \
                 mock.patch("builtins.input", return_value="m"):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(["watch", "--target", str(t), "--max-runs", "1", "--debounce", "0", "--interval", "0.05", "--no-bell"])
            self.assertEqual(rc, 0)
            self.assertIn("Switched STATE.md to `Mode: manual`", buf.getvalue())
            self.assertIn("Mode: manual", (t / ".bridge" / "exchange" / "STATE.md").read_text(encoding="utf-8"))

    def test_init_brownfield_detection_and_no_roadmap_v090(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self._init_git(t)
            (t / "src").mkdir()
            orig_code = "def existing():\n    return 42\n"
            (t / "src" / "app.py").write_text(orig_code, encoding="utf-8")
            subprocess.run(["git", "add", "src/app.py"], cwd=t, check=True)
            subprocess.run(["git", "commit", "-m", "init existing app"], cwd=t, check=True, stdout=subprocess.DEVNULL)

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli.main(["init", "--target", str(t), "--profile", "auto", "--no-roadmap"])
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("Existing / brownfield project detected", out)
            self.assertFalse((t / ".bridge" / "exchange" / "ROADMAP.md").exists())
            self.assertEqual((t / "src" / "app.py").read_text(encoding="utf-8"), orig_code)

    def test_watch_missing_cli_fails_fast_and_doctor_reports_clis_v091(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "cli-script"]), 0)
            state_path = t / ".bridge" / "exchange" / "STATE.md"
            self.assertIn("Mode: manual", state_path.read_text(encoding="utf-8"))

            with mock.patch.object(cli.shutil, "which", return_value=None):
                err_buf = io.StringIO()
                with mock.patch("sys.stderr", err_buf):
                    rc = cli.main(["watch", "--target", str(t), "--exec", "agy", "--once"])
                self.assertEqual(rc, 1)
                err_out = err_buf.getvalue()
                self.assertIn("was not found on PATH", err_out)
                self.assertIn("agy-looper watch", err_out)
                self.assertIn("Mode: manual", state_path.read_text(encoding="utf-8"))

                doc_buf = io.StringIO()
                with redirect_stdout(doc_buf):
                    self.assertEqual(cli.main(["doctor", "--target", str(t)]), 0)
                self.assertIn("Headless CLIs on PATH: none detected", doc_buf.getvalue())

    def test_watch_exec_agy_edit_only_then_host_verify_and_perm_hint_v092(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "cli-script"]), 0)
            brief_path = t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md"
            brief_path.write_text(
                "# EXECUTION_BRIEF\n\n## Goal\nUpdate calc\n\n## Target Files\n- `calc.py`\n\n"
                "## Verification Command\n```bash\necho verified-ok\n```\n",
                encoding="utf-8",
            )
            fake_ok = subprocess.CompletedProcess(args=["agy"], returncode=0, stdout="Edited calc.py\n", stderr="")
            with mock.patch.object(cli.shutil, "which", return_value="/usr/bin/agy"), \
                 mock.patch.object(cli.subprocess, "run", return_value=fake_ok) as mock_run, \
                 mock.patch.object(cli, "cmd_verify", return_value=0) as mock_verify:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli.main(["watch", "--target", str(t), "--exec", "agy", "--once", "--debounce", "0", "--interval", "0.05", "--no-bell"])
            self.assertEqual(rc, 0)
            called_argv = mock_run.call_args.args[0]
            self.assertIn("do NOT run shell/terminal commands", called_argv[called_argv.index("-p") + 1])
            self.assertIn("do NOT call MCP tools", called_argv[called_argv.index("-p") + 1])
            mock_verify.assert_called_once()
            self.assertIn("[VERIFY]", buf.getvalue())

            # Permission auto-denied output (command or mcp) triggers friendly guard, skips verify & copies manual prompt
            brief_path.write_text(
                "# EXECUTION_BRIEF\n\n## Goal\nUpdate calc v2\n\n## Target Files\n- `calc.py`\n\n"
                "## Verification Command\n```bash\necho verified-ok\n```\n",
                encoding="utf-8",
            )
            fake_deny = subprocess.CompletedProcess(
                args=["agy"],
                returncode=0,
                stdout="",
                stderr='agy: no output produced - a tool required the "mcp" permission that headless mode cannot prompt for.',
            )
            copied_msgs: list[str] = []
            with mock.patch.object(cli.shutil, "which", return_value="/usr/bin/agy"), \
                 mock.patch.object(cli.subprocess, "run", return_value=fake_deny), \
                 mock.patch.object(cli, "cmd_verify") as mock_verify_deny, \
                 mock.patch.object(cli, "copy_to_clipboard", side_effect=lambda txt, **_: (copied_msgs.append(txt) or True, "mock")):
                buf2 = io.StringIO()
                with redirect_stdout(buf2):
                    rc2 = cli.main(["watch", "--target", str(t), "--exec", "agy", "--once", "--debounce", "0", "--interval", "0.05", "--no-bell"])
            self.assertEqual(rc2, 1)
            self.assertIn("[GUARD]", buf2.getvalue())
            self.assertIn("`mcp`", buf2.getvalue())
            mock_verify_deny.assert_not_called()
            self.assertTrue(copied_msgs and "Execute brief" in copied_msgs[-1])

    def test_state_loop_normalizes_duplicate_and_markdown_formats_v100(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "STATE.md"
            state_path.write_text(
                "# STATE\nBranch: main\nLoop: #01\n- **Loop:** #03\n- Loop: #02\n\n## Next\n- Continue\n",
                encoding="utf-8",
            )
            self.assertEqual(cli._read_state_loop(state_path), 3)
            new_seq = cli._bump_state_loop(state_path)
            self.assertEqual(new_seq, 4)
            updated = state_path.read_text(encoding="utf-8")
            self.assertIn("Loop: #04", updated)
            self.assertEqual(len(list(cli._STATE_LOOP_RE.finditer(updated))), 1)
            self.assertNotIn("- **Loop:**", updated)
            self.assertNotIn("Loop: #01", updated)

    def test_detect_project_profile_non_coding_and_ambiguous_v100(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            p, conf = security.detect_project_profile_with_confidence(t)
            self.assertFalse(conf)
            self.assertEqual(p, "cli-script")

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "draft_content.json").write_text("{}", encoding="utf-8")
            (t / "render.py").write_text("print('ok')\n", encoding="utf-8")
            p, conf = security.detect_project_profile_with_confidence(t)
            self.assertTrue(conf)
            self.assertEqual(p, "creative-media")

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "laporan.docx").write_bytes(b"docx")
            (t / "data.xlsx").write_bytes(b"xlsx")
            p, conf = security.detect_project_profile_with_confidence(t)
            self.assertTrue(conf)
            self.assertEqual(p, "docs-office")

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "package.json").write_text('{"dependencies":{"react":"19"}}', encoding="utf-8")
            (t / "clip.mp4").write_bytes(b"mp4")
            (t / "clip2.mp4").write_bytes(b"mp4")
            p, conf = security.detect_project_profile_with_confidence(t)
            self.assertTrue(conf)
            self.assertEqual(p, "landing-static")

    def test_init_non_coding_creates_style_lock_5block_brief_and_data_boundary_v100(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "docs-office"]), 0)
            sl = t / ".bridge" / "exchange" / "STYLE_LOCK.md"
            self.assertTrue(sl.is_file())
            self.assertLessEqual(len(sl.read_text(encoding="utf-8").splitlines()), 40)
            self.assertFalse((t / ".bridge" / "exchange" / "DESIGN_TOKENS.md").exists())

            brief = (t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").read_text(encoding="utf-8")
            for heading in ("## Goal", "## Out of Scope", "## Inputs & Outputs", "## Creative / Quality Spec", "## Verify"):
                self.assertIn(heading, brief)
            self.assertNotIn("## Security Invariants", brief)

            state = (t / ".bridge" / "exchange" / "STATE.md").read_text(encoding="utf-8")
            self.assertIn("Profile: docs-office", state)

            gem_ignore = (t / ".geminiignore").read_text(encoding="utf-8")
            self.assertIn(".env", gem_ignore)
            self.assertIn("*.db", gem_ignore)
            self.assertNotIn("*.pdf", gem_ignore)
            self.assertNotIn("*.xlsx", gem_ignore)
            self.assertNotIn("*.csv", gem_ignore)

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "cli-script"]), 0)
            gem_ignore = (t / ".geminiignore").read_text(encoding="utf-8")
            self.assertIn("*.pdf", gem_ignore)
            self.assertIn("*.xlsx", gem_ignore)
            self.assertIn("*.csv", gem_ignore)

    def test_review_packet_non_git_delta_and_hides_security_noise_v100(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "creative-media"]), 0)
            (t / "qc").mkdir()
            (t / "qc" / "preview.mp4").write_bytes(b"0" * 2048)
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                self.assertEqual(cli.main(["pack-state", "--target", str(t), "--review"]), 0)
            rev1 = (t / ".bridge" / "exchange" / "REVIEW_PACKET.md").read_text(encoding="utf-8")
            self.assertNotIn("## Automated Security Audit", rev1)
            self.assertNotIn("## Git Status", rev1)
            self.assertIn("End-User & Target-App Gate", rev1)
            self.assertIn("VERIFIED_LOCAL", rev1)
            self.assertIn("qc/preview.mp4", rev1)
            self.assertIn("2.0 KB", rev1)

            # Second loop picks up newly created file as [new]
            (t / "qc" / "final.png").write_bytes(b"1" * 1024)
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                self.assertEqual(cli.main(["pack-state", "--target", str(t), "--review"]), 0)
            rev2 = (t / ".bridge" / "exchange" / "REVIEW_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("qc/final.png", rev2)
            self.assertIn("[new]", rev2)
            self.assertIn("Loop: #02", (t / ".bridge" / "exchange" / "STATE.md").read_text(encoding="utf-8"))

    def test_style_lock_populated_injection_and_verify_short_heading_v100(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "creative-media"]), 0)
            sl = t / ".bridge" / "exchange" / "STYLE_LOCK.md"
            self.assertFalse(cli._is_style_lock_populated(sl.read_text(encoding="utf-8")))
            sl.write_text("# STYLE_LOCK\n- Safe Zone / Margins: x:90..930 y:160..1580\n", encoding="utf-8")
            self.assertTrue(cli._is_style_lock_populated(sl.read_text(encoding="utf-8")))
            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                self.assertEqual(cli.main(["pack-context", "--target", str(t)]), 0)
            ctx = (t / ".bridge" / "exchange" / "PROJECT_CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("## Style Lock (.bridge/exchange/STYLE_LOCK.md)", ctx)
            self.assertIn("x:90..930", ctx)

            brief = t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md"
            brief.write_text(
                "# EXECUTION_BRIEF\n\n## Goal\nCheck verify heading\n\n## Verify\n```bash\necho ok-verify\n```\n",
                encoding="utf-8",
            )
            self.assertEqual(cli._parse_verification_command(brief.read_text(encoding="utf-8")), "echo ok-verify")

    def test_v100_skill_sync_and_dual_gates_present(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        pairs = (
            ("gemini-skill/agy-architect/SKILL.md", "gemini_agy_bridge/assets/gemini/SKILL.md"),
            (".agents/skills/agy-bridge/SKILL.md", "gemini_agy_bridge/assets/agents/agy/SKILL.md"),
        )
        for s, d in pairs:
            self.assertEqual((repo_root / s).read_bytes(), (repo_root / d).read_bytes())
        arch = (repo_root / "gemini-skill/agy-architect/SKILL.md").read_text(encoding="utf-8")
        for marker in ("STYLE_LOCK.md", "Creative Micro-Fix", "Perceptual / End-User Gate", "VERIFIED_LOCAL", "APPROVED_SHIP", "creative-media", "docs-office"):
            self.assertIn(marker, arch)
        self.assertNotIn("—", arch)

    def test_v110_all_15_profiles_and_role_contracts(self) -> None:
        from gemini_agy_bridge import roadmap
        expected_non_coding = {
            "creative-media",
            "docs-office",
            "research-academic",
            "spreadsheet-ops",
            "content-marketing",
            "knowledge-notes",
            "automation-nocode",
            "writing-publishing",
            "education-course",
        }
        self.assertEqual(roadmap.NON_CODING_PROFILES, expected_non_coding)
        self.assertEqual(len(roadmap.PROFILES), 15)
        for prof in roadmap.PROFILES:
            md = roadmap.render_roadmap(prof)
            self.assertIn(f"# PROJECT_ROADMAP ({prof})", md)
            if prof in roadmap.NON_CODING_PROFILES:
                rc = roadmap.format_role_contract(prof)
                self.assertIn("Gemini Owns:", rc)
                self.assertIn("AGY Owns:", rc)
                self.assertIn("Mandatory Gate:", rc)

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "research-academic", "--no-tools"]), 0)
            sl_text = (t / ".bridge" / "exchange" / "STYLE_LOCK.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(sl_text.splitlines()), 40)
            self.assertIn("## Role Split (`research-academic`)", sl_text)
            self.assertFalse(cli._is_style_lock_populated(sl_text))
            brief = (t / ".bridge" / "exchange" / "EXECUTION_BRIEF.md").read_text(encoding="utf-8")
            self.assertIn("## Pre-Staged by Gemini", brief)
            self.assertIn("Recommended AGY Tools:", brief)
            self.assertFalse((t / ".bridge" / "exchange" / "AVAILABLE_TOOLS.md").exists())

    def test_v110_non_coding_detection_expanded(self) -> None:
        from gemini_agy_bridge import security

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / ".obsidian").mkdir()
            self.assertEqual(security.detect_project_profile_with_confidence(t), ("knowledge-notes", True))

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "appsscript.json").write_text("{}", encoding="utf-8")
            self.assertEqual(security.detect_project_profile_with_confidence(t), ("automation-nocode", True))

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "flow.json").write_text('{"nodes":[],"connections":{},"typeVersion":2}', encoding="utf-8")
            self.assertEqual(security.detect_project_profile_with_confidence(t), ("automation-nocode", True))

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "refs.bib").write_text("@article{a}", encoding="utf-8")
            self.assertEqual(security.detect_project_profile_with_confidence(t), ("research-academic", True))

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "glossary.md").write_text("# Glossary\n", encoding="utf-8")
            self.assertEqual(security.detect_project_profile_with_confidence(t), ("writing-publishing", True))

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "budget.xlsx").write_bytes(b"x")
            (t / "sales.csv").write_text("a,b\n1,2\n", encoding="utf-8")
            self.assertEqual(security.detect_project_profile_with_confidence(t), ("spreadsheet-ops", True))

    def test_v110_tools_scanner_secret_free_and_profile_relevance(self) -> None:
        from gemini_agy_bridge import tools

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            fake_home = base / "secret_username_home"
            proj = base / "proj"
            proj.mkdir()

            p_dir = fake_home / ".gemini" / "config" / "plugins" / "antislop"
            (p_dir / "skills" / "antislop-ui").mkdir(parents=True)
            (p_dir / "skills" / "antislop-ui" / "SKILL.md").write_text("---\nname: antislop-ui\ndescription: Visual UI checks.\n---\n", encoding="utf-8")
            (p_dir / "plugin.json").write_text('{"name":"antislop","description":"Anti-slop UI quality rules and checks"}', encoding="utf-8")

            s_dir = fake_home / ".gemini" / "config" / "skills" / "zotero-helper"
            s_dir.mkdir(parents=True)
            (s_dir / "SKILL.md").write_text("---\nname: zotero-helper\ndescription: Search Zotero citations and PDFs.\n---\nBODY SECRET SHOULD NOT READ", encoding="utf-8")

            mcp_cfg = fake_home / ".gemini" / "config" / "mcp_config.json"
            mcp_cfg.write_text(
                '{"mcpServers":{"capcut-windows":{"command":"python","env":{"API_KEY":"sk-super-secret-value-9999"}},"zotero":{"url":"https://private.internal/tok=abc"}}}',
                encoding="utf-8",
            )

            inv = tools.scan_installed_tools(proj, home_dir=fake_home, check_agy_cli=False)
            md = tools.render_available_tools_md(inv)
            self.assertLessEqual(len(md.splitlines()), 60)
            self.assertIn("`antislop`", md)
            self.assertIn("`zotero-helper`", md)
            self.assertIn("`capcut-windows`", md)
            self.assertIn("`zotero`", md)
            # Strict secret & username leak guards
            self.assertNotIn("sk-super-secret-value-9999", md)
            self.assertNotIn("private.internal", md)
            self.assertNotIn("secret_username_home", md)
            self.assertNotIn("BODY SECRET SHOULD NOT READ", md)

            research_top = tools.select_relevant_tools(inv, "research-academic")
            self.assertTrue(any("zotero" in x for x in research_top))
            media_top = tools.select_relevant_tools(inv, "creative-media")
            self.assertTrue(any("capcut-windows" in x for x in media_top))

    def test_v110_init_pack_context_and_review_gate_with_tools(self) -> None:
        from gemini_agy_bridge import tools

        fake_inv = tools.ToolInventory(
            plugins=[tools.ToolEntry("canva", "plugin", "enabled", "Create Canva designs", 4)],
            standalone_skills=[tools.ToolEntry("officecli", "skill", "installed", "Edit Office docs")],
            mcp_servers=[tools.ToolEntry("capcut-windows", "mcp", "mcp")],
            workspace_skills=[],
        )
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            with mock.patch.object(cli, "scan_installed_tools", return_value=fake_inv):
                self.assertEqual(cli.main(["init", "--target", str(t), "--profile", "creative-media"]), 0)
            tools_md = t / ".bridge" / "exchange" / "AVAILABLE_TOOLS.md"
            self.assertTrue(tools_md.is_file())
            self.assertIn("`capcut-windows`", tools_md.read_text(encoding="utf-8"))
            self.assertIn(".bridge/exchange/AVAILABLE_TOOLS.md", (t / ".gitignore").read_text(encoding="utf-8"))

            with (
                mock.patch.object(cli, "scan_installed_tools", return_value=fake_inv),
                mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")),
            ):
                self.assertEqual(cli.main(["pack-context", "--target", str(t)]), 0)
            ctx = (t / ".bridge" / "exchange" / "PROJECT_CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("## Non-Coding Role Contract (`creative-media`)", ctx)
            self.assertIn("## Relevant AGY Tools (Top Match for Profile)", ctx)
            self.assertIn("`capcut-windows` [MCP]", ctx)

            with mock.patch.object(cli, "copy_to_clipboard", return_value=(True, "mock")):
                self.assertEqual(cli.main(["pack-state", "--target", str(t), "--review"]), 0)
            rev = (t / ".bridge" / "exchange" / "REVIEW_PACKET.md").read_text(encoding="utf-8")
            self.assertIn("Profile Gate (`creative-media`)", rev)

    def test_v110_skill_sync_gemini_first_and_reverse_guardrail(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        pairs = (
            ("gemini-skill/agy-architect/SKILL.md", "gemini_agy_bridge/assets/gemini/SKILL.md"),
            (".agents/skills/agy-bridge/SKILL.md", "gemini_agy_bridge/assets/agents/agy/SKILL.md"),
        )
        for s, d in pairs:
            self.assertEqual((repo_root / s).read_bytes(), (repo_root / d).read_bytes())
        arch = (repo_root / "gemini-skill/agy-architect/SKILL.md").read_text(encoding="utf-8")
        bridge = (repo_root / ".agents/skills/agy-bridge/SKILL.md").read_text(encoding="utf-8")
        for m in ("Gemini-First Pre-Flight Rule", "AVAILABLE_TOOLS.md", "Pre-Staged by Gemini", "automation-nocode", "writing-publishing", "education-course", "research-academic", "spreadsheet-ops", "content-marketing", "knowledge-notes"):
            self.assertIn(m, arch)
        self.assertIn("Reverse Quota Guardrail", bridge)
        self.assertIn("--refresh-tools", bridge)
        self.assertNotIn("—", arch)
        self.assertNotIn("—", bridge)


if __name__ == "__main__":
    unittest.main()
