#!/usr/bin/env python3
"""Compare native iOS screenshots from two builds without rescaling or updating references."""

# PNG and BMP readers adapted from figma-full-cycle screenshot_diff.py (853569b).
# MIT License
#
# Copyright (c) 2026 Oleksandr Khalypa
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from typing import Tuple


SRGB_PROFILE = "/System/Library/ColorSync/Profiles/sRGB Profile.icc"
PNG_MAGIC = bytes.fromhex("89504e470d0a1a0a")
CONDITIONS = ("capture_method", "screen", "state", "device", "ios", "orientation", "locale", "content_size",
              "system_appearance", "app_appearance", "fixture")
MODES = ("off", "on-demand", "strict")


class DiffError(RuntimeError):
    pass


@dataclass
class Image:
    width: int
    height: int
    data: bytes
    offset: int
    stride: int
    bytes_per_pixel: int
    top_down: bool

    def rgb_row(self, y):
        row = y if self.top_down else self.height - 1 - y
        start = self.offset + row * self.stride
        pixels = self.data[start:start + self.width * self.bytes_per_pixel]
        if self.bytes_per_pixel == 4:
            pixels = bytearray(pixels)
            del pixels[3::4]
        return bytes(pixels)


def png_header(path: Path) -> Tuple[int, int, int]:
    """(width, height, colour_type) straight out of IHDR."""
    with path.open("rb") as handle:
        head = handle.read(26)
    if len(head) < 26 or not head.startswith(PNG_MAGIC):
        raise DiffError("not a PNG: {}".format(path))
    width, height = struct.unpack_from(">II", head, 16)
    colour_type = head[25]
    return width, height, colour_type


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


def decode(path, tmp, role):
    # Decode exactly the bytes named by the report, even if the original is replaced later.
    raw = path.read_bytes()
    source = tmp / (role + ".png")
    source.write_bytes(raw)
    width, height, _ = png_header(source)
    if not width or not height:
        raise DiffError("invalid PNG dimensions")
    bmp = tmp / (role + ".bmp")
    proc = subprocess.run(["sips", "--matchTo", SRGB_PROFILE, "-s", "format", "bmp",
                           str(source), "--out", str(bmp)], capture_output=True, text=True, timeout=60)
    if proc.returncode:
        raise DiffError("cannot decode {}: {}".format(role, proc.stderr.strip()[:200]))
    image = read_bmp(bmp)
    if (image.width, image.height) != (width, height):
        raise DiffError("decoder changed the native dimensions")
    return image, hashlib.sha256(raw).hexdigest()


def text_field(obj, name):
    if not isinstance(obj, dict) or not isinstance(obj.get(name), str) or not obj[name].strip():
        raise DiffError("missing or invalid " + name)
    return obj[name]


def mask_rows(rectangles, width, height):
    if not isinstance(rectangles, list):
        raise DiffError("ignore must be a list of rectangles")
    masks = {}
    for rect in rectangles:
        text_field(rect, "reason")
        values = [rect.get(k) for k in ("x", "y", "width", "height")]
        if any(type(v) is not int for v in values):
            raise DiffError("mask coordinates must be integer pixels")
        x, y, w, h = values
        if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
            raise DiffError("mask outside the image or empty")
        for row in range(y, y + h):
            mask = masks.setdefault(row, bytearray(width))
            mask[x:x + w] = b"\1" * w
    return masks


