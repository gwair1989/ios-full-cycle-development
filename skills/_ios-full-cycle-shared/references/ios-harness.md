# Configure the runner and isolate its resources

Apply the [command order](build-commands.md) before selecting a runner. During setup document actual project-relative commands per operation, the rule that selects each one and any required host-specific override. Keep local paths out of shared defaults. Preserve the configured test levels and the project's own timeouts, locking, worker limits and evidence handling. Adding a wrapper must not bypass the project gate.

Provide discoverable commands for prerequisite checks, bootstrap, build, tests and verification; retain existing names and wrappers when they cover these roles. Keep a single implementation used by local work and CI. If an existing runner already provides the required behavior, adapt it instead of introducing a competing one.

## Bundled runner configuration

Use this section only when adopting or maintaining the bundled runner. Start with [agent.py](../scripts/agent.py) and [its tests](../scripts/tests/test_agent.py) in project `scripts/` and `scripts/tests/`. Add optional helpers and matching tests individually. Keep package discovery, visual comparison and pipeline tools out of project test discovery. For an existing project runner, verify the isolation rules below.

The [base manifest](../config/agent-build.example.json) configures the shared Python runner. Use the actual project or workspace, scheme, configuration, deployment minimum, device selector and targets. Keep `scheme_path` for a required shared file. Omit it only for an automatically resolved scheme. The doctor checks an explicit file or resolves the name via Xcode and checks any configured plan. A single `test_targets` list or separate `unit_test_targets` and `ui_test_targets` are supported. When CI passes `-testPlan`, set `test_plan` to that exact name. The runner selects it for both build-for-testing and test-without-building and records it in the run manifest. Omitting the key uses the scheme default. If CI mandates particular plan configurations, set `required_test_configurations` to their exact names, for example `["English", "German"]`. This checks coverage without filtering the plan.

Optional `packages` run on the Mac. SwiftPM describes the test targets and their sources, including custom paths. XCTest runs with one worker to produce its xUnit report alongside Swift Testing results. Keep any configured `spec_command`, `sdd` and `formatter_timeout_seconds` that the project uses.

The [strict settings](../config/test-regime.example.json) are merged into the same project manifest only when installing the test regime. They set per-test and simulator-run budgets, a silence timeout, a foreign-simulator wait and the problem registry. Base preparation preserves existing values. The command timeout applies in both modes. A configured foreign-simulator wait or a one-run `IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS` override makes `verify` wait and then refuse. Without a wait it records other booted simulators and proceeds. A missing test duration is recorded by name and counts as an unverified budget for its test kind. The configured enforcement decides whether this fails the run.

The example manifest is illustrative: replace every Example path and inspect device/runtime availability. For a workspace replace `project` with `workspace`. A shared scheme file can still live inside a project. The runner requires a Git checkout and records `unborn` when there is no HEAD; never make a commit merely to satisfy a template. It runs SwiftFormat and SwiftLint with repository-owned configuration, and Python tests from `scripts/tests`. Generate those configs and entry points from existing conventions. Optional `install_tools.py` and `tool-downloads.json` provide pinned Apple Silicon downloads; verify release metadata when changing versions. Export `.agent-local/tools/bin` in the entry points before invoking installed tools. Ignore `.agent-local/`.

## Isolation

- Follow [Git workspace selection](git-workflow.md#choose-the-git-workspace). Use separate worktrees for concurrent independent edits. Preserve required local preparation inputs.
- Namespace DerivedData and writable SwiftPM checkouts by checkout and toolchain; concurrent writers need separate paths or a lock. Reuse a compatible owned cache under the existing lock; use a fresh cache for a stated diagnostic or isolation need.
- Give logs, xcresult and other artifacts a unique run ID.
- Create a dedicated simulator or use a real atomic lease. A name or a text note is not a lease. A global active MCP profile may be shared; verify scope before relying on it.
- Serialize or bound heavy jobs with a machine-level mechanism shared by participating wrappers. Python `fcntl.flock` works on macOS; keep its inode rather than deleting the lock file after release. Kernel locks release after crashes. Set a bounded waiting policy and avoid killing an owner.
- Clean only recorded owned IDs/paths. Never use shutdown/erase-all, global process killing or global DerivedData deletion.
- Preserve evidence after failures. Before deleting temporary resources, including successful-run caches or worktrees, save required logs, result bundles and artifacts outside them and verify the handoff links still work. Failed preservation blocks deletion. A SIGKILL or power failure cannot run cleanup; leave ownership metadata and require inspection before removing an orphan.

The default bundled runner permits one `xcodebuild` invocation at a time across participating repositories for the same user; format, lint, runner tests and package tests run outside that lock. Scripts outside the protocol are not controlled. Isolated storage is necessary even if execution is serialized.

After changing the runner, test isolation, real lock contention, failure propagation and owned cleanup. Verify [test results and logs](verification.md) on the final inputs.
