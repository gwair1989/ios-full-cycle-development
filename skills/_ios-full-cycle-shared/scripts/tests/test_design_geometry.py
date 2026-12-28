#!/usr/bin/env python3

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[2]
CLI = SKILL_ROOT / "scripts" / "design_geometry.py"

BACKGROUND = (30, 30, 40)
CARD = (220, 90, 60)
BAR = (255, 255, 255)

# Point sizes, not retina pixels: the fixtures are written by a pure-Python PNG
# writer, and the cross-size behaviour under test does not care about the scale.
MOCK_SIZE = (393, 852)
RENDER_SIZE = (375, 667)  # a different aspect — another device class
SAME_ASPECT_RENDER_SIZE = (262, 568)  # 393:852 exactly, a pure scale change


def write_png(path: Path, width: int, height: int, pixel, alpha: bool = False) -> None:
    """Minimal stdlib PNG writer — fixtures, not a library."""
    channels = 4 if alpha else 3
    colour_type = 6 if alpha else 2
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter: none
        for x in range(width):
            values = pixel(x, y)
            raw.extend(values[:channels] if len(values) >= channels else tuple(values) + (255,))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + tag
            + payload
            + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        )

    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, colour_type, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )


def scaled_box(width: int, height: int, left: float, right: float, top: float, bottom: float):
    """A card occupying the same relative area at any canvas size.

    This is a *proportional* layout — what a fixed canvas produces. Every early
    fixture in this file was built this way, which is why the suite could not
    see that the grid diff fails on a correctly adapted screen: it was only ever
    shown the defect, never the fix. Use `native_rows` for the other side.
    """

    def pixel(x: int, y: int):
        inside = left * width < x < right * width and top * height < y < bottom * height
        return CARD if inside else BACKGROUND

    return pixel


def native_rows(width: int, height: int, count: int, inset: int = 16, top: int = 120,
                gap: int = 12, row_height: int = 60):
    """Rows whose metrics stay fixed in points as the canvas changes.

    How a native layout actually adapts: insets, gaps and row heights do not
    scale, so content lands somewhere other than where a stretched mock puts it,
    and fewer rows fit on a shorter screen. A grid diff cannot tell this apart
    from broken scaling — which is the whole point of these fixtures.
    """

    def pixel(x: int, y: int):
        if not (inset < x < width - inset):
            return BACKGROUND
        for index in range(count):
            start = top + index * (row_height + gap)
            if start < y < start + row_height:
                return CARD
        return BACKGROUND

    return pixel


def run(*args: str) -> subprocess.CompletedProcess:
    # Synthetic rectangles do not need the Swift runtime. The OCR smoke
    # test explicitly opts in, text matching has its own deterministic suite.
    if "--ocr" not in args:
        args = (*args, "--ocr", "off")
    return subprocess.run(
        [sys.executable, str(CLI), *args], text=True, capture_output=True, check=False
    )


@unittest.skipUnless(shutil.which("sips"), "sips is macOS-only; the script requires it")
class ScreenshotDiffTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

        self.mock = self.root / "mock.png"
        write_png(self.mock, *MOCK_SIZE, pixel=scaled_box(*MOCK_SIZE, 0.13, 0.87, 0.23, 0.74))

        self.render = self.root / "render.png"
        write_png(self.render, *RENDER_SIZE, pixel=scaled_box(*RENDER_SIZE, 0.13, 0.87, 0.23, 0.74))

    def compare(self, render: Path, *extra: str) -> subprocess.CompletedProcess:
        return run("compare", "--render", str(render), "--mock", str(self.mock), *extra)

    def verdict(self, render: Path, *extra: str) -> dict:
        result = self.compare(render, "--format", "json", *extra)
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return json.loads(result.stdout)[0]

    def render_with(self, name: str, pixel) -> Path:
        path = self.root / name
        write_png(path, *RENDER_SIZE, pixel=pixel)
        return path


class TestCrossSizeComparison(ScreenshotDiffTestCase):
    def test_same_layout_at_a_different_size_and_aspect_passes(self) -> None:
        result = self.compare(self.render)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SCREENSHOT_DIFF_CLEAN", result.stdout)
        self.assertIn("PASS", result.stdout)

    def test_identical_sizes_also_work(self) -> None:
        same = self.root / "same.png"
        write_png(same, *MOCK_SIZE, pixel=scaled_box(*MOCK_SIZE, 0.13, 0.87, 0.23, 0.74))

        self.assertTrue(self.verdict(same)["pass"])

    def test_every_run_states_what_it_cannot_see(self) -> None:
        result = self.compare(self.render)

        self.assertIn("Blind to:", result.stdout)
        self.assertIn("typeface", result.stdout)
        self.assertIn("one PASS per screen", result.stdout)


