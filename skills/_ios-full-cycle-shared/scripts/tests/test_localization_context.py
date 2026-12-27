"""Exercise localization checks in temporary repositories without a build or simulator."""
import importlib.util
import json
import os
from pathlib import Path
import plistlib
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
CAT = "App/Localizable.xcstrings"
EN = "App/en.lproj/Localizable.strings"
FR = "App/fr.lproj/Localizable.strings"


def entry(**locales):
    return {"localizations": {k: {"stringUnit": {"value": v, "state": "translated"}}
                              for k, v in locales.items()}}


class LocalizationTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for name in list(os.environ):
            if name.startswith(("GIT_", "IOS_LOCALIZATION_")):
                os.environ.pop(name)
        temp = tempfile.TemporaryDirectory(prefix="localization fixture ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.write(".gitignore", ".agent-local/\nIgnored.strings\n")
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                        *args], check=True, capture_output=True, cwd=self.root)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")

    def write(self, name, text):
        target = self.root / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(text if isinstance(text, bytes) else text.encode())
        return target

    def catalog(self, data):
        return self.write(CAT, json.dumps({"version": "1.0", "sourceLanguage": "en", "strings": data}))

    def invoke(self, verb, *args, code=0):
        result = subprocess.run([sys.executable, str(SCRIPTS / "localization_context.py"),
                                 verb, "--root", ".", *args], cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout[:500])
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def rules(self, *args, code=0):
        data = json.loads(self.invoke("preflight", *args, code=code))
        self.assertEqual(bool(data["errors"]), bool(code))
        return {f["rule"] for f in data["findings"]}

    def test_states_cover_changed_translations_and_nested_variants(self):
        catalog = {"old": entry(en="Unused", fr="Ancien"), "title": entry(en="Title", fr="Titre")}
        self.catalog(catalog)
        self.commit()
        catalog["title"]["localizations"]["fr"]["stringUnit"]["state"] = "machine_translated"
        catalog["title"]["generatesSymbol"] = False
        catalog["title"]["localizations"]["de"] = {"variations": {"device": {
            "iphone": {"stringUnit": {"value": "Titel", "state": "needs_review"}},
            "other": {"stringUnit": {"value": "Titel", "state": "translated"}}}}}
        self.catalog(catalog)
        result = json.loads(self.invoke("preflight"))
        self.assertEqual(result["translation_states"], {"fr": {"machine_translated": 1},
                                                        "de": {"needs_review": 1, "translated": 1}})
        rules = {item["rule"] for item in result["findings"]}
        self.assertIn("translation-review", rules)
        self.assertIn("symbol-generation-changed", rules)
        self.assertEqual(result["errors"], 0)

    def test_changed_only_and_unborn(self):
        self.write(EN, '"a" = "A";')
        self.git("add", EN)
        self.write("Ignored.strings", "bad")
        self.assertEqual(json.loads(self.invoke("preflight"))["files"], 1)
        self.write("Legacy.strings", "broken")
        self.commit()
        self.assertEqual(self.rules(), set())
        self.write(EN, '"a" = "B";')
        self.write(FR, '"a" = "F";')
        self.git("add", FR)
        self.catalog({"a": entry(en="A")})
        self.assertEqual(json.loads(self.invoke("preflight"))["files"], 3)

    def test_malformed_duplicate_and_symlink(self):
        self.write(EN, '"a" = "one"; "a" = "two";')
        self.write(CAT, '{"version":"1.0","strings":{"a":{},"a":{}}}')
        self.write("Invalid.stringsdict", b"bad")
        self.write(FR, '"b" = "unterminated')
        (self.root / "Link.strings").symlink_to(EN)
        result = json.loads(self.invoke("preflight", code=1))
        self.assertEqual(result["errors"], 5)
        self.assertIn("duplicate-key", {f["rule"] for f in result["findings"]})

    def test_key_deletion_requires_separate_path_approval(self):
        file = self.write(EN, '"a" = "A";')
        self.commit()
        file.unlink()
        self.write("plan", EN + "::a\n")
        self.write("wrong", FR + "::a\n")
        self.assertIn("unapproved-removal", self.rules("--entries-file", "plan",
                      "--approved-removals-file", "wrong", code=1))
        self.assertEqual(self.rules("--entries-file", "plan", "--approved-removals-file", "plan"), set())

    def test_comments_translation_scope_and_wrong_catalog_are_warnings(self):
        self.catalog({"old": dict(entry(en="a", fr="b"), comment="Keep")})
        self.commit()
        self.catalog({"old": entry(en="a", fr="b"), "new": entry(en="c")})
        self.write("plan", "Other.xcstrings::new\n")
        self.assertEqual(self.rules("--entries-file", "plan"),
                         {"unexpected-entry", "missing-expected-entry", "removed-comment", "missing-translation"})
        self.catalog({"old": entry(en="a", fr="b"), "new": {"shouldTranslate": False}})
        self.assertNotIn("missing-translation", self.rules())

    def test_legacy_siblings_only_for_touched_keys(self):
        self.write(EN, '/* hint */ "key" = "%@"; "existing" = "ok";')
        self.write(FR, '"key" = "%@"; "existing" = "%d";')
        self.commit()
        self.write(EN, '"key" = "Hi %@"; "existing" = "ok"; "new" = "Add";'.encode("utf-16"))
        self.assertEqual(self.rules(), {"scope-unverified", "removed-comment", "missing-translation"})
        self.write(FR, '"key" = "%lld";')
        self.assertIn("incompatible-placeholder", self.rules(code=1))

    def test_format_reordering_escape_width_and_type(self):
        self.catalog({"summary": entry(en="%@ %lld %% %.*f", fr="%2$lld %1$@ %4$.*3$f %%")})
        self.write("plan", CAT + "::summary")
        self.assertEqual(self.rules("--entries-file", "plan"), set())
        self.commit()
        self.catalog({"summary": entry(en="%@ %lld %% %.*f", fr="%@ %d")})
        self.assertIn("incompatible-placeholder", self.rules(code=1))
        self.catalog({"summary": entry(en="%d", fr="%d")})
        self.assertIn("changed-placeholder", self.rules(code=1))

    def test_plurals_and_substitutions(self):
        forms = {"NSStringFormatSpecTypeKey": "NSStringPluralRuleType", "NSStringFormatValueTypeKey": "ld",
                 "one": "one", "other": "%ld items"}
        plural = {"count": {"NSStringLocalizedFormatKey": "%#@n@", "n": forms}}
        name = EN + "dict"
        self.write(name, plistlib.dumps(plural))
        text = entry(en="%#@arg1@", fr="%ld")
        text["localizations"]["en"]["substitutions"] = {"arg1": {"argNum": 1, "formatSpecifier": "ld",
            "variations": {"plural": {"other": {"stringUnit": {"value": "%ld items"}}}}}}
        self.catalog({"count": text})
        self.assertEqual(self.rules(), {"scope-unverified"})
        forms["other"] = "%@ items"
        self.write(name, plistlib.dumps(plural))
        self.assertIn("invalid-format", self.rules(code=1))
        del forms["other"]
        self.write(name, plistlib.dumps(plural))
        self.assertIn("invalid-file", self.rules(code=1))

    def test_compact_lookup_and_bounded_findings(self):
        data = {"k" + str(i): entry(en="private source " + str(i)) for i in range(51)}
        file = self.catalog(data)
        original = file.read_bytes()
        result = self.invoke("lookup", "--key", "k1", "--key", "k2")
        self.assertIn("k1", result)
        self.assertIn("k2", result)
        self.assertNotIn("k40", result)
        output = self.invoke("preflight", "--locale", "fr", "--limit", "3")
        self.assertNotIn("private source", result + output)
        self.assertEqual(len(json.loads(output)["findings"]), 3)
        self.assertEqual(json.loads(output)["warnings"], 52)
        self.assertEqual(file.read_bytes(), original)

    def runner(self, policy):
        runner = agent.Runner.__new__(agent.Runner)
        runner.root = runner.output = self.root
        runner.config = {"source_directories": ["App"], "command_timeout_seconds": 10, "localization": policy}
        runner.report = {"commands": [], "revision": "HEAD"}
        run = runner.run
        runner.run = lambda name, args: run(name, args) if name == "localization" else None
        return runner

    def test_project_command_runs_once_only_on_change(self):
        self.commit()
        runner = self.runner({"command": [sys.executable, "-c", "raise SystemExit(7)"]})
        runner.preflight()
        self.assertEqual(runner.report["commands"], [])
        self.write(EN, "broken")
        with self.assertRaises(agent.CheckFailed):
            runner.preflight()
        self.assertEqual([c["exit_code"] for c in runner.report["commands"]], [7])

    def test_runner_compares_committed_feature_and_records_failure(self):
        self.commit()
        (self.root / "scripts").mkdir()
        shutil.copy(SCRIPTS / "localization_context.py", self.root / "scripts")
        self.catalog({"key": entry(en="%@")})
        self.commit()
        self.write("plan", CAT + "::key")
        runner = self.runner({"locales": ["en", "fr"]})
        with patch.dict(os.environ, IOS_LOCALIZATION_BASE="HEAD~1", IOS_LOCALIZATION_ENTRIES="plan"):
            runner.preflight()
            self.assertEqual(runner.report["localization"]["warnings"], 1)
            self.catalog({"key": entry(en="%@", fr="%d")})
            with self.assertRaises(agent.CheckFailed):
                runner.preflight()
            self.assertEqual(runner.report["localization"]["errors"], 1)
