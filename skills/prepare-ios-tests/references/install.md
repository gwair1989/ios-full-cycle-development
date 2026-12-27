# Install the requested test regime

## The regime

| Part | Content |
| --- | --- |
| Levels | `preflight`, `test-core`, `test --only`, `quick`, `verify`, `build`, `build-release`. Checks that need no simulator run before the run queues for the machine. |
| One build | `build-for-testing` once, for the architecture of the Mac; the tests run from that build. |
| Budgets | Seconds per package test, unit test and UI test, and for the simulator tests of a run. Enforcement follows the saved budget mode. |
| Compiler warnings | Xcode builds report warnings. The owner can enable strict `verify` to build with fresh DerivedData and fail on warnings in the project's compiled sources. |
| Refusals | A command with no output is stopped. The gate does not start beside a simulator it does not own. |
| Rules | Where a test lives, a closed list of UI routes, behaviour instead of appearance, no waiting for time. |
| Working order | The cheapest level that can fail for the change; the gate once, at the handoff. |
| Problem log | Every change records its problems in one format; a registry joins their causes across changes; `preflight` checks both. A repeated cause gets an owner. |

## 1. Measure

Reuse the [baseline](diagnosis.md) from the selected checkout. Keep the original gate and inputs available for comparison.

## 2. Ask the owner once

Read the engineering profile first. Reuse the recorded values. Ask about the remaining decisions together and give the recommended answer first.

1. **Budgets.** Recommended: the defaults in [levels and budgets](levels.md#3-budgets-and-refusals). When step 1 shows tests over them: the defaults, reported and not enforced until the list is empty.
2. **UI routes.** Propose the closed list from the product's main flows, as its specification or the owner states them. A UI test the project has that is a route is on the list. The routes and the unit tests together fit the budget of a run. The owner confirms the list.
3. **Local package for pure logic.** Recommended: yes. It edits the project file. In the `project.pbxproj` format the owner makes that link in Xcode; name this one step with the decision.
4. **Release build checked by hand at milestones.** Recommended: yes for a product with milestones.
5. **Compiler warnings.** For a new opt-in, recommend enforcing on `verify` once a fresh build of the selected scheme reports zero source warnings. Ask whether to enable enforcement when that baseline is clean. Start in report-only mode while warnings remain or the baseline is unknown.

Save the answers where the project records decisions, such as its engineering profile. Record each decision with its source and date.

## 3. Install the levels

The shared runner and tests live in `<shared-root>/scripts/`. For a project without the runner, adapt the [base configuration](../../_ios-full-cycle-shared/config/agent-build.example.json) using the [harness guide](../../_ios-full-cycle-shared/references/ios-harness.md).

- Runner: copy `agent.py` and `tests/test_agent.py` from the package. When the project's copy carries edits of its own (its `git log -- scripts/agent.py` shows them), port them onto the new runner and keep both sets of tests. Resolve conflicting local behavior with the owner before replacing it.
- Merge the [strict example settings](../../_ios-full-cycle-shared/config/test-regime.example.json) into the single project `config/agent-build.json`. Classify targets by product type, including Swift Testing with XCUIAutomation for UI routes. Check enabled targets and required configurations in the CI plan using [discovery](../../_ios-full-cycle-shared/references/discovery.md) before replacing `test_targets`. Apply the agreed budgets, compiler warning policy and journal paths. Retain the CI test plan and add `packages` for selected local packages. Write `warnings.enforced` as `false` while an agreed transition depends on the baseline in step 5. Preserve previously agreed settings on reruns.
- Add `scripts/preflight` and `scripts/quick`, plus `scripts/test-core` for a package and `scripts/build-release` for the Release check. Each passes its arguments to the runner. Keep the project's `scripts/build`, `scripts/test` and `scripts/verify` entry points and ensure they forward arguments such as `--only` and `--strict-warnings`.
- The package, when the owner agreed: [local-package.md](local-package.md).
- Problem log, by [problem-log.md](problem-log.md): copy `check_problems.py` and `tests/test_check_problems.py` beside the runner, add `problem_log` to the configuration, and create the registry. Changes whose logs predate the format go to `legacy`, and their causes into the registry.

Done when `python3 -m unittest discover -s scripts/tests` passes, `python3 scripts/check_problems.py` prints `problem logs ok`, and every level has its entry point.

## 4. Write the rules

Write all five sections from [levels and budgets](levels.md) and [test rules](test-rules.md) into the project's testing document, and the commands into its agent entry point and wherever else the project lists its commands. Write the entry format of [problem-log.md](problem-log.md) where the project describes a change's verification file, the registration step where it describes accepting a change, and a pointer to the registry into its agent entry point. A rule of the project that the regime replaces, such as the full gate after every edit, is removed. A rule that existing tests still need stays, marked as theirs.

Done when each section and the problem-log rules are there with the project's names and values, and each rule has one home.

Continue with [the audit, proof and handoff](verification.md) after the configuration and project rules are in place.
