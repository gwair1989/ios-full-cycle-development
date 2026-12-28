import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

CLI = Path(__file__).resolve().parents[1] / "figcraft.py"
sys.path.insert(0, str(CLI.parent))
import figcraft


class FigCraftTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.file = self.root / "Sample project.figcraft"
        self.graph = {
            "format": "figcraft", "version": 1, "pages": [1],
            "nodes": {
                "1": {"id": 1, "name": "Main", "type": "page", "children": [2, 5]},
                "2": {"id": 2, "type": "frame", "children": [3, 4]},
                "3": {"id": 3, "type": "frame", "name": "Экран", "width": 402, "height": 874},
                "4": {"id": 4, "type": "vector", "width": 20, "height": 0},
                "5": {"id": 5, "type": "frame"},
            },
        }
        self.write_graph()

    def write_graph(self):
        with zipfile.ZipFile(self.file, "w") as z:
            z.writestr("document.json", json.dumps(self.graph))
            z.writestr("../do-not-extract", "unused")
        self.version = hashlib.sha256(self.file.read_bytes()).hexdigest()

    def call(self, *args, success=True):
        result = subprocess.run([sys.executable, str(CLI), args[0], str(self.file), *args[1:]],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return json.loads(result.stdout) if success else result.stderr

    def test_inspect_maps_current_graph_and_pages_with_bounded_output(self):
        self.assertEqual(self.call("inspect")["pages"][0]["node_id"], "1")
        args = ("inspect", "--node", "2", "--document-id", "sample", "--limit", "1")
        first = self.call(*args)
        self.assertEqual(first["design_pin"], {
            "provider": "figcraft", "document_id": "sample", "parent_node_id": "2", "version": self.version
        })
        self.assertEqual(first["children"][0]["name"], "Экран")
        self.assertEqual(first["next_offset"], 1)
        self.assertNotIn(str(self.root), json.dumps(first))
        last = self.call(*args, "--offset", "1")
        self.assertEqual(last["children"][0]["node_id"], "4")
        self.assertIsNone(last["next_offset"])
        self.assertEqual(figcraft.digest(self.file), self.version)

    def test_malformed_file_version_mismatch_unknown_node_and_cycle(self):
        args = ("inspect", "--document-id", "a", "--node", "7")
        self.assertIn("invalid FigCraft node", self.call(*args, success=False))
        self.assertIn("Stale", self.call("inspect", "--version", "0" * 64, success=False))
        self.graph["nodes"]["3"]["children"] = [2]
        self.write_graph()
        with self.assertRaisesRegex(ValueError, "cyclic"):
            figcraft.Document(self.file).require_scope("2", {"3"})
        self.file.write_bytes(b"invalid")
        self.assertIn("archive", self.call("inspect", success=False))

    def test_scope_and_output_checked_before_cli_invocation(self):
        out = self.root / "capture.png"
        args = ("export", "--parent", "2", "--version", self.version, "--out", str(out))
        self.assertIn("out-of-scope", self.call(*args, "--node", "5", success=False))
        self.assertFalse(out.exists())
        out.write_bytes(b"previous evidence")
        self.assertIn("already exists", self.call(*args, "--node", "3", success=False))
        self.assertEqual(out.read_bytes(), b"previous evidence")

    def evidence(self, action, name, node, result, data=None):
        args = argparse.Namespace(action=action, node=node, parent="2", out=self.root / name, scale=1)

        def run(document, command, params, workspace):
            self.assertEqual(params.get("ids", [params.get("id")]), [int(node)])
            if data:
                self.assertFalse(params["includeBoundingBox"])
                (workspace / params["path"]).write_bytes(data)
            return result

        with patch.object(figcraft, "engine", side_effect=run):
            return figcraft.save_evidence(figcraft.Document(self.file), args)

    def test_context_is_scoped_and_reports_missing_fonts_and_partial_reads(self):
        context = {"target": {"ids": [3], "layers": 1}, "nodes": [{"id": 3}],
                   "missing": [{"what": "responsive behaviour"}],
                   "fonts": [{"family": "Missing", "installed": False}], "truncated": {"layersLeftOut": 2}}
        summary = self.evidence("context", "screen.json", "3", context)
        self.assertEqual(summary["missing_fonts"], ["Missing"])
        self.assertEqual(summary["truncated"], context["truncated"])
        self.assertEqual(summary["missing"], context["missing"])
        self.assertEqual(json.loads((self.root / "screen.json").read_bytes()), context)
        with self.assertRaisesRegex(ValueError, "different or empty"):
            self.evidence("context", "wrong.json", "4", context)
        self.assertFalse((self.root / "wrong.json").exists())

    def test_vector_uses_painted_bounds_and_empty_export_is_rejected(self):
        for height in ("0", "2"):
            svg = f'<svg viewBox="0 0 20 {height}"><path d="M0 1H20"/></svg>'.encode()
            args = ("export", "icon.svg", "4", {"format": "svg", "bytes": len(svg)}, svg)
            if height == "0":
                with self.assertRaisesRegex(ValueError, "viewBox"):
                    self.evidence(*args)
                self.assertFalse((self.root / "icon.svg").exists())
            else:
                self.assertEqual(self.evidence(*args)["sha256"], hashlib.sha256(svg).hexdigest())
                self.assertEqual((self.root / "icon.svg").read_bytes(), svg)

    @unittest.skipUnless(shutil.which("figcraft-cli"), "optional FigCraft engine not installed")
    def test_native_file_context_and_scaled_export_with_official_cli(self):
        script = self.root / "create.json"
        sample = self.root / "generated screen.figcraft"
        script.write_text(json.dumps([{"command": "node.create", "params": {
            "type": "frame", "name": "Sample", "width": 64, "height": 98,
            "props": {"fill": "#EE3355"},
        }}]))
        result = subprocess.run(
            ["figcraft-cli", "run", str(script), "--out", str(sample),
             "--automation-read-root", str(self.root), "--automation-write-root", str(self.root)],
            cwd=self.root, capture_output=True, text=True, check=True,
        )
        self.file = sample
        node = str(json.loads(result.stdout)["result"]["id"])
        pin = self.call("inspect", "--document-id", "sample", "--node", node)["design_pin"]
        scope = ["--node", node, "--parent", node, "--version", pin["version"]]
        context = self.call("context", *scope, "--out", str(self.root / "context.json"))
        self.assertEqual(context["layers"], 1)
        self.assertFalse(context["missing_fonts"])
        png = self.root / "sample.png"
        self.call("export", *scope, "--out", str(png), "--scale", "3")
        self.assertEqual(struct.unpack(">II", png.read_bytes()[16:24]), (192, 294))
        self.assertEqual(figcraft.digest(sample), pin["version"])
