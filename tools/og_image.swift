// Refait assets/og.png, l'image montrée quand on partage un lien du site, à partir de tools/og.html.
// À lancer depuis la racine du dépôt, sur un Mac :   swift tools/og_image.swift
// Puis relancer python3 build.py : l'adresse de l'image porte un numéro tiré de son contenu.
import AppKit
import WebKit

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let page = root.appendingPathComponent("tools/og.html")
let out = URL(fileURLWithPath: CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "assets/og.png", relativeTo: root).absoluteURL   // un autre fichier d'arrivée peut être donné, pour un essai
let W = 1200, H = 630, ZOOM: CGFloat = 2   // dessiné deux fois plus grand puis réduit : le texte est plus net

final class Shot: NSObject, WKNavigationDelegate {
  let web: WKWebView
  let window: NSWindow
  override init() {
    let frame = NSRect(x: 0, y: 0, width: CGFloat(W) * ZOOM, height: CGFloat(H) * ZOOM)
    web = WKWebView(frame: frame)
    web.pageZoom = ZOOM
    window = NSWindow(contentRect: frame, styleMask: [.borderless], backing: .buffered, defer: false)
    window.contentView = web
    super.init()
    web.navigationDelegate = self
    web.loadFileURL(page, allowingReadAccessTo: root)
  }
  func webView(_ w: WKWebView, didFinish n: WKNavigation!) { wait(0) }
  func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { fail("page non chargée : \(e.localizedDescription)") }
  func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { fail("page non chargée : \(e.localizedDescription)") }
  func fail(_ m: String) -> Never { FileHandle.standardError.write((m + "\n").data(using: .utf8)!); exit(1) }

  // on attend que le nom soit dessiné et que la photo soit chargée
  func wait(_ n: Int) {
    let js = "document.documentElement.getAttribute('data-ready') === '1' && Array.from(document.images).every(function (i) { return i.complete && i.naturalWidth > 0; })"
    web.evaluateJavaScript(js) { v, _ in
      if (v as? Bool) == true { DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { self.snap() } }
      else if n > 100 { self.fail("la page n'est pas prête (photo introuvable ?)") }
      else { DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { self.wait(n + 1) } }
    }
  }
  func snap() {
    let conf = WKSnapshotConfiguration()
    conf.afterScreenUpdates = true
    web.takeSnapshot(with: conf) { image, error in
      guard let image = image, let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else { self.fail("capture impossible : \(error?.localizedDescription ?? "?")") }
      let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
      ctx.interpolationQuality = .high
      ctx.draw(cg, in: CGRect(x: 0, y: 0, width: W, height: H))
      let png = out.pathExtension.lowercased() == "png"
      guard let dest = CGImageDestinationCreateWithURL(out as CFURL, (png ? "public.png" : "public.jpeg") as CFString, 1, nil) else { self.fail("écriture impossible : \(out.path)") }
      // PNG par défaut : couleurs exactes et fichier plus léger qu'un JPEG de même netteté ; en JPEG, qualité maximale
      CGImageDestinationAddImage(dest, ctx.makeImage()!, [kCGImageDestinationLossyCompressionQuality: 1.0] as CFDictionary)
      guard CGImageDestinationFinalize(dest) else { self.fail("écriture impossible : \(out.path)") }
      print("\(out.path) : \(W) × \(H), capture \(cg.width) × \(cg.height)")
      exit(0)
    }
  }
}

let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let shot = Shot()
app.run()
