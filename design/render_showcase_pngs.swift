import AppKit
import Foundation

func hexColor(_ hex: UInt32, _ alpha: CGFloat = 1.0) -> NSColor {
    let r = CGFloat((hex >> 16) & 0xFF) / 255.0
    let g = CGFloat((hex >> 8) & 0xFF) / 255.0
    let b = CGFloat(hex & 0xFF) / 255.0
    return NSColor(srgbRed: r, green: g, blue: b, alpha: alpha)
}

func renderPNG(width: Int, height: Int, outPath: String, draw: (CGContext, CGFloat, CGFloat) -> Void) {
    guard let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: width,
        pixelsHigh: height,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: width * 4,
        bitsPerPixel: 32
    ) else {
        fatalError("Failed to create bitmap rep")
    }

    guard let baseCtx = NSGraphicsContext(bitmapImageRep: rep) else {
        fatalError("Failed to create NSGraphicsContext")
    }

    let cg = baseCtx.cgContext
    let w = CGFloat(width)
    let h = CGFloat(height)

    // Flip to top-left coordinate system and inform AppKit via flipped: true
    cg.saveGState()
    cg.translateBy(x: 0, y: h)
    cg.scaleBy(x: 1, y: -1)
    let flippedCtx = NSGraphicsContext(cgContext: cg, flipped: true)

    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = flippedCtx

    draw(cg, w, h)

    NSGraphicsContext.restoreGraphicsState()
    cg.restoreGState()

    guard let pngData = rep.representation(using: .png, properties: [:]) else {
        fatalError("Failed to encode PNG")
    }
    try! pngData.write(to: URL(fileURLWithPath: outPath))
    print("Wrote \(outPath) (\(width)x\(height))")
}

func drawRadialGlow(cg: CGContext, center: CGPoint, radius: CGFloat, color: NSColor) {
    let colors = [color.cgColor, color.withAlphaComponent(0).cgColor] as CFArray
    let locs: [CGFloat] = [0.0, 1.0]
    guard let grad = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: colors, locations: locs) else { return }
    cg.drawRadialGradient(grad, startCenter: center, startRadius: 0, endCenter: center, endRadius: radius, options: [])
}

func drawRoundedRect(cg: CGContext, rect: CGRect, radius: CGFloat, fill: NSColor? = nil, stroke: NSColor? = nil, lineWidth: CGFloat = 1.0) {
    let path = CGPath(roundedRect: rect, cornerWidth: radius, cornerHeight: radius, transform: nil)
    if let fill = fill {
        cg.saveGState()
        cg.addPath(path)
        cg.setFillColor(fill.cgColor)
        cg.fillPath()
        cg.restoreGState()
    }
    if let stroke = stroke {
        cg.saveGState()
        cg.addPath(path)
        cg.setStrokeColor(stroke.cgColor)
        cg.setLineWidth(lineWidth)
        cg.strokePath()
        cg.restoreGState()
    }
}

func drawFlippedText(_ text: String, at point: CGPoint, width: CGFloat, font: NSFont, color: NSColor, alignment: NSTextAlignment = .left) {
    let style = NSMutableParagraphStyle()
    style.alignment = alignment
    let attrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .foregroundColor: color,
        .paragraphStyle: style,
    ]
    let attrStr = NSAttributedString(string: text, attributes: attrs)
    attrStr.draw(with: CGRect(x: point.x, y: point.y, width: width, height: 120), options: [.usesLineFragmentOrigin, .usesFontLeading])
}

