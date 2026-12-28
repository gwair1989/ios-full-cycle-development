# Comparing native captures to a design

Use [design_geometry.py](../scripts/design_geometry.py) for a native PNG and its pinned full-frame Figma, FigCraft or supplied design PNG. Match state, appearance, locale, fixture, animation phase and scroll position. Use a matching size-specific design when one exists. Keep earlier-build regression evidence separate.

## Preparing a pair

Get each scale from the actual capture/export metadata. Confirm both PNG dimensions divided by that scale agree with the device viewport or design frame in points. A resized preview or window screenshot can have a different scale from the device. Never guess a device from its aspect ratio.

```bash
python3 <shared-root>/scripts/design_geometry.py compare \
  --render compact.png --render-scale 2 --mock design.png --mock-scale 1 \
  --label "Welcome/compact" --elements measured.json --out result.json
```

For `batch` use one entry per pair. Here a 750×1334 screenshot at 2× represents 375×667 pt. The same 402×874 design at 1× also matches a 1206×2622 capture at 3× on the reference device. Paths are relative to `--project-root` unless using `--relative-to-plan`.

```json
[
  {
    "label": "Welcome/compact",
    "render": "compact.png", "render_scale": 2,
    "mock": "design.png", "mock_scale": 1,
    "ignore_top": "3%",
    "elements": [
      {"id": "art.caption", "frame": [80, 310, 215, 22], "clip": [0, 64, 375, 256]},
      {"id": "continue", "frame": [24, 591, 327, 52], "min_size": [44, 44],
       "insets": {"left": 24, "right": 24, "bottom": 24}}
    ]
  },
  {
    "label": "Welcome/reference",
    "render": "reference.png", "render_scale": 3,
    "mock": "design.png", "mock_scale": 1
  }
]
```

- Supply both scales. Legacy plans without either scale use likely 1×, 2× and 3× ratios and the aspect tolerance. `size_source=inferred` requires confirmation. Never widen tolerance to clear a failure.
- Mask only volatile system chrome with `ignore_top` and `ignore_bottom` in render pixels or percent of height. Masks apply proportionally to the mock. Inspect the unmasked originals, especially controls near a safe area. Measured bounds always use the full screen.
- Where measurements are available, pass the `elements` array inline or as the entire JSON file for `--elements`. Use stable ids and actual unclipped content bounds in screen points, origin at top left. Obtain them from layout diagnostics, native inspection or measured captures, with source recorded. A visible fragment or an accessibility hit target can hide the original extent. Never copy design coordinates into the measured frame.
- For each required, simultaneously visible item use `frame: [x,y,width,height]` or `frame: null` for confirmed absence. Include the intersection of clipping ancestors as `clip` in the same coordinates. The example caption extends 12 pt past the bottom of its parent. The check allows 0.5 pt for rounding. Supply `min_size` or screen-edge `insets` only for documented constraints. Expected insets allow 1 pt drift. Compute safe-area-dependent values for that device.
- Exclude intentional decoration bleed, hidden states and scrollable content outside the requested viewport. For scrolling screens also review the end position and reachability. Check every required label, icon and control inside bounded artwork, even when the outer frame fits. If measurements are unavailable, record the gap and inspect those elements directly.

## Reading the result

At matching logical dimensions the structural grid contributes to the verdict. At different sizes it stays diagnostic, including when the aspect ratios match. Insets, wrapping, flexible space and artwork can legitimately move. Compare their intended relationships across sizes.

On every size the helper checks edge bands and background corners. If a clear design margin becomes a high-contrast shape touching the physical screen edge, `checks.edge_bands.<side>.contact_range_px` gives the affected span in render pixels. This is a vertical range for left/right edges and a horizontal range for top/bottom. An ignored strip never creates a new screen edge. Check whether the artwork intentionally bleeds to the edge.

The helper also looks for a distinct wide, high-contrast footer in the design and searches for a moved counterpart in the lower part of the render. A missing or severely shortened bar prompts review. Repeated rows and artwork can confuse the heuristic. Inspect icons, partial crops, overlays, overlap and smaller controls directly.

Local Apple Vision (`xcrun swift`, `--ocr auto`) reads each original PNG once per batch, including text baked into illustrations. It compares reliable alphanumeric text across line wraps, allowing punctuation and minor recognition differences. `checks.text.issues` locates possible missing or truncated text in **original mock pixels**. Recognized strings stay in memory. Short labels, unsupported scripts and low-contrast text can escape recognition. A wording change or a different fixture can also trigger a flag.

Use `--ocr required` to fail on an unavailable engine. A successful run with `no-reference-text` still has no text coverage. For legitimately different copy, locales or scroll content set `ocr: "off"` on that row and document the reason. Explicit global `required` or `off` must agree with row overrides. Review `off`, `unavailable` and `no-reference-text` manually.

Keep the actual marker and JSON. Exit 0 (`SCREENSHOT_DIFF_CLEAN`) covers the checks that ran. Exit 1 (`SCREENSHOT_DIFF_DIRTY`) requires investigation. Exit 2 indicates invalid input or a missing required capability. `--format json` prints verdicts only. In the full report, use `layout`, `checks.text`, `checks.footer` and `checks.elements` to locate the evidence. Record confirmed defects, justified adaptation, false alarms and remaining gaps separately. Visually inspect every failure, every adaptive or inferred pair, the smallest device and one passing pair per screen. Recheck affected sizes after fixes.