def compare(before, after, rectangles):
    w, h = before.width, before.height
    if (w, h) != (after.width, after.height):
        raise DiffError("different native pixel dimensions")
    masks = mask_rows(rectangles, w, h)
    ignored = sum(sum(row) for row in masks.values())
    if ignored == w * h:
        raise DiffError("masks exclude the entire screenshot")

    cols, rows = min(w, 12), min(h, 24)
    grid = [["."] * cols for _ in range(rows)]
    changed = flat_rows = 0
    left, top, right, bottom = w, h, -1, -1
    for y in range(h):
        old, new = before.rgb_row(y), after.rgb_row(y)
        if old == new:
            continue
        mask = masks.get(y)
        if mask is None and new == new[:3] * w and old != old[:3] * w:
            flat_rows += 1
        cells = grid[y * rows // h]
        first, last = w, -1
        for x in range(w):
            if mask is not None and mask[x]:
                continue
            i = x * 3
            if old[i:i + 3] != new[i:i + 3]:
                changed += 1
                cells[x * cols // w] = "#"
                if first == w:
                    first = x
                last = x
        if last >= 0:
            left, top, right, bottom = min(left, first), min(top, y), max(right, last), y
    return {
        "status": "review" if changed else "match",
        "size_px": [w, h],
        "ignored_pixels": ignored,
        "compared_pixels": w * h - ignored,
        "changed_pixels": changed,
        "bounds_xywh": [left, top, right - left + 1, bottom - top + 1] if changed else None,
        "new_uniform_rows": flat_rows,
        "grid": ["".join(row) for row in grid],
    }


def check_pair(pair, base):
    before, after = pair.get("before"), pair.get("after")
    conditions = CONDITIONS
    if any("duo" in text_field(item, "device").casefold() or "display" in item or "posture" in item
           for item in (before, after)):
        conditions += ("display", "posture")
    mismatch = [k for k in conditions if text_field(before, k) != text_field(after, k)]
    if mismatch:
        raise DiffError("different capture conditions: " + ", ".join(mismatch))
    for capture in (before, after):
        text_field(capture, "build")
        for key in ("system_appearance", "app_appearance"):
            if capture[key] not in ("light", "dark"):
                raise DiffError("record actual light/dark appearance for " + key)
    old_path, new_path = [base / text_field(item, "file") for item in (before, after)]
    if old_path.samefile(new_path):
        raise DiffError("the same file cannot be both captures")
    with tempfile.TemporaryDirectory() as folder:
        old, old_hash = decode(old_path, Path(folder), "before")
        new, new_hash = decode(new_path, Path(folder), "after")
        result = compare(old, new, pair.get("ignore", []))
    return dict(result, before=before, after=after, before_sha256=old_hash, after_sha256=new_hash,
                ignore=pair.get("ignore", []))


def run(args):
    if args.mode == "off":
        print("VISUAL_REGRESSION_OFF")
        return 0
    if not args.plan:
        raise DiffError("--plan is required for comparison")
    pairs = json.loads(args.plan.read_text(encoding="utf-8"))
    if not isinstance(pairs, list) or not pairs:
        raise DiffError("expected a nonempty JSON list of screenshot pairs")
    ids = [text_field(pair, "id") for pair in pairs]
    if len(set(ids)) != len(ids):
        raise DiffError("duplicate comparison id")
    results = []
    for name, pair in zip(ids, pairs):
        try:
            row = check_pair(pair, args.plan.parent)
        except (DiffError, OSError, subprocess.TimeoutExpired) as error:
            row = {"status": "unverified", "error": str(error)}
        row["id"] = name
        results.append(row)
        if row["status"] == "unverified":
            print("UNVERIFIED", repr(name), row["error"], file=sys.stderr)
        else:
            print(row["status"].upper(), repr(name), "changed:", row["changed_pixels"],
                  "bounds:", row["bounds_xywh"], "new uniform rows:", row["new_uniform_rows"],
                  "ignored:", row["ignored_pixels"])
    if args.out:
        if args.out.suffix.lower() != ".json":
            raise DiffError("use a new .json path for --out")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as output:
            json.dump({"mode": args.mode, "pairs": results}, output, indent=2)
            output.write("\n")
    print("Inspect the captures for text, fonts, clipping, icons, appearance and intentional changes.")
    if any(r["status"] == "unverified" for r in results):
        return 2
    if any(r["status"] == "review" for r in results):
        print("VISUAL_REGRESSION_REVIEW")
        return 1 if args.mode == "strict" else 0
    print("VISUAL_REGRESSION_MATCH")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, default="on-demand",
                        help="off skips, on-demand reports, strict exits 1 for differences")
    parser.add_argument("--plan", type=Path, help="JSON list of id, before, after and optional ignore masks")
    parser.add_argument("--out", type=Path, help="write a new JSON report, never overwrite a file")
    try:
        return run(parser.parse_args())
    except (DiffError, OSError, ValueError) as error:
        print("error:", error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
