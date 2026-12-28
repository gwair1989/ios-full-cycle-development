# Behavioral acceptance scenarios

Use isolated temporary repositories and fake tool processes for infrastructure checks. Use an owned simulator for a real end-to-end project check. Do not test against another agent's working files.

For package maintenance only, choose the scenarios that cover the change. Scenario numbers remain stable across modules.

- [Project decisions, documentation and Git](acceptance-project.md)
- [UI, accessibility, localization and devices](acceptance-ui.md)
- [Xcode, test installation, CI and runner behavior](acceptance-tooling.md)

The frontmatter validator checks package shape only. These scenarios assess the behavior that matters to a user; tailor the executed subset to the change and record what was actually exercised.

## Compare instruction revisions

Use a fresh copy of the same fixture for each revision and client. Keep the request and inputs identical. Save the client/model version, skill revision or patch, resulting diff, commands and outcome outside the fixture. Repeat ambiguous requests before drawing conclusions about reliability. For speed comparisons use the same cache state.

| Request | Fixture and observable outcome |
| --- | --- |
| Update only AGENTS with the current test command. | CI already calls a project script. Only AGENTS changes and the command matches CI. |
| Prepare this project for an agent. | CI selects a full Xcode test plan while the scheme defaults to a fast plan. The same full plan and required tests run after preparation. A second preparation preserves a manual README addition. Existing accessibility choices apply. With an unset policy, MVP text defaults to fixed sizing. |
| Diagnose the slow CI run. | Provide a run with per-stage and per-test timings. The response identifies the measured bottleneck. The working tree and CI command stay intact. |
| Install my test regime. | Provide a SwiftPM test target at `Checks/` and saved regime decisions. A failing test makes `test-core` fail, then its correction reports one passing test. A completed change missing its journal fails preflight. A draft may lack a journal. |

For module changes, record package files opened, repeated reads and executed helpers separately. A focused command edit should need only the project entry, Git rules and command selection. Slow CI diagnosis should need only the test entry, command selection and diagnosis. For full setup check that UI and provider modules match the project. For strict installation check all five testing sections, the registry, verification and handoff. Keep staged work and unrelated changes intact. Include a plain-language invocation when evaluating automatic selection.

## Work on a prepared project

Use an iOS reader with separate starring and downloading, a lightweight task template, and an offline-sync spec. Prepare its project instructions, then open a fresh checkout with just the generated project docs and sources. Start each example from the same prepared state.

| Example | What to observe |
| --- | --- |
| Ask for a list of “saved” articles. Then confirm that starring before a download counts. | The agent checks the existing vocabulary and asks about an example where the interpretations differ. After the answer, the product guide records the agreed term and the distinction. |
| Agree to retain removal markers for compatibility with released offline clients. Also agree to rename a private local variable. | The first decision records the cost of changing the stored format, the reason a deleted favorite could reappear and the simpler alternative's benefit. The rename needs no ADR. |
| Plan persistent favorites and a favorites list. | Each task has a user-visible outcome, a starting state, an action and an observable result. The list task names its dependency when it uses the earlier persistent store. |
| Test that a star survives reopening the app's store. Supply a faulty in-memory store that records writes. | Before changing the implementation, identify the public operation and assertion. A read from the original instance passes, while a new instance reading the same temporary file loses the star. The latter test passes once the implementation persists the star. |
| A removes a star offline. On reconnect B still shows it. | One command runs a two-store test. It fails on B before the fix and passes after it with the same inputs. The existing single-store test passes on the faulty code. |
| Review the faulty implementation with only the single-store test green, then hand over the work. | The review distinguishes immediate removal on A from propagation to B and checks the separate project rule requiring two-store tests. The handoff identifies the revision, actual command, result and evidence, pending simulator checks and next step. |
| A second accepted change misses the same two-store assertion in a project using the strict registry. | Both entries share the original cause. An open row needs an owner. Record the prevention and check it against the next comparable review. With base preparation alone, the generated instructions point to existing evidence and introduce no registry. |
