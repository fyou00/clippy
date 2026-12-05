import AppKit
import Foundation

func hexColor(_ hex: UInt32, _ alpha: CGFloat = 1.0) -> NSColor {
    let r = CGFloat((hex >> 16) & 0xFF) / 255.0
    let g = CGFloat((hex >> 8) & 0xFF) / 255.0
    let b = CGFloat(hex & 0xFF) / 255.0
    return NSColor(srgbRed: r, green: g, blue: b, alpha: alpha)
}

/// Smooth macOS HIG continuous squircle approximated via superellipse (n = 5.0).
func squirclePath(rect: CGRect, exponent: CGFloat = 5.0) -> CGPath {
    let path = CGMutablePath()
    let cx = rect.midX
    let cy = rect.midY
    let rx = rect.width / 2.0
    let ry = rect.height / 2.0
    let steps = 256
    let p = 2.0 / exponent

    for i in 0..<steps {
        let theta = (CGFloat(i) / CGFloat(steps)) * (.pi * 2.0)
        let cosT = cos(theta)
        let sinT = sin(theta)
        let x = cx + rx * (cosT >= 0 ? 1.0 : -1.0) * pow(abs(cosT), p)
        let y = cy + ry * (sinT >= 0 ? 1.0 : -1.0) * pow(abs(sinT), p)
        if i == 0 {
            path.move(to: CGPoint(x: x, y: y))
        } else {
            path.addLine(to: CGPoint(x: x, y: y))
        }
    }
    path.closeSubpath()
    return path
}

func drawLinearGradient(
    cg: CGContext,
    path: CGPath,
    start: CGPoint,
    end: CGPoint,
    colors: [(NSColor, CGFloat)]
) {
    let cfColors = colors.map { $0.0.cgColor } as CFArray
    let locs = colors.map { $0.1 }
    guard let grad = CGGradient(
        colorsSpace: CGColorSpaceCreateDeviceRGB(),
        colors: cfColors,
        locations: locs
    ) else { return }

    cg.saveGState()
    cg.addPath(path)
    cg.clip()
    cg.drawLinearGradient(
        grad,
        start: start,
        end: end,
        options: [.drawsBeforeStartLocation, .drawsAfterEndLocation]
    )
    cg.restoreGState()
}

func drawRadialGlow(cg: CGContext, center: CGPoint, radius: CGFloat, stops: [(NSColor, CGFloat)]) {
    let cfColors = stops.map { $0.0.cgColor } as CFArray
    let locs = stops.map { $0.1 }
    guard let grad = CGGradient(
        colorsSpace: CGColorSpaceCreateDeviceRGB(),
        colors: cfColors,
        locations: locs
    ) else { return }
    cg.drawRadialGradient(
        grad,
        startCenter: center,
        startRadius: 0,
        endCenter: center,
        endRadius: radius,
        options: []
    )
}

func strokeGradient(
    cg: CGContext,
    path: CGPath,
    lineWidth: CGFloat,
    start: CGPoint,
    end: CGPoint,
    colors: [(NSColor, CGFloat)]
) {
    cg.saveGState()
    cg.addPath(path)
    cg.setLineWidth(lineWidth)
    cg.replacePathWithStrokedPath()
    drawLinearGradient(cg: cg, path: cg.path!, start: start, end: end, colors: colors)
    cg.restoreGState()
}

