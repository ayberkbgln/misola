import AppIntents
import ExpoModulesCore
import UIKit

/// Kestirme, denetim ve Eylem Düğmesi "not al" isteğini buraya bırakır (plugins/kisayol/Eylem.swift).
/// Uygulama kapalıyken istek JavaScript'ten önce gelir, o yüzden alınana kadar burada bekler.
public enum Istek {
  static let geldi = Notification.Name("misola.istek")
  private static let kilit = NSLock()
  private static var bekliyor = false

  @MainActor public static func birak() {
    paylasimiKapat()
    kilit.withLock { bekliyor = true }
    NotificationCenter.default.post(name: geldi, object: nil)
  }

  static func al() -> Bool {
    kilit.withLock {
      defer { bekliyor = false }
      return bekliyor
    }
  }

  /// Açık kalmış paylaşım penceresi dinleme ekranını örterdi.
  @MainActor private static func paylasimiKapat() {
    for case let s as UIWindowScene in UIApplication.shared.connectedScenes {
      var v = s.keyWindow?.rootViewController
      while let u = v?.presentedViewController { v = u }
      guard let p = v as? UIActivityViewController else { continue }
      let bitti = p.completionWithItemsHandler
      p.completionWithItemsHandler = nil
      p.dismiss(animated: false)
      bitti?(nil, false, nil, nil)
    }
  }
}

public class MisolaKisayolModule: Module {
  private var gozcu: NSObjectProtocol?

  public func definition() -> ModuleDefinition {
    Name("MisolaKisayol")
    Events("istek")

    OnStartObserving("istek") {
      self.gozcu = NotificationCenter.default.addObserver(forName: Istek.geldi, object: nil, queue: nil) { [weak self] _ in self?.sendEvent("istek") }
    }
    OnStopObserving("istek") { self.birak() }
    OnDestroy { self.birak() }

    Function("al") { Istek.al() }

    View(KestirmeDugmesi.self) {
      Prop("ad") { (v: KestirmeDugmesi, ad: String) in v.dugme.accessibilityLabel = ad }      // düğme kendi adını ekran okuyucuya söylemiyor
    }
  }

  private func birak() {
    if let gozcu { NotificationCenter.default.removeObserver(gozcu) }
    gozcu = nil
  }
}

/// Apple'ın kendi düğmesi: Kestirmeler'de Misola'nın sayfasını açar.
final class KestirmeDugmesi: ExpoView {
  let dugme = ShortcutsUIButton(style: .darkOutline)

  required init(appContext: AppContext? = nil) {
    super.init(appContext: appContext)
    dugme.maximumContentSizeCategory = .extraLarge      // daha büyüğünde iki satıra çıkıp yerinden taşıyor
    addSubview(dugme)
  }

  override func layoutSubviews() {
    super.layoutSubviews()
    // Sola yaslı, kendi genişliğinde
    let en = min(bounds.width, dugme.sizeThatFits(bounds.size).width)
    dugme.frame = CGRect(x: 0, y: 0, width: en > 0 ? en : bounds.width, height: bounds.height)
  }
}
