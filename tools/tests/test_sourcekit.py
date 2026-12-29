import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch


HELPER = Path(__file__).resolve().parents[2] / "skills/prepare-ios-project/scripts/configure_sourcekit.py"
configure = runpy.run_path(str(HELPER))["configure"]


class SourceKitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.project = Path("New App.xcodeproj")
        self.workspace = self.project / "project.xcworkspace"
        self.workspace.mkdir(parents=True)
        self.derived = Path("Local Build").resolve()
        self.derived.mkdir()
        self.config = Path("buildServer.json")
        self.ignore = Path(".gitignore")
        binary = Path("xcode-build-server").resolve()
        binary.write_text("""#!/usr/bin/env python3
import json, sys
from pathlib import Path
def option(flag):
    return sys.argv[sys.argv.index(flag) + 1]
workspace = option('-workspace') if '-workspace' in sys.argv else option('-project') + '/project.xcworkspace'
root = option('--build_root') if '--build_root' in sys.argv else str(Path(sys.argv[0]).parent / 'Local Build')
data = dict(kind='xcode', workspace=workspace, scheme=option('-scheme'), build_root=root, argv=[sys.argv[0]])
Path('buildServer.json').write_text(json.dumps(data))
""")
        binary.chmod(0o700)
        mocked = patch.dict(configure.__globals__, tool_path=lambda: binary)
        mocked.start()
        self.addCleanup(mocked.stop)

    def test_new_project_and_repeat(self):
        self.ignore.write_bytes(b"*.log")
        configure(self.project, "Demo QA")
        self.assertEqual(self.ignore.read_bytes(), b"*.log\n/buildServer.json\n")
        data = json.loads(self.config.read_text())
        self.assertEqual(data["workspace"], str(self.workspace.resolve()))
        self.assertEqual(data["scheme"], "Demo QA")
        data["manual"] = True
        self.config.write_text(json.dumps(data))
        before = self.config.read_bytes()
        configure(self.project, "Demo QA")
        self.assertEqual(self.config.read_bytes(), before)
        with self.assertRaises(ValueError):
            configure(self.project, "Different scheme")
        self.assertEqual(self.config.read_bytes(), before)

    def test_workspace_custom_derived_data_and_existing_ignore(self):
        subprocess.run(["git", "init", "-q"], check=True)
        self.ignore.write_text("*.json\n")
        workspace = Path("Demo.xcworkspace")
        workspace.mkdir()
        derived = Path("Custom DerivedData")
        derived.mkdir()
        configure(workspace, "Demo", derived)
        data = json.loads(self.config.read_text())
        self.assertEqual(data["build_root"], str(derived.resolve()))
        self.assertEqual(data["workspace"], str(workspace.resolve()))
        self.assertEqual(self.ignore.read_text(), "*.json\n")
        subprocess.run(["git", "check-ignore", "-q", "buildServer.json"], check=True)

    def test_invalid_symlinked_or_tracked_config_is_preserved(self):
        self.config.write_text("manual")
        with self.assertRaises(ValueError):
            configure(self.project, "Demo")
        self.assertEqual(self.config.read_text(), "manual")
        subprocess.run(["git", "init", "-q"], check=True)
        subprocess.run(["git", "add", "-f", "buildServer.json"], check=True)
        self.config.unlink()
        with self.assertRaises(ValueError):
            configure(self.project, "Demo")
        self.assertFalse(self.config.exists())
        self.config.symlink_to("missing")
        with self.assertRaises(ValueError):
            configure(self.project, "Demo")
        self.assertTrue(self.config.is_symlink())
        self.assertFalse(self.ignore.exists())

    def test_no_partial_install_on_missing_build_root(self):
        self.derived.rmdir()
        with self.assertRaises(ValueError):
            configure(self.project, "Demo")
        self.assertFalse(self.config.exists())
        self.assertFalse(self.ignore.exists())
