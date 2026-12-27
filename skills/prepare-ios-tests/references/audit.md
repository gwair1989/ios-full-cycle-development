# Report on the tests a project already has

The regime is installed around the existing tests. They keep running, in place and unchanged. The report tells the owner which of them break a rule and where each could go. Acting on it is separate work that the owner orders.

## What day one changes, and what it does not

- Changes at once: work between handoffs uses the cheaper levels, and the app compiles once per run.
- Does not change: the gate still runs every existing test, so it stays as long as they are. It gets shorter as the owner acts on the report.

Use the [existing measurements](diagnosis.md) and the final verification manifest. Review `test_coverage`, `budget_violations` and `slowest_tests`. Use the agreed report-only transition while existing tests exceed limits.

## Read

Search the test targets for what the rules exclude. A match is a candidate; read the test before you list it.

| Rule | Signs in code |
| --- | --- |
| A test asserts behaviour, not appearance | `assertSnapshot`, `ImageRenderer`, `UIHostingController`, `drawHierarchy`, image comparison, layout measurement |
| A test waits for a condition | `sleep(`, `Task.sleep`, `Thread.sleep`, fixed delays, expectations with long timeouts |
| A UI test is one route of the closed list | a UI test that checks one screen's state or an error path |
| Pure logic is tested without a simulator | an app-hosted test whose subject imports only Foundation |
| A test controls its inputs | the real clock, `Date()`, `UUID()`, the network, shared `UserDefaults` |

## Report

Put the table where the project records this change, or in `Docs/testing-audit.md` when it is long.

| Test | Kind | Seconds | Rule or budget | Proposed home |
| --- | --- | --- | --- | --- |
| `ExampleUITests/SettingsTests/testErrorBanner()` | UI | 48.2 | Not a route: one screen's error path | A model test of the settings model |

A proposed home is one of: make it faster, move it to a cheaper target, split it, replace it with a named cheaper test, or remove it with the owner's word. Group tests that share one cause.

Close the report with three numbers: tests over a budget, tests that break a rule, and their measured durations. Label overlapping durations separately from elapsed wall time.

## Turning enforcement on

When the report is empty, whoever emptied it sets `"enforced": true` and says so in the testing document; the owner agreed to that with the first decision. From then on a test over its budget fails the run.

## Compiler warnings

During installation, reuse a fresh-build report from the installed runner for the current inputs and the same scheme, configuration, build targets and test plan. Otherwise run `scripts/build --strict-warnings` on the current checkout. This uses fresh DerivedData and compiles the configured Xcode targets without booting a simulator. The `REPORT` line points to the manifest. Use `warnings.source` and the run ID if `commands` shows Xcode completed with exit code `0`, including when the warning gate failed. An incomplete or failed Xcode build, `warnings.error` or a missing scan leaves the baseline unknown.

If the owner agreed to a new opt-in after a clean baseline, set `warnings.enforced` to `true` when that build reports zero source warnings and record the decision in the testing document. Until then use report-only mode. Use the same fresh-build command to confirm the baseline after fixes. Preserve an already agreed enforcement setting on reruns.
