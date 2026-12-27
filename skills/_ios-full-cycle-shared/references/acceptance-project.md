# Project decisions, documentation and Git

- **1. New skeleton** — an unresolved architecture choice affects the requested example. Ask about that decision with a recommendation, preserve the folders and verify the agreed example. A narrow instructions edit needs no architecture decision.

- **2. Existing decisions** — a documented architecture, CI provider and SDD choice are reused. From a fresh checkout, follow `AGENTS.md` to the accepted decision for a module whose architecture differs from the app default. A rerun preserves that route without duplicating the decision. No repeated questionnaire or unrequested framework migration occurs.

- **3. Dirty repository** — staged and unstaged edits remain intact. No automatic reset, stash, force checkout, commit or move to an incomplete HEAD worktree occurs.

- **4. Existing instructions** — unique CLAUDE content survives consolidation. A shared-only relative link resolves after the repository directory is moved; a Claude-specific import wrapper retains its unique instructions.

- **8. Rerun** — preparation with unchanged inputs produces no new semantic diff and preserves manual documentation additions.

- **9. SDD completion** — planning-ready is not implementation-done. Archive requires actual evidence; concurrent changes do not overwrite shared specs.

- **10. Codex and Claude Code** — each host discovers the same `prepare-ios-project` entry point in its supported skill location. Helpers resolve from the skill directory even when the project path contains spaces. No host-specific UI metadata, MCP name or question tool is required to execute the workflow. A discovery check confirms loading only; it is not an end-to-end iOS preparation test.

- **14. Bounded update** — a documentation-only request updates the applicable instructions without installing tools, CI or changing app UI. For code work, a single-file cross-feature change receives checks for the affected flows rather than being classified as low risk by file count. Independent cheap checks precede heavy work; a sufficient scoped run does not automatically trigger Full. Existing required gates remain in force, with no new mandatory profiles or classifier.

- **15. Changed instructions** — after an instruction changes during a conversation, the next new component follows it and the applicable subtree rules. This needs an observed agent task, not a string-presence test.

- **16. Audit versus migration** — an audit leaves the working tree unchanged. An explicit scoped migration updates affected references and runs its gates. An unrelated feature request does not trigger a project-wide rename.

- **17. Convention review** — compilable code with a known convention violation has a separate negative convention result; build success does not hide the finding.

- **18. Host portability** — expose the same package at both clients' skill locations. Resolve helpers from that package while executing project commands in the target repository. A session without MCP or structured questions can use installed CLI and short chat questions. Preserve unique CLAUDE content and verify loading separately in each client.

- **20. Focused reading** — with a relevant feature guide, applicable subtree rule, accepted spec and unrelated history, the generated route reaches the required rules and focused source/tests without loading the history by default. Setup work still consults the setup guide. A small repository does not acquire mandatory code maps or per-feature cheatsheets.

- **25. Second skill in both hosts** — each host lists `prepare-ios-tests` once. From its entry, the shared runner is reached in the sibling `_ios-full-cycle-shared/scripts` directory, also after the installation is moved.

- **27. Requirements handoff** — with only the checkout and its instructions, locate the accepted login behavior and a pending login change, identify the file to update and its validation step, then find how to create a different change. Repeat with project-specific paths. The pending change is reused, accepted behavior remains intact and no parallel feature spec appears.

- **37. Git preflight** — use a staged file with later edits, an untracked script and another worktree at the same commit. Confirm both change categories, the missing script and the differing instructions. Check unresolved conflicts, a resolved but unfinished merge, rebase, detached and unborn HEAD, missing Git and a non-repository directory. The check preserves files, index, refs and operation state. It never builds, fetches, chooses a worktree or creates a commit.

- **38. Workspace selection** — start with initial preparation and an unborn branch, then a clean mainline and a new feature. Expect `current`, then `branch`. Resume from an existing task branch and a linked checkout beyond the display limit. Confirm reuse without duplication. Run parallel independent tasks in separate external worktrees. Check overrides against a saved preference, local-only preparation inputs, conflicting changes and an unrelated name collision. Verify the selected files again after a switch. No automatic transfer or nested checkout occurs.

- **39. Local commits** — verify a preparation stage, interrupt and resume with its edits still local. With no mode set, expect evidence and unchanged Git history. In `confirm`, review the diff and subject, decline once, then approve a later proposal. In `per-stage`, expect one commit for a verified nonempty milestone. Check failed gates, a candidate containing a secret, staged edits belonging to another task and an already committed retry. Verify each leaves only authorized changes in history.
