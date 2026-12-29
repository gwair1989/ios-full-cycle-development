---
name: prepare-ios-project
description: Prepare or upgrade an existing Swift iOS project for agent work in Codex or Claude Code with Xcode 27.3+. Use for project instructions, spec-driven development, reproducible build and test commands, local SourceKit-LSP setup and isolated verification.
---

# Prepare an iOS project

Choose the scope first. Open a linked module only when its condition applies. Reuse unchanged guidance. Resolve `<shared-root>` as `../_ios-full-cycle-shared` from the real skill directory and run project commands in the selected checkout. Preserve existing decisions, manual edits, architecture, folders and mandatory checks. Xcode operations require 27.3+ locally and on CI. Report unknown or incompatible environments and continue independent documentation work.

## Choose one starting point

- **Review** the requested area and report findings with evidence. Leave the project unchanged.
- **Focused edit** — check the checkout below and inspect the relevant project instructions and source of truth. For a command correction use [command selection](../_ios-full-cycle-shared/references/build-commands.md) and the actual CI or script. For other requests select only matching topics below. Change only the requested guidance, check links, walk through the affected scenario and review the diff. Treat this as one verified milestone. Stop without setup, a general interview or simulator work.
- **Slow checks or an explicit test regime request** — use `prepare-ios-tests`. Diagnosis ends with findings.
- **Install this skill or troubleshoot discovery** — follow [client setup](references/hosts.md).
- **Full preparation** — check the checkout, then follow the stages below. Reconcile previous work on reruns. Ask only about unresolved consequential choices.

## Before editing

For full preparation run `python3 "<shared-root>/scripts/probe.py" "<project-root>" --summary`. For focused edits run [git_preflight.py](../_ios-full-cycle-shared/scripts/git_preflight.py) with the project directory. Read the Git report and apply [workspace and commit rules](../_ios-full-cycle-shared/references/git-workflow.md). Repeat after switching or resuming. Preserve staging and local changes. Pause affected edits during conflicts or unfinished operations. Never create a commit just to satisfy setup.

## Full preparation

1. Establish the [project, toolchain and test plan](../_ios-full-cycle-shared/references/discovery.md) and [command for each operation](../_ios-full-cycle-shared/references/build-commands.md). Preserve signing and deployment settings.
2. Record missing decisions in the engineering profile, including `git_workspace_mode` (default `auto`) and `git_commit_mode` (default `manual`). Reuse [the requirements workflow](../_ios-full-cycle-shared/references/workflows.md) and active changes. Recommend lightweight Markdown for a new setup.
3. Prepare [README, AGENTS and CLAUDE](references/documents.md) with [maintenance rules](../_ios-full-cycle-shared/references/maintenance.md). Adapt the [change template](../_ios-full-cycle-shared/assets/project-workflow.md) for acceptance, review, rechecks and handoff. Keep one home per rule and project-local links that work without this package. Preserve external slash commands.
4. For every local Xcode project, include [SourceKit-LSP setup](references/sourcekit.md) after the first successful build below. Reuse the selected container, scheme and DerivedData. SwiftPM-only packages need no buildServer.json.
5. Apply the relevant topics below. For instructions-only work document practices without installing tools. Keep product changes and audits within scope.

| When applicable | Module to use |
| --- | --- |
| iOS app | Save [physical iPhone policy](../_ios-full-cycle-shared/references/physical-iphone.md) and affected routes. Setup grants no device access. |
| UI | Record [conventions and appearance](references/ui-conventions.md), [accessibility and fixed sizing](../_ios-full-cycle-shared/references/accessibility.md), [states and adaptivity](../_ios-full-cycle-shared/references/screen-checks.md) and [visual comparison policy](../_ios-full-cycle-shared/references/visual-regression.md). |
| SwiftUI | Reuse the [layout and color check](references/ui-guard.md) or start report-only. |
| Localized resources | Preserve ownership and set up [batched edits and checks](references/localization.md). |
| Runner setup or changes | Follow [configuration and isolation](../_ios-full-cycle-shared/references/ios-harness.md). Pin new tools. Keep strict settings opt-in. |
| CI | Prepare only the [selected provider](references/ci.md) locally. Do not connect accounts, publish or push. |

## Verify full preparation

Follow project links from AGENTS for a representative change. Check architecture, acceptance coverage, conventions, UI policy and documentation impact separately from build results. For visible changes perform applicable checks, including bounded text sizing when required.

Exercise actual bootstrap, build and required tests. Follow [verification](../_ios-full-cycle-shared/references/verification.md) for plan coverage, exit codes, logs and result bundles. Verify semantic navigation separately and record any SourceKit-LSP gaps. Distinguish local checks from cloud runs. Report missing, failed, skipped or unverified checks.

Review the final diff and rerun safety. Recheck stale results. Apply the selected commit mode at verified milestones and record inputs, evidence and commit outcome. Close a change only after acceptance and verification. Link the entry point, evidence and remaining gaps.