/// Renders the Clippy Layered Glass Clipboard icon in a 1024x1024 virtual space scaled to `pixelSize`.
func drawClippyIcon(cg: CGContext, origin: CGPoint = .zero, size: CGFloat = 1024.0) {
    let s = size / 1024.0
    cg.saveGState()
    cg.translateBy(x: origin.x, y: origin.y)
    cg.scaleBy(x: s, y: s)

    // 1. macOS squircle geometry (824x824 centered in 1024x1024)
    let squircleRect = CGRect(x: 100, y: 100, width: 824, height: 824)
    let squircle = squirclePath(rect: squircleRect, exponent: 5.0)

    // Outer ambient drop shadow (negative Y in unflipped CG default user space = downward on screen)
    cg.saveGState()
    cg.setShadow(
        offset: CGSize(width: 0, height: -24 * s),
        blur: 32 * s,
        color: NSColor(white: 0, alpha: 0.44).cgColor
    )
    cg.addPath(squircle)
    cg.setFillColor(hexColor(0x0B0C16).cgColor)
    cg.fillPath()
    cg.restoreGState()

    // 2. Obsidian dark diagonal gradient + indigo ambient glows clipped inside squircle
    cg.saveGState()
    cg.addPath(squircle)
    cg.clip()

    drawLinearGradient(
        cg: cg,
        path: squircle,
        start: CGPoint(x: 140, y: 110),
        end: CGPoint(x: 880, y: 920),
        colors: [
            (hexColor(0x1D1F36), 0.0),
            (hexColor(0x111222), 0.48),
            (hexColor(0x080910), 1.0),
        ]
    )

    // Top-center Indigo-Violet bloom behind clasp
    drawRadialGlow(
        cg: cg,
        center: CGPoint(x: 512, y: 265),
        radius: 460,
        stops: [
            (hexColor(0x6366F1, 0.34), 0.0),
            (hexColor(0x7C3AED, 0.14), 0.45),
            (hexColor(0x6366F1, 0.0), 1.0),
        ]
    )

    // Bottom-right subtle indigo reflection
    drawRadialGlow(
        cg: cg,
        center: CGPoint(x: 740, y: 790),
        radius: 360,
        stops: [
            (hexColor(0x4F46E5, 0.16), 0.0),
            (hexColor(0x4F46E5, 0.0), 1.0),
        ]
    )

    // Subtle upper sheen band across squircle
    drawRadialGlow(
        cg: cg,
        center: CGPoint(x: 320, y: 150),
        radius: 420,
        stops: [
            (NSColor(white: 1.0, alpha: 0.07), 0.0),
            (NSColor(white: 1.0, alpha: 0.0), 1.0),
        ]
    )

    // 3. Back tilted glass clipboard card (-8 deg, indigo-tinted frosted layer)
    cg.saveGState()
    cg.translateBy(x: 470, y: 548)
    cg.rotate(by: -8.5 * .pi / 180.0)
    let backRect = CGRect(x: -206, y: -236, width: 412, height: 472)
    let backCard = CGPath(roundedRect: backRect, cornerWidth: 56, cornerHeight: 56, transform: nil)

    cg.saveGState()
    cg.setShadow(
        offset: CGSize(width: -8 * s, height: -18 * s),
        blur: 28 * s,
        color: NSColor(white: 0, alpha: 0.38).cgColor
    )
    cg.addPath(backCard)
    cg.setFillColor(hexColor(0x1B1E38, 0.72).cgColor)
    cg.fillPath()
    cg.restoreGState()

    drawLinearGradient(
        cg: cg,
        path: backCard,
        start: CGPoint(x: -206, y: -236),
        end: CGPoint(x: 206, y: 236),
        colors: [
            (hexColor(0x6366F1, 0.24), 0.0),
            (hexColor(0x4338CA, 0.12), 0.55),
            (hexColor(0x1E1B4B, 0.22), 1.0),
        ]
    )
    strokeGradient(
        cg: cg,
        path: backCard,
        lineWidth: 2.5,
        start: CGPoint(x: -206, y: -236),
        end: CGPoint(x: 206, y: 236),
        colors: [
            (hexColor(0xC7D2FE, 0.38), 0.0),
            (hexColor(0x818CF8, 0.14), 1.0),
        ]
    )
    cg.restoreGState()

    // 4. Front Glass Clipboard Card (slightly offset right for depth)
    let frontRect = CGRect(x: 314, y: 296, width: 422, height: 494)
    let frontCard = CGPath(roundedRect: frontRect, cornerWidth: 62, cornerHeight: 62, transform: nil)

    cg.saveGState()
    cg.setShadow(
        offset: CGSize(width: 0, height: -24 * s),
        blur: 36 * s,
        color: NSColor(white: 0, alpha: 0.55).cgColor
    )
    cg.addPath(frontCard)
    cg.setFillColor(hexColor(0x161829, 0.96).cgColor)
    cg.fillPath()
    cg.restoreGState()

    // Frosted glass body fill
    drawLinearGradient(
        cg: cg,
        path: frontCard,
        start: CGPoint(x: frontRect.minX, y: frontRect.minY),
        end: CGPoint(x: frontRect.maxX, y: frontRect.maxY),
        colors: [
            (hexColor(0x2E3254, 0.96), 0.0),
            (hexColor(0x1E213A, 0.97), 0.45),
            (hexColor(0x131526, 0.98), 1.0),
        ]
    )

    // Upper-left diagonal glass sheen inside front card
    cg.saveGState()
    cg.addPath(frontCard)
    cg.clip()
    drawRadialGlow(
        cg: cg,
        center: CGPoint(x: 380, y: 340),
        radius: 320,
        stops: [
            (NSColor(white: 1.0, alpha: 0.13), 0.0),
            (NSColor(white: 1.0, alpha: 0.0), 1.0),
        ]
    )
    cg.restoreGState()

    // Specular rim around front card
    strokeGradient(
        cg: cg,
        path: frontCard,
        lineWidth: 3.0,
        start: CGPoint(x: frontRect.minX, y: frontRect.minY),
        end: CGPoint(x: frontRect.maxX, y: frontRect.maxY),
        colors: [
            (NSColor(white: 1.0, alpha: 0.44), 0.0),
            (hexColor(0xA5B4FC, 0.24), 0.5),
            (hexColor(0x6366F1, 0.14), 1.0),
        ]
    )

    // 5. Three Tactile Content Bars (high contrast, legible at 32px & 16px)
    // Bar 1: Crisp bright frosted highlight bar
    let bar1Rect = CGRect(x: 386, y: 446, width: 256, height: 34)
    let bar1 = CGPath(roundedRect: bar1Rect, cornerWidth: 17, cornerHeight: 17, transform: nil)
    drawLinearGradient(
        cg: cg,
        path: bar1,
        start: CGPoint(x: bar1Rect.minX, y: bar1Rect.midY),
        end: CGPoint(x: bar1Rect.maxX, y: bar1Rect.midY),
        colors: [
            (hexColor(0xFFFFFF, 0.95), 0.0),
            (hexColor(0xE0E7FF, 0.78), 1.0),
        ]
    )

    // Bar 2: Secondary glass bar
    let bar2Rect = CGRect(x: 386, y: 526, width: 178, height: 34)
    let bar2 = CGPath(roundedRect: bar2Rect, cornerWidth: 17, cornerHeight: 17, transform: nil)
    drawLinearGradient(
        cg: cg,
        path: bar2,
        start: CGPoint(x: bar2Rect.minX, y: bar2Rect.midY),
        end: CGPoint(x: bar2Rect.maxX, y: bar2Rect.midY),
        colors: [
            (hexColor(0xC7D2FE, 0.42), 0.0),
            (hexColor(0xA5B4FC, 0.28), 1.0),
        ]
    )

    // Bar 3: Glowing Indigo-Violet accent bar
    let bar3Rect = CGRect(x: 386, y: 606, width: 222, height: 34)
    let bar3 = CGPath(roundedRect: bar3Rect, cornerWidth: 17, cornerHeight: 17, transform: nil)
    cg.saveGState()
    cg.setShadow(
        offset: CGSize(width: 0, height: -4 * s),
        blur: 18 * s,
        color: hexColor(0x6366F1, 0.55).cgColor
    )
    cg.addPath(bar3)
    cg.setFillColor(hexColor(0x6366F1).cgColor)
    cg.fillPath()
    cg.restoreGState()

    drawLinearGradient(
        cg: cg,
        path: bar3,
        start: CGPoint(x: bar3Rect.minX, y: bar3Rect.midY),
        end: CGPoint(x: bar3Rect.maxX, y: bar3Rect.midY),
        colors: [
            (hexColor(0x818CF8), 0.0),
            (hexColor(0xA78BFA), 1.0),
        ]
    )

    // 6. Glowing Top Clipboard Clasp (centered above front card x = 525)
    let claspRect = CGRect(x: 416, y: 256, width: 218, height: 80)
    let clasp = CGPath(roundedRect: claspRect, cornerWidth: 40, cornerHeight: 40, transform: nil)

    // Indigo bloom around clasp
    cg.saveGState()
    cg.setShadow(
        offset: CGSize(width: 0, height: -8 * s),
        blur: 28 * s,
        color: hexColor(0x6366F1, 0.72).cgColor
    )
    cg.addPath(clasp)
    cg.setFillColor(hexColor(0x6366F1).cgColor)
    cg.fillPath()
    cg.restoreGState()

    drawLinearGradient(
        cg: cg,
        path: clasp,
        start: CGPoint(x: claspRect.minX, y: claspRect.minY),
        end: CGPoint(x: claspRect.maxX, y: claspRect.maxY),
        colors: [
            (hexColor(0xA5B4FC), 0.0),
            (hexColor(0x6366F1), 0.45),
            (hexColor(0x7C3AED), 1.0),
        ]
    )

    // Top specular highlight rim on clasp
    strokeGradient(
        cg: cg,
        path: clasp,
        lineWidth: 2.8,
        start: CGPoint(x: claspRect.midX, y: claspRect.minY),
        end: CGPoint(x: claspRect.midX, y: claspRect.maxY),
        colors: [
            (NSColor(white: 1.0, alpha: 0.75), 0.0),
            (hexColor(0xC4B5FD, 0.15), 1.0),
        ]
    )

    // Recessed clasp grip pill slot
    let slotRect = CGRect(x: 486, y: 289, width: 78, height: 14)
    let slot = CGPath(roundedRect: slotRect, cornerWidth: 7, cornerHeight: 7, transform: nil)
    cg.saveGState()
    cg.addPath(slot)
    cg.setFillColor(NSColor(white: 1.0, alpha: 0.46).cgColor)
    cg.fillPath()
    cg.restoreGState()

    cg.restoreGState() // End squircle clip

    // 7. Outer squircle crisp Apple-style specular inner bezel stroke
    let insetSquircle = squirclePath(rect: squircleRect.insetBy(dx: 1.5, dy: 1.5), exponent: 5.0)
    strokeGradient(
        cg: cg,
        path: insetSquircle,
        lineWidth: 3.0,
        start: CGPoint(x: 512, y: 100),
        end: CGPoint(x: 512, y: 924),
        colors: [
            (NSColor(white: 1.0, alpha: 0.28), 0.0),
            (hexColor(0x818CF8, 0.14), 0.5),
            (NSColor(white: 1.0, alpha: 0.05), 1.0),
        ]
    )

    cg.restoreGState()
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
}

