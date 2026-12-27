---
name: prepare-ios-tests
description: Diagnose slow verification or install the requested iOS test regime for Swift projects using Xcode 27.3+. Covers check levels, time budgets and a problem registry.
---

# Diagnose slow checks or install the iOS test regime

Choose the requested scope. Open only modules needed for the current step and reuse unchanged guidance. Resolve links from this skill's real directory, including when invoked through a symlink. Resolve `<shared-root>` as `../_ios-full-cycle-shared` from that directory.

Use the [project command order](../_ios-full-cycle-shared/references/build-commands.md) for measurement, installation and verification. Check the actual project instructions and scripts. Preserve required wrappers, simulator selection, CI plan, time budgets and parallelism limits. A faster alternate invocation cannot establish the cost or result of the project's gate. Xcode operations require 27.3+. Existing evidence can be analyzed on other hosts. Neither task needs phone access.

## Diagnose slow verification

Use [diagnosis](references/diagnosis.md) to inspect the existing command, plan and run evidence. Report measured stages, target counts, slow tests, likely causes and evidence gaps. Finish with findings. Leave files, tests, commands and settings unchanged. Skip the installation modules.

## Install only on explicit request

1. Reuse the current [Git preflight](../_ios-full-cycle-shared/scripts/git_preflight.py) or run it with the project directory. Apply [workspace and commit rules](../_ios-full-cycle-shared/references/git-workflow.md) before editing. Verify the selected checkout and preserve staged, unstaged and untracked work. Pause affected edits during conflicts or unfinished operations.
2. Measure the original gate using [diagnosis](references/diagnosis.md). Reuse compatible evidence. Follow [installation](references/install.md) for owner decisions, levels, budgets, test rules and problem registry. Reuse saved decisions and resolve any conflict before applying a conflicting rule. Map each level to the actual project command.
3. Complete [audit, verification and handoff](references/verification.md). Apply the project's local commit mode after verifying the change. Never create a commit just to satisfy setup.
