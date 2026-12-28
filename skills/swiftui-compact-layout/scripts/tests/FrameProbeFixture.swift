import AppKit
import SwiftUI

@available(macOS 14, *)
private struct Fixture: View {
    let height: CGFloat

    var body: some View {
        VStack(spacing: 8) {
            Color.red.frame(width: 90, height: 30)
                .modifier(LayoutFrameProbe(label: "title"))
            Color.blue.frame(width: 90, height: height)
                .modifier(LayoutFrameProbe(label: "art", minimumHeight: 72))
        }
        .frame(width: 100, height: 150, alignment: .top)
        .modifier(LayoutFrameReport(sample: "test"))
    }
}

@main
struct FrameProbeFixture {
    @MainActor
    static func main() {
        guard #available(macOS 14, *) else { return }
        _ = NSApplication.shared
        let host = NSHostingView(rootView: Fixture(height: 90))
        host.frame = CGRect(x: 0, y: 0, width: 100, height: 150)
        for height: CGFloat in [90, 72, 70] {
            host.rootView = Fixture(height: height)
            host.layoutSubtreeIfNeeded()
            RunLoop.main.run(until: Date().addingTimeInterval(0.1))
            precondition(host.fittingSize == CGSize(width: 100, height: 150))
        }
    }
}
