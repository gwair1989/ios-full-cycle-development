# One package for Codex and Claude Code

Use this guide for installation, discovery or switching clients. The workflow itself stays in `SKILL.md`; do not maintain separate Codex and Claude versions.

## Install or expose the package

Use one installation method per client. Install the `ios-full-cycle-development` plugin as a unit or run `./install.sh --target "$HOME/.agents/skills" --copy --skill prepare-ios-project` from the distribution. Use `$HOME/.claude/skills` for standalone Claude Code skills. Repeat `--skill` for other entries, including `prepare-ios-tests`. The installer supplies the shared sibling folder. Preserve the complete set when moving a copy.

Select the exact live skill name in the host. For Codex the plugin invocation is `$ios-full-cycle-development:prepare-ios-project`. Portable copies use `$prepare-ios-project` or `/prepare-ios-project`. A Codex symlink pointing into the plugin can retain its namespace. Use the name reported by the active client. Check old installations for collisions before switching.

## Run the shared workflow

The package uses plain `name` and `description` frontmatter. `agents/openai.yaml` supplies optional Codex UI metadata; Claude Code does not need it. The workflow does not depend on Claude-specific substitutions, slash commands from other packages, MCP tool names or permission overrides.

Obtain the loaded package path from the active client, then resolve its scripts, references and assets from there. Keep the target project as the working directory for its own commands. Use callable tools actually exposed in the session; use installed CLI fallbacks and ordinary chat questions when necessary.

Store durable decisions and verification in the project, so a handoff to another client does not require the earlier conversation. Reuse those decisions and inspect current changes before continuing.

For workspace inspection and MCP queries in Xcode 27.3+, use [project discovery](../../_ios-full-cycle-shared/references/discovery.md).

## Project instruction loading

Keep common policy in AGENTS. A relative CLAUDE symlink works for shared-only content; a CLAUDE file importing `@AGENTS.md` preserves additional Claude-specific instructions. Edit AGENTS directly when CLAUDE is a symlink.

Some Claude Code configurations read AGENTS natively; others select CLAUDE instead. Do not assume both files load automatically or change user-wide settings to force it. Preserve a verified arrangement, and inspect applicable nested files and imports. See [Claude Code project memory](https://code.claude.com/docs/en/memory).

## Verify at three levels

1. Package: metadata, references, relative paths and fixtures pass `./check.sh`.
2. Discovery: in each installed client, inspect its skill list and confirm the loaded path is this package, not another same-named installation. Each skill of the package appears once. Use current client help; restart/reload if necessary. Record client versions and observed results separately.
3. Behavior: in an isolated project, exercise an authorized preparation scenario from [acceptance.md](acceptance.md) in each client. Record actual changes and checks. Discovery alone is not a successful preparation, iOS build or cloud run.

If a client or its authenticated execution is unavailable, report that check as not run rather than implying cross-client end-to-end validation.
