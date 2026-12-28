#!/usr/bin/env python3
"""Compare a native screenshot to a design at reference or adaptive sizes.

The normalized grid measures structural drift at the same logical size. At
other sizes check edges, visible content and supplied layout measurements
independently of the grid. A flag directs visual review. A pass covers only
the checks listed in the report. See references/design-geometry.md.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from design_visibility import DiffError, element_visibility, layout_sizes, recognize, text_visibility


SRGB_PROFILE = "/System/Library/ColorSync/Profiles/sRGB Profile.icc"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
ALPHA_COLOR_TYPES = {4, 6}

# What a "same colour" and a "real difference" mean, in 0-255 max-channel
# distance. Defaults are tuned to pass an sRGB/Display-P3 round trip (~10-15 on
# saturated colours) while still catching a structural break.
DEFAULT_BAND_TOLERANCE = 10
DEFAULT_BAND_MISMATCH = 30
DEFAULT_MIN_BAND_PX = 8
DEFAULT_CORNER_THRESHOLD = 30
DEFAULT_CELL_THRESHOLD = 25
DEFAULT_BAD_RATIO = 0.05
DEFAULT_GRID = (12, 24)
DEFAULT_SAMPLE_STEP = 3
LINE_SAMPLES = 48
# Beyond this relative difference in aspect ratio the grid stops being able to
# separate a correctly adapted layout from a badly scaled one. 2% keeps the
# ordinary retina-scale mismatch comparable and drops device-class changes.
DEFAULT_ASPECT_TOLERANCE = 0.02

BLIND_TO = (
    "typeface, weight and letter spacing",
    "a colour difference below the cell threshold",
    "copy accuracy, short or unrecognized text and translations",
    "occlusion and clipping outside the measured regions and OCR evidence",
    "icon shape, and a mirrored or wrong glyph",
    "anything inside an ignored band",
)


EPILOG = """Exit codes: 0 every pair passed, 1 at least one failed, 2 usage error.
The last stdout line is SCREENSHOT_DIFF_CLEAN or SCREENSHOT_DIFF_DIRTY — those two values,
nothing else, safe to grep.

Supply both pixel scales to compare logical sizes. Only reference-size pairs gate on
the grid. Adaptive pairs still check edge bands, corners, a distinct footer, local
Vision text evidence and any measured element bounds. Inspect every flag, every adaptive
pair and at least one pass per screen. Missing text can also mean changed copy or state.

