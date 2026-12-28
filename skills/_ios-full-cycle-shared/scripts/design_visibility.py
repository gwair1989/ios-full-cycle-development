"""Visibility evidence independent of the stretched design grid."""

from __future__ import annotations

import json
import math
import subprocess
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from typing import Iterable, Optional, Tuple


class DiffError(RuntimeError):
    """Invalid inputs or a failed required check."""


def number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def layout_sizes(render: Tuple[int, int], mock: Tuple[int, int], render_scale, mock_scale,
                 aspect_matches: bool, legacy_tolerance: float = 0) -> dict:
    """Point equality takes priority over any guess based on PNG dimensions."""
    if render_scale is None and mock_scale is None:
        # Legacy plans contain only pixels. Infer common @1x/@2x/@3x export
        # ratios, never a device model or absolute point sizes.
        # Even a 1% difference can be a different phone. By default allow
        # only pixel rounding on both axes. Honour wider legacy overrides.
        matches = any(
            all(abs(r - m * ratio) <= max((1 + ratio) / 2, m * ratio * legacy_tolerance)
                for r, m in zip(render, mock))
            for ratio in (1, 2, 3, 1/2, 1/3, 2/3, 3/2)
        )
        return {"source": "inferred", "grid_comparable": matches and aspect_matches}
    if not all(number(scale) and scale > 0 for scale in (render_scale, mock_scale)):
        raise DiffError("render_scale and mock_scale must both be positive finite pixels per point")
    rp = [n / render_scale for n in render]
    mp = [n / mock_scale for n in mock]
    # Allow half a raster pixel of rounding in each export.
    rounding = 0.5 / render_scale + 0.5 / mock_scale
    matches = all(abs(r - m) <= rounding for r, m in zip(rp, mp))
    return {"source": "explicit", "render_pt": rp, "mock_pt": mp,
            "render_scale": render_scale, "mock_scale": mock_scale,
            "grid_comparable": matches and aspect_matches}


def recognize(paths: Iterable[Path]) -> dict:
    """Run local OCR once per distinct PNG. None means unavailable, [] means no text."""
    script = Path(__file__).with_name("recognize_text.swift")
    unique = list(dict.fromkeys(paths))
    results = dict.fromkeys(unique)
    for start in range(0, len(unique), 48):
        group = unique[start:start + 48]
        try:
            proc = subprocess.run(
                ["xcrun", "swift", str(script), *(str(path.absolute()) for path in group)],
                capture_output=True, timeout=30 + 5 * len(group), check=True,
            )
            rows = json.loads(proc.stdout)
            if isinstance(rows, list) and len(rows) == len(group):
                results.update(zip(group, rows))
        except (OSError, subprocess.SubprocessError, ValueError):
            # Never echo the helper's stdout or stderr. It may contain private text.
            continue
    return results


def visible_lines(lines, top, bottom, *, reference):
    for line in lines:
        _, y, _, h = line["rect"]
        # A moved label can straddle a mask on a compact device. Count any
        # visible part on the render, but never expect text from masked chrome.
        if reference and (not top <= y + h / 2 < bottom or line["confidence"] < 0.7):
            continue
        if not reference and (y + h <= top or y >= bottom):
            continue
        normalized = unicodedata.normalize("NFKC", line["text"]).casefold()
        text = "".join(c for c in normalized if c.isalnum())
        if text and (not reference or len(text) >= 3):
            yield text, line["rect"], normalized.rstrip().endswith("...")