func drawDMGBackground(scale: CGFloat, outPath: String) {
    let wPx = Int(660 * scale)
    let hPx = Int(400 * scale)

    renderPNG(width: wPx, height: hPx, outPath: outPath) { cg, _, _ in
        cg.scaleBy(x: scale, y: scale)

        // Base dark gradient backdrop
        let bgColors = [hexColor(0x0A0B12).cgColor, hexColor(0x111322).cgColor] as CFArray
        if let grad = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: bgColors, locations: [0, 1]) {
            cg.drawLinearGradient(grad, start: CGPoint(x: 0, y: 0), end: CGPoint(x: 660, y: 400), options: [])
        }

        // Subtle ambient orbs behind drop targets
        drawRadialGlow(cg: cg, center: CGPoint(x: 180, y: 195), radius: 190, color: hexColor(0x6366F1, 0.24))
        drawRadialGlow(cg: cg, center: CGPoint(x: 480, y: 195), radius: 180, color: hexColor(0x10B981, 0.16))

        // Subtle grid dots
        cg.saveGState()
        cg.setFillColor(hexColor(0xFFFFFF, 0.05).cgColor)
        for gx in stride(from: 24, to: 640, by: 24) {
            for gy in stride(from: 24, to: 380, by: 24) {
                cg.fillEllipse(in: CGRect(x: CGFloat(gx), y: CGFloat(gy), width: 1.5, height: 1.5))
            }
        }
        cg.restoreGState()

        // Title & subtitle
        drawFlippedText(
            "Install Clippy",
            at: CGPoint(x: 0, y: 34),
            width: 660,
            font: NSFont.systemFont(ofSize: 22, weight: .bold),
            color: hexColor(0xF5F5F7),
            alignment: .center
        )
        drawFlippedText(
            "Drag Clippy.app into Applications to add it to your Mac",
            at: CGPoint(x: 0, y: 66),
            width: 660,
            font: NSFont.systemFont(ofSize: 13, weight: .regular),
            color: hexColor(0x9CA3AF),
            alignment: .center
        )

        // App drop ring (center at 180, 195)
        drawRoundedRect(
            cg: cg,
            rect: CGRect(x: 112, y: 127, width: 136, height: 136),
            radius: 30,
            fill: hexColor(0xFFFFFF, 0.04),
            stroke: hexColor(0x818CF8, 0.45),
            lineWidth: 1.5
        )

        // Applications drop ring (center at 480, 195)
        drawRoundedRect(
            cg: cg,
            rect: CGRect(x: 412, y: 127, width: 136, height: 136),
            radius: 30,
            fill: hexColor(0xFFFFFF, 0.04),
            stroke: hexColor(0x34D399, 0.40),
            lineWidth: 1.5
        )

        // Center directional arrow
        cg.saveGState()
        cg.setStrokeColor(hexColor(0xA5B4FC, 0.9).cgColor)
        cg.setLineWidth(3.0)
        cg.setLineCap(.round)
        cg.setLineJoin(.round)
        cg.move(to: CGPoint(x: 288, y: 195))
        cg.addLine(to: CGPoint(x: 372, y: 195))
        cg.move(to: CGPoint(x: 356, y: 181))
        cg.addLine(to: CGPoint(x: 372, y: 195))
        cg.addLine(to: CGPoint(x: 356, y: 209))
        cg.strokePath()
        cg.restoreGState()

        // Bottom hint pill
        drawRoundedRect(
            cg: cg,
            rect: CGRect(x: 198, y: 334, width: 264, height: 30),
            radius: 15,
            fill: hexColor(0xFFFFFF, 0.05),
            stroke: hexColor(0xFFFFFF, 0.1),
            lineWidth: 1.0
        )
        drawFlippedText(
            "Press ⇧⌘V anytime after launching",
            at: CGPoint(x: 198, y: 341),
            width: 264,
            font: NSFont.systemFont(ofSize: 11.5, weight: .medium),
            color: hexColor(0xCBD5E1),
            alignment: .center
        )
    }
}

