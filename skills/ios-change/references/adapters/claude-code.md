# Adapter: Claude Code

Maps the core capabilities (`../../SKILL.md`) onto Claude Code tools.

## Capability map

| Capability | Claude Code |
|---|---|
| Call a sub-skill | `Skill` tool, with the name exactly as registered (plugin entries keep their `plugin:skill` prefix, directory-scoped ones their path prefix) |
| Enumerate skills | the session's available-skills listing + the user-invocable slash commands; never guess a name that is not there |
| Enumerate MCP tools | `ToolSearch` per role keyword (`"figma"`, `"figcraft"`, `"simulator build"`, `"review"`, …); deferred tools are loaded by `select:<name>` before the first call; a server listed as needing authentication counts as unavailable until it is authorized |
| Enumerate MCP resources / plugins | `ListMcpResourcesTool` / `ReadMcpResourceTool` for skills served as resources; plugin skills appear prefixed in the skills listing |
| Third-party Swift package documentation | Use the installed `find-docs` skill with `ctx7` when an API, behavior or migration needs verification. Read the affected target's version from the owning `Package.resolved`. Use `ctx7 docs` with `--language Swift` and `--tag` for a pinned release. For upgrades, compare public release notes or `ctx7 get-upgrade-guide` with the checked-out API. Verify version-sensitive details against the resolved source if the index returns a nearby version. Use only public library names and generic questions. |
| FigCraft file (only for FigCraft) | Use [the local reader](../../../_ios-full-cycle-shared/references/figcraft.md) and `figcraft-cli` or the verified FigCraft MCP engine. Skip Figma rows and declarations. |
| Check Figma MCP availability | `ToolSearch("figma")` → one `whoami` as the auth probe → a real `get_metadata` on the parsed parent node (the server is sometimes "connecting"); record transport, identity and the actual capabilities in the ledger |
| Ask the user | `AskUserQuestion`, batches of ≤4 questions per call; more than that → several calls |
| Subagent explorer | `Explore` (saved design evidence, comparison and code search) |
| Subagent worker | `general-purpose` with an explicit list of assigned files |
| Separate worktree only | Follow [workspace selection](../workspace-selection.md). Reuse existing checkouts. Use `EnterWorktree` only if it honors the selected external path and branch, otherwise use verified `git worktree add`. |
| Show/set build defaults | read the project's effective settings and runner selection. With MobileBuildMCP as the selected builder, inspect `session_show_defaults` before any scoped `session_set_defaults`. When that provider owns selection, pin the verified `simulatorId` and clear the name |
| Build / test / run | [Command order](../../../_ios-full-cycle-shared/references/xcode-capabilities.md#discovery) per operation. Follow explicit user instructions, project rules and suitable scripts or wrappers before MCP and direct system commands. |
| List simulators | selected provider's actual destination list; with MobileBuildMCP, `list_sims` and `simulatorId` (UDID) in defaults |
| Simulator UI input | independently discover observation/input/capture tools; MobileBuildMCP's `snapshot_ui` → `tap`/`swipe` uses `elementRef`, other providers follow their own schema |
| Preview rendering | independently discover Apple `RenderPreview` or another rendering route; verify destination/configuration per shared Xcode capabilities |
| Debugging / profiling / localization | optional roles from discovery, activated only for the corresponding scoped work |
| Physical iPhone control | bundled `device-usage` via its discovered name; use available desktop Computer Use and the skill's CLI workflow, never simulator-only input tools |
| Figma read acquisition | `get_metadata` once for the parent map; scoped `get_design_context` as the primary child read; `get_screenshot`, `get_variable_defs`, optional `get_code_connect_map` / `get_motion_context` only for evidence gaps; `download_assets` at stage 2 |
| Figma write boundary | never call `use_figma`, `add_code_connect_map`, `send_code_connect_mappings`, `upload_assets`, `create_new_file`, `generate_figma_design` without a separate explicit user request to modify Figma |
| Compact Strings inspection | `python3 <shared-root>/scripts/localization_context.py` (read-only `inventory/lookup/diff/validate`; root = the repo or owning scope) |
| UI Plan validation (add `--design-file "$file"` for FigCraft) | `python3 <skill-root>/scripts/ui_plan.py validate --plan <PLAN> --manifest <MANIFEST> --project-root <REPO> --phase <ui\|production>` |
| Finalize the branch | manually: final gates → ask the user → PR / merge / leave it, by their choice |

## Role bindings

Roles come from `../capability-discovery.md`. Only the pinned rows are fixed; every other row lists **candidates commonly registered in a Claude Code catalog** — verify each against this run's listing before use, and bind a better-matching or newer entry when the sweep finds one.

| Stage | Role | Candidates seen in Claude Code catalogs | Fallback |
|---|---|---|---|
| 1 | `feature-spec` | pinned `figma-feature-spec` | — |
| 1, 2, 3, 5, 8 | `design-source-read` | selected FigCraft reader or authenticated Figma MCP | no read path → blocker |
| 2 | `asset-import` | pinned `import-figma-assets` | — |
| 5–7, physical scope only | `physical-device-control` | bundled `device-usage`, exact registered name | report unavailable control; required physical UI checks stay blocked |
| 1, 3 | `design-to-code-workflow` | Load a workflow required by the chosen provider. For Figma prefer the official design-to-code skill. | Use the UI Plan and project conventions. Omit unsupported declarations. |
| 3 | `platform-design-translator` | a provider-specific SwiftUI translator (`figma-swiftui` and the like) | generic binding + the project's UI skills |
| 3, 4 | `platform-ui-idiom` | `pfw-modern-swiftui` | project documentation + precedent |
| 3, 7 | `app-architecture` | a discovered skill matching the documented or user-confirmed project architecture | implement the resolved architecture contract directly; unresolved → ask the user |
| 4 | `view-refactor` | a discovered skill for splitting and cleaning up oversized SwiftUI views | skip the conditional stage, record why |
| 5 | `visual-comparison` | bundled `figma-design-compare`, exact registered name | missing companion is a blocker; its internal reviewer fallback remains available |
| 6 | `adaptivity-check` | bundled `swiftui-adaptivity-check`, exact registered name | missing companion is a blocker |
| 3, 6 | `compact-layout` | bundled `swiftui-compact-layout`, exact registered name | required for compact fixes only |
| 7 | `test-authoring` | `pfw-testing` | the project's test conventions |
| 8 | `code-review` | `/code-review` | the built-in review path |
| 0, 2–8 | `build-run` | user-directed or project commands and wrappers | compatible Apple Xcode MCP or MobileBuildMCP, then permitted direct CLI |

The optional Xcode roles and fallback rules live in
[capability discovery](../capability-discovery.md); apply
[Xcode capabilities](../../../_ios-full-cycle-shared/references/xcode-capabilities.md#discovery)
before selecting a provider. Tool names above are examples; neither Apple MCP nor MobileBuildMCP
is required when the project has another working route.

For Figma only, stage 3 context stays `clientLanguages=swift`, `clientFrameworks=swiftui`; the exact mapping label goes only into `codeConnectLabel` of a separate `get_code_connect_map`.

Use the [shared preflight checks](../capability-discovery.md#preflight-checks).
