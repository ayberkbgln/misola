import AVFoundation
import ExpoModulesCore
import onnxruntime_objc

/// Windows'taki misola/anlam.py ve misola/ses.py Algi ile aynı hesap.
public class MisolaOnnxModule: Module {
  private let anlamKilit = NSLock()
  private let vadKilit = NSLock()
  private static let ortam = Result {
    MisolaOlcumuKapat()
    return try ORTEnv(loggingLevel: .error)
  }
  private var anlam: ORTSession?
  private var anlamGirdi: Set<String> = []
  private var vad: ORTSession?
  private var hatlar = [Hat(), Hat()]
  private var gozcu: [NSObjectProtocol] = []

  public func definition() -> ModuleDefinition {
    Name("MisolaOnnx")
    Events("kesinti")

    // Arama gelince mikrofon susar ama expo-audio bunu haber vermez
    OnStartObserving("kesinti") {
      let m = NotificationCenter.default
      self.gozcu = [
        m.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: nil) { [weak self] b in
          let tur = b.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt
          if tur == AVAudioSession.InterruptionType.began.rawValue { self?.sendEvent("kesinti", ["neden": "arama"]) }
        },
        m.addObserver(forName: AVAudioSession.mediaServicesWereResetNotification, object: nil, queue: nil) { [weak self] _ in
          self?.sendEvent("kesinti", ["neden": "kesinti"])
        },
      ]
    }
    OnStopObserving("kesinti") { self.gozcuBirak() }
    OnDestroy { self.gozcuBirak() }

    AsyncFunction("anlamYukle") { (yol: String) in
      self.anlamKilit.lock()
      defer { self.anlamKilit.unlock() }
      guard self.anlam == nil else { return }
      let o = try self.oturum(yol, ip: 2)
      self.anlamGirdi = Set(try o.inputNames())
      self.anlam = o
    }

    AsyncFunction("anlamYon") { (kimlikler: [Int]) -> [Float] in
      self.anlamKilit.lock()
      defer { self.anlamKilit.unlock() }
      guard let o = self.anlam else { throw YuklenmediException("anlam") }
      let n = kimlikler.count
      let bicim: [NSNumber] = [1, NSNumber(value: n)]
      func deger(_ L: [Int64]) throws -> ORTValue {
        try ORTValue(tensorData: NSMutableData(data: L.withUnsafeBytes { Data($0) }), elementType: .int64, shape: bicim)
      }
      var girdi = [
        "input_ids": try deger(kimlikler.map(Int64.init)),
        "attention_mask": try deger([Int64](repeating: 1, count: n)),
        "token_type_ids": try deger([Int64](repeating: 0, count: n)),
      ]
      girdi = girdi.filter { self.anlamGirdi.contains($0.key) }
      let cikti = try o.run(withInputs: girdi, outputNames: ["last_hidden_state"], runOptions: nil)
      guard let d = cikti["last_hidden_state"] else { throw BicimException("anlam") }
      let ham = try d.tensorData() as Data
      guard ham.count == n * 384 * 4 else { throw BicimException("anlam") }
      var v = [Double](repeating: 0, count: 384)
      ham.withUnsafeBytes { (p: UnsafeRawBufferPointer) in
        let x = p.bindMemory(to: Float.self)
        for i in 0..<n { for j in 0..<384 { v[j] += Double(x[i * 384 + j]) } }
      }
      let boy = max(v.reduce(0) { $0 + $1 * $1 }.squareRoot(), .leastNonzeroMagnitude)
      return v.map { Float($0 / boy) }
    }

    AsyncFunction("anlamBirak") {
      self.anlamKilit.lock()
      defer { self.anlamKilit.unlock() }
      self.anlam = nil
    }

    AsyncFunction("vadYukle") { (yol: String) in
      self.vadKilit.lock()
      defer { self.vadKilit.unlock() }
      if self.vad == nil { self.vad = try self.oturum(yol, ip: 1) }
    }

    Function("vadSifirla") { (hat: Int) in
      self.vadKilit.lock()
      defer { self.vadKilit.unlock() }
      self.hatlar[hat] = Hat()
    }

    // 512 örnek, 32 ms. Bir çağrı bir milisaniyenin altında sürer, bu yüzden beklemesiz.
    Function("vadVer") { (hat: Int, p: Int16Array) -> Double in
      self.vadKilit.lock()
      defer { self.vadKilit.unlock() }
      let s = self.hatlar[hat]
      guard let o = self.vad else { throw YuklenmediException("vad") }
      guard p.length == 512 else { throw BicimException("vad") }
      var x = s.once
      x.reserveCapacity(576)
      for i in 0..<512 { x.append(Float(p[i]) / 32768) }
      func deger(_ L: [Float], _ bicim: [NSNumber]) throws -> ORTValue {
        try ORTValue(tensorData: NSMutableData(data: L.withUnsafeBytes { Data($0) }), elementType: .float, shape: bicim)
      }
      func oku(_ d: ORTValue?) throws -> [Float] {
        guard let d else { throw BicimException("vad") }
        let ham = try d.tensorData() as Data
        return ham.withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
      }
      let girdi = ["input": try deger(x, [1, 576]), "h": try deger(s.h, [1, 1, 128]), "c": try deger(s.c, [1, 1, 128])]
      let r = try o.run(withInputs: girdi, outputNames: ["speech_probs", "hn", "cn"], runOptions: nil)
      self.hatlar[hat] = Hat(h: try oku(r["hn"]), c: try oku(r["cn"]), once: Array(x.suffix(64)))
      return Double(try oku(r["speech_probs"]).first ?? 0)
    }

    Function("bellek") { Double(ProcessInfo.processInfo.physicalMemory) }

    // Klasör iCloud yedeğine girmez, telefon onu yer açmak için de silmez
    Function("yedekDisi") { (adres: URL) in
      var u = adres
      var d = URLResourceValues()
      d.isExcludedFromBackup = true
      try u.setResourceValues(d)
    }
  }

  private func oturum(_ yol: String, ip: Int32) throws -> ORTSession {
    let a = try ORTSessionOptions()
    try a.setIntraOpNumThreads(ip)
    try a.addConfigEntry(withKey: "session.intra_op.allow_spinning", value: "0")
    return try ORTSession(env: Self.ortam.get(), modelPath: yol, sessionOptions: a)
  }

  private func gozcuBirak() {
    gozcu.forEach(NotificationCenter.default.removeObserver)
    gozcu = []
  }
}

private struct Hat {
  var h = [Float](repeating: 0, count: 128)
  var c = [Float](repeating: 0, count: 128)
  var once = [Float](repeating: 0, count: 64)
}

final class YuklenmediException: GenericException<String> {
  override var reason: String { "Model yüklenmedi: \(param)" }
}

final class BicimException: GenericException<String> {
  override var reason: String { "Beklenmeyen biçim: \(param)" }
}