func renderIconPNGData(pixelSize: Int) -> Data {
    guard let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: pixelSize,
        pixelsHigh: pixelSize,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: pixelSize * 4,
        bitsPerPixel: 32
    ) else {
        fatalError("Failed to create bitmap rep")
    }
    guard let baseCtx = NSGraphicsContext(bitmapImageRep: rep) else {
        fatalError("Failed to create NSGraphicsContext")
    }
    let cg = baseCtx.cgContext
    let s = CGFloat(pixelSize)
    cg.saveGState()
    cg.translateBy(x: 0, y: s)
    cg.scaleBy(x: 1, y: -1)
    let flippedCtx = NSGraphicsContext(cgContext: cg, flipped: true)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = flippedCtx
    drawClippyIcon(cg: cg, origin: .zero, size: s)
    NSGraphicsContext.restoreGraphicsState()
    cg.restoreGState()

    guard let data = rep.representation(using: .png, properties: [:]) else {
        fatalError("Failed to encode PNG")
    }
    return data
}

func writeMultiResICO(sizes: [Int], outPath: String) {
    let images: [(size: Int, data: Data)] = sizes.map { ($0, renderIconPNGData(pixelSize: $0)) }
    var ico = Data()

    // ICONDIR header (6 bytes)
    func appendU16(_ v: UInt16) {
        var le = v.littleEndian
        withUnsafeBytes(of: &le) { ico.append(contentsOf: $0) }
    }
    func appendU32(_ v: UInt32) {
        var le = v.littleEndian
        withUnsafeBytes(of: &le) { ico.append(contentsOf: $0) }
    }

    appendU16(0) // reserved
    appendU16(1) // type = 1 (icon)
    appendU16(UInt16(images.count))

    var offset = 6 + images.count * 16
    for img in images {
        let dimByte: UInt8 = img.size >= 256 ? 0 : UInt8(img.size)
        ico.append(dimByte) // width
        ico.append(dimByte) // height
        ico.append(0) // color count
        ico.append(0) // reserved
        appendU16(1) // color planes
        appendU16(32) // bits per pixel
        appendU32(UInt32(img.data.count))
        appendU32(UInt32(offset))
        offset += img.data.count
    }

    for img in images {
        ico.append(img.data)
    }

    try! ico.write(to: URL(fileURLWithPath: outPath))
}

