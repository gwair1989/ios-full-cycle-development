# Screen behavior and layout

## Check screen states and transitions

For every new or changed screen, including changes to its model or navigation, identify the applicable cases before implementation. Start with the agreed requirements, project rules and existing behavior. A mockup showing success alone leaves other cases open. If a consequential decision is missing, ask before implementing it. Keep it pending until resolved.

- Consider initial, loading, success, empty, error, offline and partial content. Check the applicable actions and transitions, including retry, refresh, cancel and back. Include any additional states the feature requires.
- Group irrelevant cases under a short reason. For example, a static About screen has no request to refresh or retry. Never add missing product behavior just to complete the list.
- Test transitions with focused unit tests at the cheapest suitable boundary. Use injected clients, local fixtures and controlled clocks. Keep automated checks off the public network. Drive failures, recovery and cancellation directly. For example, if retry is supported, return an error, trigger retry and assert the resulting content and request count. A failed test still fails the run.
- Inspect distinct visible states in previews or on a simulator. Verify actual navigation and input in the running app where required. Reuse existing adaptivity observations and approved UI routes. Keep UI automation for agreed user journeys. Preserve test budgets and avoid adding a route per state.

Record each applicable case in the change's existing verification record. Use the same screen and scenario IDs as the spec or UI plan when available. For a small change a single line suffices.

| Screen / requirement | Starting state → action or event → expected result | Observed result | Check and evidence at tested revision | Status |
| --- | --- | --- | --- | --- |
| Search / retry after error | Error → Retry → results | <observed state and request count> | <test or observation, fixture, revision and result link> | pending |

Use the [recheck rules](../assets/project-workflow.md#recheck-after-changes) for status and reuse. Distinguish behavior, appearance and runtime evidence. A passing model test cannot confirm a visible message. Link to existing results instead of copying them into another report. Identify any outstanding checks at handoff.

## Check adaptivity after UI changes

Before handing off a visible UI change, inspect the affected screens and states. Include representative uses of a changed shared component, style, string or image. Skip this review for changes with no visible effect. Keep existing required checks. This review adds no test routes or steps to every `quick` or `verify` run.

Use an existing preview for quick exploration when helpful. With Xcode `RenderPreview`, select a supported destination and variant, check the returned overrides, and record the actual rendering conditions. For supported iPhone Duo flows, check the relevant display transitions and state preservation. Use [XCUIHinge](https://developer.apple.com/documentation/xcuiautomation/xcuihinge) in an approved UI route where available.

1. Check the smallest and largest supported layouts on a simulator or device. Cover relevant safe areas, including devices with and without a home indicator when supported. Inspect clipping, overlap, unintended gaps, alignment, background coverage and access to primary actions. Content meant to fit without scrolling must fit on the smallest layout.
2. Cover the relevant supported orientations, long localized text and text directions. Follow the saved accessibility policy for text sizing and any additional adaptations. Combine cases where practical without dropping required coverage.
   - Test with the **system** set to Light and Dark, including a switch while the screen is open. Record the system setting, expected app appearance and observed app appearance separately. Fixed modes must stay fixed. In `system` mode the app follows the change. Respect documented exceptions.
   - Check foregrounds against their actual backgrounds, including text fields, placeholders, icons, pickers, toggles, lists, navigation and tab bars, sheets and alerts where present. Check presented content after opening it. A forced preview alone cannot prove system behavior. Compare designs only with the matching app appearance.
3. For text entry, focus the lowest relevant field on the smallest layout. Confirm the field and completion action remain reachable with the keyboard open. Dismiss it in the running app and check that the draft survives and the layout recovers.
4. Record the screen, state, actual configuration, result and screenshot or observation in the existing verification record. Reuse current evidence for matching cases. A preview helps exploration. It cannot prove runtime interaction. Report unavailable cases as unverified, fix confirmed defects within scope and recheck affected cases.
