#if DEBUG
import SwiftUI

private struct FrameMarker {
    let label: String
    let bounds: Anchor<CGRect>
    let minimumHeight: CGFloat?
}

private struct FrameMarkers: PreferenceKey {
    static var defaultValue: [FrameMarker] { [] }

    static func reduce(value: inout [FrameMarker], nextValue: () -> [FrameMarker]) {
        value.append(contentsOf: nextValue())
    }
}

/// Attach to the exact slot being measured. Use static identifiers without user data.
struct LayoutFrameProbe: ViewModifier {
    let label: String
    var minimumHeight: CGFloat? = nil

    func body(content: Content) -> some View {
        content.anchorPreference(key: FrameMarkers.self, value: .bounds) {
            [FrameMarker(label: label, bounds: $0, minimumHeight: minimumHeight)]
        }
    }
}

/// Attach once to the common viewport. All coordinates are local to its overlay, in points.
@available(iOS 17, macOS 14, tvOS 17, watchOS 10, visionOS 1, *)
struct LayoutFrameReport: ViewModifier {
    let sample: String

    func body(content: Content) -> some View {
        content.overlayPreferenceValue(FrameMarkers.self) { markers in
            GeometryReader { proxy in
                let lines = markers.map { marker in
                    let frame = proxy[marker.bounds]
                    var line = "\(marker.label) x=\(frame.minX) y=\(frame.minY) width=\(frame.width) height=\(frame.height) bottom=\(frame.maxY)"
                    if let minimum = marker.minimumHeight {
                        line += " aboveMin=\(frame.height - minimum)"
                    }
                    return line
                }
                let report = (["[LayoutFrame] \(sample) viewport=\(proxy.size) pt"] + lines)
                    .joined(separator: "\n")
                Color.clear
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                    .onChange(of: report, initial: true) { _, value in
                        if !lines.isEmpty { print(value) }
                    }
            }
        }
    }
}
#endif
