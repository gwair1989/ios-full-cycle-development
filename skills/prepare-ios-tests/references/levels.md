# Test targets, levels and budgets

Use these defaults only for new choices. Adapt sections 1–3 to the project for the [testing document](test-rules.md).

State the effective budget mode at the start. With enforcement on, exceeding a budget fails the run. During a report-only transition, name the outstanding violations and the agreed condition for enabling enforcement.

## 1. Where a test lives

| Target | Runs on | Holds |
| --- | --- | --- |
| `ExampleCore/Tests/ExampleCoreTests` | The Mac, through `swift test`: no simulator, no machine slot | Domain values, the rules computed from them, parsing, math and their fixtures. |
| `ExampleTests` | Simulator, hosted in the app | Feature and flow models with client doubles, live clients at a faked system boundary, build-setting guards. |
| `ExampleUITests` | Simulator, separate runner | The closed list of user routes. |

A test goes to the first row that can hold it. Give measured stage times and the observed time to the first test when available. A project without a local package has two rows.

Below the table, the closed list of UI routes: a numbered list, one line per route, each a path a user walks from launch to a result. A route is written to finish in about 20 s; 60 s is the limit. A state or an error path of one screen is a model test, not a route. Only the owner adds a route, because every route is paid in every run of the gate.

## 2. Levels

| Command | Runs | Simulator | Machine slot | Use it |
| --- | --- | --- | --- | --- |
| `scripts/preflight` | Format check, lint, runner tests, and the project's configured UI and specification checks | no | no | Before each commit. |
| `scripts/test-core [--filter REGEX]` | Builds the packages and runs their tests | no | no | In the red-green loop of pure logic. |
| `scripts/test --only TARGET[/SUITE[/TEST]]` | One build, then the named tests; repeat `--only` for more. Without `--only`, all configured simulator targets. No preflight or host SwiftPM tests | yes | yes | In the red-green loop of a model or of one UI route. |
| `scripts/quick` | Preflight, package tests, one build, the unit targets | yes | yes | When a piece of app code is finished. |
| `scripts/verify` | Preflight, package tests, one build, every test | yes | yes | Once, at the handoff. It is the gate. |
| `scripts/build [--strict-warnings]` | Compiles the app and configured test bundles | no | yes | To check compilation. Use the flag for a fresh build that enforces the warning gate. |
| `scripts/build-release` | Release build of the app; prints its path | no | yes | Before a milestone is accepted by hand. |

Leave out `scripts/test-core` in a project without a package and `scripts/build-release` when the owner declined the Release check. Keep the project's existing command names where they already cover a role. Link to the project-local command selection rules or adapt the [command order](../../_ios-full-cycle-shared/references/build-commands.md) here when missing. Document any wrapper exceptions.

After the table, explain that simulator checks compile once with `build-for-testing` for the Mac's architecture and then run tests from that build. Checks that need no slot run before the run queues for it. State where the run manifest lives and which evidence it records, including command timings, slot wait, slowest tests, budget violations, foreign simulators and the warning report.

## 3. Budgets and refusals

| Limit | Default | When it is crossed |
| --- | --- | --- |
| One package test | 1 s | The run fails and names the test. |
| One unit test in the app | 1 s | Same. |
| One UI test | 60 s | Same. |
| The test command of one run: its start-up and every simulator test | 480 s | The run fails. |
| A command that writes no output | 600 s | The runner stops it and records `stalled`. |
| A foreign booted simulator | `scripts/verify` waits 600 s in all, then refuses; it checks before the build and again before the tests | `scripts/test` and `scripts/quick` record it and run. |

- The values are in `config/agent-build.json`. Only the owner changes a budget or the route list.
- A test over its budget is made faster, moved to a cheaper target or split.
- A budget is wall time on a machine that may be busy. A test that normally takes more than a third of its budget is already too slow. A parameterized test counts as one test. The first UI test of a run also pays the first launch of the app, tens of seconds; a route keeps its budget when it runs alone.
- A refusal names the foreign simulator. Its owner shuts it down; a run stops only the simulator it created.
- With `"enforced": false` the runner reports every violation and passes. State in the document which mode is on and what turns enforcement on. A new or changed test meets its budget in either mode; its author reads the warnings of the run.
- Record the project's compiler warning mode. Ordinary Xcode builds report any diagnostics emitted for the files compiled in that run. `warnings.enforced: true` enables the gate on `verify`. The one-run `--strict-warnings` flag also enables it, using fresh DerivedData. Either strict path fails on a source warning within the checkout or an unavailable warning scan. Tool, linker and dependency warnings remain available in `warnings.other`. This check covers the selected iOS Simulator build. Host SwiftPM test targets require their own check.
