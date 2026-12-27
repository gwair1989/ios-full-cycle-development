"""Test the standalone comparator separately from the project's routine preflight."""
import copy
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib


ASSETS = Path(__file__).resolve().parents[2] / "assets"
CLI = ASSETS.parent / "scripts/visual_regression.py"


def fixture(path, width=32, height=60, card=12, clock=False, background=240):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    lines = bytearray()
    for y in range(height):
        lines.append(0)
        for x in range(width):
            value = 20 if 8 <= x < 24 and card <= y < card + 10 else background
            if clock and (x, y) == (2, 1):
                value = 0
            lines.extend([value] * 3)
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(bytes.fromhex("89504e470d0a1a0a") + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(lines)) + chunk(b"IEND", b""))


class RegressionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="visual regression ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = self.root / "pairs.json"
        self.out = self.root / "report.json"
        self.pairs = json.loads((ASSETS / "visual-regression.example.json").read_text())
        self.pair = self.pairs[0]
        self.before = self.root / self.pair["before"]["file"]
        self.after = self.root / self.pair["after"]["file"]
        fixture(self.before)
        fixture(self.after)

    def cli(self, code, *extra):
        self.plan.write_text(json.dumps(self.pairs))
        args = [sys.executable, str(CLI), "--plan", str(self.plan), *extra]
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def report(self, code, *extra):
        self.cli(code, "--out", str(self.out), *extra)
        return json.loads(self.out.read_text())["pairs"]

    def test_off_never_reads_captures_or_writes_report(self):
        self.before.unlink()
        self.assertIn("VISUAL_REGRESSION_OFF", self.cli(0, "--mode", "off", "--out", str(self.out)))
        self.assertFalse(self.out.exists())

    def test_mismatched_conditions_and_missing_fields(self):
        for key in ("ios", "device", "locale", "orientation", "state", "screen", "content_size",
                    "system_appearance", "app_appearance", "fixture"):
            with self.subTest(key=key):
                capture = self.pair["after"]
                original = capture[key]
                capture[key] = "different"
                self.assertIn(key, self.cli(2))
                capture[key] = original
        del self.pair["after"]["build"]
        self.assertIn("build", self.cli(2))

    def test_capture_method_and_duo_conditions(self):
        self.pair["after"]["capture_method"] = "preview"
        self.assertIn("capture_method", self.cli(2))
        for side in ("before", "after"):
            self.pair[side].update(device="iPhone Duo", capture_method="simctl")
        self.assertIn("display", self.cli(2))
        for side in ("before", "after"):
            self.pair[side].update(display="inner", posture="partially-open")
        self.pair["after"]["posture"] = "open"
        self.assertIn("posture", self.cli(2))
        self.pair["before"]["posture"] = "open"
        self.pair["before"]["display"] = "outer"
        self.assertIn("display", self.cli(2))
        self.pair["before"]["display"] = "inner"
        self.cli(0)

    def test_missing_or_reused_file_and_empty_plan(self):
        self.after.unlink()
        self.assertIn("UNVERIFIED", self.cli(2))
        self.after.symlink_to(self.before)
        self.assertIn("same file", self.cli(2))
        self.pairs.clear()
        self.assertIn("nonempty", self.cli(2))

    @unittest.skipUnless(shutil.which("sips"), "requires macOS sips")
    def test_exact_native_match_and_exclusive_report(self):
        row = self.report(0, "--mode", "strict")[0]
        self.assertEqual(row["status"], "match")
        self.assertEqual(row["changed_pixels"], 0)
        self.assertEqual(row["before_sha256"], row["after_sha256"])
        original = self.out.read_bytes()
        self.cli(2, "--out", str(self.out))
        self.assertEqual(self.out.read_bytes(), original)

    @unittest.skipUnless(shutil.which("sips"), "requires macOS sips")
    def test_move_and_clock_mask_preserve_input(self):
        initial = self.before.read_bytes()
        fixture(self.after, card=18, clock=True)
        self.pair["ignore"] = [{"x": 1, "y": 0, "width": 4, "height": 3, "reason": "clock"}]
        self.assertIn("VISUAL_REGRESSION_REVIEW", self.cli(0))
        row = self.report(1, "--mode", "strict")[0]
        self.assertEqual(row["status"], "review")
        self.assertEqual(row["bounds_xywh"], [8, 12, 16, 16])
        self.assertEqual(row["changed_pixels"], 192)
        self.assertEqual(row["ignored_pixels"], 12)
        self.assertEqual(row["new_uniform_rows"], 6)
        self.assertEqual(self.before.read_bytes(), initial)
        self.cli(2, "--out", str(self.before))
        self.assertEqual(self.before.read_bytes(), initial)

    @unittest.skipUnless(shutil.which("sips"), "requires macOS sips")
    def test_only_masked_pixels_differ(self):
        fixture(self.after, clock=True)
        self.assertIn("changed: 1 ", self.cli(1, "--mode", "strict"))
        self.pair["ignore"] = [{"x": 2, "y": 1, "width": 1, "height": 1, "reason": "clock"}]
        self.assertIn("VISUAL_REGRESSION_MATCH", self.cli(0, "--mode", "strict"))

    @unittest.skipUnless(shutil.which("sips"), "requires macOS sips")
    def test_full_mask_bad_geometry_and_invalid_png(self):
        rect = {"x": 0, "y": 0, "width": 32, "height": 60, "reason": "bad mask"}
        self.pair["ignore"] = [rect]
        self.assertIn("entire screenshot", self.cli(2))
        rect["x"] = -1
        self.assertIn("outside", self.cli(2))
        self.after.write_bytes(b"not a PNG")
        self.assertIn("not a PNG", self.cli(2))

    @unittest.skipUnless(shutil.which("sips"), "requires macOS sips")
    def test_dimension_mismatch_and_background_change_in_one_batch(self):
        fixture(self.after, width=33)
        dark = copy.deepcopy(self.pair)
        dark["id"] = "changed-background"
        dark["after"]["file"] = "dark.png"
        fixture(self.root / "dark.png", background=0)
        self.pairs.append(dark)
        first, second = self.report(2, "--mode", "strict")
        self.assertIn("dimensions", first["error"])
        self.assertEqual(second["bounds_xywh"], [0, 0, 32, 60])
        self.assertEqual(second["status"], "review")


if __name__ == "__main__":
    unittest.main()
