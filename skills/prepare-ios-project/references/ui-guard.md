# Layout and color check

Inspect project scripts, lint rules, CI and the documented UI conventions first. Reuse an existing layout or palette check and preserve its enforcement. If preflight already runs it, leave that step in place and omit the bundled setting. Otherwise connect its existing command once, for example `"ui_guard": {"command": ["scripts/check-ui"]}`. That command owns its flags and exit status. Record any missing coverage for review. Do not replace a custom runner or install a second checker to duplicate an existing one.

For a SwiftUI project without a guard, copy [ui_guard.py](../../_ios-full-cycle-shared/scripts/ui_guard.py) to `scripts/ui_guard.py` and the [focused tests](../../_ios-full-cycle-shared/scripts/tests/test_ui_guard.py) to `scripts/tests/` when using the bundled runner. The script uses the Python standard library. No simulator, Figma credentials or installed skill is required. For an existing non-bundled runner, wire the standalone invocation below into its equivalent preflight. Keep this step out of projects without applicable UI. A missing `ui_guard` setting preserves the behavior of older runner configurations.

Adapt this example to the actual project in `config/agent-build.json`. Omit optional entries without project evidence. A minimal `"ui_guard": {"enforced": false}` uses the runner's source directories. Only enable enforcement by explicit choice.

```json
{
  "ui_guard": {
    "enforced": false,
    "source_directories": ["App", "Shared/UI"],
    "reference_canvas": "393x852",
    "context_sources": ["Shared/UI/Dimensions.swift"],
    "asset_catalogs": ["App/Assets.xcassets"],
    "palette_symbols": ["brandRed"],
    "semantic_layers": ["Shared/UI/Theme.swift"],
    "palette_name_regex": "[a-z][A-Za-z0-9]*"
  }
}
```

- Run the existing preflight once. The bundled runner includes it in `quick` and `verify` before simulator work. Record the exact standalone equivalent for feature review. For example, `python3 scripts/ui_guard.py check --changed-since HEAD --source-dir App --asset-catalog App/Assets.xcassets --report-only`. Include the project's corresponding `--context-source`, `--reference-canvas`, `--palette-symbol`, `--semantic-layer` and `--palette-name-regex` flags when configured. Remove `--report-only` for strict CLI checks.
- Local `HEAD` covers staged, unstaged and nonignored untracked files as they currently exist. Before the first commit it covers existing tracked and nonignored files. For a feature or CI run, pass the actual comparison commit via `IOS_UI_GUARD_BASE` (overrides `ui_guard.base`, default `HEAD`) or CLI `--changed-since`. Verify that base exists. A clean checkout compared with itself gives no feature coverage.
- The guard scans whole changed Swift files. Use context sources to resolve shared constants without reporting unrelated findings. Palette symbols and semantic layer globs detect direct access. Changed color sets are compared with configured catalogs for duplicate values and alpha variants. Naming uses a full regex match only when the project defines a convention. Without an approved pattern leave naming to review.
- A justified Swift exception uses `// ui-guard: allow LAY-04 — animated entrance, restored on completion` on the affected line or directly above it. Keep the rule ID and concrete reason. Review recorded waivers. Do not suppress a finding just to pass.
- Inspect `ui_guard` in the run manifest and `ui-guard.log` for findings and coverage. Report-only findings still produce `UI_GUARD_DIRTY`. With `enforced: true` the runner fails preflight on active findings. Execution and input failures remain failures in either mode. The matcher uses patterns and can miss violations or flag legitimate code. Review uncovered rules and check actual layout separately.
- Verify with an isolated fixture containing a changed screen using a static position and a color literal. Confirm warning and strict behavior, then fix both and rerun. For an existing guard verify the native command runs once and a failure propagates. Keep the command and comparison base discoverable from the project's UI instructions.
