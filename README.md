# iOS Full Cycle Development

**English** · [Русский](README.ru.md)

`ios-full-cycle-development` brings 11 skills to Codex and Claude Code for working on existing Swift and SwiftUI apps. Use `ios-change` to take a feature or bug fix from requirements through verification, or call any skill directly. You can fix a logic bug or build a screen from written requirements without Figma.

[Download the interactive HTML guide](https://github.com/gwair1989/ios-full-cycle-development/releases/download/v0.1.0/best-practices.html) · [Русский](https://github.com/gwair1989/ios-full-cycle-development/releases/download/v0.1.0/best-practices.ru.html) · [Source file](docs/best-practices.html)

Each file works offline. Switch between English and Russian without losing your selected prompt, client, form entries or review checklist.

## Install the plugin

Clone the repository into a directory you can keep for future updates.

```sh
git clone https://github.com/gwair1989/ios-full-cycle-development.git
cd ios-full-cycle-development
```

If you downloaded a ZIP archive, extract it and open the directory containing `plugin.json`. Run the commands for your client from that directory and keep it after installation.

**Codex**

```sh
codex plugin marketplace add "$PWD"
codex plugin add ios-full-cycle-development@ios-full-cycle-development-local
```

**Claude Code**

```sh
claude plugin marketplace add "$PWD"
claude plugin install ios-full-cycle-development@ios-full-cycle-development-local
```

Start a new session in your app's directory. Select a skill by its full name, including the `ios-full-cycle-development:` prefix. Installation registers the commands. The agent works on your project, reads Figma or interacts with a device only when requested.

## Example requests

Each line is a separate Codex request. Use the same change ID to resume work.

```text
$ios-full-cycle-development:prepare-ios-project Prepare this project. Keep the current architecture and CI test plan.
$ios-full-cycle-development:ios-change Favorites disappear after the app restarts. Reproduce the bug, then fix it.
$ios-full-cycle-development:ios-change Build the search flow from <Figma URL>. Use change ID search-retry. UI only for now.
$ios-full-cycle-development:ios-change Resume search-retry. Tapping Retry must send exactly one request.
$ios-full-cycle-development:swiftui-adaptivity-check Check the search screen at all supported sizes. Report findings only.
```

In Claude Code, put `/` before the same full skill name.

```text
/ios-full-cycle-development:prepare-ios-tests Find out why verification takes 15 minutes. Leave the project unchanged.
/ios-full-cycle-development:figma-feature-spec Write a specification from <Figma URL>.
```

## Choose a skill

| Skill | What it does |
|---|---|
| [ios-change](skills/ios-change/SKILL.md) | Start or resume a change and verify the acceptance scenarios, with or without Figma. |
| [prepare-ios-project](skills/prepare-ios-project/SKILL.md) | Review or configure project instructions, build commands and documentation. |
| [prepare-ios-tests](skills/prepare-ios-tests/SKILL.md) | Diagnose slow checks. Configure test levels and time budgets on explicit request. |
| [figma-full-cycle](skills/figma-full-cycle/SKILL.md) | Enter the Figma workflow directly using the original skill name and stages 0–8. |
| [figma-feature-spec](skills/figma-feature-spec/SKILL.md) | Turn a design into a specification, scenarios and an asset inventory. |
| [import-figma-assets](skills/import-figma-assets/SKILL.md) | Import artwork into an Xcode asset catalog. |
| [figma-design-compare](skills/figma-design-compare/SKILL.md) | Compare the implementation with a specific version of a Figma design. |
| [swiftui-adaptive-layout](skills/swiftui-adaptive-layout/SKILL.md) | Build or review adaptive SwiftUI layouts. |
| [swiftui-compact-layout](skills/swiftui-compact-layout/SKILL.md) | Measure and adjust a screen to fit shorter displays. |
| [swiftui-adaptivity-check](skills/swiftui-adaptivity-check/SKILL.md) | Check layouts across screen sizes, UI states and supported configurations. |
| [device-usage](skills/device-usage/SKILL.md) | Run approved checks on a connected iPhone through Device Hub. |

## How a change works

1. The agent checks the working directory, Git state, module instructions, active change and project commands. It reuses existing decisions and runs full project setup only on request.
2. For a bug fix, the agent reproduces the issue, makes a focused change and checks related scenarios. For a screen described in text, it checks the UI against the acceptance criteria and looks for regressions.
3. The [Figma workflow](skills/ios-change/references/figma.md) keeps stages 0–8. In `ui-first` mode the agent stops after UI verification at stage 6 and records `prototype/UI-only`. When you supply the remaining requirements, it resumes the same change and rechecks affected states.
4. The agent links each required scenario to its result, runs project checks and reports missing verification and CI status separately. Publishing, opening a pull request and merging each require separate approval.

Figma changes use the existing requirements document, `docs/<feature>_PIPELINE.md` and `docs/<feature>_UI_PLAN.json`. On resume, the [validator](skills/ios-change/references/ui-plan-contract.md) checks the original base commit, Figma file, node, design version and link to the active change. The `--check-recorded` option verifies the recorded plan path, schema, phase, status and SHA-256 digest. For a small fix without a design, use the project's existing change record.

## Install individual skills

The plugin includes every skill. To install a selection, run `install.sh` separately. With `--copy`, use short commands such as `$prepare-ios-tests` in Codex or `/prepare-ios-tests` in Claude Code. For symlinks, Codex may keep the plugin prefix. In the version tested, that command was `$ios-full-cycle-development:prepare-ios-tests`. Use the name shown by your client.

```sh
# Preview the installation without writing files
./install.sh --target "$HOME/.agents/skills" --copy --skill prepare-ios-project --dry-run

# Install two skills for Codex
./install.sh --target "$HOME/.agents/skills" --copy --skill prepare-ios-project --skill prepare-ios-tests

# Install a portable copy for Claude Code
./install.sh --target "$HOME/.claude/skills" --copy --skill swiftui-adaptivity-check
```

- The installer creates symlinks in `~/.claude/skills` by default. Use `--target` to choose another directory. Omit `--skill` to install all skills. If you move a `--copy` installation, keep the skills and their dependencies together.
- The [dependency list](tools/skills.json) determines what gets installed. For example, `prepare-ios-tests` needs only the shared files. `ios-change` also installs six design and SwiftUI skills. Add project preparation, test setup and iPhone control separately as needed. `_ios-full-cycle-shared` contains scripts and references and has no command of its own.
- If an existing entry conflicts, the installer stops before replacing files. After reviewing the differences, use `--force` to move conflicting entries into `.skill-backups` beside the target directory. `--uninstall` removes only symlinks to this checkout, preserves copies and unrelated links, and blocks removal of skills still required by another installed skill.

## Migrate from earlier versions

Keep the original sources until you verify the new installation. Enable one version of each skill per client to avoid duplicate suggestions. Review local changes before disabling an older version.

| Previous Codex command | New plugin command |
|---|---|
| `$prepare-ios-project` | `$ios-full-cycle-development:prepare-ios-project` |
| `$prepare-ios-tests` | `$ios-full-cycle-development:prepare-ios-tests` |
| `$figma-full-cycle:figma-full-cycle` | `$ios-full-cycle-development:figma-full-cycle` or `$ios-full-cycle-development:ios-change` |
| `$figma-full-cycle:figma-design-compare` | `$ios-full-cycle-development:figma-design-compare` |

For other Figma commands, only the prefix changes. To resume work, provide the existing change ID or path. The plugin supports pipeline manifest schema 17 and UI Plan schema 1. The [resume procedure](skills/ios-change/references/resume.md) preserves the original base commit and history. Update any scripts in your app separately. Installing the plugin leaves them untouched.

## Repository layout

Each command lives in [`skills/<name>/`](skills) with its own `SKILL.md` and `agents/openai.yaml`. Keep files with the skill that uses them.

| Directory | Contents |
|---|---|
| `skills/<name>/references/` | Instructions for specific tasks. The client adapters and Figma stages live under [`ios-change/references/`](skills/ios-change/references). |
| `skills/<name>/assets/` and `templates/` | Files to adapt or copy into an app, such as the [CI example](skills/prepare-ios-project/assets/ci) and [change templates](skills/ios-change/templates). |
| `skills/<name>/scripts/` | Helpers and their tests in `scripts/tests/`. |
| [`skills/_ios-full-cycle-shared/`](skills/_ios-full-cycle-shared) | Common checks, configuration, references and assets used across workflows. |
| [`tools/`](tools) | Installer, skill dependencies, package validation and installation tests. |
| [`docs/`](docs) and [`assets/`](assets) | Offline guides and the plugin icon. |

## Requirements and verification

- Scripts require Python 3.9+. The package requires Xcode 27.3+ for Xcode operations on macOS and in CI. It uses the project's own commands and test plan.
- Reading designs requires an authenticated Figma MCP connection. Stage 5 of the full workflow also checks for `FIGMA_ACCESS_TOKEN`. Keep token values out of change records and messages. Physical iPhone testing requires separate authorization and a suitable connection.
- Package tests require macOS, Git, Swift, `sips` and Node.js 22+. Run `./check.sh --quick` with one Python interpreter or `./check.sh` to test the available Python versions. These tests use temporary directories and local fixtures. Verify the actual app, design access and cloud CI as part of each project task.
- This package combines `prepare-ios-project` (`9bf69b2`) and `figma-full-cycle` 1.4.2 (`eb17f08`). See [LICENSE](LICENSE) and the [device-usage license](skills/device-usage/LICENSE).
