import AppIntents
#if !MISOLA_UZANTI
internal import MisolaKisayol
#endif

/// "Not al": Misola'yı öne getirir, dinleme ekranı açılır ve dinleme başlar.
/// Hem uygulamanın hem uzantının üyesidir: denetim uygulamayı yalnız böyle açabilir. İş hep uygulamada yapılır.
struct NotAl: AppIntent {
  static let title: LocalizedStringResource = "Take a note"
  static let description: IntentDescription? = IntentDescription("Opens Misola and starts listening.")
  static let openAppWhenRun: Bool = true

  @available(iOS 26.0, *)
  static var supportedModes: IntentModes { .foreground(.immediate) }

  @MainActor
  func perform() async throws -> some IntentResult {
    #if !MISOLA_UZANTI
    Istek.birak()
    #endif
    return .result()
  }
}
