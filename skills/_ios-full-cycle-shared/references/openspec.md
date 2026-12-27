# OpenSpec

Prefer an already pinned compatible version. If absent, inspect current stable documentation/help, choose a version and install it locally with a lockfile. Avoid a moving `npx ...@latest` dependency in everyday commands. A repository wrapper makes the chosen binary explicit and runs at the repo root. Disable telemetry per process if the project requires local-only tooling behavior.

The CLI workflow below was checked against 1.14.1; inspect installed help before assuming newer flags. For a new setup without additional agent integrations:

```sh
openspec init --tools none --profile core --no-animation
openspec new change <change-id> --schema spec-driven --json
openspec status --change <change-id> --json
openspec instructions proposal --change <change-id> --json
openspec instructions specs --change <change-id> --json
openspec instructions design --change <change-id> --json
openspec instructions tasks --change <change-id> --json
openspec validate <change-id> --type change --strict --json --no-interactive
openspec instructions apply --change <change-id> --json
```

Use returned artifact paths/dependencies. Instructions are a template and context, not an implementation result. Follow the discovered schema, not a hardcoded number of artifacts. Preserve structural headings and SHALL/MUST/WHEN/THEN syntax while using the selected documentation language.

- `openspec/specs/` contains accepted current behavior.
- `openspec/changes/<id>/` contains proposed changes and implementation work.
- Engineering docs remain in the established docs directory; no second normative `docs/specs/` tree.
- A small `verification.md` in the change can map requirements to commands and evidence, but the CLI does not enforce it automatically.

`isPlanningComplete` (and compatible `isComplete`) only means planning files exist. After actual implementation checks, separately confirm completed tasks and evidence, inspect `instructions archive`, then archive and validate main specs and archived tasks. `archive --yes` may skip the incomplete-task warning; never treat it as a quality gate or use `--no-validate` routinely.

Scope validation to the current change during parallel work; another agent may legitimately have an incomplete draft. Coordinate updates to shared main specs and archive operations through one integrator. Keep open change IDs explicit.

`openspec update` refreshes installed integrations and is not a required step for every feature. Do not install additional agent workflows merely to make bootstrap function; this procedure works through CLI commands and bundled knowledge.

Official documentation: https://github.com/Fission-AI/OpenSpec/tree/main/docs
