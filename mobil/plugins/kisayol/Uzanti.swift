import AppIntents
import SwiftUI
import WidgetKit

@main
struct Uzanti: WidgetBundle {
  var body: some Widget {
    KilitDugmesi()
    if #available(iOS 18.0, *) { NotDenetimi() }
  }
}

/// Denetim Merkezi, kilit ekranının alt düğmeleri ve Eylem Düğmesi için.
@available(iOS 18.0, *)
struct NotDenetimi: ControlWidget {
  var body: some ControlWidgetConfiguration {
    StaticControlConfiguration(kind: "app.misola.denetim.not") {
      ControlWidgetButton(action: NotAl()) {
        Label("Take a note", systemImage: "waveform")
      }
    }
    .displayName("Take a note")
    .description("Opens Misola and starts listening.")
  }
}

/// Kilit ekranında saatin altındaki yuvarlak. iOS 18'den eski telefonlarda tek yol budur.
struct KilitDugmesi: Widget {
  var body: some WidgetConfiguration {
    StaticConfiguration(kind: "app.misola.kilit.not", provider: Sabit()) { _ in KilitCizimi() }
      .configurationDisplayName("Take a note")
      .description("Opens Misola and starts listening.")
      .supportedFamilies([.accessoryCircular])
  }
}

struct An: TimelineEntry {
  let date: Date
}

/// Görüntü hiç değişmez.
struct Sabit: TimelineProvider {
  func placeholder(in context: Context) -> An { An(date: .now) }
  func getSnapshot(in context: Context, completion: @escaping (An) -> Void) { completion(An(date: .now)) }
  func getTimeline(in context: Context, completion: @escaping (Timeline<An>) -> Void) { completion(Timeline(entries: [An(date: .now)], policy: .never)) }
}

struct KilitCizimi: View {
  var body: some View {
    ZStack {
      AccessoryWidgetBackground()
      Image(systemName: "waveform").font(.system(size: 26, weight: .medium))
    }
    .accessibilityLabel(Text("Take a note"))
    .widgetURL(URL(string: "misola://dinle"))
    .zeminsiz()
  }
}

private extension View {
  @ViewBuilder func zeminsiz() -> some View {
    if #available(iOS 17.0, *) { containerBackground(.clear, for: .widget) } else { self }
  }
}
