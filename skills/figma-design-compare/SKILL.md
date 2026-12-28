---
name: figma-design-compare
description: Compare implemented SwiftUI screens or native captures against a pinned Figma frame or a local FigCraft (.figcraft) file. Use independently or for stage 5 of ios-change. Report visual differences and verify authorized fixes.
---

# Compare a design with native screens

Compare an existing implementation with a pinned design. Owns the comparison workflow
and completion criteria used independently and by `ios-change` or `figma-full-cycle` at stage 5.

## Inputs and setup

- Required: Figma frame URL or a local FigCraft file and frame ID, and runnable screens or supplied native app captures.
- Supply/discover project root, screen/state mapping, capture devices and build details.
- Optional: output path, approved deviations, permission to fix findings, pipeline context.
- Default report: `docs/<RUN>_DESIGN_COMPARE.md`.

Read [validation-context.md](../_ios-full-cycle-shared/references/validation-context.md) first:
it defines modes, project audit, discovery, physical checks, fix scope and reports.
`<shared-root>` is the sibling `_ios-full-cycle-shared`. Standalone use needs no manifest/UI Plan.

Follow the [design source contract](../_ios-full-cycle-shared/references/design-source.md)
and recheck the selected source. For FigCraft verify the saved revision and obtain the full
frame export with the correct fonts. For standalone Figma comparisons, authenticated MCP
reads suffice when they supply the required evidence. The pipeline's separate Figma token
check applies only to Figma. Missing evidence blocks the affected comparison.

Load the bundled [SwiftUI Adaptive Layout skill](../swiftui-adaptive-layout/SKILL.md) by its
exact registered name in review mode. Apply LAY-07 and comparison rules from its canonical
[layout rules](../swiftui-adaptive-layout/references/layout-rules.md), plus
COL-06/07 in the [Colors contract](../_ios-full-cycle-shared/references/colors-contract.md).

## Workflow

1. Establish the design pin (provider, document, node, revision) in the report or verify the caller's pin
   before reusing evidence. Changed design invalidates dependent comparisons and is reported.
   Apply shared acquisition/cache rules; keep raw responses out of the report.
2. Identify selected screens/states. Obtain the full screen/frame screenshot with its parent
   context; isolated icon/asset exports are not style references. Get exact typography/color
   values from design context and record deviations required by project conventions.
   Pair each mock only with the matching effective app appearance. Record the system setting
   separately. If a supported appearance has no matching mock, report the gap and verify its
   usability during adaptivity review. Never claim visual fidelity for an absent reference.
3. Capture each selected screen at reference size and at least one non-reference size, using
   Preview, simulator or requested native device capture. Supplied evidence lacking either size
   leaves coverage open. Runtime navigation is outside this comparison.
   For previews follow shared [Preview evidence](../_ios-full-cycle-shared/references/xcode-capabilities.md#preview-evidence):
   select and verify the actual destination, fixture and overrides before recording a pair;
   a successful default render does not establish the requested configuration.
4. Run geometry over **every pair** when `sips` and the shared helper are available:

   ```bash
   python3 <shared-root>/scripts/design_geometry.py compare \
     --render <native-render.png> --mock <pinned-frame.png> \
     --render-scale <capture-px-per-pt> --mock-scale <export-px-per-pt> \
     --label "<screen>/<state>/<device>" \
     --ignore-top <status-bar> --ignore-bottom <home-indicator> \
     --out <artifact-root>/reports/diff-<pair>.json
   ```

   Follow [design geometry](../_ios-full-cycle-shared/references/design-geometry.md) for scales,
   narrow masks and measured elements. Verify the real point dimensions. The grid gates only
   matching sizes. Across sizes check the intended insets, wrapping, footer and visibility of
   required controls and artwork contents. Supply measured frames and clipping ancestors with
   `--elements` when available. Record missing measurements and local OCR coverage. Without
   `sips`, mark geometry `not-run` and review every pair visually.
5. Visually compare every `FAIL`, inferred size and row lacking OCR, one content-dense `PASS`
   pair per screen, and **every non-reference pair regardless of mechanical result**.
   Use an available specialized reviewer
   or inspect images directly; never route review back into this skill. Check typeface, icons,
   copy and subtle colors. Inspect every flagged mock region against the original capture.
   Separate content loss from deliberate reflow, changed state, translation and OCR errors.
6. Apply shared inset tolerance, relational geometry and system-owned root-shape rules. Confirm
   intended equal-edge relations on the non-reference size with the shared tolerance. Explain
   contract-required deviations. For authorized fixes, fix causes, recapture and recompare.
   Pipeline calls return affected assets/screens for the orchestrator's stage 2/3 loop-backs.
7. Write the shared report. Pair rows also identify the provider, screen node and revision and contain a
   nonempty **Looked at by eye** field naming reviewed pairs and method. Return report path,
   result, unresolved findings and coverage gaps.

## Completion criteria

- Report on disk with pin, explained deviations and reference/non-reference coverage per screen.
- Every mechanical comparison records actual `SCREENSHOT_DIFF_CLEAN` / `SCREENSHOT_DIFF_DIRTY`
  markers and JSON paths, or an explicit fallback reason.
- Every pair selected for visual review above was inspected and recorded.
- A passing result has no unresolved visual defect; authorized fixes were recaptured/recompared.
  Required physical rows meet the shared evidence contract.
- Audit-only use reports remaining defects as `failed`; it does not silently fix or claim a pass.
