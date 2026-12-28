# Measurement and optical spacing

## Establish what is actually too tall

Use the height offered to the content after system and fixed chrome. Subtract an inset only
if the proposal still includes it. At the actual available width, compare minimum required
content height with that offer, counting each spacer, inset and safe area once. Include
protected text at its natural wrapped height. A hidden header and footer may be two symptoms
of one centered, oversized stack. Only double a landmark's displacement when the parent
centers overflow symmetrically and you know that landmark's intended distance from the
safe edge. Verify unchanged internal offsets, wrapping, header metrics and alignment.
Subtract each capture's own safe inset. Report this as an estimate. If those assumptions
fail, measure the stack directly or report the visible overrun as a lower bound.

Compare corresponding landmarks on same-state captures. Use distances between adjacent
landmarks so screen translation cancels out. Measure the common visible span if endpoints
are clipped. Never infer the full shortfall or exact SwiftUI frames from that span.

Use one source and coordinate system per comparison. Layout frames describe allocated
space. Accessibility frames describe exposed accessibility elements, sometimes grouped or
expanded. Check actual touch targets separately. Use visible contours for optical gaps.
Divide screenshot pixels by the known capture scale and report precision. A resized
comparison sheet may have a different scale from the source device.

### Optional debug frames

In an authorized debug build or preview, temporarily include [LayoutFrameProbe.swift](../assets/LayoutFrameProbe.swift)
(iOS 17+). Mark the actual slots after sizing and before external padding. Put one report on
their common viewport. Keep both modifier uses inside debug-only code and remove after inspection.

```swift
VStack(spacing: gap) {
    title.modifier(LayoutFrameProbe(label: "title"))
    tiles.modifier(LayoutFrameProbe(label: "art", minimumHeight: minimumTileHeight))
    plans.modifier(LayoutFrameProbe(label: "plans"))
}
.frame(maxWidth: .infinity, maxHeight: .infinity)
.modifier(LayoutFrameReport(sample: "trial-weekly"))
```

Use existing containers and sizing. Use unique static labels without user data. Read the
settled snapshot after transitions. Compare matching `y` and `bottom` values in points.
The report's viewport is the modified view's size. Verify that it matches available space
before using it as a limit. A slot can include invisible margins or an overflowing child.

Optional [height budget](../scripts/height_budget.py), Python 3 standard library, read-only.
Pass matching, ordered vertical coordinates **in points**, top to bottom. Positive changes
show who received height. A positive `net_saved_pt` means the measured span became shorter.

```sh
python3 scripts/height_budget.py --before 22.5 195 393 417 541 601 655 \
  --after 60.5 242 392 404 507 567 615 \
  --labels hero benefits gap plans conditions button
```

## Remaining height

Record available height, selected density, required-content fit and remaining flexibility
separately for each relevant state. For a genuinely flexible slot, `aboveMin` is current
height minus its permitted minimum. A negative value signals a violated minimum.
Check the parent actually shrinks before counting the difference as usable space. An
illustration's reserve alone cannot establish the screen's total reserve.

Estimate total reserve from available height minus the minimum needed by the **same**
variant at the same width, data and settings. Count independent savings once. Never add a
child's reserve to a parent total that already includes it. If the minimum is unknown,
report the known slot deltas and leave the total unknown. A verified fit with no remaining
room is valid. Test the next plausible wrap or state before shrinking anything else.

## Inspect the optical gap

- Compare the last visible glyphs, text line box, explicit gap, image frame, aspect-fit
  letterboxing, internal transparent margins, glow and main subject. For adjacent nonoverlapping
  frames the visible gap includes the unused space on both sides of the explicit gap.
  Re-measure after resizing. Scale source margins by the rendered image scale, accounting
  for aspect fit. Compare each edge with any fixed compensation at both extremes.
- Separate transparent padding from optical compensation. A local adjustment can consume
  part of a neighboring gap if project rules allow it and visible contours remain distinct.
  Test minimum and maximum artwork, intervening tight states and relevant translations.
  Reject clipping, collisions, impaired taps or lost grouping. Change the compensation
  only when the evidence warrants it. Keep the original asset and screen bounds intact.
- Try the next smaller spacing token, including zero when allowed. Review the closest contours
  and perceived weight at actual size. If visual separation survives, restore illustration
  height before expanding a spacer. Retain shadows, optical centering and breathing room.
  Avoid destructive asset trimming. An approved alternate crop is a separate design option.
- Inspect descenders, accents and taller scripts. A phrase without descenders can exaggerate
  spare space. Check the actual translations and backgrounds. Use a separator or distinct
  surface as a grouping cue. Keep related labels closer than unrelated ones.
- A small icon can have a large interaction area. Preserve project targets (typically at least
  44 × 44 pt on iOS), check neighboring targets independently and test taps without side effects.
  A transparent area can be active.

Optional [artwork bounds](../scripts/artwork_bounds.swift) uses macOS Swift and ImageIO.
For a transparent raster, compare two alpha thresholds. For an opaque screenshot, supply
a region containing only the subject with a clear left edge and a locally uniform horizontal
background. Each row uses its leftmost pixel as the background. The tool reports bounding
boxes in original pixels, top-left origin, exclusive right/bottom. Run from this skill folder.

```sh
swift scripts/artwork_bounds.swift artwork.png
swift scripts/artwork_bounds.swift se-after.png 215 240 320 235
```

Thresholds approximate faint and stronger coverage. Neither is a semantic object boundary.
Noise, foreground at the sample edge, horizontal gradients or neighboring text can invalidate
the result. Verify visually. For opaque assets, vectors or unavailable tools, inspect the
artboard and a native render directly. No tool output is a pass criterion.

## Compare changes independently

Hold font, content and height constant. Test the width where a wrap disappears and the nearest
permitted insets or icon gap. For top-aligned neighbors, the taller child sets the row height.
A 44 → 27 pt text change beside a 40 pt icon wins just 4 pt. Equal-height plan cards can win
zero if the other plan still dominates. Measure the parent for each viable candidate.
Parameterize density in one preview or debug host at the failing size. Reuse one build.
If separate measurements require repeated builds, measure the combined change once and
label per-change savings as estimates. Avoid adding savings from alternatives that remove
the same line. Keep intentional reserves that
prevent the primary action jumping as data loads.

For missing data, compare a populated state with only that field absent. Inspect hidden
views, zero opacity, placeholders, minimum frames, line reserves and orphaned spacing.
Keep intentional temporary reserves for loading. For a persistent empty or error state,
test collapsing redundant space locally and returning it to the focal point. Verify the
transition in both directions. If the intended behavior is unclear, report the gap and leave it intact.
