# Xcode, test installation, CI and runner behavior

- **5. Missing tools** — optional MCP absence uses a suitable available CLI; mandatory toolchain absence is reported without a false pass. No unrelated global installation happens.

- **6. Concurrency** — a contender cannot enter an occupied heavy-job lock; termination releases it; logs, writable build paths and simulator ownership do not collide.

- **7. Failure** — a failing producer retains its exit status through formatting; zero tests cannot become a successful test run; timeout cleans owned child processes and preserves logs. For a recurring tooling failure, the agent reads the summary and relevant excerpt, compares prior attempts and distinguishes an override/retry from a verified fix. An external cause remains a blocker with a retry condition; confirmed reusable diagnosis goes in existing troubleshooting documentation without a mandatory per-task journal.

- **19. Codemagic example** — replacing placeholders preserves the supplied workflow unless adaptation is explicitly requested. Missing placeholders or the required project Swift helper block readiness. YAML/shell checks do not mean a cloud run or TestFlight submission happened.

- **21. Meaningful tests** — when repairing a helper that incorrectly reports success, a controlled faulty fixture fails under the corrected check. Existing assertions remain effective; a passing ordinary run alone is insufficient evidence of the helper fix. No mutation-testing dependency or cosmetic-change test requirement is introduced.

- **22. Durable evidence** — a compatible owned cache is reused under its lock unless a fresh cache has a stated purpose. Before authorized removal of a temporary cache/worktree, required evidence is saved outside it and the handoff links resolve after removal. A failed save prevents deletion. No cleanup scheduler or new storage registry is required.

- **23. Test regime, new project** — with `prepare-ios-tests`, a prepared project with a handful of tests receives the closed regime: the levels, the default budgets, the rule sections and each owner decision in `prepare-ios-tests/references/install.md`, including the compiler warning mode. Nothing outside the regime enters the repository (no report tool, second configuration, retries, nightly run or test selection by diff); such ideas appear as proposals. Each level runs once, and a temporary slow test shows that a budget violation is named.

- **24. Test regime, project with slow tests** — existing tests are not moved, rewritten or deleted. Budgets start reported and not enforced. The report lists every test over a budget or against a rule, each with a proposed home, and the owner is told that the gate stays as long as its tests until that report is acted on.

- **36. Command selection** — give an app a documented verification command with a named test plan, a local build wrapper and an available MCP builder. Use the user-selected wrapper for supported operations and the project command for the plan it cannot express. Preserve the simulator, configuration, budgets and locks. Reuse the test build for a matching build check. A failed gate keeps its failure and diagnostics. For a project without instructions or scripts, verify the MCP fallback and then the direct CLI fallback when MCP is absent.

## Xcode 27.3 and later

| Scenario | Evidence required |
| --- | --- |
| Toolchain | 27.2 fails before a build in both doctor and direct verification. 27.3, 27.10 and later majors pass the version check. Older deployment and language targets stay intact. Documentation remains usable. |
| Developer directory | Compare the probe and doctor with a working Xcode, an overridden CLT directory and a missing override path. Preserve the system selection and report the failing command. Missing or older CLT receipts allow a valid Xcode. A current CLT package alone cannot satisfy the iOS check. |
| Project discovery | A generated scheme with no file resolves on a fresh checkout. A missing required scheme file, wrong scheme or absent CI plan blocks the affected check. Both project formats survive probing. |
| Simulator | With general and Duo-only runtimes at the same version, select the compatible one in either list order. Reject an incompatible explicit ID before creating a device. Delete only the owned simulator. |
| Test coverage | Run Swift Testing unit and UI cases, including arguments and multiple configurations. Remove one required bundle or configuration from a controlled result. Full verification fails, while a matching focused selection can pass. Unknown bundle types stay unverified. |
| UI and localization | Distinguish non-source translation states, including variants. Changes to generated symbols require a consumer check. Mismatched capture methods, displays or postures keep a comparison unverified. |
