# Select and initialize the SDD workflow

All branches link intent → acceptance scenarios → bounded implementation → evidence. Keep a quick path for a small fix; a large PRD is not required for a typo.

Adapt the [change template](../assets/project-workflow.md) when defining how to plan, review and hand off changes. Put a demo alongside each independently deliverable task in its native task list or ticket. Put the requirement and convention review outcomes in the existing verification or review record. For OpenSpec and Spec Kit preserve the tool's required headings and update the project's existing template or authoring instructions so the next change gets the same guidance.

For every branch follow the maintenance and convention-change contract in [maintenance](maintenance.md). Include documentation impact and actual convention checks in task evidence; a small fix needs only a brief record. Rule migrations use the selected workflow with explicit scope and acceptance, not a second spec system.

Treat an Xcode agent plan as a draft. Preserve accepted decisions and required checks in the project's chosen workflow so another client can resume from the checkout.

## Requirements in project instructions

During preparation, leave a short route from the applicable `AGENTS.md` to the selected workflow. Keep details in the project's existing instructions or engineering profile. Use project-relative paths, verified commands or documented manual steps. A fresh checkout should answer these questions without a particular skill installed.

- **Read.** Which workflow applies to this module? Where is accepted behavior recorded, and how does a feature name or ID identify its active change?
- **Create.** How do you check for an existing change first? If none exists, which command, template or naming rule creates the proposal and its acceptance scenarios?
- **Update.** Which files or records own proposed requirements, design notes, tasks and verification? Explain how to reference a requirement by section or stable ID, who can promote a change to accepted behavior and when.
- **Verify.** How do you check a single change and trace a scenario to a test or observation? Include the project's required checks and completion rules.

Verify the route against a real change when available. Otherwise check the template, paths and command help without creating a dummy change in the project. Keep each requirement in its owning workflow. Screen plans, progress logs and other technical records link back to it. Preserve explicit project choices and resolve conflicting destinations before writing.

## Lightweight Markdown

Preserve existing conventions, otherwise use a small change directory with spec, optional design/plan, tasks and verification. State scope/non-goals and concrete success scenarios. Give parallel tasks explicit dependencies and file ownership. Store durable architecture separately. Validate links and required acceptance coverage with a small check rather than inventing a framework.

## OpenSpec

For projects using OpenSpec, follow [OpenSpec setup and validation](openspec.md).

## Spec Kit

Inspect any existing `.specify` configuration and the installed CLI's help first. Preserve the established constitution and workflow. For a new setup, present available normal/lean presets with a recommendation; use current official installation instructions and a pinned version where supported. Do not guess old slash-command syntax.

Carry the agreed scope through specification, plan and tasks, using the tool's current consistency checks. Keep implementation verification in repository commands. Generated assistant integrations are optional delivery mechanisms; the bootstrap procedure must not depend on invoking a separate workflow package. If a requested integration cannot operate under the user's constraints, state the limitation and offer the compatible CLI/artifact path.

Official documentation: https://github.com/github/spec-kit

## Custom workflow

Use the user's selected format and current documentation. Map its artifacts to the same intent/acceptance/implementation/evidence roles, preserve its conventions and verify its commands. Ask only where the custom workflow leaves a consequential ambiguity.
