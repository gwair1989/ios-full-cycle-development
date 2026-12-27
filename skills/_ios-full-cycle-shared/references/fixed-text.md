# Fixed text while Dynamic Type is off

Within the authorized UI scope, use the design's existing point sizes and font tokens. Record the normal baseline category, using `.large` if the project does not specify one. Centralize the sizing policy at the existing typography or app-root boundary so later enablement has a known change location.

For SwiftUI, a single-value override fixes the environment size for the covered subtree:

```swift
AppRootView()
    .dynamicTypeSize(.large)
```

Apply the policy to each app-owned scene or presentation root that does not inherit it. Inspect nested overrides, custom fonts, `@ScaledMetric` and UIKit bridges for paths that still read the user's category. A range such as `.dynamicTypeSize(...DynamicTypeSize.large)` only caps growth and still permits smaller sizes; it does not meet the fixed-size contract. An explicit font on one view also does not establish an app-wide policy.

For UIKit text, use fixed point-size fonts and disable automatic content-size adjustment on owned labels/text views. Cover system-managed text in owned navigation, controls and presentations through a deployment-compatible content-size trait override when needed; a SwiftUI override alone is not proof that a UIKit bridge is fixed. Preserve unrelated traits. External system UI is outside the app-owned typography contract.

Choose the smallest compatible implementation for the current stack. Keep design tokens and the policy location reusable rather than scattering permanent scaling restrictions through every view. A policy-only preparation records the implementation gap; it does not claim the app's text has already been fixed or expand a documentation-only scope into UI rewrites.

## API references

- [SwiftUI single-value Dynamic Type override](https://developer.apple.com/documentation/swiftui/view/dynamictypesize(_:)-1m2tf)
- [UIKit automatic font scaling](https://developer.apple.com/documentation/uikit/scaling-fonts-automatically)
