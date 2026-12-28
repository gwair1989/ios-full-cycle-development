# Choose the Git workspace

Apply the [shared Git policy](../../_ios-full-cycle-shared/references/git-workflow.md#choose-the-git-workspace) in the verified checkout. Record stage results separately from any commit.

During the [local Git check](design.md#local-git-check), pass `--task-branch <name>` to the bundled helper for an exact local branch lookup. Inspect both `task_branch.exists` and `task_branch.checkouts` even for an unborn branch. The checkout matches include entries beyond the display limit. This lookup cannot establish task ownership.

Keep the project preference in existing project guidance. When no preference exists, document the default in the pipeline manifest. Record the project preference, any task override, the decision source, effective mode, actual branch and base in the manifest. On resume use the saved task decision unless the user changes it. Keep paths in the local runtime file. For an older manifest verify the existing checkout and fill in missing fields without starting over.