class TestDefectDetection(ScreenshotDiffTestCase):
    def test_pillarbox_is_detected(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.22, 0.78, 0.23, 0.74)
        render = self.render_with(
            "pillarbox.png",
            lambda x, y: BAR if (x < width * 0.09 or x > width * 0.91) else inner(x, y),
        )

        verdict = self.verdict(render)

        self.assertTrue(verdict["pillarbox"])
        self.assertFalse(verdict["pass"])

    def test_letterbox_is_detected(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.13, 0.87, 0.30, 0.67)
        render = self.render_with(
            "letterbox.png",
            lambda x, y: BAR if (y < height * 0.09 or y > height * 0.91) else inner(x, y),
        )

        verdict = self.verdict(render)

        self.assertTrue(verdict["letterbox"])
        self.assertFalse(verdict["pass"])

    def test_background_not_reaching_the_edges_is_detected(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.13, 0.87, 0.23, 0.74)
        render = self.render_with(
            "inset-bg.png",
            lambda x, y: (250, 250, 250)
            if (x < width * 0.04 or x > width * 0.96 or y < height * 0.02 or y > height * 0.98)
            else inner(x, y),
        )

        verdict = self.verdict(render)

        self.assertFalse(verdict["bg_reaches_edges"])
        self.assertFalse(verdict["pass"])

    def clipped_mock(self) -> None:
        """The mock carries a bottom bar the render loses off the bottom edge."""
        mock_width, mock_height = MOCK_SIZE
        base_mock = scaled_box(*MOCK_SIZE, 0.13, 0.87, 0.23, 0.74)
        write_png(
            self.mock,
            mock_width,
            mock_height,
            lambda x, y: CARD
            if (0.08 * mock_width < x < 0.92 * mock_width and 0.86 * mock_height < y < 0.95 * mock_height)
            else base_mock(x, y),
        )

    def test_content_clipped_at_the_bottom_is_detected_at_the_same_aspect(self) -> None:
        self.clipped_mock()
        render = self.root / "same-aspect.png"
        write_png(
            render,
            *SAME_ASPECT_RENDER_SIZE,
            pixel=scaled_box(*SAME_ASPECT_RENDER_SIZE, 0.13, 0.87, 0.23, 0.74),
        )

        verdict = self.verdict(render)

        self.assertTrue(verdict["grid_comparable"])
        self.assertGreater(verdict["bottom_area_diff_cells"], 0)
        self.assertFalse(verdict["pass"])

    def test_lost_footer_fails_even_when_grid_is_diagnostic(self) -> None:
        self.clipped_mock()

        verdict = self.verdict(self.render)

        self.assertFalse(verdict["grid_comparable"])
        self.assertFalse(verdict["pass"])
        self.assertIn("footer", verdict["visibility_issues"][0])

    def test_moved_footer_survives_but_clipped_fragment_fails(self) -> None:
        self.clipped_mock()
        body = scaled_box(*RENDER_SIZE, 0.13, 0.87, 0.12, 0.55)
        def with_bar(start, end):
            footer = scaled_box(*RENDER_SIZE, 0.1, 0.9, start, end)
            return lambda x, y: body(x, y) if y < RENDER_SIZE[1] * 0.6 else footer(x, y)
        render = self.render_with("adapted.png", with_bar(0.64, 0.75))
        fragment = self.render_with("fragment.png", with_bar(0.97, 1))
        flags = ("--render-scale", "1", "--mock-scale", "1")
        self.assertTrue(self.verdict(render, *flags)["pass"])
        self.assertFalse(self.verdict(fragment, *flags)["pass"])

    def test_new_nontext_edge_contact_fails_even_without_ocr_or_frames(self) -> None:
        for side, box in (("left", (-0.1, 0.8, 0.3, 0.5)), ("right", (0.2, 1.1, 0.3, 0.5)),
                          ("top", (0.2, 0.8, -0.1, 0.5)), ("bottom", (0.2, 0.8, 0.4, 1.1))):
            with self.subTest(side=side):
                render = self.render_with(side + ".png", scaled_box(*RENDER_SIZE, *box))
                verdict = self.verdict(render)
                self.assertFalse(verdict["pass"])
                self.assertIn(side + " edge", verdict["visibility_issues"][0])
                self.assertFalse(verdict["grid_comparable"])

    def test_a_mask_cutting_across_a_visible_item_is_not_a_screen_edge(self) -> None:
        render = self.render_with("item.png", scaled_box(*RENDER_SIZE, 0.25, 0.75, 0.04, 0.5))
        self.assertTrue(self.verdict(render, "--ignore-top", "6%")["pass"])

    def test_element_clipped_by_parent_reports_side_and_points(self) -> None:
        path = self.root / "elements.json"
        path.write_text(json.dumps([{"id": "icon", "frame": [40, 48, 60, 44],
                                     "clip": [40, 48, 60, 32]}]), encoding="utf-8")
        result = self.compare(self.mock, "--render-scale", "1", "--mock-scale", "1",
                              "--elements", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("icon clipped bottom 12pt", result.stdout)
        self.assertIn("SCREENSHOT_DIFF_DIRTY", result.stdout)

    def test_failure_output_names_the_reasons(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.22, 0.78, 0.23, 0.74)
        render = self.render_with(
            "pillarbox.png",
            lambda x, y: BAR if (x < width * 0.09 or x > width * 0.91) else inner(x, y),
        )

        result = self.compare(render)

        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL", result.stdout)
        self.assertIn("pillarbox", result.stdout)
        self.assertIn("SCREENSHOT_DIFF_DIRTY", result.stdout)


class TestAspectAwareness(ScreenshotDiffTestCase):
    """The grid diff compares absolute positions after the mock is stretched to
    the render's size. Across device classes a correct native layout does not
    match that stretch, so the grid must report and not gate."""

    def setUp(self) -> None:
        super().setUp()
        write_png(self.mock, *MOCK_SIZE, pixel=native_rows(*MOCK_SIZE, count=8))

    def native_render(self, size, count: int) -> Path:
        path = self.root / "native-{}x{}.png".format(*size)
        write_png(path, *size, pixel=native_rows(*size, count=count))
        return path

    def test_a_correctly_adapted_layout_passes_across_aspects(self) -> None:
        # Same insets, gaps and row heights in points; one row fewer fits.
        verdict = self.verdict(self.native_render(RENDER_SIZE, count=7))

        self.assertFalse(verdict["grid_comparable"])
        self.assertGreater(verdict["grid_bad_ratio"], 0.05)
        self.assertTrue(verdict["pass"], verdict)

    def test_the_ungated_grid_is_still_reported(self) -> None:
        render = self.native_render(RENDER_SIZE, count=7)
        result = self.compare(render)

        self.assertIn("not gated", result.stdout)
        self.assertIn("aspect", result.stdout)

    def test_a_pass_across_aspects_still_requires_review(self) -> None:
        result = self.compare(self.native_render(RENDER_SIZE, count=7))

        self.assertIn("check content clipping by eye", result.stdout)

    def test_larger_device_near_identical_aspect_keeps_native_metrics(self) -> None:
        render = self.native_render((430, 932), count=8)
        for flags in ((), ("--render-scale", "1", "--mock-scale", "1")):
            verdict = self.verdict(render, *flags)
            self.assertEqual(verdict["mode"], "adaptive")
            self.assertGreater(verdict["grid_bad_ratio"], 0.05)
            self.assertTrue(verdict["review_required"])
            self.assertTrue(verdict["pass"])

    def test_a_fixed_canvas_still_fails_across_aspects(self) -> None:
        width, height = RENDER_SIZE
        squeezed = native_rows(width, height, count=8, inset=44, top=70, gap=9, row_height=47)
        render = self.render_with(
            "fixed-canvas.png",
            lambda x, y: BAR if (x < 44 or x > width - 45) else squeezed(x, y),
        )

        verdict = self.verdict(render)

        self.assertTrue(verdict["pillarbox"])
        self.assertFalse(verdict["pass"])

    def test_band_widths_appear_in_the_failure_line(self) -> None:
        width, height = RENDER_SIZE
        squeezed = native_rows(width, height, count=8, inset=44, top=70, gap=9, row_height=47)
        render = self.render_with(
            "fixed-canvas.png",
            lambda x, y: BAR if (x < 44 or x > width - 45) else squeezed(x, y),
        )

        result = self.compare(render)

        self.assertIn("left band", result.stdout)
        self.assertIn("px", result.stdout)

    def test_the_grid_still_gates_when_the_aspect_matches(self) -> None:
        # A pure scale change: the mock's stretch is faithful, so a layout that
        # does not match it is a real defect.
        render = self.native_render(SAME_ASPECT_RENDER_SIZE, count=4)

        verdict = self.verdict(render)

        self.assertTrue(verdict["grid_comparable"])
        self.assertFalse(verdict["pass"])

    def test_a_matching_layout_at_the_same_aspect_passes(self) -> None:
        width, height = SAME_ASPECT_RENDER_SIZE
        scale = width / float(MOCK_SIZE[0])
        render = self.root / "scaled.png"
        write_png(
            render,
            width,
            height,
            pixel=native_rows(
                width,
                height,
                count=8,
                inset=int(16 * scale),
                top=int(120 * scale),
                gap=int(12 * scale),
                row_height=int(60 * scale),
            ),
        )

        verdict = self.verdict(render)

        self.assertTrue(verdict["grid_comparable"])
        self.assertTrue(verdict["pass"], verdict)

    def test_tolerance_can_force_the_grid_to_gate(self) -> None:
        render = self.native_render(RENDER_SIZE, count=7)

        verdict = self.verdict(render, "--aspect-tolerance", "1.0")

        self.assertTrue(verdict["grid_comparable"])
        self.assertFalse(verdict["pass"])


class TestIgnoreBands(ScreenshotDiffTestCase):
    def status_bar_render(self) -> Path:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.13, 0.87, 0.23, 0.74)
        return self.render_with(
            "statusbar.png",
            lambda x, y: (0, 0, 0) if y < height * 0.05 else inner(x, y),
        )

    def test_a_band_present_only_in_the_render_fails_by_default(self) -> None:
        self.assertFalse(self.verdict(self.status_bar_render())["pass"])

    def test_ignoring_that_band_clears_it(self) -> None:
        verdict = self.verdict(self.status_bar_render(), "--ignore-top", "6%")

        self.assertTrue(verdict["pass"], verdict)

    def test_pixels_and_percentages_are_both_accepted(self) -> None:
        render = self.status_bar_render()
        by_percent = self.verdict(render, "--ignore-top", "6%")
        by_pixels = self.verdict(render, "--ignore-top", "80")

        self.assertEqual(by_percent["pass"], by_pixels["pass"])

    def test_ignoring_everything_is_an_error(self) -> None:
        result = self.compare(self.render, "--ignore-top", "60%", "--ignore-bottom", "60%")

        self.assertEqual(result.returncode, 2)
        self.assertIn("nothing to compare", result.stderr)


