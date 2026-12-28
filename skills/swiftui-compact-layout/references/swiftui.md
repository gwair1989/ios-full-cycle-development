# SwiftUI compact implementation

## Locate the constraint

Measure the available content width after fixed siblings and gaps. In a custom Layout,
ask the text subview for `sizeThatFits(ProposedViewSize(width: textWidth, height: nil))`.
An unconstrained width can hide wrapping. Use the same proposal during placement.
Inspect minimum frames, `lineLimit(_:reservesSpace:)`, clipping and overlays. A temporary
`fixedSize(horizontal: false, vertical: true)` can expose suppressed height. It does not
undo truncation from a line limit or guarantee fit inside the parent.

For a confusing case, use the optional [debug modifier](../assets/TextFitProbe.swift) in a local
preview or development build. Apply `.modifier(TextFitProbe(label: "benefit-1"))` to
one suspect Text. It reports lines and truncation without logging copy. Requires an SDK
that provides Text.LayoutKey and iOS 18+ for the truncation flag. Remove temporary diagnostics
after inspection. A false flag does not rule out clipping by an ancestor or overlap by a badge.

## Prefer the smallest useful variation

A price wrapping inside one plan may need only a local spacing change. Try horizontal
gains that recover a line before reducing font sizes. For approved two-line headings,
compare a tighter leading token. Avoid tight leading for longer paragraphs. If an authorized
typeface has a narrower cut, compare it at the same size when it can remove a wrap.
Keep Dynamic Type and Bold Text behavior as required. Avoid arbitrary tracking, one-line
limits or scaling body text to make a check pass.

If several blocks need coordinated changes, share the hierarchy, state owner and actions.
Resolve density to project tokens locally. Keep shared components' regular defaults intact.
On targets supporting ViewThatFits (iOS 16+), a pattern inside the view is:

```swift
private enum Density { case regular, compact }

var body: some View {
    ViewThatFits(in: .vertical) {
        content(.regular)
        content(.compact)
    }
    .background { screenBackground }
}
```

Both candidates must receive the intended width and a finite available height. A vertical
ScrollView can remove the height constraint. ViewThatFits tests ideal sizes in order and
can display the last child even when it overflows. For earlier deployment targets use the
project's supported layout mechanism. Keep interactive state outside variant branches.

- Let the illustration yield first. Bound its minimum and maximum locally, preserve aspect
  ratio and give its slot lower layout priority than protected text. For the fit test,
  advertise the slot's minimum as its ideal height when the component can actually compress
  that far. A fixed frame at that height would prevent regrowth. Check the component's
  real response to proposals. A spacer or nested fixed frame can consume the recovered room.
  Check [optical compensation](measurement.md#inspect-the-optical-gap) over the actual
  size range. A fixed inset can remain valid when the artwork shrinks.
- Keep the header, footer and main content inside the safe area. Backgrounds can extend
  independently. Check badges and shadows at their drawn bounds. An overlay can extend
  beyond the space its parent reserved.
- Locate the transition by varying only the offered height in one preview or debug host.
  Hold width, safe-area treatment, data and type settings constant. Failing height plus
  estimated shortfall is a starting point. Observe which variant wins and whether it
  actually fits. Bracket a switch and retest just below and above it. If the ideal size
  differs from the usable minimum, investigate an early switch or a false fit. Record
  unobserved boundaries. Repeat for a width that changes wrapping when relevant.
  Verify the regular view wins when artwork alone can yield. Reuse native matrix cases
  for device checks. Two different device widths cannot prove a single height threshold.
  Recheck on native targets and with relevant translations, storefront prices and loading
  states. Preserve the chosen plan and keep the primary action stable through transitions.
  If supported accessibility sizes need a different flow, follow its approved requirements.

For data-driven screens, reuse one parameterized fixture with a baseline, individual
variations and a combined stress case. For example, vary price length, selection, trial
eligibility and missing data separately. Check loading and error transitions when present.
Compare the primary action position and flexible slot heights in each state. If a combined
case is the only evidence, report its result without attributing it to one changed input.

Apple references: [ViewThatFits](https://developer.apple.com/documentation/swiftui/viewthatfits),
[Text.LayoutKey](https://developer.apple.com/documentation/swiftui/text/layoutkey/anchoredlayout),
[truncation](https://developer.apple.com/documentation/swiftui/text/layout/istruncated),
[typography](https://developer.apple.com/design/human-interface-guidelines/typography).
