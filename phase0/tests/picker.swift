// Optional macOS test driver. Only inspect the probe we launch and its own panel.
import ApplicationServices
import Foundation

func attribute(_ element: AXUIElement, _ name: String) -> CFTypeRef? {
    var value: CFTypeRef?
    AXUIElementCopyAttributeValue(element, name as CFString, &value)
    return value
}

func find(_ element: AXUIElement, role: String, name: String, depth: Int = 0) -> AXUIElement? {
    guard depth < 16 else { return nil }
    if attribute(element, "AXRole") as? String == role,
       attribute(element, "AXTitle") as? String == name || attribute(element, "AXValue") as? String == name {
        return element
    }
    for child in attribute(element, "AXChildren") as? [AXUIElement] ?? [] {
        if let match = find(child, role: role, name: name, depth: depth + 1) { return match }
    }
    return nil
}

func selectCard(in window: AXUIElement) -> Bool {
    guard var row = find(window, role: "AXTextField", name: "card.png"),
          let open = find(window, role: "AXButton", name: "Open") else { return false }
    for _ in 0..<5 {
        if attribute(row, "AXRole") as? String == "AXRow" {
            guard AXUIElementSetAttributeValue(row, "AXSelected" as CFString, kCFBooleanTrue) == .success else { return false }
            usleep(200000)
            return AXUIElementPerformAction(open, kAXPressAction as CFString) == .success
        }
        guard let parent = attribute(row, "AXParent") else { return false }
        row = parent as! AXUIElement
    }
    return false
}

guard AXIsProcessTrusted() else {
    print("Accessibility is unavailable. Run ../native-probe pick interactively.")
    exit(2)
}
let probe = Process()
probe.executableURL = URL(fileURLWithPath: FileManager.default.currentDirectoryPath, isDirectory: true)
    .deletingLastPathComponent().appendingPathComponent("native-probe")
probe.arguments = ["pick"]
do { try probe.run() } catch { print(error); exit(2) }
let app = AXUIElementCreateApplication(probe.processIdentifier)
var pressed = false
for _ in 0..<40 {
    if !probe.isRunning { break }
    usleep(250000)
    if probe.isRunning, !pressed, let windows = attribute(app, "AXWindows") as? [AXUIElement],
       let panel = windows.first(where: { attribute($0, "AXTitle") as? String == "Redband fixture" }) {
        pressed = selectCard(in: panel)
    }
}
if probe.isRunning { probe.terminate() }
probe.waitUntilExit()
guard pressed && probe.terminationStatus == 0 else {
    print("Could not select card.png. Check the panel is in list view and the Open button is in English.")
    exit(1)
}
