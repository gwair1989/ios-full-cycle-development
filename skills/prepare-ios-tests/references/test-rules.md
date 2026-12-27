# The rules a project receives

Write [sections 1–3](levels.md) and sections 4–5 below into the project's testing document (`Docs/testing.md`, or the file the project already uses), with the project's own names, values and links. Replace `Example`, `ExampleCore` and the sample values. Keep one copy of each rule: when the agent entry point (`AGENTS.md`) needs one, it points to this document.

In section 4, link to the project's screen state review or adapt the [screen state guidance](../../_ios-full-cycle-shared/references/screen-checks.md#check-screen-states-and-transitions) there if missing. Use project-local links in the generated document.

For iOS apps, link section 4 to the existing physical iPhone policy. If missing, adapt the [physical iPhone guidance](../../_ios-full-cycle-shared/references/physical-iphone.md) there using the saved mode and project evidence location. Keep physical routes separate from the closed list of automated UI routes. Preserve the five sections and existing budgets.

## 4. Rules

- Test behaviour at a stable boundary: a pure function, or model intent → state and client calls with injected doubles.
- For each new or changed screen follow the project's state review. Exercise applicable transitions with controlled responses and no live internet. Test the user's retry action inside the model test. Keep visual checks in the change's evidence and preserve the approved routes and time limits.
- Inject clocks, dates, UUIDs and the calendar. A test waits for a condition, never for time.
- Each new test names the defect it catches. Keep assertions as strong as the requirement.
- A test asserts state and behaviour. Appearance is compared with the design by eye when a change is accepted.
- Keep XCTest and Swift Testing where the project uses them. Xcode 27.3+ supports `import Testing` with `import XCUIAutomation` in a UI test target. Use the target's product type for classification and the framework's own assertions. Preserve the plan’s crash handling and framework interoperability settings.
- A UI test is one route of the closed list. It finds elements by a stable non-localized `accessibilityIdentifier`, runs on test doubles chosen by launch arguments and uses a fast clock.
- Exercise hardware-dependent behaviour with client doubles in automated tests. Record the applicable physical route separately under the saved device policy. Use the optional `device-usage` skill only for authorized checks. Record actual device evidence or the remaining gap independently of simulator results.
- A failed test fails the run. A test that fails now and then is fixed or removed; the runner does not retry it.

A check that the owner keeps against one of these rules (for example a fixed text size test) is listed here as a named exception with its reason. Only the owner names an exception; any other test that breaks a rule goes to the report.

## 5. Working order

Run the cheapest level that can fail for what just changed:

1. Pure logic: write it in the package and loop on `scripts/test-core --filter <suite>`.
2. A model, a client or one UI route: loop on `scripts/test --only <target>/<suite>`.
3. Before each commit: `scripts/preflight`.
4. When a piece of app code is finished: `scripts/quick`.
5. `scripts/verify` once on the final inputs at handoff. If a later fix, rebase or configuration change affects those inputs, the previous gate is stale. Repeat the gate on the final inputs. Keep required CI and test plans intact.

After edits and on resume, trace shared dependencies and mark affected results stale in the current change record. Recheck affected cases at the cheapest sufficient level during development. Preserve applicable results with their original evidence. Expand coverage when impact is uncertain. A stale required result keeps the change open.

While a run is in flight, edit only documents: a run whose inputs changed is rejected.

## In the agent entry point

List commands and link the levels table in AGENTS. State whether budget violations fail verification or are currently reported. Keep thresholds and exceptions in the testing document.
