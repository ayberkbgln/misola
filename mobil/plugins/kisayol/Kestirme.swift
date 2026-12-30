import AppIntents

/// Uygulama kurulunca Kestirmeler'de, Spotlight'ta, Siri'de ve Eylem Düğmesi'nde hazır durur.
/// Sözlerin beş dildeki karşılığı soz.js'te. Buradaki İngilizceler oradaki anahtarlardır.
struct Kestirmeler: AppShortcutsProvider {
  static var appShortcuts: [AppShortcut] {
    AppShortcut(
      intent: NotAl(),
      phrases: [
        "Take a note with \(.applicationName)",
        "\(.applicationName) take a note",
        "Make a note with \(.applicationName)",
        "\(.applicationName) listen",
        "\(.applicationName)",
      ],
      shortTitle: "Take a note",
      systemImageName: "waveform"
    )
  }

  static let shortcutTileColor: ShortcutTileColor = .teal
}
