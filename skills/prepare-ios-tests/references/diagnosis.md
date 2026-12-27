# Measure the existing verification command

Inspect the project instructions, CI invocation, selected test plan and run evidence. Preserve timeouts and test selection. Prefer existing evidence. For a missing measurement, use the authorized project check once. Identify what the evidence can establish before proposing a rerun.

1. Use a recent complete run of the same sources, command, plan, configuration, toolchain and destination. Preserve failure evidence and label partial measurements.
2. Report wall time per stage, including queue wait, build, boot and test command. Measure time to the first test only from the command start and an observed first-test event on the same timeline. When the event is missing, report the gap. Subtracting summed test durations includes teardown and double-counts overlapping tests.
3. For a local result bundle read `xcrun xcresulttool get test-results tests --path "<bundle>.xcresult" --format json`. For exported results use the available test records. Count cases per target and configuration. Use `durationInSeconds` when present. Keep arguments and repetitions separate from logical tests. Identify unavailable durations and absent required targets explicitly.

## Investigating a hang

Separate slow compilation, simulator boot and test work from application hangs. When an existing trace contains Hangs and Time Profiler, use `xcrun xctrace triage --input Run.trace --format markdown`. For SwiftUI or Swift Tasks, find tracks and graph names with `xcrun xctrace toc Run.trace`, then request a focused `xctrace show` with `--track`, `--object-graph`, `--seed` and `--depth`. Keep traces local. Profiling is optional and outside routine verification.