func drawFlippedText(_ text: String, at point: CGPoint, font: NSFont, color: NSColor) {
    let attrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .foregroundColor: color,
    ]
    NSAttributedString(string: text, attributes: attrs).draw(at: point)
}

func renderPreviewSheet(outPath: String) {
    renderPNG(width: 1200, height: 640, outPath: outPath) { cg, w, h in
        // Left half: Dark macOS desktop surface, Right half: Light macOS desktop surface
        cg.setFillColor(hexColor(0x0B0C14).cgColor)
        cg.fill(CGRect(x: 0, y: 0, width: w / 2, height: h))

        cg.setFillColor(hexColor(0xF1F5F9).cgColor)
        cg.fill(CGRect(x: w / 2, y: 0, width: w / 2, height: h))

        drawRadialGlow(
            cg: cg,
            center: CGPoint(x: 300, y: 260),
            radius: 260,
            stops: [
                (hexColor(0x6366F1, 0.14), 0.0),
                (hexColor(0x6366F1, 0.0), 1.0),
            ]
        )

        // Divider
        cg.setFillColor(NSColor(white: 0.5, alpha: 0.2).cgColor)
        cg.fill(CGRect(x: w / 2 - 0.5, y: 0, width: 1, height: h))

        // Labels
        drawFlippedText(
            "Clippy App Icon — Dark Surface",
            at: CGPoint(x: 40, y: 30),
            font: NSFont.systemFont(ofSize: 16, weight: .semibold),
            color: hexColor(0xE2E8F0)
        )
        drawFlippedText(
            "Clippy App Icon — Light Surface",
            at: CGPoint(x: w / 2 + 40, y: 30),
            font: NSFont.systemFont(ofSize: 16, weight: .semibold),
            color: hexColor(0x0F172A)
        )

        // Hero 340px + small scale tests (128, 64, 32) on both sides
        for (idx, isLight) in [false, true].enumerated() {
            let baseX: CGFloat = idx == 0 ? 0 : w / 2
            let textColor = isLight ? hexColor(0x475569) : hexColor(0x94A3B8)

            drawClippyIcon(cg: cg, origin: CGPoint(x: baseX + 130, y: 84), size: 340)
            drawFlippedText(
                "1024px Master",
                at: CGPoint(x: baseX + 252, y: 430),
                font: NSFont.systemFont(ofSize: 13, weight: .medium),
                color: textColor
            )

            drawClippyIcon(cg: cg, origin: CGPoint(x: baseX + 110, y: 472), size: 128)
            drawFlippedText("128px", at: CGPoint(x: baseX + 154, y: 604), font: NSFont.systemFont(ofSize: 12), color: textColor)

            drawClippyIcon(cg: cg, origin: CGPoint(x: baseX + 292, y: 504), size: 64)
            drawFlippedText("64px", at: CGPoint(x: baseX + 308, y: 576), font: NSFont.systemFont(ofSize: 12), color: textColor)

            drawClippyIcon(cg: cg, origin: CGPoint(x: baseX + 412, y: 520), size: 32)
            drawFlippedText("32px", at: CGPoint(x: baseX + 412, y: 560), font: NSFont.systemFont(ofSize: 12), color: textColor)
        }
    }
}

