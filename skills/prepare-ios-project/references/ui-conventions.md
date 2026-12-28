# UI conventions

During full preparation, cover the five areas below. For a focused documentation request, cover only the requested areas. Start with accepted project and module guidance, then check the relevant design system, build settings, resources and representative uses. Inspect only the needed localization metadata and sample keys.

| Area | What to record or link when known |
| --- | --- |
| Layout | Supported device sizes and orientations, safe areas, spacing, adaptive layout and scaling rules, reference size if used, and patterns to avoid. |
| Strings | Catalog or strings file, table, bundle, lookup API, key naming, extraction and generated symbols, source and supported languages, translation ownership and checks. |
| Typography | Text styles and font APIs, families, sizes, weights, line height and tracking. Link to the saved Dynamic Type policy for scaling. |
| Colors | Palette and semantic names, how views access colors, system and brand roles, appearance variants, permitted literals and existing validation commands. |
| Images | Asset catalogs and owning bundles, namespaces, naming and accessors, formats, scales, rendering modes and variants. |

Keep existing guides authoritative. Put missing guidance in the existing engineering profile or project instructions and link to each rule once. A single section can cover all five areas. Describe a code-only pattern as an observation with a source, and mark an undecided rule as open. If an area does not apply, give a brief reason. Do not invent defaults, create a design system, migrate resources or change UI as part of this inventory. Resolve accessibility separately using [the saved policy and defaults](../../_ios-full-cycle-shared/references/accessibility.md).

## App appearance

Record the app target, mode, decision source, implementation location and any exceptions in the engineering profile or existing design guide. Link it from `AGENTS.md`. Appearance is independent of accessibility. Follow explicit user decisions and applicable project documentation first. Preserve existing apps' supported modes, user choices and intentional overrides. Check target settings, window configuration and actual behavior before changing anything. Resolve a conflict with existing support before removing it.

For a new app with no decision, use confirmed app-wide design variants. A single feature, a dark illustration or a new screen in an existing app cannot establish a global policy. Mark a default chosen without design evidence as provisional and revisit it when initial designs arrive.

| Mode | New app design | System Light → app | System Dark → app |
| --- | --- | --- | --- |
| `light` | Light only or no design | Light | Light |
| `dark` | Dark only | Dark | Dark |
| `system` | Both variants | Light | Dark |

When app configuration is in scope, use the target's existing Info.plist mechanism, including generated settings. Set `UIUserInterfaceStyle` to `Light` or `Dark` for a fixed mode. For `system`, use `Automatic` or leave the key absent. Check the effective built value and any conflicting overrides. Keep this choice at app level. Avoid per-screen `preferredColorScheme` overrides. Add a theme picker only when requested. Use semantic colors and preserve existing variants. Never invent a missing palette. For instructions-only work, document any implementation gap.
