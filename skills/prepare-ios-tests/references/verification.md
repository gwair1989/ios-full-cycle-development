# Verify the installed test regime

## 5. Report on existing tests and compiler warnings

Existing tests stay as they are, in place and unchanged: what they need is the owner's decision. Your work on them is the report of [audit.md](audit.md).

Measure the warning baseline with the installed runner using [audit.md](audit.md#compiler-warnings). Apply the owner's decision based on the result and record the mode in the testing document.

Done when the report names the tests that break a rule or exceed a budget and proposes a home for each. Include the warning count and its run ID or explain why the baseline is unknown.

## 6. Prove it

1. The runner's tests pass.
2. A temporary slow test shows that a budget violation is caught and named in the mode the project is in: a failed run when budgets are enforced, the warning when they are not. Use the cheapest level that runs it. Remove the test.
3. A temporary change folder whose log has an entry without its `- Cost:` line fails `scripts/preflight` at the step `problems`. Remove it.
4. Each installed level passed once on the final sources: `scripts/test` with `--only` for one fast suite, and `scripts/verify` last. Check the manifest's `test_coverage` against the selected plan, required targets and configurations. Reuse that result while its inputs remain current.
5. In a project with tests over a budget, `budget_violations` of that run names the tests of the report.
6. Check the compiler-warning decision against the fresh baseline and the final `verify` manifest. If enforcement is on, that run uses fresh DerivedData and records `warnings.enforced: true` with no source warnings. If report-only mode is on, the final run records `warnings.enforced: false`.

Done when line 1 has its test count and lines 2 to 4 a run id for each run. A check that did not run is reported as not run.

## Handoff

The final message has these parts, in this order:

1. The gate before and after, in seconds, per command.
2. The levels installed, and the problem log: the registry's path, the causes listed from earlier logs, the `legacy` changes.
3. The [owner decisions](install.md#2-ask-the-owner-once), including compiler warning mode.
4. The report on existing tests, with counts per rule and a link. Include the compiler warning baseline and its run ID. While tests are over budget, state that the full gate still runs them.
5. What was not verified.
6. Proposals beyond the regime, if any.
