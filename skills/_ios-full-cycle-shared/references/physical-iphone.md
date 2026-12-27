# Check on a physical iPhone

Read the saved physical check mode and the affected feature's requirements before planning device work. Keep this decision independent of visual regression. A required device case is a project requirement for that route. Respect an explicit user choice for the current run and report any unmet project requirement.

| Mode | When to use the phone |
| --- | --- |
| `simulator-only` | Stay on the simulator. Record hardware coverage gaps without accessing the phone. |
| `on-demand` (default) | When requested or when an affected behavior needs real hardware, identify the specific check and obtain any missing access permission. |
| `required` | Verify the agreed physical routes before completing the affected change. Identify the relevant routes from the requirements. Clarify missing scope before accessing a device. |

Keep ordinary layout, navigation and automated tests on their existing paths. For camera capture, Bluetooth, biometrics, haptics, push delivery, performance or background execution, identify what must actually be observed on hardware. Use client doubles for deterministic tests. Do not add phone access to routine `preflight`, `quick`, `verify` or CI. Preserve existing required checks and simulator coverage.

1. Confirm the authorized device, app/build, routes and allowed test data. Reuse permission already granted for this scope. Neither a saved mode nor a connected phone authorizes access. Do not install, reinstall or replace an app without permission. Preserve user data. Never delete it. Obtain explicit authorization before real purchases, new permissions or other sensitive actions.
2. For an authorized device check, find `device-usage` in the live skill catalog and load its instructions using the exact registered name, including a plugin namespace if present. Avoid fixed paths, package names and duplicate installations. No Figma session is needed. Follow the user's chosen channel or use Device Hub first and iPhone Mirroring as fallback. Keep a single owner of device input. Never pass a physical identifier to simulator tools.
3. If the skill, permission, device or control channel is missing, continue available work. Use a documented authorized manual route when available. Otherwise record the affected step, what remains unverified and the next check. A successful simulator run cannot close a physical requirement.
4. Record physical results separately from simulator results in the existing change record. Include route, required or optional, neutral device alias, iOS, app build, channel, expected and observed result, coverage, status and evidence reference. Keep identifiers, personal data, logs and captures out of Git. For visual comparisons use reviewed full-resolution native iPhone captures. A Mac window screenshot documents control only.
5. Report any data changes and stop collectors started for this run. Apply the [recheck rules](../assets/project-workflow.md#recheck-after-changes) after edits. Required routes stay open until fully verified. Mark blocked, partial, not-run or stale cases explicitly. Report optional gaps separately.
