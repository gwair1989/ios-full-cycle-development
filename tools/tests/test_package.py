import json
import unittest
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class PackageTests(unittest.TestCase):
    def test_portable_and_codex_manifests_describe_the_same_package(self):
        portable = json.loads((ROOT / "plugin.json").read_text())
        codex = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())
        claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        directory = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(portable["name"], "ios-full-cycle-development")
        self.assertEqual(directory["plugins"][0]["name"], portable["name"])
        self.assertEqual(directory["plugins"][0]["version"], portable["version"])
        self.assertEqual((ROOT / directory["plugins"][0]["source"]).resolve(), ROOT)
        for key in ("name", "version", "description"):
            self.assertEqual(portable[key], claude[key])
            self.assertEqual(portable[key], codex[key])
        self.assertEqual(codex["skills"], "./skills/")
        self.assertTrue((ROOT / codex["skills"]).is_dir())

    def test_marketplace_resolves_the_bundle_inside_a_fresh_checkout(self):
        marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        self.assertEqual(len(marketplace["plugins"]), 1)
        entry = marketplace["plugins"][0]
        self.assertEqual(entry["source"]["source"], "local")
        self.assertTrue(entry["source"]["path"].startswith("./"))
        plugin_root = (ROOT / entry["source"]["path"]).resolve()
        self.assertEqual(plugin_root, ROOT)
        manifest = json.loads((plugin_root / "plugin.json").read_text())
        self.assertEqual(entry["name"], manifest["name"])
        self.assertEqual(entry["policy"]["installation"], "AVAILABLE")

    def test_all_eleven_skill_entry_points_are_real_bundled_directories(self):
        expected = {"prepare-ios-project", "prepare-ios-tests", "ios-change", "figma-full-cycle", "figma-feature-spec", "import-figma-assets", "device-usage",
                    "figma-design-compare", "swiftui-adaptivity-check", "swiftui-adaptive-layout", "swiftui-compact-layout"}
        actual = {entry.parent.name for entry in (ROOT / "skills").glob("*/SKILL.md")}
        self.assertEqual(actual, expected)
        registry = json.loads((ROOT / "tools/skills.json").read_text())
        self.assertEqual(set(registry), actual | {"_ios-full-cycle-shared"})
        for name in expected:
            directory = ROOT / "skills" / name
            self.assertFalse(directory.is_symlink(), name)
            self.assertFalse(any(entry.is_symlink() for entry in directory.rglob("*")), name)

    def test_codex_includes_complete_skill_instructions(self):
        # Measured on explicit skill invocations with Codex CLI 0.180.0-alpha.5.1.
        # The client reads the first 8,000 UTF-8 bytes, including frontmatter.
        for entry in (ROOT / "skills").glob("*/SKILL.md"):
            with self.subTest(skill=entry.parent.name):
                self.assertLessEqual(len(entry.read_bytes()), 8000,
                                     "Move detailed steps to a linked reference to avoid truncation")

    def test_template_covers_every_guard_and_review_rule_once(self):
        path = ROOT / "skills/ios-change/templates/PIPELINE.template.md"
        rows = re.findall(r"^\| ((?:LAY|COL)-\d{2}) ", path.read_text(), re.MULTILINE)
        expected = [f"LAY-{i:02}" for i in range(1, 14)] + [f"COL-{i:02}" for i in range(1, 10)]
        self.assertCountEqual(rows, expected)

    def test_validation_helpers_have_one_canonical_copy(self):
        shared = ROOT / "skills" / "_ios-full-cycle-shared"
        self.assertFalse((shared / "SKILL.md").exists())
        for helper in ("visual_regression.py", "design_geometry.py", "design_visibility.py", "recognize_text.swift", "git_preflight.py", "probe.py", "agent.py", "ui_guard.py", "localization_context.py", "xcode_version.py"):
            self.assertEqual(list((ROOT / "skills").rglob(helper)), [shared / "scripts" / helper])


if __name__ == "__main__":
    unittest.main()
