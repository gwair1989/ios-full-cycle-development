# Documents and preservation

## Canonical instructions

Use the portable filenames `README.md`, `AGENTS.md` and `CLAUDE.md`. Inspect case variants and symlinks before creating anything. Preserve unrelated content; resolve conflicting instructions with the user when the intended rule is unclear.

For shared-only content, `CLAUDE.md -> AGENTS.md` is a relative link committed with the repository. Verify it resolves within the checkout and its bytes equal the canonical file; edit the canonical target rather than writing through the link. Merge shared rules from an existing CLAUDE file without losing unique content. If it contains Claude-specific imports or instructions, retain a thin CLAUDE entry point with `@AGENTS.md` and those instructions. This import is also the fallback when symlinks cannot be preserved. Keep an already verified loading arrangement; do not flatten host-specific rules into the shared file. For client loading issues see [hosts](hosts.md#project-instruction-loading).

## Entry point content

Keep AGENTS brief enough to read at task start. Include the commands and non-obvious decisions that change agent behavior:

- Where to read product scope and accepted requirements, and how to find or start an active change. Link to the [project's requirements workflow](../../_ios-full-cycle-shared/references/workflows.md#requirements-in-project-instructions) using repository-local guidance.
- For each distinct architecture, identify the app or modules it covers and link directly from the applicable `AGENTS.md` to the decision using a relative path and section. Reuse an existing link. A decision already recorded inline can stay there.
- How to run the real build and verification, and where evidence is stored.
- Architecture boundaries and a real exemplary path when one exists.
- Where to find the applicable [UI conventions](ui-conventions.md) before changing a screen, component or resource. Use relative links to the relevant sections and identify any module exceptions.
- Effective accessibility feature states and a pointer to the saved policy, following [accessibility.md](../../_ios-full-cycle-shared/references/accessibility.md). UI changes must consult that policy before choosing typography, adaptation work or checks.
- Ownership of shared files, local state and simulators.
- Completion criteria and excluded areas such as signing or production migrations when relevant.

Use nested instructions only when a subtree genuinely has different rules. Avoid full generated trees, tutorial prose, tool catalogs and duplicated policy. Instructions describe intent; scripts and tests enforce measurable rules.

README should help a new human start the project. Deeper documents hold product context, architecture, engineering choices, testing and troubleshooting. Prefer existing filenames and navigation. Empty speculative directories are not useful preparation.

## Saved decisions

Keep each accepted architecture decision in one place. If it already lives in project instructions, a guide or an ADR, reference that section from the engineering profile. Otherwise record it in the profile with its scope and source of confirmation. Include settled rules for state ownership, data flow, navigation, dependencies and async work where known. Distinguish observations and open choices from accepted decisions so a later feature can reuse the decision without another interview.

The engineering profile also records the SDD choice, directory roles, deployment baseline, documentation language, CI provider, required gates, allowed setup scope, concurrency limit, the per-feature accessibility policy and deferred product decisions. The accessibility record includes the fixed text baseline, implementation location and deferred work, using [accessibility.md](../../_ios-full-cycle-shared/references/accessibility.md). Runtime UDIDs, logs and absolute host paths belong in ignored local state.

On rerun compare desired state with existing state before editing. Preserve manual additions. Never append a second rules block to avoid reconciling the first. A migration of the canonical spec location must leave a pointer, not two maintained copies.

For full preparation or updates to ongoing responsibilities, adapt the [maintenance rules](../../_ios-full-cycle-shared/references/maintenance.md).