class TestReportingAndPlumbing(ScreenshotDiffTestCase):
    @unittest.skipUnless(shutil.which("xcrun"), "local Vision runtime requires Xcode")
    def test_swift_ocr_bridge_on_synthetic_input(self) -> None:
        verdict = self.verdict(self.mock, "--ocr", "required")
        self.assertEqual(verdict["text_status"], "no-reference-text")
        self.assertTrue(verdict["review_required"])

    def test_incomplete_scales_are_a_usage_error(self) -> None:
        result = self.compare(self.render, "--render-scale", "3")
        self.assertEqual(result.returncode, 2)
        self.assertIn("mock_scale", result.stderr)

    def test_out_writes_the_full_report_and_stdout_stays_short(self) -> None:
        out = self.root / "reports" / "diff.json"
        result = self.compare(self.render, "--out", str(out))

        self.assertTrue(out.is_file())
        payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertIn("checks", payload[0])
        self.assertIn("edge_bands", payload[0]["checks"])
        self.assertNotIn("edge_bands", result.stdout)

    def test_the_grid_map_shows_where_the_cells_differ(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.22, 0.78, 0.23, 0.74)
        render = self.render_with(
            "pillarbox.png",
            lambda x, y: BAR if (x < width * 0.09 or x > width * 0.91) else inner(x, y),
        )

        result = self.compare(render, "--grid-map")

        self.assertIn("(. match, # differs)", result.stdout)
        self.assertIn("#", result.stdout)

    def test_the_map_is_always_in_the_full_report(self) -> None:
        out = self.root / "diff.json"
        self.compare(self.render, "--out", str(out))
        payload = json.loads(out.read_text(encoding="utf-8"))

        grid = payload[0]["checks"]["grid"]
        self.assertEqual(len(grid["map"]), grid["rows"])
        self.assertEqual(len(grid["map"][0]), grid["cols"])

    def test_the_markers_are_documented_in_help(self) -> None:
        result = run("compare", "--help")

        self.assertIn("SCREENSHOT_DIFF_CLEAN", result.stdout)
        self.assertIn("aspect-tolerance", result.stdout)

    def test_json_format_prints_verdicts_only(self) -> None:
        result = self.compare(self.render, "--format", "json")
        payload = json.loads(result.stdout)

        self.assertEqual(len(payload), 1)
        self.assertIn("pass", payload[0])
        self.assertNotIn("checks", payload[0])

    def test_alpha_input_is_flagged(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.13, 0.87, 0.23, 0.74)
        render = self.root / "alpha.png"
        write_png(render, width, height, lambda x, y: inner(x, y) + (255,), alpha=True)

        result = self.compare(render)

        self.assertIn("alpha channel", result.stderr)

    def test_missing_input_is_a_usage_error(self) -> None:
        result = self.compare(self.root / "absent.png")

        self.assertEqual(result.returncode, 2)
        self.assertIn("render not found", result.stderr)

    def test_non_png_input_is_a_usage_error(self) -> None:
        broken = self.root / "broken.png"
        broken.write_bytes(b"not a png at all")

        result = self.compare(broken)

        self.assertEqual(result.returncode, 2)
        self.assertIn("not a PNG", result.stderr)

    def test_bad_grid_is_a_usage_error(self) -> None:
        result = self.compare(self.render, "--grid", "12")

        self.assertEqual(result.returncode, 2)
        self.assertIn("COLSxROWS", result.stderr)


