"""Exercise an installed guard in isolated Git checkouts, without Xcode or Figma."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("agent", SCRIPTS / "agent.py")
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)
BAD = 'Text("Title").position(x: 30, y: 40)\n'


class GuardTests(unittest.TestCase):
    def setUp(self):
        # A Git hook may export the caller's index or repository into the fixture.
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                     "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
            os.environ.pop(name, None)
        tmp = tempfile.TemporaryDirectory(prefix="guard app ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write(".gitignore", ".agent-local/\nIgnored.swift\n")
        self.write("App/Legacy.swift", BAD)
        self.write("App/Style.swift", "enum Sizes { static let width = 390 }\n")
        self.git("init", "-q")
        self.git("add", ".")

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(content)
        return target

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org",
                        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                        *args], check=True, cwd=self.root, capture_output=True)

    def check(self, *args, code=1):
        result = subprocess.run([sys.executable, str(SCRIPTS / "ui_guard.py"), "check",
                                 "--changed-since", "HEAD", "--format", "json", *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout[:400])
        return json.loads(result.stdout) if code != 2 else None

    def test_unborn_staged_unstaged_and_untracked(self):
        self.assertEqual(self.check()["files_scanned"], 2)
        self.git("commit", "-qm", "base")
        self.write("App/Ignored.swift", BAD)
        self.write("App/Новый экран.swift", BAD)
        self.write("App/Added.swift", BAD)
        self.git("add", "App/Added.swift")
        self.write("App/Style.swift", BAD)
        self.write("Elsewhere/Test.swift", BAD)
        report = self.check("--source-dir", "App")
        self.assertEqual({x["path"] for x in report["findings"]},
                         {"App/Added.swift", "App/Новый экран.swift", "App/Style.swift"})

    def test_reason_required_and_only_one_rule_waived(self):
        self.git("commit", "-qm", "base")
        self.write("App/Bad.swift", "// ui-guard: allow LAY-04\n" + BAD +
                   "// ui-guard: allow LAY-04 — animated entrance\n" + BAD +
                   "let ink = Color(red: 1, green: 0, blue: 0)\n")
        findings = self.check("--report-only", code=0)["findings"]
        self.assertEqual([(f["rule"], f["waived"]) for f in findings],
                         [("LAY-04", False), ("LAY-04", True), ("COL-05", False)])

    def test_shared_constants_supply_context_without_linting_unchanged_code(self):
        self.write("App/Style.swift", BAD + "enum K { static let w: CGFloat = 393 }\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.write("App/Screen.swift", 'Text("A").frame(width: K.w, height: 852).scaleEffect(scale)\n')
        report = self.check("--context-source", "App/Style.swift", "--reference-canvas", "393x852")
        self.assertEqual(report["files_scanned"], 1)
        self.assertTrue(any(f["rule"] == "LAY-01" for f in report["findings"]))
        self.assertTrue(all(f["path"] == "App/Screen.swift" for f in report["findings"]))
        self.assertTrue({"COL-01", "COL-02", "COL-03", "COL-04"}.isdisjoint(report["checked_rules"]))

    def test_palette_reference_and_owner(self):
        self.git("commit", "-qm", "base")
        for name in ["Theme", "Screen"]:
            self.write(f"App/{name}.swift", "let ink = Palette.brandRed\n")
        report = self.check("--palette-symbol", "brandRed", "--semantic-layer", "App/Theme.swift")
        self.assertEqual([(f["path"], f["rule"]) for f in report["findings"]],
                         [("App/Screen.swift", "COL-01")])

    def test_report_only_does_not_hide_broken_configuration_or_catalog(self):
        self.git("commit", "-qm", "base")
        self.write("Colors.xcassets/Other.colorset/Contents.json", "{")
        flags = ("--report-only", "--asset-catalog", "Colors.xcassets")
        self.check(*flags, code=2)
        self.check(*flags, "--palette-name-regex", "[", code=2)
        self.check("--report-only", "--asset-catalog", "Missing.xcassets", code=2)
        self.check("--report-only", "--source-dir", "Missing", code=2)

    def test_changed_colors_against_unchanged_palette(self):
        def color(name):
            data = {"colors": [{"color": {"components": {"red":"1","green":"0","blue":"0","alpha":"1"}}}]}
            self.write(f"Art.xcassets/{name}.colorset/Contents.json", json.dumps(data))
        color("Old")
        color("Legacy")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        flags = ("--asset-catalog", "Art.xcassets", "--palette-name-regex", "[a-z]+")
        self.assertTrue(self.check(*flags, code=0)["clean"])
        color("New")
        findings = self.check(*flags)["findings"]
        self.assertEqual({f["rule"] for f in findings}, {"COL-02", "COL-03"})
        self.assertTrue(all("New.colorset" in f["path"] for f in findings))

    def test_preflight_modes_and_invalid_ref(self):
        self.git("commit", "-qm", "base")
        self.write("App/Form.swift", BAD)
        self.git("add", ".")
        self.git("commit", "-qm", "feature")
        (self.root / "scripts").mkdir()
        shutil.copy(SCRIPTS / "ui_guard.py", self.root / "scripts")
        runner = agent.Runner.__new__(agent.Runner)
        runner.root = runner.output = self.root
        runner.config = {"source_directories": ["App"], "command_timeout_seconds": 10, "ui_guard": {}}
        runner.report = {"commands": []}
        run = runner.run
        runner.run = lambda name, args: run(name, args) if name == "ui-guard" else None
        with patch.dict(os.environ, IOS_UI_GUARD_BASE="HEAD~1"):
            runner.preflight()
            self.assertEqual(runner.report["ui_guard"]["active"], 1)
            runner.config["ui_guard"]["enforced"] = True
            with self.assertRaises(agent.CheckFailed):
                runner.preflight()
        with patch.dict(os.environ, IOS_UI_GUARD_BASE="invalid-ref"):
            runner.config["ui_guard"]["enforced"] = False
            with self.assertRaises(agent.CheckFailed):
                runner.preflight()

    def test_reuse_existing_command_once(self):
        runner = agent.Runner.__new__(agent.Runner)
        runner.config = {"source_directories": ["App"], "ui_guard": {"command": ["scripts/guard"]}}
        commands = []
        runner.run = lambda name, args: commands.append(args)
        runner.preflight()
        self.assertEqual([a for a in commands if any("guard" in s for s in a)], [["scripts/guard"]])