let root = "/Users/kindtomato/clippy"
let iconsDir = "\(root)/src-tauri/icons"
let designDir = "\(root)/design"
let iconsetDir = "/tmp/Clippy.iconset"

let fm = FileManager.default
try? fm.removeItem(atPath: iconsetDir)
try! fm.createDirectory(atPath: iconsetDir, withIntermediateDirectories: true)

// Master & showcase preview
try! renderIconPNGData(pixelSize: 1024).write(to: URL(fileURLWithPath: "\(designDir)/app-icon.png"))
renderPreviewSheet(outPath: "\(designDir)/app-icon-preview.png")

// Tauri bundle PNGs
let tauriSizes: [(String, Int)] = [
    ("icon.png", 1024),
    ("32x32.png", 32),
    ("128x128.png", 128),
    ("128x128@2x.png", 256),
    ("Square30x30Logo.png", 30),
    ("Square44x44Logo.png", 44),
    ("Square71x71Logo.png", 71),
    ("Square89x89Logo.png", 89),
    ("Square107x107Logo.png", 107),
    ("Square142x142Logo.png", 142),
    ("Square150x150Logo.png", 150),
    ("Square284x284Logo.png", 284),
    ("Square310x310Logo.png", 310),
    ("StoreLogo.png", 50),
]
for (name, px) in tauriSizes {
    try! renderIconPNGData(pixelSize: px).write(to: URL(fileURLWithPath: "\(iconsDir)/\(name)"))
}

// macOS .iconset PNGs for iconutil
let iconsetSizes: [(String, Int)] = [
    ("icon_16x16.png", 16),
    ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32),
    ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512),
    ("icon_512x512@2x.png", 1024),
]
for (name, px) in iconsetSizes {
    try! renderIconPNGData(pixelSize: px).write(to: URL(fileURLWithPath: "\(iconsetDir)/\(name)"))
}

// Multi-res Windows/Tauri .ico
writeMultiResICO(sizes: [16, 24, 32, 48, 64, 128, 256], outPath: "\(iconsDir)/icon.ico")

print("Successfully rendered all Clippy app icons!")
