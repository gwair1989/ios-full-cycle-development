"""Synthetic visibility cases. No simulator, design service or OCR runtime needed."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from design_visibility import DiffError, element_visibility, layout_sizes, recognize, text_visibility


class TestLayoutSizes(unittest.TestCase):
    def test_near_equal_aspects_at_different_point_sizes_are_adaptive(self):
        for scales in ((3, 1), (None, None)):
            layout = layout_sizes((1320, 2868), (402, 874), *scales, True)
            self.assertFalse(layout["grid_comparable"])
        self.assertEqual(layout["source"], "inferred")
        self.assertFalse(layout_sizes((390, 844), (393, 852), None, None, True)["grid_comparable"])

    def test_explicit_scales_override_a_plausible_pixel_ratio(self):
        self.assertFalse(layout_sizes((900, 1800), (600, 1200), 2, 2, True, 1)["grid_comparable"])
        layout = layout_sizes((900, 1800), (600, 1200), 3, 2, True, 0.02)
        self.assertTrue(layout["grid_comparable"])
        self.assertEqual(layout["render_pt"], [300, 600])
        self.assertEqual(layout["render_pt"], layout["mock_pt"])

    def test_invalid_scale_fails_closed(self):
        for scale in (None, 0, -1, "3", True, float("inf"), float("nan")):
            with self.subTest(scale=scale), self.assertRaises(DiffError):
                layout_sizes((300, 700), (300, 700), scale, 1, True, 0.02)


class TestElements(unittest.TestCase):
    layout = {"render_pt": [320, 600]}

    def check(self, **kwargs):
        return element_visibility([{"id": "badge", **kwargs}], self.layout)["issues"]

    def test_required_frame_intersects_viewport_and_clipping_ancestor(self):
        issues = self.check(frame=[-5, 90, 330, 80], clip=[0, 95, 320, 60])
        self.assertEqual(issues, [{"id": "badge", "reason": "clipped",
                                   "overflow_pt": {"left": 5, "top": 5, "right": 5, "bottom": 15}}])
        self.assertEqual(self.check(frame=[10, 580, 300, 44])[0]["overflow_pt"], {"bottom": 24})

    def test_absent_hidden_and_partially_visible_are_distinct(self):
        self.assertEqual(self.check(frame=None)[0]["reason"], "missing")
        self.assertEqual(self.check(frame=[0, 0, 0, 4])[0]["reason"], "hidden")
        self.assertEqual(self.check(frame=[0, 0, 50, 10], clip=[0, 20, 50, 50])[0]["reason"], "hidden")
        self.assertEqual(self.check(frame=[0, 0, 320, 600]), [])

    def test_adaptive_insets_and_minimum_size_use_points(self):
        insets = {"left": 16, "right": 16, "bottom": 20}
        self.assertEqual(self.check(frame=[15, 536, 288, 44], min_size=[44, 44], insets=insets), [])
        issues = self.check(frame=[24, 548, 280, 32], min_size=[44, 44], insets=insets)
        self.assertEqual([item["reason"] for item in issues], ["undersized", "inset"])
        self.assertEqual(issues[-1]["side"], "left")

    def test_malformed_measurements_are_not_passes(self):
        frame = {"id": "hero", "frame": [10, 110, 260, 270]}
        for elements in ([], {}, [frame, frame], [{"id": "hero"}], [{**frame, "clip": [0]}],
                         [{**frame, "frame": [0, 0, 10, -1]}], [{**frame, "min_size": [1]}],
                         [{**frame, "insets": {"edge": 0}}]):
            with self.subTest(elements=elements), self.assertRaises(DiffError):
                element_visibility(elements, self.layout)
        with self.assertRaises(DiffError):
            element_visibility([frame], {"source": "inferred"})


def line(text, y=0.25, confidence=1):
    return {"text": text, "confidence": confidence, "rect": [0.1, y, 0.5, 0.05]}


def compare(render, reference, mode="auto"):
    return text_visibility(render, reference, (300, 600), 0.07, 0.96, mode)


class TestText(unittest.TestCase):
    def test_reflow_case_hyphenation_new_order_and_ocr_noise(self):
        reference = [line("Подтвердите"), line("Your new pre-"), line("ferences"), line("Settings")]
        render = [line("SETTINGS"), line("Подтвердите"), line("Your"), line("new preferenees")]
        self.assertEqual(compare(render, reference)["issues"], [])

    def test_repeated_label_requires_both_occurrences(self):
        report = compare([line("Diary")], [line("Diary"), line("Diary", 0.5)])
        self.assertEqual(len(report["issues"]), 1)
        self.assertEqual(report["issues"][0]["mock_rect_px"], [30, 300, 150, 30])
        self.assertNotIn("Diary", json.dumps(report))

    def test_missing_and_partially_clipped_text(self):
        reference = [line("Continue without account")]
        self.assertEqual(compare([], reference)["issues"][0]["reason"], "missing")
        self.assertEqual(compare([line("Continue with…")], reference)["issues"][0]["reason"], "partial")

    def test_ellipsis_exposes_a_short_truncated_suffix(self):
        self.assertTrue(compare([line("Contin…")], [line("Continue")])["issues"])
        self.assertEqual(compare([line("Contin…")], [line("Contin…")])["issues"], [])

    def test_ignore_masked_chrome_but_keep_straddling_render_label(self):
        reference = [line("Clock", 0.01), line("Done", 0.8), line("unreliable", confidence=0.3)]
        report = compare([line("Done", 0.95)], reference)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["reference_lines"], 1)
        self.assertTrue(compare([line("Done", 0.97)], reference)["issues"])

    def test_no_coverage_is_reported_separately(self):
        self.assertEqual(compare([], [])["status"], "no-reference-text")
        self.assertEqual(compare(None, [], "off")["status"], "off")
        self.assertEqual(compare(None, [])["status"], "unavailable")
        with self.assertRaises(DiffError):
            compare(None, [], "required")

    @patch("design_visibility.subprocess.run")
    def test_local_ocr_deduplicates_inputs_and_handles_failure(self, command):
        a, b = Path("same.png"), Path("other.png")
        command.return_value.stdout = b'[[],null]'
        self.assertEqual(recognize([a, b, a]), {a: [], b: None})
        command.assert_called_once()
        self.assertEqual(command.call_args.args[0][-2:], [str(a.absolute()), str(b.absolute())])
        command.side_effect = FileNotFoundError
        self.assertEqual(recognize([a]), {a: None})


if __name__ == "__main__":
    unittest.main()
