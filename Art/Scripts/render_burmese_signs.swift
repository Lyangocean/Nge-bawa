import AppKit
import CoreGraphics
import Foundation

struct SignSpec {
    let filename: String
    let title: String
    let subtitle: String
    let bgHex: (CGFloat, CGFloat, CGFloat)
    let borderHex: (CGFloat, CGFloat, CGFloat)
    let textHex: (CGFloat, CGFloat, CGFloat)
    let width: Int
    let height: Int
}

func renderSign(_ spec: SignSpec, outDir: String) {
    let w = spec.width
    let h = spec.height
    guard let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: w,
        pixelsHigh: h,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: 0,
        bitsPerPixel: 0
    ) else { return }

    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)

    let rect = NSRect(x: 0, y: 0, width: w, height: h)
    NSColor(calibratedRed: spec.bgHex.0, green: spec.bgHex.1, blue: spec.bgHex.2, alpha: 1.0).setFill()
    rect.fill()

    // Inner vintage border frame
    let borderRect = rect.insetBy(dx: 14, dy: 14)
    let borderPath = NSBezierPath(roundedRect: borderRect, xRadius: 10, yRadius: 10)
    borderPath.lineWidth = 7.0
    NSColor(calibratedRed: spec.borderHex.0, green: spec.borderHex.1, blue: spec.borderHex.2, alpha: 1.0).setStroke()
    borderPath.stroke()

    let pStyle = NSMutableParagraphStyle()
    pStyle.alignment = .center
    pStyle.lineSpacing = 8

    let titleSize = spec.filename == "sign_chalkboard.png" ? CGFloat(h) * 0.16 : CGFloat(h) * 0.25
    let subSize = spec.filename == "sign_chalkboard.png" ? CGFloat(h) * 0.088 : CGFloat(h) * 0.14

    let titleFont = NSFont(name: "NotoSansMyanmar-Bold", size: titleSize)
        ?? NSFont(name: "Myanmar MN", size: titleSize)
        ?? NSFont.boldSystemFont(ofSize: titleSize)

    let subFont = NSFont(name: "NotoSansMyanmar-Regular", size: subSize)
        ?? NSFont.systemFont(ofSize: subSize, weight: .semibold)

    let mainColor = NSColor(calibratedRed: spec.textHex.0, green: spec.textHex.1, blue: spec.textHex.2, alpha: 1.0)
    let titleAttr: [NSAttributedString.Key: Any] = [
        .font: titleFont,
        .foregroundColor: mainColor,
        .paragraphStyle: pStyle,
    ]
    let subAttr: [NSAttributedString.Key: Any] = [
        .font: subFont,
        .foregroundColor: NSColor(calibratedRed: spec.borderHex.0, green: spec.borderHex.1, blue: spec.borderHex.2, alpha: 1.0),
        .paragraphStyle: pStyle,
    ]

    let titleStr = NSAttributedString(string: spec.title, attributes: titleAttr)
    let titleRect = NSRect(x: 24, y: CGFloat(h) * 0.34, width: CGFloat(w - 48), height: CGFloat(h) * 0.48)
    titleStr.draw(in: titleRect)

    if !spec.subtitle.isEmpty {
        let subStr = NSAttributedString(string: spec.subtitle, attributes: subAttr)
        let subRect = NSRect(x: 24, y: CGFloat(h) * 0.12, width: CGFloat(w - 48), height: CGFloat(h) * 0.24)
        subStr.draw(in: subRect)
    }

    NSGraphicsContext.restoreGraphicsState()

    if let pngData = rep.representation(using: .png, properties: [:]) {
        let url = URL(fileURLWithPath: outDir).appendingPathComponent(spec.filename)
        try? pngData.write(to: url)
        print("Rendered Burmese sign:", url.path)
    }
}

let outDir = CommandLine.arguments.count > 1
    ? CommandLine.arguments[1]
    : "/Users/luekbrett/Documents/nge bawa/Art/Textures"

let signs = [
    SignSpec(
        filename: "sign_school.png",
        title: "အ.ထ.က (၁) ရွှေသဇင်",
        subtitle: "SHWE THA-ZIN HIGH SCHOOL • EST. 1966",
        bgHex: (0.09, 0.31, 0.18),
        borderHex: (0.94, 0.78, 0.28),
        textHex: (0.98, 0.96, 0.88),
        width: 1024,
        height: 256
    ),
    SignSpec(
        filename: "sign_teashop.png",
        title: "ရွှေသဇင် လက်ဖက်ရည်ဆိုင်",
        subtitle: "TEA • MOHINGA • SAMOSA • SNACKS",
        bgHex: (0.96, 0.90, 0.74),
        borderHex: (0.74, 0.22, 0.16),
        textHex: (0.64, 0.14, 0.11),
        width: 1024,
        height: 256
    ),
    SignSpec(
        filename: "sign_comicshop.png",
        title: "မိုးသောက်ပန်း စာအုပ်အငှားဆိုင်",
        subtitle: "COMIC RENTAL • 20 KYAT / DAY",
        bgHex: (0.16, 0.40, 0.58),
        borderHex: (0.95, 0.76, 0.24),
        textHex: (0.99, 0.96, 0.86),
        width: 1024,
        height: 256
    ),
    SignSpec(
        filename: "sign_chalkboard.png",
        title: "မင်္ဂလာပါ ကျောင်းသားများ",
        subtitle: "အနော်ရထာ • ကျန်စစ်သား • ဘုရင့်နောင် • အလောင်းဘုရား • ဗန္ဓုလ",
        bgHex: (0.10, 0.22, 0.16),
        borderHex: (0.86, 0.82, 0.68),
        textHex: (0.95, 0.94, 0.88),
        width: 1024,
        height: 384
    ),
    SignSpec(
        filename: "sign_monezay.png",
        title: "မုန့်ဈေးတန်း",
        subtitle: "MONT LET SAUNG • CANDIES • SNACKS",
        bgHex: (0.12, 0.42, 0.24),
        borderHex: (0.96, 0.78, 0.26),
        textHex: (0.99, 0.96, 0.86),
        width: 1024,
        height: 256
    ),
]

for s in signs {
    renderSign(s, outDir: outDir)
}
