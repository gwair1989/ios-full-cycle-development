# Git workspace and local commits

## Inspect the checkout before editing

On start, resume or a directory change, check the actual project directory, repository root, branch, last commit, staged and unstaged changes, untracked files, conflicts and existing worktrees. Use local read-only commands such as `git --no-optional-locks status --porcelain=v2 --branch --no-ahead-behind --untracked-files=all` and `git worktree list --porcelain`. Check merge and rebase markers using `git rev-parse --git-path` for the current checkout. Keep this inspection independent of builds and remote access.

Preserve existing edits and staging. Report conflicts and unfinished operations before touching affected work. Verify that required project instructions, docs, settings and scripts are present and usable here. Compare relevant local preparation changes with the original directory when changing checkouts. Equal commits alone cannot establish that those files match. If Git or HEAD is missing, identify which steps remain possible. Do not initialize, commit, move files or change branches as part of this check.

For a candidate branch run [git_preflight.py](../scripts/git_preflight.py) with the project directory and `--task-branch`. Use repeated `--check` paths and `--compare-with` across checkouts. Inspect external symlinks separately. Check truncated lists before concluding a branch or path is absent. Treat inspection errors as unknown.

## Choose the Git workspace

Use the user's explicit choice for this task, then the project's documented `git_workspace_mode`, then `auto`. Keep a one-time override local to the task. Read-only work stays in place. Plan the choice during inspection and apply it only after validating the task.

| Mode | Editing location |
|---|---|
| `current` | Stay in this directory on the current branch. |
| `branch` | Use a dedicated task branch in this directory. |
| `worktree` | Use a dedicated task branch in a separate checkout. |
| `auto` | Apply the rules below. |

Identify the task by its change ID, recorded branch and project naming rules. Check local branches and **all** worktrees, including any assigned by the host. Verify that a match belongs to this task. A matching slug alone is insufficient. If the name is taken by unrelated work, ownership is unclear or an explicit mode conflicts with the existing checkout, agree on a safe location first.

**In auto mode**

1. Stay in place for initial preparation, outside Git or before the first commit. Keep Git-dependent steps pending where unavailable.
2. Resume in the verified task checkout, including an existing worktree or the current task branch. Reuse the recorded base. For an existing task branch with no checkout, use it in place when safe or in its own worktree for parallel tasks.
3. Give each independent concurrent editing task a separate worktree. For one new feature on a clean mainline, choose `branch`. Otherwise stay in place for compatible edits. Verify the intended base before starting a feature from an unrelated branch or detached HEAD.

**Safety takes priority in every mode.** Preserve staged, unstaged and untracked preparation work. If required inputs exist only here, stay here in `auto` for a single compatible task. If isolation would lose those inputs, concurrent edits would overlap, or unrelated changes could conflict, ask how to isolate the work before proceeding. Never switch at risk to local edits, force a checkout, recreate a branch, stash or transfer uncommitted files automatically.

For a new branch use the project's naming convention and verified base. Reuse existing branches by name without a creation flag. If the branch is checked out elsewhere, use that verified location when compatible. Never nest worktrees. Use an external host-approved directory for a new one. If a mode cannot be applied safely, report the reason and agree on an alternative.

Verify the actual branch, directory and required files before editing and on resume. For an in-place switch, note required file versions and permissions beforehand and compare afterward. For another checkout, compare against the original directory. Re-read changed instructions and pause work that needs missing inputs. Record the chosen mode and effective location in the task record, keeping machine-specific paths local.

## Choose when to commit

Read the project's documented `git_commit_mode`. Use `manual` when unset. An explicit user instruction for this task takes precedence. Keep a one-time request scoped to the named changes. Record the project preference in the project's existing guidance and any task override with the change.

| Mode | When to make a local commit |
|---|---|
| `manual` (default) | Only on the user's direct request. Record stage results and continue after required checks pass. |
| `confirm` | After a verified stage with changes, show the proposed diff summary, files and commit subject. Wait for approval of that specific diff before committing. A decline or pending answer leaves the files in place and allows independent work to continue. |
| `per-stage` | Automatically commit the task's changes once per successfully verified stage. For an empty diff, record the gate result and skip the commit. |

Before any commit, check the exact candidate diff, including staged changes, against task ownership. Preserve unrelated edits and existing staging, including separate hunks in a shared file. If the intended change cannot be isolated, defer the commit and report why. Run the project’s required pre-commit checks and scan the proposed content for secrets, including new files. If a check or the scan fails, defer the commit and report the affected paths without exposing secret values. Commit only the reviewed, nonempty diff. If it changes after review, repeat the checks and obtain fresh approval in `confirm`.

Keep the check result, tested inputs and evidence in the task record so a stage can finish and resume with local edits. Record an actual commit only after Git confirms it. After interruption, verify the evidence and inspect local history before retrying an authorized commit. A pending or failed commit is a separate outcome from the stage checks. Push, PR creation and merge each require user authorization.
