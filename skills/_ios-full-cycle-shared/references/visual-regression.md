# Visual regression

Read the project's engineering profile, test documentation, existing screenshot tools and reference policy. Reuse a suitable command and its enforcement. Preserve mandatory project and CI checks. With no policy, save `on-demand`. Record the chosen mode, triggers, actual invocation, baseline location and approval owner if known. Adapt the [capture workflow](#compare-before-and-after-captures) into project-local instructions. An instructions-only request adds no tooling.

For a UI project without a checker, skip installation when `off`. Otherwise copy [visual_regression.py](../scripts/visual_regression.py) to `scripts/` and the [sample plan](../assets/visual-regression.example.json) to a documented example location. The helper uses Python 3 and macOS `sips`. It needs no third-party libraries, network, Figma or other installed skill. Leave it out of the routine runner, preflight, test discovery and default CI. Do not capture app screens just to prepare the project.

At review time, copy the sample into a fresh ignored directory such as `.agent-local/visual/<run>/`. Verify the directory is ignored and untracked. Use one unique ID per pair. Fill `before` and `after` independently from real capture records. The PNG paths resolve relative to the plan. Use separate files and record actual build IDs. Record the actual `capture_method` on each side, including when migrating older plans. For iPhone Duo also record `display` and `posture` (for example `inner` and `partially-open`). Missing or different conditions leave a pair unverified. Recover metadata from evidence or recapture. Set both appearance fields to observed `light` or `dark`. Align the remaining conditions before comparison. Only for a genuinely dynamic area, add an entry like `{"x": 12, "y": 8, "width": 64, "height": 24, "reason": "clock"}` to `ignore`. Coordinates are native pixels from the top left. Measure them per case. Never hide app content or intended edits behind masks.

Run the saved mode explicitly. This example assumes a run named `checkout-01`.

```sh
python3 scripts/visual_regression.py --mode on-demand \
  --plan .agent-local/visual/checkout-01/pairs.json \
  --out .agent-local/visual/checkout-01/result.json
```

The helper checks declared conditions and actual dimensions, converts both PNGs to sRGB and compares every unmasked RGB pixel at native size. The report includes input hashes, changed bounds, a coarse location map (`#` denotes change), newly uniform rows and excluded pixel count. A newly flat row can indicate lost content. Inspect the originals to decide. Metadata accuracy, transparency and visual meaning require review.

| Result | Interpretation |
| --- | --- |
| `off` | Exit 0 without reading captures. Record skipped. |
| `match` | Exit 0. Review content and appearance before marking the case passed. |
| `review` | A difference exits 0 in `on-demand` and 1 in `strict`. Inspect the pair. Keep strict cases open until resolved or the intended difference is explicitly accepted under project policy. Preserve stricter existing gates. |
| Invalid input or `unverified` | Exit 2 even if other pairs matched. Correct the inputs or report the gap. |

Each report must have a new path. No command updates baselines. If no previous capture can be recovered for an existing screen, record it as unverified. An approved baseline change is a separate decision from accepting the UI change.

## Compare before and after captures

Before editing visible UI, read the project's visual regression mode and select [affected cases](../assets/project-workflow.md#recheck-after-changes), including shared consumers. Keep existing project checks. This comparison runs separately from routine `quick` and `verify`.

- `off` skips this comparison.
- `on-demand` (default) compares when requested or when unintended changes are likely, for example after a shared control, font, theme, navigation layout or broad localization change.
- `strict` requires reviewed coverage of every affected existing screen before completion. Missing or incomparable required pairs keep the check open.

1. Use a matching approved reference first. Otherwise save the current implementation before editing as a temporary comparison point. Record the actual build, local edits and expected change. If edits already started, recover a verified earlier artifact or use an isolated build of the actual previous inputs. Preserve ongoing work. Never use the new result as its own reference. For a genuinely new screen with no previous version, explain why comparison is inapplicable, inspect the new UI directly and check existing consumers.
2. Use native PNGs from the same capture method, device model, iOS version, orientation, pixel dimensions, language, text size, system and app appearance, screen state and deterministic data. Record the actual capture method. For iPhone Duo also match display and posture. Keep preview captures separate from app captures. Settle animations and reproduce scroll position, keyboard and overlays. Use synthetic data. Mask only unavoidable changing system content such as the clock or battery. Record the reason and inspect the rest of the status area.
3. Capture the same case after the change. Reuse matching app captures from other checks. Keep screenshots, local plans and reports in a unique ignored run directory. Keep approved references read-only. Creating or replacing an approved baseline requires explicit approval.
4. Compare each pair with the documented project command. Inspect changed regions and both original images for spacing, empty bands, background, clipping, text, typography, icons and appearance. Distinguish intended changes from regressions. Verify actual theme behavior separately. A mechanical match alone cannot prove correctness.
5. In the existing change record link the pair, input identities, masks, tool result, review and final status. Preserve reported differences even when justified. Fix unintended changes within scope and repeat affected checks. Leave unresolved differences open. A design comparison and a before/after comparison answer separate questions and can use the same current app screenshot.