class TestBatch(ScreenshotDiffTestCase):
    def test_batch_scales_and_required_visibility_are_per_row(self) -> None:
        item = {"mock": self.mock.name, "render": self.mock.name, "mock_scale": 1}
        plan = self.root / "plan.json"
        plan.write_text(json.dumps([
            dict(item, label="A", render_scale=1),
            dict(item, label="B", render_scale=2, elements=[{"id": "label", "frame": None}]),
        ]), encoding="utf-8")
        result = run("batch", "--plan", str(plan), "--relative-to-plan", "--format", "json")
        self.assertEqual(result.returncode, 1, result.stderr)
        reference, adaptive = json.loads(result.stdout)
        self.assertTrue(reference["pass"])
        self.assertTrue(reference["grid_comparable"])
        self.assertFalse(adaptive["grid_comparable"])
        self.assertEqual(adaptive["visibility_issues"], ["label missing"])
        self.assertEqual(adaptive["text_status"], "off")

    def test_plan_cannot_silently_downgrade_required_ocr(self) -> None:
        plan = self.root / "plan.json"
        plan.write_text(json.dumps([{"render": "a", "mock": "b", "ocr": "off"}]))
        result = run("batch", "--plan", str(plan), "--ocr", "required")
        self.assertEqual(result.returncode, 2)
        self.assertIn("conflicting OCR", result.stderr)

    def test_batch_runs_every_pair_and_fails_if_any_pair_fails(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.22, 0.78, 0.23, 0.74)
        broken = self.render_with(
            "broken.png",
            lambda x, y: BAR if (x < width * 0.09 or x > width * 0.91) else inner(x, y),
        )

        plan = self.root / "plan.json"
        plan.write_text(
            json.dumps(
                [
                    {"label": "Onboarding/iPhone 15", "render": self.render.name, "mock": self.mock.name},
                    {"label": "Onboarding/iPhone SE", "render": broken.name, "mock": self.mock.name},
                ]
            ),
            encoding="utf-8",
        )

        result = run("batch", "--plan", str(plan), "--relative-to-plan")

        self.assertEqual(result.returncode, 1)
        self.assertIn("PASS  Onboarding/iPhone 15", result.stdout)
        self.assertIn("FAIL  Onboarding/iPhone SE", result.stdout)
        self.assertIn("2 pairs, 1 failed", result.stdout)

    def test_plan_entry_without_paths_is_a_usage_error(self) -> None:
        plan = self.root / "plan.json"
        plan.write_text(json.dumps([{"label": "no paths"}]), encoding="utf-8")

        result = run("batch", "--plan", str(plan), "--relative-to-plan")

        self.assertEqual(result.returncode, 2)
        self.assertIn("needs `render` and `mock`", result.stderr)

    def test_per_entry_ignore_bands_override_the_defaults(self) -> None:
        width, height = RENDER_SIZE
        inner = scaled_box(width, height, 0.13, 0.87, 0.23, 0.74)
        with_bar = self.render_with(
            "statusbar.png", lambda x, y: (0, 0, 0) if y < height * 0.05 else inner(x, y)
        )

        plan = self.root / "plan.json"
        plan.write_text(
            json.dumps([{"label": "SE", "render": with_bar.name, "mock": self.mock.name, "ignore_top": "6%"}]),
            encoding="utf-8",
        )

        result = run("batch", "--plan", str(plan), "--relative-to-plan")

        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
