# Local commits

Apply the [shared Git policy](../../_ios-full-cycle-shared/references/git-workflow.md#choose-when-to-commit) in the verified checkout. Record stage results separately from any commit.

## Resume a pipeline

Read the full manifest and verify the actual task checkout, current project policy, tested inputs and gate evidence. Reconcile local history and working files with the same feature, stage, base and diff. A subject or an unchanged HEAD alone cannot establish which changes were verified. Mark affected evidence stale and repeat the affected checks when inputs differ.

For older manifests without a mode, apply the project policy or the default. Treat prefilled subjects and `ready_to_commit` rows as proposals. If a matching commit already landed, record its actual subject once. If none landed and the gate is current, complete the stage and handle the pending commit under the effective mode. In `confirm`, reuse approval only for the exact reviewed diff. In `per-stage`, retry only if the stage diff can still be isolated. Keep a failed or deferred commit visible in the stage note until resolved. Never create a catch-up commit merely because a subject is missing.

Record the outcome and gate evidence before moving on. For an authorized stage commit use the project's naming convention or `pipeline(<FEATURE>): stage N — <name>`. When only recording a commit's own metadata, keep the update for the next authorized change or handoff. A bookkeeping update alone need not trigger a further stage commit.
