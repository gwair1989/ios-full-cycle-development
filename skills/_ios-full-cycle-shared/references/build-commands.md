# Choose build and test commands

Resolve build, focused tests, launch and final verification separately in the active checkout. Use the first applicable option in this order.

1. Explicit user instructions for this operation, including a required local wrapper.
2. Applicable project instructions in `AGENTS.md`, `CLAUDE.md` and current project documentation. Check the actual scheme and CI test plan.
3. Existing project scripts, Make targets or wrappers that cover the operation.
4. An available MCP tool whose verified capabilities cover the operation.
5. Direct system commands such as `xcodebuild` or `swift test` when permitted.

Preserve the workspace or project, scheme, configuration, destination and runtime, test plan, requested scope, time budgets, concurrency limits and resource isolation. Respect a runner that selects and owns its simulator. If a wrapper cannot express the workflow, use the project's designated command. If a mandatory entry point is unavailable and no permitted equivalent exists, report that check as blocked. A failed command remains a failure. Diagnose it through its logs and result ID before considering another run.

Reuse a successful build when the source and resources, dependencies, toolchain, settings, destination and required products match and remain available. A test run that built the app can cover a compatible build requirement. An app build alone cannot prove tests ran. Keep explicit clean runs, final verification and required CI intact. Use separate MCP capabilities for diagnostics, simulator control and screenshots without triggering another build. Record the selected command, effective inputs, outcome and any reused evidence in the change record.

For example, where instructions require `~/.local/bin/ios-build`, confirm its local help and run it from the project directory with the actual `--workspace` or `--project`, `--scheme`, `--configuration` and chosen `--simulator` and `--os` when applicable. Add `--test` for tests. Start with compact output and request `--get-errors <result-id>` for diagnostics. Use the project command for unsupported workflows such as an explicit test plan the installed wrapper cannot select. Never assume this wrapper exists on another host or add it as a CI prerequisite.