func drawGitHubBanner(outPath: String) {
    renderPNG(width: 1280, height: 640, outPath: outPath) { cg, w, h in
        // Obsidian deep gradient background
        let bgColors = [hexColor(0x090A10).cgColor, hexColor(0x111322).cgColor] as CFArray
        if let grad = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: bgColors, locations: [0, 1]) {
            cg.drawLinearGradient(grad, start: CGPoint(x: 0, y: 0), end: CGPoint(x: w, y: h), options: [])
        }

        // Ambient radial glows
        drawRadialGlow(cg: cg, center: CGPoint(x: 920, y: 240), radius: 420, color: hexColor(0x6366F1, 0.28))
        drawRadialGlow(cg: cg, center: CGPoint(x: 260, y: 520), radius: 320, color: hexColor(0x10B981, 0.14))
        drawRadialGlow(cg: cg, center: CGPoint(x: 1080, y: 520), radius: 280, color: hexColor(0x38BDF8, 0.14))

        // Subtle grid pattern
        cg.saveGState()
        cg.setStrokeColor(hexColor(0xFFFFFF, 0.03).cgColor)
        cg.setLineWidth(1)
        for gx in stride(from: 0, to: 1280, by: 48) {
            cg.move(to: CGPoint(x: CGFloat(gx), y: 0))
            cg.addLine(to: CGPoint(x: CGFloat(gx), y: h))
        }
        for gy in stride(from: 0, to: 640, by: 48) {
            cg.move(to: CGPoint(x: 0, y: CGFloat(gy)))
            cg.addLine(to: CGPoint(x: w, y: CGFloat(gy)))
        }
        cg.strokePath()
        cg.restoreGState()

        // Left hero copy
        drawRoundedRect(
            cg: cg,
            rect: CGRect(x: 72, y: 128, width: 174, height: 30),
            radius: 15,
            fill: hexColor(0x6366F1, 0.16),
            stroke: hexColor(0x818CF8, 0.35),
            lineWidth: 1
        )
        drawFlippedText(
            "RUST + TAURI V2",
            at: CGPoint(x: 72, y: 135),
            width: 174,
            font: NSFont.systemFont(ofSize: 11.5, weight: .bold),
            color: hexColor(0xA5B4FC),
            alignment: .center
        )

        drawFlippedText(
            "Clippy",
            at: CGPoint(x: 154, y: 176),
            width: 340,
            font: NSFont.systemFont(ofSize: 64, weight: .bold),
            color: hexColor(0xFFFFFF)
        )
        if let appIcon = NSImage(contentsOfFile: "/Users/kindtomato/clippy/design/app-icon.png") {
            appIcon.draw(
                in: CGRect(x: 68, y: 176, width: 76, height: 76),
                from: .zero,
                operation: .sourceOver,
                fraction: 1.0,
                respectFlipped: true,
                hints: [.interpolation: NSImageInterpolation.high]
            )
        }
        drawFlippedText(
            "Tactile macOS clipboard manager\nbuilt with spring physics, SQLite,\nand native glass vibrancy.",
            at: CGPoint(x: 72, y: 266),
            width: 430,
            font: NSFont.systemFont(ofSize: 21, weight: .regular),
            color: hexColor(0xA1A1AA)
        )

        let pills: [(String, UInt32)] = [
            ("⇧⌘V Summon", 0x6366F1),
            ("Direct Paste", 0x38BDF8),
            ("⌘1–⌘9 Quick", 0x10B981),
            ("5 Accent Colors", 0xF59E0B),
        ]
        for (i, (label, col)) in pills.enumerated() {
            let colIdx = i % 2
            let rowIdx = i / 2
            let px: CGFloat = 72 + CGFloat(colIdx) * 168
            let py: CGFloat = 392 + CGFloat(rowIdx) * 46
            let pw: CGFloat = 156
            drawRoundedRect(
                cg: cg,
                rect: CGRect(x: px, y: py, width: pw, height: 34),
                radius: 10,
                fill: hexColor(0xFFFFFF, 0.05),
                stroke: hexColor(col, 0.38),
                lineWidth: 1
            )
            drawFlippedText(
                label,
                at: CGPoint(x: px, y: py + 8),
                width: pw,
                font: NSFont.systemFont(ofSize: 13, weight: .semibold),
                color: hexColor(0xE5E7EB),
                alignment: .center
            )
        }

        // Right floating Clippy window mockup
        let winRect = CGRect(x: 548, y: 92, width: 660, height: 456)
        cg.saveGState()
        cg.setShadow(offset: CGSize(width: 0, height: -24), blur: 48, color: hexColor(0x000000, 0.65).cgColor)
        drawRoundedRect(cg: cg, rect: winRect, radius: 18, fill: hexColor(0x11121A, 0.96), stroke: hexColor(0xFFFFFF, 0.16), lineWidth: 1.5)
        cg.restoreGState()

        // Search header inside mockup
        drawRoundedRect(cg: cg, rect: CGRect(x: 572, y: 114, width: 22, height: 22), radius: 7, fill: hexColor(0x6366F1, 0.25), stroke: hexColor(0x818CF8, 0.4))
        drawFlippedText("Search clipboard history, #hex, links...", at: CGPoint(x: 604, y: 116), width: 340, font: NSFont.systemFont(ofSize: 13.5, weight: .regular), color: hexColor(0x71717A))
        drawRoundedRect(cg: cg, rect: CGRect(x: 1160, y: 112, width: 26, height: 26), radius: 8, fill: hexColor(0xFFFFFF, 0.06), stroke: hexColor(0xFFFFFF, 0.1))
        cg.saveGState()
        cg.setStrokeColor(hexColor(0x9CA3AF, 0.9).cgColor)
        cg.setLineWidth(1.5)
        cg.strokeEllipse(in: CGRect(x: 1167, y: 119, width: 12, height: 12))
        cg.restoreGState()

        cg.saveGState()
        cg.setFillColor(hexColor(0xFFFFFF, 0.08).cgColor)
        cg.fill(CGRect(x: 548, y: 150, width: 660, height: 1))
        cg.fill(CGRect(x: 548, y: 194, width: 660, height: 1))
        cg.fill(CGRect(x: 822, y: 194, width: 1, height: 312))
        cg.fill(CGRect(x: 548, y: 506, width: 660, height: 1))
        cg.restoreGState()

        // Filter pills inside mockup
        var fx: CGFloat = 564
        for (i, tab) in ["All", "Starred", "Text", "Code", "Link", "Color"].enumerated() {
            let tw: CGFloat = 68
            drawRoundedRect(cg: cg, rect: CGRect(x: fx, y: 161, width: tw, height: 24), radius: 7, fill: hexColor(0xFFFFFF, i == 0 ? 0.14 : 0.03), stroke: i == 0 ? hexColor(0xFFFFFF, 0.18) : nil)
            drawFlippedText(tab, at: CGPoint(x: fx, y: 165), width: tw, font: NSFont.systemFont(ofSize: 11, weight: i == 0 ? .semibold : .regular), color: hexColor(i == 0 ? 0xFFFFFF : 0x9CA3AF), alignment: .center)
            fx += tw + 8
        }

        // Left list rows
        let rows: [(String, String, UInt32, Bool)] = [
            ("#6366F1", "Color • Just now", 0x6366F1, true),
            ("https://v2.tauri.app", "Link • 2m ago", 0x38BDF8, false),
            ("fn spring_pop(scale: f32)", "Code • 8m ago", 0xA855F7, false),
            ("#10B981", "Color • 14m ago", 0x10B981, false),
            ("Welcome to Clippy!", "Text • Starred", 0x94A3B8, false),
        ]
        for (i, (title, meta, col, sel)) in rows.enumerated() {
            let ry = 208 + CGFloat(i) * 56
            if sel {
                drawRoundedRect(cg: cg, rect: CGRect(x: 560, y: ry, width: 250, height: 48), radius: 11, fill: hexColor(0xFFFFFF, 0.11), stroke: hexColor(0xFFFFFF, 0.16))
            }
            drawRoundedRect(cg: cg, rect: CGRect(x: 570, y: ry + 9, width: 30, height: 30), radius: 8, fill: hexColor(col, sel ? 1.0 : 0.25), stroke: hexColor(col, 0.45))
            drawFlippedText(title, at: CGPoint(x: 610, y: ry + 8), width: 162, font: NSFont.systemFont(ofSize: 12, weight: .semibold), color: hexColor(sel ? 0xFFFFFF : 0xD4D4D8))
            drawFlippedText(meta, at: CGPoint(x: 610, y: ry + 26), width: 162, font: NSFont.systemFont(ofSize: 10, weight: .regular), color: hexColor(0x71717A))
            drawFlippedText(
                sel ? "↵" : "⌘\(i + 1)",
                at: CGPoint(x: 774, y: ry + 16),
                width: 28,
                font: NSFont.monospacedSystemFont(ofSize: 10, weight: .medium),
                color: hexColor(0x9CA3AF, sel ? 0.85 : 0.45),
                alignment: .right
            )
        }

        // Right color preview card inside mockup
        drawRoundedRect(cg: cg, rect: CGRect(x: 842, y: 212, width: 344, height: 158), radius: 16, fill: hexColor(0x6366F1), stroke: hexColor(0xFFFFFF, 0.22))
        drawRoundedRect(cg: cg, rect: CGRect(x: 858, y: 322, width: 92, height: 32), radius: 10, fill: hexColor(0x000000, 0.45), stroke: hexColor(0xFFFFFF, 0.2))
        drawFlippedText("#6366F1", at: CGPoint(x: 858, y: 330), width: 92, font: NSFont.monospacedSystemFont(ofSize: 12.5, weight: .semibold), color: hexColor(0xFFFFFF), alignment: .center)

        drawRoundedRect(cg: cg, rect: CGRect(x: 842, y: 384, width: 166, height: 52), radius: 12, fill: hexColor(0xFFFFFF, 0.05), stroke: hexColor(0xFFFFFF, 0.09))
        drawFlippedText("HEX", at: CGPoint(x: 856, y: 393), width: 80, font: NSFont.systemFont(ofSize: 9.5, weight: .semibold), color: hexColor(0x71717A))
        drawFlippedText("#6366F1", at: CGPoint(x: 856, y: 408), width: 120, font: NSFont.monospacedSystemFont(ofSize: 12.5, weight: .medium), color: hexColor(0xF5F5F7))

        drawRoundedRect(cg: cg, rect: CGRect(x: 1020, y: 384, width: 166, height: 52), radius: 12, fill: hexColor(0xFFFFFF, 0.05), stroke: hexColor(0xFFFFFF, 0.09))
        drawFlippedText("RGB", at: CGPoint(x: 1034, y: 393), width: 80, font: NSFont.systemFont(ofSize: 9.5, weight: .semibold), color: hexColor(0x71717A))
        drawFlippedText("rgb(99, 102, 241)", at: CGPoint(x: 1034, y: 408), width: 140, font: NSFont.monospacedSystemFont(ofSize: 11.5, weight: .medium), color: hexColor(0xF5F5F7))

        drawRoundedRect(cg: cg, rect: CGRect(x: 1106, y: 462, width: 80, height: 30), radius: 8, fill: hexColor(0x6366F1), stroke: hexColor(0x818CF8, 0.5))
        drawFlippedText("Copy ↵", at: CGPoint(x: 1106, y: 469), width: 80, font: NSFont.systemFont(ofSize: 11.5, weight: .semibold), color: hexColor(0xFFFFFF), alignment: .center)

        drawFlippedText("↑↓ Navigate   •   ↵ Copy   •   ⌘1-9 Quick   •   Tab Filter   •   ⌘S Star", at: CGPoint(x: 564, y: 519), width: 470, font: NSFont.systemFont(ofSize: 10.5, weight: .regular), color: hexColor(0x71717A))
    }
}

let root = "/Users/kindtomato/clippy/design"
drawDMGBackground(scale: 1.0, outPath: "\(root)/dmg-background.png")
drawDMGBackground(scale: 2.0, outPath: "\(root)/dmg-background@2x.png")
drawGitHubBanner(outPath: "\(root)/github-banner.png")
