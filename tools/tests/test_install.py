import os
import json
import subprocess
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREPARATION = {"prepare-ios-project", "prepare-ios-tests"}
SKILLS = PREPARATION | {"ios-change", "figma-full-cycle", "figma-feature-spec", "import-figma-assets", "device-usage",
          "figma-design-compare", "swiftui-adaptivity-check", "swiftui-adaptive-layout", "swiftui-compact-layout"}
SHARED = "_ios-full-cycle-shared"
CONSUMERS = {"figma-full-cycle", "figma-design-compare", "swiftui-adaptivity-check"}
LAYOUT = "swiftui-adaptive-layout"
LAYOUT_CONSUMERS = CONSUMERS | {"figma-feature-spec"}


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="skill-install-")
        self.addCleanup(self.temp.cleanup)
        self.target = Path(self.temp.name) / "skills with spaces"

    def run_install(self, *args):
        return subprocess.run(
            ["bash", str(ROOT / "install.sh"), "--target", str(self.target), *args],
            text=True, capture_output=True,
        )

    def installed(self):
        return ({entry.name for entry in self.target.iterdir() if (entry / "SKILL.md").is_file()}
                if self.target.exists() else set())

    def test_default_installs_all_eleven_entry_points_and_one_shared_resource_directory(self):
        result = self.run_install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed(), SKILLS)
        self.assertEqual({entry.name for entry in self.target.iterdir()}, SKILLS | {SHARED})
        for name in SKILLS:
            self.assertEqual((self.target / name).resolve(), ROOT / "skills" / name)

    def test_each_companion_installs_only_its_required_dependencies(self):
        for name in sorted(SKILLS - {"figma-full-cycle", "ios-change"}):
            with self.subTest(name=name):
                self.target = Path(self.temp.name) / name / "skills with spaces"
                result = self.run_install("--skill", name)
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = {name, LAYOUT} if name in LAYOUT_CONSUMERS else {name}
                self.assertEqual(self.installed(), expected)
                if name in CONSUMERS | PREPARATION:
                    self.assertTrue((self.target / SHARED / "scripts/design_geometry.py").is_file())
                self.assertEqual(self.run_install("--uninstall", "--skill", name).returncode, 0)

    def test_full_cycle_installs_required_companions_without_device_skill(self):
        result = self.run_install("--skill=figma-full-cycle")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed(), SKILLS - PREPARATION - {"device-usage"})

    def test_repeatable_selection_and_uninstall_do_not_touch_other_skills(self):
        result = self.run_install("--skill", "device-usage", "--skill", "figma-feature-spec")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_install("--uninstall", "--skill=device-usage")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed(), {"figma-feature-spec", LAYOUT})

    def test_full_cycle_uninstall_does_not_remove_its_shared_companions(self):
        self.assertEqual(self.run_install().returncode, 0)
        result = self.run_install("--uninstall", "--skill", "figma-full-cycle")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.installed(), SKILLS - {"figma-full-cycle"})
        self.assertTrue((self.target / SHARED).is_dir())

    def test_uninstall_one_validator_preserves_resources_for_the_other(self):
        result = self.run_install("--skill", "figma-design-compare", "--skill", "swiftui-adaptivity-check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.run_install("--uninstall", "--skill", "figma-design-compare").returncode, 0)
        self.assertEqual(self.installed(), {"swiftui-adaptivity-check", LAYOUT})
        self.assertTrue((self.target / SHARED / "scripts/design_geometry.py").is_file())

    def assert_local_links(self, directory):
        for doc in directory.rglob("*.md"):
            for link in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", doc.read_text()):
                if link.startswith(("http:", "https:", "mailto:", "#")) or any(
                    marker in link for marker in ("{{", "<", "$")):
                    continue
                resolved = (doc.parent / link.split("#", 1)[0]).resolve()
                self.assertTrue(resolved.is_file(), f"{doc}: {link}")
                self.assertTrue(resolved.is_relative_to(directory.resolve()), f"{doc}: {link}")

    def test_each_skill_copy_resolves_links_inside_its_own_installation(self):
        for name in sorted(SKILLS):
            with self.subTest(skill=name):
                target = self.target / name
                result = subprocess.run(
                    ["bash", str(ROOT / "install.sh"), "--copy", "--target", str(target),
                     "--skill", name], text=True, capture_output=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((target / name / "SKILL.md").is_file())
                self.assert_local_links(target)

    def test_design_commands_include_the_shared_providers_after_relocation(self):
        for name in ("ios-change", "figma-feature-spec", "import-figma-assets", "figma-design-compare"):
            with self.subTest(name=name):
                result = self.run_install("--copy", "--skill", name)
                self.assertEqual(result.returncode, 0, result.stderr)
                moved = self.target.rename(self.target.parent / ("installed " + name))
                for relative in ("references/design-source.md", "references/figcraft.md",
                                 "references/figma-mcp-acquisition.md", "scripts/design_sources.py"):
                    self.assertTrue((moved / SHARED / relative).is_file(), relative)
                reader = moved / SHARED / "scripts/figcraft.py"
                result = subprocess.run([sys.executable, str(reader), "inspect", "--help"],
                                        cwd=moved, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                if name == "ios-change":
                    result = subprocess.run([
                        sys.executable, "ios-change/scripts/ui_plan.py", "validate", "--allow-placeholders",
                        "--plan", "ios-change/templates/UI_PLAN.template.json",
                    ], cwd=moved, text=True, capture_output=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("schema=2", result.stdout)

    def test_copied_standalone_validators_run_shared_cli_without_full_cycle(self):
        for name in ("figma-design-compare", "swiftui-adaptivity-check"):
            with self.subTest(name=name):
                target = Path(self.temp.name) / name / "isolated skills"
                result = subprocess.run(
                    ["bash", str(ROOT / "install.sh"), "--copy", "--target", str(target), "--skill", name],
                    text=True, capture_output=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual({entry.name for entry in target.iterdir()}, {name, SHARED, LAYOUT})
                self.assertFalse(any(entry.is_symlink() for entry in target.rglob("*")))
                for resource in ("scripts/design_visibility.py", "scripts/recognize_text.swift",
                                 "references/design-geometry.md"):
                    self.assertEqual((target / SHARED / resource).read_bytes(),
                                     (ROOT / "skills" / SHARED / resource).read_bytes())
                for helper in ("design_geometry.py", "ui_guard.py", "localization_context.py", "xcode_version.py"):
                    command = subprocess.run(
                        [sys.executable, str(target / SHARED / "scripts" / helper), "--help"],
                        env={**os.environ, "PATH": self.temp.name},
                        cwd=self.temp.name, text=True, capture_output=True,
                    )
                    self.assertEqual(command.returncode, 0, command.stderr)

    def test_copied_layout_skill_works_without_checkout_or_plugin_resources(self):
        self.check_portable_skill(LAYOUT, "references/layout-rules.md")

    def test_copied_compact_skill_runs_without_checkout_or_plugin_resources(self):
        skill = self.check_portable_skill("swiftui-compact-layout", "references/measurement.md")
        for resource in ("references/paywall-p2.md", "assets/LayoutFrameProbe.swift", "assets/TextFitProbe.swift"):
            self.assertEqual((skill / resource).read_bytes(), (ROOT / "skills" / skill.name / resource).read_bytes())
        result = subprocess.run(
            [sys.executable, str(skill / "scripts/height_budget.py"),
             "--before", "22.5", "195", "393", "417", "541", "601", "655",
             "--after", "60.5", "242", "392", "404", "507", "567", "615"],
            cwd=self.temp.name, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("released_pt=87 gained_pt=9 net_saved_pt=78", result.stdout)

    def test_incomplete_compact_install_does_not_partially_install_full_cycle(self):
        existing = self.target / "swiftui-compact-layout"
        existing.mkdir(parents=True)
        (existing / "SKILL.md").write_text("existing standalone version")
        result = self.run_install("--skill", "figma-full-cycle")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("swiftui-compact-layout", result.stderr)
        self.assertEqual(list(self.target.iterdir()), [existing])
        self.assertEqual((existing / "SKILL.md").read_text(), "existing standalone version")

    def check_portable_skill(self, name, reference):
        source = Path(self.temp.name) / "standalone source"
        shutil.copytree(ROOT / "tools", source / "tools")
        shutil.copyfile(ROOT / "install.sh", source / "install.sh")
        shutil.copytree(ROOT / "skills" / name, source / "skills" / name)
        result = subprocess.run(
            ["bash", str(source / "install.sh"), "--copy", "--target", str(self.target),
             "--skill", name], text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        shutil.rmtree(source)
        self.assertEqual({entry.name for entry in self.target.iterdir()}, {name})
        skill = self.target / name
        self.assertFalse(any(entry.is_symlink() for entry in skill.rglob("*")))
        self.assertTrue((skill / "agents/openai.yaml").is_file())
        self.assertTrue((skill / reference).is_file())
        self.assert_local_links(skill)
        return skill

    def test_missing_layout_rules_fail_before_installing_a_consumer(self):
        source = Path(self.temp.name) / "incomplete layout source"
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(".git"))
        (source / "skills" / LAYOUT / "references/layout-rules.md").unlink()
        result = subprocess.run(
            ["bash", str(source / "install.sh"), "--target", str(self.target),
             "--skill", "figma-feature-spec"], text=True, capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("layout-rules.md", result.stderr)
        self.assertFalse(self.target.exists())

    def test_missing_shared_resources_fail_before_any_install(self):
        isolated = Path(self.temp.name) / "incomplete source"
        shutil.copytree(ROOT, isolated, ignore=shutil.ignore_patterns(".git"))
        shutil.rmtree(isolated / "skills" / SHARED)
        result = subprocess.run(
            ["bash", str(isolated / "install.sh"), "--target", str(self.target), "--skill", "figma-full-cycle"],
            text=True, capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("required shared resource missing", result.stderr)
        self.assertFalse(self.target.exists())

    def test_incomplete_existing_shared_directory_requires_force_before_install(self):
        existing = self.target / SHARED
        existing.mkdir(parents=True)
        (existing / "sentinel").write_text("preserve until replacement is authorized")
        result = self.run_install("--copy", "--skill", "swiftui-adaptivity-check")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.installed(), set())
        self.assertTrue((existing / "sentinel").is_file())
        result = self.run_install("--copy", "--force", "--skill", "swiftui-adaptivity-check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((existing / "scripts/design_geometry.py").is_file())
        backups = list((self.target.parent / ".skill-backups").glob(SHARED + ".bak-*"))
        self.assertEqual(len(backups), 1)
        self.assertTrue((backups[0] / "sentinel").is_file())

    def test_incomplete_existing_layout_requires_force_before_installing_a_consumer(self):
        existing = self.target / LAYOUT
        existing.mkdir(parents=True)
        (existing / "sentinel").write_text("preserve this existing directory")
        result = self.run_install("--copy", "--skill", "figma-feature-spec")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--force", result.stderr)
        self.assertFalse((self.target / "figma-feature-spec").exists())
        self.assertTrue((existing / "sentinel").is_file())
        result = self.run_install("--copy", "--force", "--skill", "figma-feature-spec")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((existing / "references/layout-rules.md").is_file())
        backups = list((self.target.parent / ".skill-backups").glob(LAYOUT + ".bak-*"))
        self.assertEqual(len(backups), 1)
        self.assertTrue((backups[0] / "sentinel").is_file())

    def test_pre_xcode_shared_copy_requires_upgrade_before_adding_visual_skill(self):
        self.assertEqual(self.run_install("--copy", "--skill", "figma-design-compare").returncode, 0)
        reference = self.target / SHARED / "references/xcode-capabilities.md"
        reference.unlink()
        old_skill = (self.target / "figma-design-compare" / "SKILL.md").read_bytes()

        result = self.run_install("--copy", "--skill", "swiftui-adaptivity-check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--force", result.stderr)
        self.assertFalse((self.target / "swiftui-adaptivity-check").exists())
        self.assertEqual((self.target / "figma-design-compare" / "SKILL.md").read_bytes(), old_skill)

        result = self.run_install("--copy", "--force", "--skill", "swiftui-adaptivity-check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(reference.is_file())
        self.assertTrue((self.target / "swiftui-adaptivity-check" / "SKILL.md").is_file())
        self.assertEqual((self.target / "figma-design-compare" / "SKILL.md").read_bytes(), old_skill)

    def test_copy_converts_owned_shared_symlinks_for_mixed_mode_installations(self):
        for force in ((), ("--force",)):
            with self.subTest(force=force):
                target = Path(self.temp.name) / ("forced" if force else "default")
                command = ["bash", str(ROOT / "install.sh"), "--target", str(target)]
                result = subprocess.run(command + ["--skill", "figma-design-compare"],
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((target / SHARED).is_symlink())
                result = subprocess.run(command + ["--copy", *force, "--skill", "swiftui-adaptivity-check"],
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse((target / SHARED).is_symlink())
                self.assertFalse((target / "swiftui-adaptivity-check").is_symlink())
                for helper in ("design_geometry.py", "design_visibility.py", "recognize_text.swift", "ui_guard.py", "localization_context.py", "xcode_version.py"):
                    self.assertEqual((target / SHARED / "scripts" / helper).read_bytes(),
                                     (ROOT / "skills" / SHARED / "scripts" / helper).read_bytes())

    def test_copy_converts_an_owned_skill_symlink_without_force(self):
        self.assertEqual(self.run_install("--skill", "figma-design-compare").returncode, 0)
        result = self.run_install("--copy", "--skill", "figma-design-compare")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("figma-design-compare", SHARED):
            self.assertFalse((self.target / name).is_symlink())

    def test_invalid_selection_fails_before_any_install(self):
        for name in ("unknown", "../device-usage", ""):
            with self.subTest(name=name):
                result = self.run_install("--skill", "figma-feature-spec", "--skill", name)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.target.exists())

    def test_each_selection_works_from_relocated_copy(self):
        for name in sorted(SKILLS):
            with self.subTest(name=name):
                result = self.run_install("--copy", "--skill", name)
                self.assertEqual(result.returncode, 0, result.stderr)
                moved = self.target.rename(self.target.parent / ("Новый путь " + name))
                for doc in moved.rglob("*.md"):
                    for link in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", doc.read_text()):
                        if link.startswith(("http:", "https:", "mailto:", "#")) or any(
                            marker in link for marker in ("{{", "<", "$")):
                            continue
                        path = (doc.parent / link.split("#", 1)[0]).resolve()
                        self.assertTrue(path.exists(), f"{doc.name}: {link}")
                        path.relative_to(moved.resolve())
                if name == "ios-change":
                    self.assertEqual({p.name for p in moved.iterdir()},
                                     (SKILLS | {SHARED}) - PREPARATION - {"figma-full-cycle", "device-usage"})
                if name in PREPARATION:
                    self.assertEqual({p.name for p in moved.iterdir()}, {SHARED, name})
                    self.probe(moved)

    def probe(self, directory):
        project = Path(self.temp.name) / "Swift project"
        project.mkdir(exist_ok=True)
        result = subprocess.run([sys.executable, str(directory / SHARED / "scripts/probe.py"),
                                 str(project), "--summary"], cwd=project, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["root"], str(project.resolve()))
        self.assertEqual(list(project.iterdir()), [])

    def test_prepare_reuses_links_and_supports_copy_upgrade(self):
        for options in ((), (), ("--copy",), ("--copy",)):
            result = self.run_install("--skill", "prepare-ios-project", *options)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.probe(self.target)
        self.assertEqual(self.run_install("--uninstall").returncode, 0)
        self.assertTrue((self.target / "prepare-ios-project/SKILL.md").is_file())

    def test_dry_run_and_collision_leave_other_entries_untouched(self):
        result = self.run_install("--dry-run", "--skill", "ios-change")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(SHARED, result.stdout)
        self.assertFalse(self.target.exists())
        old = self.target / "prepare-ios-project"
        old.mkdir(parents=True)
        (old / "SKILL.md").write_text("legacy")
        result = self.run_install()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(self.target.iterdir()), [old])
        self.assertEqual((old / "SKILL.md").read_text(), "legacy")

    def test_source_cannot_be_target(self):
        result = self.run_install("--target", str(ROOT / "skills"), "--dry-run", "--force")
        self.assertNotEqual(result.returncode, 0)

    def test_uninstall_rejects_removal_of_active_dependencies(self):
        self.assertEqual(self.run_install("--skill", "figma-full-cycle").returncode, 0)
        self.assertNotEqual(self.run_install("--uninstall", "--skill", "ios-change").returncode, 0)
        self.assertTrue((self.target / "ios-change/SKILL.md").exists())
        self.assertEqual(self.run_install("--uninstall").returncode, 0)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_copy_keeps_device_resources_inside_the_installed_skill(self):
        result = self.run_install("--copy", "--skill", "device-usage")
        self.assertEqual(result.returncode, 0, result.stderr)
        skill = self.target / "device-usage"
        self.assertFalse(skill.is_symlink())
        for relative in ("SKILL.md", "LICENSE", "agents/openai.yaml", "references/control.md",
                         "scripts/capture-evidence.mjs", "scripts/tests/capture-evidence.test.mjs"):
            self.assertEqual((skill / relative).read_bytes(),
                             (ROOT / "skills/device-usage" / relative).read_bytes())
        self.assertFalse(any(entry.is_symlink() for entry in skill.rglob("*")))


if __name__ == "__main__":
    unittest.main()
