# Accessibility policy for MVP and later stages

## Save independent choices

Read the engineering profile and accepted requirements first. Reuse explicit feature choices; the MVP defaults fill missing choices and do not overwrite a saved enabled feature. A later user request can enable any subset or all features. An MVP label alone does not reset an existing policy.

In the engineering profile, record UI-test identifiers separately from the feature table. By default, allow adding and using stable, nonlocalized `accessibilityIdentifier` values on elements targeted by UI tests. This permission requires no separate approval and enables no accessibility adaptations.

For unset accessibility features, record the following defaults in the same profile. These settings define the engineering scope. They require no in-app settings screen or new configuration framework.

| Feature | Default | Effect while off |
| --- | --- | --- |
| `dynamic_type` | `off` | App-owned text stays at the recorded design size, regardless of the system text-size setting. |
| `voiceover` | `off` | Defer custom spoken descriptions, grouping, focus/order work and VoiceOver-specific checks. |
| `contrast` | `off` | Defer accessibility-specific palette adaptation and contrast audits. |
| `reduce_motion` | `off` | Defer additional reduced-motion behavior and its checks. |
| `reduce_transparency` | `off` | Defer additional transparency alternatives and their checks. |
| `bold_text` | `off` | Defer additional Bold Text adaptation and its checks. |
| `differentiate_without_color` | `off` | Defer additional non-color cues and their checks. |
| `alternative_input` | `off` | Defer custom Voice Control, Switch Control and keyboard/focus adaptation and their checks. Split these into separate choices when requested. |

Use `on` or `off` per feature. Add another capability as an independent choice when needed. Record the typography baseline, where it is applied, any existing implementation being retained, and the applicable verification.

Except for the explicit fixed-text contract of `dynamic_type: off`, off means feature-specific implementation and verification are deferred. Keep native control semantics and existing useful accessibility behavior. Do not implement off by hiding controls from accessibility, removing labels, suppressing system assistive technologies, or changing device-wide settings. Record retained behavior without claiming complete support for a deferred feature. Existing explicit requirements that conflict with a default take precedence.

## Generate project instructions

Put the effective feature states and a conditional pointer to the canonical policy in AGENTS. Preserve the project's documentation language and paths. The entry must make these decisions unambiguous:

- Before UI changes, read the saved feature policy and typography baseline.
- While Dynamic Type is off, preserve fixed text sizing. Other off features have no adaptation or audit work in the current scope.
- Enable a feature only on an explicit user request or an already accepted requirement. Keep unrelated feature states unchanged.
- State the effective UI-test identifier policy explicitly. The default wording is “You may add and use stable, nonlocalized `accessibilityIdentifier` values for UI tests even when all accessibility adaptations are off.” Preserve existing identifiers. Apply any explicit project restrictions instead of the default.

The project-local policy must be understandable without access to this skill. Keep the full feature table in one canonical project document; AGENTS carries the effective summary and navigation. Include deferred work and selected checks in the SDD acceptance criteria and testing policy so another agent cannot silently expand the MVP scope.

When implementing or checking fixed sizing, use the [fixed-text guidance](fixed-text.md).

## Enable selected features later

When the user enables a feature, update its canonical state, AGENTS summary, affected implementation and acceptance checks in the same change. A documented `on` without the needed implementation and verification is incomplete. Preserve existing folder conventions and other feature states.

- **VoiceOver only:** add the requested labels, values, traits, grouping, actions and focus behavior, with focused checks. For an approved iOS 27+ UI test, [XCUIVoiceOverService](https://developer.apple.com/documentation/xcuiautomation/xcuivoiceoverservice) can check focus order and speech on a compatible destination. Restore any state changed by the test. Keep the fixed-text policy while Dynamic Type remains off.
- **Dynamic Type only:** remove or conditionally bypass fixed-category overrides at all relevant roots and bridges. Use scalable typography from the existing tokens, then verify the agreed normal and accessibility sizes for wrapping, clipping and usable controls. Other adaptations remain off.
- **Other features:** implement and verify that capability without enabling unrelated ones. A request for all features selects every recorded capability and its applicable checks; it is not permission to invent unrelated product features.

Do not assume an app becoming accessible requires a new architecture, an accessibility dependency or a runtime feature-flag system.

## UI-test identification stays independent

Give app-owned elements used by UI tests stable, nonlocalized `accessibilityIdentifier` values, for example `profile.saveButton`. Identify repeated items using stable item identity. Query those identifiers rather than translated labels or changing content.

`accessibilityLabel` is human-facing spoken content; `accessibilityIdentifier` is automation metadata. Retain suitable native or existing labels. Do not put a technical identifier into a spoken label, turn VoiceOver on merely to locate an element, or hide the element from accessibility to implement an off policy. Identifier availability alone is not evidence of VoiceOver support.

## Bounded verification

Keep the repository's functional build/test gates and identifier-based UI smoke checks. Add accessibility-specific adaptation work, audits and broad device/text-size matrices only for enabled capabilities.

For `dynamic_type: off`, a bounded check establishes that the fixed-size implementation is real: inspect the shared policy and compare representative app-owned text at a smaller category, the recorded baseline and an accessibility category. The text size must remain at its design baseline. Cover distinct SwiftUI/UIKit or presentation boundaries only when present; this is a fixed-sizing regression check, not a large-text adaptation project. Reuse existing evidence until relevant typography or policy code changes.

Record off features as `deferred / not run`, not passed accessibility checks. If the fixed-size check cannot run, report that gap. For this skill's documentation-only edits, package validation and behavioral instruction scenarios are appropriate; they do not prove an app was built or tested.

See [Accessibility and UI automation identifiers](https://developer.apple.com/videos/play/wwdc2025/344/).