def text_visibility(render_lines, mock_lines, mock_size, top, bottom, mode) -> dict:
    """Find absent text spans while allowing extra copy, reordering and reflow."""
    if mode == "off":
        return {"status": "off", "issues": []}
    if render_lines is None or mock_lines is None:
        if mode == "required":
            raise DiffError("required Apple Vision OCR unavailable for this pair (check xcrun swift)")
        return {"status": "unavailable", "issues": []}

    expected = list(visible_lines(mock_lines, top, bottom, reference=True))
    observed = list(visible_lines(render_lines, top, bottom, reference=False))
    actual = "".join(s for s, _, _ in observed)
    ellipses = [s for s, _, clipped in observed if clipped and len(s) >= 3]
    # Reserve each exact occurrence only once. Prefer complete long labels over
    # substrings also found in a shorter title. Ignore line breaks in either PNG.
    unmatched = []
    for text, rect, _ in sorted(expected, key=lambda item: -len(item[0])):
        if text in actual:
            actual = actual.replace(text, "\0", 1)
        else:
            unmatched.append((text, rect))

    issues = []
    # Match the remaining spans in reading order. A single OCR typo or an
    # inserted icon should not turn into a missing paragraph.
    unmatched.sort(key=lambda item: (item[1][1], item[1][0]))
    remaining = "".join(text for text, _ in unmatched)
    matched = bytearray(len(remaining))
    for a, _, size in SequenceMatcher(None, remaining, actual, autojunk=False).get_matching_blocks():
        matched[a:a + size] = b"\1" * size
    start = 0
    for text, rect in unmatched:
        end = start + len(text)
        covered = matched[start:end]
        missing = len(text) - sum(covered)
        truncated = any(text.startswith(prefix) and len(prefix) < len(text) for prefix in ellipses)
        if truncated or missing >= max(2, len(text) * 0.4) or b"\0" * 4 in covered:
            issues.append({
                "reason": "missing" if missing == len(text) else "partial",
                "mock_rect_px": [round(v * n) for v, n in zip(rect, mock_size * 2)],
                "unmatched_chars": missing,
            })
        start = end
    return {"status": "checked" if expected else "no-reference-text",
            "reference_lines": len(expected), "issues": issues}


SIDES = ("left", "top", "right", "bottom")


def bounds(rect, key):
    if not (isinstance(rect, list) and len(rect) == 4 and all(map(number, rect))
            and min(rect[2:]) >= 0):
        raise DiffError("{} must be [x, y, width, height] in screen points".format(key))
    x, y, width, height = rect
    return (x, y, x + width, y + height)


def element_visibility(elements: Optional[list], layout: dict) -> dict:
    """Check required, simultaneously visible frames against their real clip and viewport."""
    if elements is None:
        return {"status": "not-supplied", "issues": []}
    if not isinstance(elements, list) or not elements or "render_pt" not in layout:
        raise DiffError("elements require a non-empty list and explicit render_scale and mock_scale")
    width, height = layout["render_pt"]
    viewport = [0, 0, width, height]
    issues = []
    seen = set()
    for item in elements:
        name = item.get("id") if isinstance(item, dict) else None
        if not isinstance(name, str) or not name.strip() or name in seen or "frame" not in item:
            raise DiffError("each element needs a unique string id and a frame (null if absent)")
        seen.add(name)
        cl, ct, cr, cb = bounds(item.get("clip", viewport), "clip")
        insets = item.get("insets", {})
        if not isinstance(insets, dict) or not all(
            side in SIDES and number(n) for side, n in insets.items()
        ):
            raise DiffError("insets must map left/top/right/bottom to expected point distances")
        minimum = item.get("min_size", [0, 0])
        if not (isinstance(minimum, list) and len(minimum) == 2
                and all(number(n) and n >= 0 for n in minimum)):
            raise DiffError("min_size must be [width, height] in points")
        if item["frame"] is None:
            issues.append({"id": name, "reason": "missing"})
            continue
        left, top, right, bottom = bounds(item["frame"], "frame")
        cl, ct, cr, cb = max(cl, 0), max(ct, 0), min(cr, width), min(cb, height)
        overflow = (cl - left, ct - top, right - cr, bottom - cb)
        if min(right, cr) <= max(left, cl) or min(bottom, cb) <= max(top, ct):
            issues.append({"id": name, "reason": "hidden"})
        elif max(overflow) > 0.5:
            issues.append({"id": name, "reason": "clipped", "overflow_pt": {
                side: round(n, 2) for side, n in zip(SIDES, overflow) if n > 0.5
            }})
        if any(n < limit - 0.5 for n, limit in zip(item["frame"][2:], minimum)):
            issues.append({"id": name, "reason": "undersized", "size_pt": item["frame"][2:]})
        for side, n in zip(SIDES, (left, top, width - right, height - bottom)):
            if side in insets and abs(n - insets[side]) > 1:
                issues.append({"id": name, "reason": "inset", "side": side,
                               "actual_pt": round(n, 2), "expected_pt": insets[side]})
    return {"status": "checked", "measurements": elements, "issues": issues}
