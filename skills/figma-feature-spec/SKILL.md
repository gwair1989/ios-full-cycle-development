---
name: figma-feature-spec
description: Write a feature specification, screen and state map, and asset inventory from a Figma frame or a local FigCraft (.figcraft) file. Use before implementation or for a read-only handoff.
---

# Feature spec from a design

## Overview

Start with a feature container or one explicitly selected screen in Figma or FigCraft.

Cover the screen spec, the asset inventory (node IDs for `import-figma-assets`) and the implementation task checklist for stage 3. In **handoff only** mode return these findings to the caller without writing a file. Otherwise produce one Markdown document.

**Spec only. Do NOT write code or UI (stage 3), and do NOT import assets (stage 2).** Product decisions
(whether a field is required, API vs static data, final navigation) are **never invented** — they go
to "Open questions / assumptions".

Use [the template](templates/SPEC.template.md) as the document structure for default Markdown output and as a coverage checklist for a handoff.

## Inputs

- Follow the [design source contract](../_ios-full-cycle-shared/references/design-source.md)
  and load only the chosen provider. Use a Figma frame URL or a saved `.figcraft` file
  with a parent ID. Resolve an omitted local ID from the page and container inventory.
- For `scope=screen` use that node as the only screen and inventory its components.
  Keep adjacent frames outside this scope.
- Optional: feature name (otherwise taken from the frame name), output path (default
  `docs/<FEATURE>_SPEC.md`), an explicit architecture decision from the user for this feature.
- Inside the full cycle, use the caller's selected output mode and existing requirements. In handoff only mode, the caller owns all project writes.
- Inside the design pipeline (`ios-change` or `figma-full-cycle`), the single reader supplies all design evidence. Reuse the parent's preflight map and cached child context. Delegates return gaps to the main thread without reading the provider.

## Resolve the architecture

Before drafting the Architecture note, reuse the resolved Project architecture contract when running inside the design pipeline (`ios-change` or `figma-full-cycle`). For standalone use, read applicable project instructions, `README*`, architecture documents / ADRs and module documentation. If no explicit user decision is already available and those documents are missing, ambiguous or contradictory, ask the user which architecture to follow before completing the spec. Do not infer the choice from source code, dependencies, a design or installed skills.

Record the selected architecture and its source (`path#section` or user decision) in the Architecture note, with the state ownership, navigation and dependency boundaries needed for this feature. Code may confirm implementation details within that choice. There is no default architecture or mandatory reducer / Store structure; copy and asset conventions still follow the project.

## Workflow

1. **Pin the source.** Record provider, document, root and revision from the selected adapter.
2. **Read the parent map.** Inventory IDs, names and dimensions of relevant children.
3. **Group into unique screens.** Several frames are often states of one screen (deduplicate by name
   or visual: empty/typing/filled/selected). For a page view / page indicator across frames of one
   flow, read [Single-flow pagers](../swiftui-adaptive-layout/references/layout-rules.md#single-flow-pagers)
   from the bundled `swiftui-adaptive-layout` skill. Record one pager's ordered page states,
   shared/changing regions, selected-page owner, inputs, animation and their provenance in the spec.
   Obtain a screenshot for each unique screen and visually distinct pager state. In the pipeline,
   use scoped design context first and request a separate screenshot only when existing evidence
   is missing, stale or inadequate. For standalone specs, fetch only the context and screenshots needed.
4. **Fill the template block per screen:**
   - **Text entry:** for screens with editable text, choose and record dismissal using
     [Keyboard dismissal](../swiftui-adaptive-layout/references/layout-rules.md#keyboard-dismissal).
   - Description derived from the visual (what the screen is, key elements).
   - **Asset inventory:** node-ids of icons, photos and illustrations that stage 2 will feed to
     `import-figma-assets`; classify raster vs vector; propose an asset name. Mark a complex masked
     illustration as "flatten export".
   - Draft logic: State / Actions / Navigation / Data-API=TBD. State and Actions describe data and interactions conceptually; they do not prescribe framework types or an architecture.
   - `View: _TBD_ (suggested <Name>View)`.
   - Implementation task checklist (what to build, which states, which assets).
5. **Navigation map (mermaid)** — from frame order, names and CTA buttons. Mark guessed edges with `?`.
   Keep page changes inside their pager; distinguish recorded pager defaults from prototype/user
   requirements and from unresolved navigation beyond the flow.
   For established pushes from a tab root, record
   [tab bar visibility and return actions](../swiftui-adaptive-layout/references/layout-rules.md#tab-bar-visibility-on-push-and-pop).
6. **Copy typos** — find them (e.g. "Add animail", "Galery"), mark `⚠️ typo`, and note "the code uses
   the corrected string through the centralized copy mechanism".
7. **Open questions / assumptions** — collect what remains unresolved after checking requirements, user decisions and design evidence, including required fields,
   source of reference data (API vs static), field dependencies, what ships as a stub, back
   behavior, exit point.
8. **Deliver.** For handoff only, return structured findings with source references, proposed scenarios and unresolved questions. Keep the project and source read-only. Use an isolated temporary directory for local engine output and remove it after the handoff. For Markdown output, update the selected path in place, preserving existing decisions and unrelated edits. Return its path and the screen, asset and open question counts.

At stage 1 inventory assets by scoped ID and classification. Production export belongs to
stage 2. In a tracked spec use portable source references and keep absolute paths local.

## Guardrails

- **Never invent product decisions.** Keep unresolved behavior in "Open questions" as
  a `TBD`. Record the referenced layout defaults as UI
  implementation decisions. Attribute observed behavior to its actual source.
- **Spec only:** no code or asset import. Write only the selected Markdown file in document mode. A handoff leaves no project artifacts.
- **Output language follows the user's language** — the language of the request, unless the user asks
  for another. Structural markers stay as the template defines them so downstream stages can parse
  the document.
- **Copy:** the spec carries corrected strings, design typos are flagged, and typos never leak into
  the "strings for code" section.
- Follow project rules (AGENTS.md / CLAUDE.md): write only in the selected project checkout and preserve the recorded base.

## Common Mistakes

- For a flow, confirm the parent container when given only a leaf.
- Treating every frame as a separate screen → collapse states of the same screen instead.
- Reading the asset inventory as "download now" → it is only node-ids for stage 2.
- An empty navigation map → record unresolved transitions as questions. Frame order alone cannot establish navigation.
- Read scoped context only for the required frames.