Use --grid-map to see where the cells differ, and --out to keep the full JSON report on disk.
"""


@dataclass
class Image:
    width: int
    height: int
    data: bytes
    offset: int
    stride: int
    bytes_per_pixel: int
    top_down: bool

    def pixel(self, x: int, y: int) -> Tuple[int, int, int]:
        row = y if self.top_down else self.height - 1 - y
        start = self.offset + row * self.stride + x * self.bytes_per_pixel
        return (self.data[start + 2], self.data[start + 1], self.data[start])


@dataclass
class Options:
    band_tolerance: int = DEFAULT_BAND_TOLERANCE
    band_mismatch: int = DEFAULT_BAND_MISMATCH
    min_band_px: int = DEFAULT_MIN_BAND_PX
    corner_threshold: int = DEFAULT_CORNER_THRESHOLD
    cell_threshold: int = DEFAULT_CELL_THRESHOLD
    bad_ratio: float = DEFAULT_BAD_RATIO
    grid: Tuple[int, int] = DEFAULT_GRID
    sample_step: int = DEFAULT_SAMPLE_STEP
    aspect_tolerance: float = DEFAULT_ASPECT_TOLERANCE
    ignore_top: str = "0"
    ignore_bottom: str = "0"
    render_scale: Optional[float] = None
    mock_scale: Optional[float] = None
    elements: Optional[list] = None
    ocr: str = "auto"
    match_profile: bool = True
    label: str = ""
    notes: List[str] = field(default_factory=list)


# --------------------------------------------------------------------------
# Input
# --------------------------------------------------------------------------


def png_header(path: Path) -> Tuple[int, int, int]:
    """(width, height, colour_type) straight out of IHDR."""
    with path.open("rb") as handle:
        head = handle.read(26)
    if len(head) < 26 or not head.startswith(PNG_MAGIC):
        raise DiffError("not a PNG: {}".format(path))
    width, height = struct.unpack_from(">II", head, 16)
    colour_type = head[25]
    return width, height, colour_type


def run_sips(args: Sequence[str]) -> None:
    result = subprocess.run(["sips", *args], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise DiffError("sips failed: {}".format(result.stderr.strip() or " ".join(args)))


def to_bmp(source: Path, out_dir: Path, size: Optional[Tuple[int, int]], match_profile: bool) -> Path:
    out = out_dir / (source.name + ".bmp")
    args: List[str] = []
    if match_profile and os.path.exists(SRGB_PROFILE):
        args += ["--matchTo", SRGB_PROFILE]
    if size is not None:
        # sips -z takes height then width.
        args += ["-z", str(size[1]), str(size[0])]
    args += ["-s", "format", "bmp", str(source), "--out", str(out)]
    run_sips(args)
    return out


def read_bmp(path: Path) -> Image:
    data = path.read_bytes()
    if len(data) < 54 or data[:2] != b"BM":
        raise DiffError("not a BMP: {}".format(path))
    offset = struct.unpack_from("<I", data, 10)[0]
    width, signed_height = struct.unpack_from("<ii", data, 18)
    bits = struct.unpack_from("<H", data, 28)[0]
    if bits not in (24, 32):
        raise DiffError("unsupported BMP depth {} in {}".format(bits, path))
    bytes_per_pixel = bits // 8
    # A negative height means the rows are stored top-down. Current macOS sips
    # writes exactly that; older ones write bottom-up. Both are valid BMP.
    top_down = signed_height < 0
    height = abs(signed_height)
    stride = (width * bytes_per_pixel + 3) & ~3
    if offset + stride * height > len(data):
        raise DiffError("truncated BMP: {}".format(path))
    return Image(width, height, data, offset, stride, bytes_per_pixel, top_down)


def parse_extent(value: str, total: int) -> int:
    """`120` → 120 px; `5%` → 5% of `total`."""
    text = value.strip()
    if not text:
        return 0
    try:
        if text.endswith("%"):
            return max(0, min(total, round(total * float(text[:-1]) / 100.0)))
        return max(0, min(total, int(round(float(text)))))
    except ValueError:
        raise DiffError("expected a number or a percentage, got {!r}".format(value))


def parse_grid(value: str) -> Tuple[int, int]:
    parts = value.lower().split("x")
    if len(parts) != 2:
        raise DiffError("--grid expects COLSxROWS, e.g. 12x24")
    try:
        cols, rows = int(parts[0]), int(parts[1])
    except ValueError:
        raise DiffError("--grid expects COLSxROWS, e.g. 12x24")
    if cols < 1 or rows < 1:
        raise DiffError("--grid needs positive dimensions")
    return cols, rows


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------


def distance(left: Tuple[int, int, int], right: Tuple[int, int, int]) -> int:
    return max(abs(left[0] - right[0]), abs(left[1] - right[1]), abs(left[2] - right[2]))


def uniform_line(
    image: Image, index: int, vertical: bool, top: int, bottom: int, tolerance: int
) -> Optional[Tuple[int, int, int]]:
    """The colour of a fully uniform column/row, or None.

    Sampled at a fixed count rather than a fixed stride: a band worth finding is
    uniform along its whole length, so extra samples buy nothing, while a fixed
    stride makes a tall retina screenshot pay per pixel.
    """
    span = (bottom - top) if vertical else image.width
    if span <= 0:
        return None
    step = max(1, span // min(LINE_SAMPLES, span))
    if vertical:
        colours = [image.pixel(index, y) for y in range(top, bottom, step)]
    else:
        colours = [image.pixel(x, index) for x in range(0, image.width, step)]
    if not colours:
        return None
    base = colours[0]
    return base if all(distance(colour, base) <= tolerance for colour in colours) else None


def edge_band(image: Image, side: str, top: int, bottom: int, tolerance: int) -> Tuple[int, Optional[Tuple[int, int, int]]]:
    """Width of the uniform full-length band at an edge, and its colour."""
    span = image.width if side in ("left", "right") else bottom - top
    limit = max(1, span // 3)
    colour: Optional[Tuple[int, int, int]] = None
    width = 0
    for step in range(limit):
        if side == "left":
            found = uniform_line(image, step, True, top, bottom, tolerance)
        elif side == "right":
            found = uniform_line(image, image.width - 1 - step, True, top, bottom, tolerance)
        elif side == "top":
            found = uniform_line(image, top + step, False, top, bottom, tolerance)
        else:
            found = uniform_line(image, bottom - 1 - step, False, top, bottom, tolerance)
        if found is None or (colour is not None and distance(found, colour) > tolerance):
            break
        colour = colour or found
        width += 1
    return width, colour


def edge_contact(image: Image, side: str, top: int, bottom: int, background) -> Optional[list]:
    """Locate a new foreground run cut flush against a formerly clear edge.

    Only physical edges count. A mask boundary can cross a visible control.
    Require contrast at the edge and slightly inside it, with background on
    both ends, to exclude a border, a full-bleed fill and isolated noise.
    """
    if (side == "top" and top) or (side == "bottom" and bottom < image.height):
        return None
    vertical = side in ("left", "right")
    lo, hi = (top, bottom) if vertical else (0, image.width)
    extent = image.width if vertical else image.height
    edge = 0 if side in ("left", "top") else extent - 1
    depth = max(1, round(extent * 0.005))
    inside = edge + depth if edge == 0 else edge - depth
    minimum = max(4, round((hi - lo) * 0.008))

    def contrast(index, depth):
        pixel = image.pixel(depth, index) if vertical else image.pixel(index, depth)
        return distance(pixel, background)

    if max(contrast(lo, edge), contrast(hi - 1, edge)) > 30:
        return None
    start = None
    for index in range(lo, hi):
        if contrast(index, edge) >= 60 and contrast(index, inside) >= 60:
            if start is None:
                start = index
        elif start is not None:
            if index - start >= minimum:
                return [start, index]
            start = None
    return None


def cell_means(
    image: Image, top: int, bottom: int, cols: int, rows: int, step: int
) -> List[Tuple[int, int, int]]:
    means: List[Tuple[int, int, int]] = []
    height = bottom - top
    for row in range(rows):
        y0 = top + height * row // rows
        y1 = top + height * (row + 1) // rows
        for col in range(cols):
            x0 = image.width * col // cols
            x1 = image.width * (col + 1) // cols
            total_r = total_g = total_b = count = 0
            for y in range(y0, max(y0 + 1, y1), step):
                for x in range(x0, max(x0 + 1, x1), step):
                    red, green, blue = image.pixel(x, y)
                    total_r += red
                    total_g += green
                    total_b += blue
                    count += 1
            if count == 0:
                means.append((0, 0, 0))
            else:
                means.append((total_r // count, total_g // count, total_b // count))
    return means


def aspect_of(size: Tuple[int, int]) -> float:
    width, height = size
    return float(height) / float(width) if width else 0.0


def grid_map(cols: int, rows: int, bad: Sequence[Dict[str, object]]) -> List[str]:
    """Where the cells differ, as text.

    `44% of cells differ` does not say whether the screen shifted, lost its
    bottom, or drifted on one side — and finding out otherwise means opening the
    images, which is the cost this script exists to avoid.
    """
    flagged = {(int(cell["col"]), int(cell["row"])) for cell in bad}
    return [
        "".join("#" if (col, row) in flagged else "." for col in range(cols)) for row in range(rows)
    ]


def footer_bands(image: Image, top: int, bottom: int) -> list:
    """Broad, contrast-filled bars. Sample both flanks to avoid the title."""
    runs = []
    start = None
    for y in range(top + (bottom - top) // 3, bottom):
        left, a, b, right = (image.pixel(int(image.width * x), y) for x in (0.02, 0.19, 0.81, 0.98))
        filled = (distance(left, right) <= 30 and distance(a, b) <= 30
                  and min(distance(left, a), distance(right, b)) >= 55)
        if filled and start is None:
            start = y
        if not filled and start is not None:
            runs.append((start, y))
            start = None
    if start is not None:
        runs.append((start, bottom))
    return runs


def footer_visibility(render, mock, top, bottom, layout) -> dict:
    """A distinct footer should survive reflow even when its location changes."""
    height = bottom - top
    bands = footer_bands(mock, top, bottom)
    # Skip repeated list rows and large artwork. The mock here has already
    # been resized to render pixels, so undo the vertical stretch for points.
    for index in reversed(range(len(bands))):
        y, end = bands[index]
        h = end - y
        if y < top + 0.72 * height or not 0.025 * height <= h <= 0.16 * height:
            continue
        if index and y - bands[index - 1][1] < 0.5 * h:
            continue
        expected = h
        if "render_pt" in layout:
            expected *= layout["mock_pt"][1] / layout["render_pt"][1]
        candidates = [(lo, hi) for lo, hi in footer_bands(render, top, bottom)
                      if hi >= top + 0.6 * height and hi - lo <= 2 * expected]
        best = max((hi - lo for lo, hi in candidates), default=0)
        return {"status": "checked", "normalized_mock_rows": [y, end],
                "render_rows": candidates, "expected_height_px": round(expected, 1),
                "suspect": best < 0.55 * expected}
    return {"status": "no-distinct-footer", "suspect": False}


def compare_images(
    render: Image,
    mock: Image,
    options: Options,
    render_size: Tuple[int, int],
    mock_size: Tuple[int, int],
    render_lines=None,
    mock_lines=None,
) -> Dict[str, object]:
    if (render.width, render.height) != (mock.width, mock.height):
        raise DiffError("normalization failed: render and mock differ after resize")

    ignore_top = parse_extent(options.ignore_top, render.height)
    ignore_bottom = parse_extent(options.ignore_bottom, render.height)
    top = ignore_top
    bottom = render.height - ignore_bottom
    if bottom - top < 8:
        raise DiffError("ignored bands leave nothing to compare")

    render_aspect = aspect_of(render_size)
    mock_aspect = aspect_of(mock_size)
    aspect_delta = abs(render_aspect - mock_aspect) / render_aspect if render_aspect else 0.0
    layout = layout_sizes(
        render_size, mock_size, options.render_scale, options.mock_scale,
        aspect_delta <= options.aspect_tolerance,
        options.aspect_tolerance if options.aspect_tolerance > DEFAULT_ASPECT_TOLERANCE else 0,
    )
    grid_comparable = layout["grid_comparable"]

    report: Dict[str, object] = {
        "size": [render.width, render.height],
        "mock_size": list(mock_size),
        "layout": layout,
        "compared_rows": [top, bottom],
        "aspect": {
            "render": round(render_aspect, 3),
            "mock": round(mock_aspect, 3),
            "delta": round(aspect_delta, 3),
            "grid_comparable": grid_comparable,
        },
        "checks": {},
    }

    bands: Dict[str, object] = {}
    for side in ("left", "right", "top", "bottom"):
        render_width, render_colour = edge_band(render, side, top, bottom, options.band_tolerance)
        mock_width, mock_colour = edge_band(mock, side, top, bottom, options.band_tolerance)
        suspect = render_width >= options.min_band_px and (
            mock_width < options.min_band_px
            or (
                render_colour is not None
                and mock_colour is not None
                and distance(render_colour, mock_colour) > options.band_mismatch
            )
        )
        bands[side] = {
            "render_band_px": render_width,
            "mock_band_px": mock_width,
            "render_color": render_colour,
            "mock_color": mock_colour,
            "suspect": suspect,
        }
        if mock_colour is not None and mock_width >= options.min_band_px:
            contact = edge_contact(render, side, top, bottom, mock_colour)
            if contact:
                bands[side]["contact_range_px"] = contact
    report["checks"]["edge_bands"] = bands

    letterbox = bool(bands["top"]["suspect"] and bands["bottom"]["suspect"])
    pillarbox = bool(bands["left"]["suspect"] and bands["right"]["suspect"])

    corners: Dict[str, object] = {}
    positions = {
        "tl": (2, top + 2),
        "tr": (render.width - 3, top + 2),
        "bl": (2, bottom - 3),
        "br": (render.width - 3, bottom - 3),
    }
    for name, (x, y) in positions.items():
        render_pixel = render.pixel(x, y)
        mock_pixel = mock.pixel(x, y)
        delta = distance(render_pixel, mock_pixel)
        corners[name] = {
            "render": list(render_pixel),
            "mock": list(mock_pixel),
            "delta": delta,
            "ok": delta <= options.corner_threshold,
        }
    report["checks"]["corners"] = corners

    cols, rows = options.grid
    render_cells = cell_means(render, top, bottom, cols, rows, options.sample_step)
    mock_cells = cell_means(mock, top, bottom, cols, rows, options.sample_step)
    bad = []
    for index, (left, right) in enumerate(zip(render_cells, mock_cells)):
        delta = distance(left, right)
        if delta > options.cell_threshold:
            bad.append({"col": index % cols, "row": index // cols, "delta": delta})
    ratio = round(len(bad) / float(cols * rows), 3)
    report["checks"]["grid"] = {
        "cols": cols,
        "rows": rows,
        "bad_cells": bad,
        "bad_ratio": ratio,
        "comparable": grid_comparable,
        "map": grid_map(cols, rows, bad),
    }

    bottom_band_rows = max(1, rows // 6)
    bottom_area_bad = sum(1 for cell in bad if cell["row"] >= rows - bottom_band_rows)
    background_ok = all(corner["ok"] for corner in corners.values())

    footer = footer_visibility(render, mock, top, bottom, layout)
    elements = element_visibility(options.elements, layout)
    text = text_visibility(render_lines, mock_lines, mock_size, top / render.height,
                           bottom / render.height, options.ocr)
    report["checks"].update(footer=footer, elements=elements, text=text)
    issues = []
    for side, band in bands.items():
        if "contact_range_px" in band:
            issues.append("possible clipping at {} edge, render px {}–{}".format(
                side, *band["contact_range_px"]
            ))
    if footer["suspect"]:
        issues.append("possible missing or clipped footer")
    for issue in text["issues"]:
        issues.append("{} text near mock px {}".format(issue["reason"], issue["mock_rect_px"]))
    for issue in elements["issues"]:
        reason = "{} {}".format(issue["id"], issue["reason"])
        if "overflow_pt" in issue:
            reason += " " + ", ".join("{} {:g}pt".format(k, v) for k, v in issue["overflow_pt"].items())
        issues.append(reason)

    structural_ok = not letterbox and not pillarbox and background_ok
    passes = structural_ok and (not grid_comparable or ratio < options.bad_ratio) and not issues

    report["verdict"] = {
        "mode": "reference" if grid_comparable else "adaptive",
        "size_source": layout["source"],
        "text_status": text["status"],
        "elements_status": elements["status"],
        "visibility_issues": issues,
        "review_required": (not passes or not grid_comparable or layout["source"] == "inferred"
                            or text["status"] != "checked"),
        "label": options.label,
        "letterbox": letterbox,
        "pillarbox": pillarbox,
        "bg_reaches_edges": background_ok,
        "bottom_area_diff_cells": bottom_area_bad,
        "grid_bad_ratio": ratio,
        "grid_comparable": grid_comparable,
        "pass": passes,
    }
    return report


# --------------------------------------------------------------------------
# Driving
# --------------------------------------------------------------------------


def analyze(render_path: Path, mock_path: Path, options: Options, headers: dict,
            lines: dict) -> Dict[str, object]:
    started = time.time()
    notes = list(options.notes)

    sizes: Dict[str, Tuple[int, int]] = {}
    for role, path in (("render", render_path), ("mock", mock_path)):
        width, height, colour_type = headers[path]
        sizes[role] = (width, height)
        if colour_type in ALPHA_COLOR_TYPES:
            # A simulator capture routinely carries alpha and there is nothing to
            # re-export; only the mock's transparency is the author's to fix.
            remedy = (
                "export the frame without transparency"
                if role == "mock"
                else "expected for a simulator capture; only the edges are affected"
            )
            notes.append(
                "{} has an alpha channel; sips flattens it and the edges may differ — {}".format(
                    role, remedy
                )
            )

    with tempfile.TemporaryDirectory() as raw_dir:
        temp = Path(raw_dir)
        render_bmp = to_bmp(render_path, temp, None, options.match_profile)
        render = read_bmp(render_bmp)
        mock_bmp = to_bmp(mock_path, temp, (render.width, render.height), options.match_profile)
        mock = read_bmp(mock_bmp)
        report = compare_images(render, mock, options, sizes["render"], sizes["mock"],
                                lines.get(render_path), lines.get(mock_path))

    report["render"] = str(render_path)
    report["mock"] = str(mock_path)
    report["notes"] = notes
    report["blind_to"] = list(BLIND_TO)
    report["elapsed_s"] = round(time.time() - started, 2)
    return report


def options_from_args(args: argparse.Namespace) -> Options:
    return Options(
        band_tolerance=args.band_tolerance,
        band_mismatch=args.band_mismatch,
        min_band_px=args.min_band_px,
        corner_threshold=args.corner_threshold,
        cell_threshold=args.cell_threshold,
        bad_ratio=args.bad_ratio,
        grid=parse_grid(args.grid),
        sample_step=args.sample_step,
        aspect_tolerance=args.aspect_tolerance,
        render_scale=args.render_scale,
        mock_scale=args.mock_scale,
        ocr=args.ocr,
        ignore_top=args.ignore_top,
        ignore_bottom=args.ignore_bottom,
        match_profile=not args.no_color_match,
    )


def emit(reports: Sequence[Dict[str, object]], args: argparse.Namespace) -> int:
    failed = [report for report in reports if not report["verdict"]["pass"]]

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(reports, indent=2, sort_keys=True), encoding="utf-8")

    if args.format == "json":
        print(json.dumps([report["verdict"] for report in reports], sort_keys=True))
    else:
        for report in reports:
            verdict = report["verdict"]
            aspect = report.get("aspect", {})
            label = verdict["label"] or Path(str(report["render"])).name
            grid_note = "{} ({})  OCR {}  elements {}  grid {:.1%}".format(
                verdict["mode"], verdict["size_source"], verdict["text_status"],
                verdict["elements_status"], verdict["grid_bad_ratio"]
            )
            if verdict["size_source"] == "explicit":
                rp, mp = report["layout"]["render_pt"], report["layout"]["mock_pt"]
                grid_note += "  render {:g}×{:g}pt vs mock {:g}×{:g}pt".format(*rp, *mp)
            if not verdict.get("grid_comparable", True):
                grid_note += " (not gated: mock {} vs render {} aspect)".format(
                    aspect.get("mock"), aspect.get("render")
                )

            if verdict["pass"]:
                print("PASS  {}  {}".format(label, grid_note))
                if not verdict.get("grid_comparable", True):
                    print("      check content clipping by eye on this adaptive layout")
                continue

            reasons = list(verdict["visibility_issues"])
            for side in ("left", "right", "top", "bottom"):
                band = report["checks"]["edge_bands"][side]
                if band["suspect"]:
                    reasons.append("{} band {}px".format(side, band["render_band_px"]))
            if verdict["letterbox"]:
                reasons.append("letterbox")
            if verdict["pillarbox"]:
                reasons.append("pillarbox")
            if not verdict["bg_reaches_edges"]:
                reasons.append("background stops before the edge")
            if verdict.get("grid_comparable", True):
                if verdict["bottom_area_diff_cells"]:
                    reasons.append(
                        "{} cells differ in the bottom band".format(verdict["bottom_area_diff_cells"])
                    )
                if verdict["grid_bad_ratio"] >= args.bad_ratio:
                    reasons.append("grid {:.1%} over threshold".format(verdict["grid_bad_ratio"]))
            print("FAIL  {}  {}".format(label, "; ".join(reasons) or "verdict false"))
            print("      {}".format(grid_note))

        if args.grid_map:
            for report in reports:
                verdict = report["verdict"]
                label = verdict["label"] or Path(str(report["render"])).name
                grid = report["checks"]["grid"]
                print("\n{}  grid {}x{}  (. match, # differs)".format(label, grid["cols"], grid["rows"]))
                for row in grid["map"]:
                    print("  {}".format(row))

        for report in reports:
            for note in report.get("notes", []):
                print("note: {}".format(note), file=sys.stderr)

        print("\nBlind to: {}.".format("; ".join(BLIND_TO)))
        print("Inspect every FAIL, adaptive or inferred pair, row without OCR and one PASS per screen.")
        if args.out:
            print("Full report: {}".format(args.out))
        print(
            "screenshot-diff: {} pair{}, {} failed".format(
                len(reports), "" if len(reports) == 1 else "s", len(failed)
            )
        )
        print("SCREENSHOT_DIFF_DIRTY" if failed else "SCREENSHOT_DIFF_CLEAN")

    return 1 if failed else 0


def run_pairs(pairs, args) -> int:
    if not math.isfinite(args.aspect_tolerance) or args.aspect_tolerance < 0:
        raise DiffError("--aspect-tolerance must be finite and nonnegative")
    paths = []
    headers = {}
    for render, mock, options in pairs:
        for role, path in (("render", render), ("mock", mock)):
            if not path.is_file():
                raise DiffError("{} not found: {}".format(role, path))
            if path not in headers:
                headers[path] = png_header(path)
            if options.ocr != "off":
                paths.append(path)
    lines = recognize(paths)
    return emit([analyze(render, mock, options, headers, lines) for render, mock, options in pairs], args)


def run_compare(args: argparse.Namespace) -> int:
    options = options_from_args(args)
    options.label = args.label or ""
    if args.elements:
        try:
            options.elements = json.loads(Path(args.elements).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise DiffError("cannot read elements: {}".format(error))
        if not isinstance(options.elements, list):
            raise DiffError("--elements expects a JSON list")
    return run_pairs([(Path(args.render), Path(args.mock), options)], args)


def run_batch(args: argparse.Namespace) -> int:
    plan_path = Path(args.plan)
    if not plan_path.is_file():
        raise DiffError("plan not found: {}".format(plan_path))
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise DiffError("plan is not valid JSON: {}".format(error))
    if not isinstance(plan, list) or not plan:
        raise DiffError("plan must be a non-empty list of {label, render, mock} objects")

    base = plan_path.parent if args.relative_to_plan else Path(args.project_root)
    pairs = []
    for index, entry in enumerate(plan):
        if not isinstance(entry, dict) or "render" not in entry or "mock" not in entry:
            raise DiffError("plan entry {} needs `render` and `mock`".format(index))
        options = options_from_args(args)
        options.label = str(entry.get("label", "")) or ""
        for key in ("ignore_top", "ignore_bottom"):
            if key in entry:
                setattr(options, key, str(entry[key]))
        for key in ("render_scale", "mock_scale", "elements", "ocr"):
            if key in entry:
                if entry[key] is None:
                    raise DiffError("plan entry {} has null {}".format(index, key))
                setattr(options, key, entry[key])
        if options.ocr not in ("auto", "required", "off") or (
            args.ocr != "auto" and options.ocr != args.ocr
        ):
            raise DiffError("plan entry {} has invalid or conflicting OCR mode".format(index))
        pairs.append((base / str(entry["render"]), base / str(entry["mock"]), options))
    return run_pairs(pairs, args)


def add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--out", help="Write the full JSON report here; stdout keeps the verdict only")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument(
        "--ignore-top",
        default="0",
        help="Band to exclude from the top, px or %% of height (status bar)",
    )
    parser.add_argument(
        "--ignore-bottom",
        default="0",
        help="Band to exclude from the bottom, px or %% of height (home indicator)",
    )
    parser.add_argument("--render-scale", type=float, help="Native screenshot pixels per point")
    parser.add_argument("--mock-scale", type=float, help="Design export pixels per point")
    parser.add_argument("--ocr", choices=("auto", "required", "off"), default="auto",
                        help="Use local Apple Vision to check visible text (default auto)")
    parser.add_argument("--grid", default="12x24", help="Grid for the coarse diff (default 12x24)")
    parser.add_argument("--cell-threshold", type=int, default=DEFAULT_CELL_THRESHOLD)
    parser.add_argument("--bad-ratio", type=float, default=DEFAULT_BAD_RATIO)
    parser.add_argument("--corner-threshold", type=int, default=DEFAULT_CORNER_THRESHOLD)
    parser.add_argument("--band-tolerance", type=int, default=DEFAULT_BAND_TOLERANCE)
    parser.add_argument("--band-mismatch", type=int, default=DEFAULT_BAND_MISMATCH)
    parser.add_argument("--min-band-px", type=int, default=DEFAULT_MIN_BAND_PX)
    parser.add_argument("--sample-step", type=int, default=DEFAULT_SAMPLE_STEP)
    parser.add_argument(
        "--grid-map",
        action="store_true",
        help="Print which cells differ as a text map — where the difference is, not just how much",
    )
    parser.add_argument(
        "--aspect-tolerance",
        type=float,
        default=DEFAULT_ASPECT_TOLERANCE,
        help=(
            "Relative aspect-ratio difference above which the grid diff is reported but not "
            "gated on, because it cannot tell a correctly adapted layout from a badly scaled "
            "one (default %(default)s)"
        ),
    )
    parser.add_argument(
        "--no-color-match",
        action="store_true",
        help="Skip the sRGB conversion (default converts both inputs with sips --matchTo)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compare implementation screenshots against design mocks of any size.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    compare = subparsers.add_parser(
        "compare",
        help="Compare one render against one mock",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    compare.add_argument("--render", required=True)
    compare.add_argument("--mock", required=True)
    compare.add_argument("--elements", help="JSON file of required element measurements in points")
    compare.add_argument("--label", help="Name for this pair in the output")
    add_common(compare)
    compare.set_defaults(handler=run_compare)

    batch = subparsers.add_parser(
        "batch",
        help="Compare every pair in a JSON plan (the stage 6 matrix)",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    batch.add_argument("--plan", required=True, help="JSON list of {label, render, mock} objects")
    batch.add_argument("--project-root", default=".")
    batch.add_argument(
        "--relative-to-plan",
        action="store_true",
        help="Resolve paths against the plan file instead of --project-root",
    )
    add_common(batch)
    batch.set_defaults(handler=run_batch)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.handler(args)
    except DiffError as error:
        print("error: {}".format(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
