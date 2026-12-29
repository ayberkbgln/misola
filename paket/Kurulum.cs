// Misola'nın kurulum ve kaldırma programı. Windows'ta hazır gelen .NET ile derlenir, ek bir şey istemez.
// Uygulama bu exe'nin içindedir (Misola.paket, zip). Büyük modeller ve NVIDIA kitaplığı kurulurken resmî yerlerinden iner, SHA-256 ile denetlenir (indirilecek.txt).
// Kaldir.exe aynı koddan paketsiz derlenir, o adla açılınca kaldırır. Yalnız bu kullanıcıya kurulur, yönetici izni istemez.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;

[assembly: AssemblyTitle("Misola kurulumu")]
[assembly: AssemblyProduct("Misola")]
[assembly: TargetFramework(".NETFramework,Version=v4.8", FrameworkDisplayName = ".NET Framework 4.8")]

namespace Misola
{
    class Vazgecildi : Exception { }
    class Sorun : Exception { public Sorun(string m) : base(m) { } }

    /// İnecek bir dosya. Yeri @ ile başlayan, kurulan dosya değil içinden dosya alınacak arşivdir.
    class Parca
    {
        public string Yer, Ozet, Kosul, Adres; public long Boy;
        public bool Arsiv { get { return Yer[0] == '@'; } }
        public string Kap { get { return Adres[0] == '@' ? Adres.Split('!')[0] : null; } }      // içinden çıktığı arşiv
        public string Ic { get { return Adres.Substring(Adres.IndexOf('!') + 1); } }
    }

    static class Is
    {
        const string LISTE = "dosyalar.txt", EKSIK = "Kurulum dosyası eksik ya da yarım inmiş. Yeniden indir.", INEN = @"^[0-9a-f]{64}(\.yarim)?$";
        const long PAY = 300L << 20;
        public static readonly string Kendi = Process.GetCurrentProcess().MainModule.FileName;
        public static volatile bool Vazgec, Iniyor, Yerlesiyor;      // Yerlesiyor: klasörler yer değiştiriyor, artık vazgeçilmez
        public static double Oran;                                  // 0..1
        public static long Indi, Inecek, Kaplar;                    // bayt. Kaplar: kurulunca tuttuğu yer, 0 ise daha bakılmadı
        static volatile HttpWebRequest suren;

#if DENEME
        static readonly string Kok = Path.GetFullPath(Environment.GetEnvironmentVariable("MISOLA_DENEME"));
        static readonly string Anahtar = @"Software\MISOLA_DENEME\" + new DirectoryInfo(Kok).Name;
        static readonly string KALDIR = Anahtar + @"\Kaldir", ACILIS = Anahtar + @"\Run";
        public static readonly string Hedef = Path.Combine(Kok, "Hedef");
        static readonly string Veri = Path.Combine(Kok, "Veri"), Menu = Path.Combine(Kok, "Menu.lnk"), Masa = Path.Combine(Kok, "Masa.lnk");
#else
        const string KALDIR = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Misola", ACILIS = @"Software\Microsoft\Windows\CurrentVersion\Run";
        public static string Hedef = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Misola");
        static string Veri { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Misola"); } }
        static string Menu { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Misola.lnk"); } }
        static string Masa { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Misola.lnk"); } }
#endif
        public static string Uygulama { get { return Path.Combine(Hedef, "Misola.exe"); } }
        public static bool Kurulu { get { return File.Exists(Uygulama) && File.Exists(Path.Combine(Hedef, LISTE)); } }
        public static bool MasadaVar { get { return File.Exists(Masa); } }
        public static bool AcilistaVar { get { using (var k = Registry.CurrentUser.OpenSubKey(ACILIS)) return k != null && k.GetValue("Misola") != null; } }

        [StructLayout(LayoutKind.Sequential)] struct Bellek { public uint boy, yuk; public ulong top, bos, ptop, pbos, stop, sbos, ek; }
        [DllImport("kernel32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern bool GlobalMemoryStatusEx(ref Bellek b);
        [DllImport("kernel32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern uint SetThreadExecutionState(uint f);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern bool CreateHardLink(string yeni, string var, IntPtr g);
        // Yalnız System32'den: kurulum dosyasının yanına, İndirilenler'e konmuş bir nvcuda.dll çalışmasın.
        [DllImport("nvcuda.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern int cuInit(uint f);
        [DllImport("nvcuda.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern int cuDeviceGetCount(out int n);

        static bool Kart()
        {
#if DENEME
            return Environment.GetEnvironmentVariable("MISOLA_KART") == "1";
#else
            try { int n; return cuInit(0) == 0 && cuDeviceGetCount(out n) == 0 && n > 0; } catch (Exception) { return false; }
#endif
        }

        /// misola/yazi.py ile aynı sınır: orada büyük modele geçen bilgisayarda büyük model de bulunsun.
        static bool Guclu()
        {
#if DENEME
            return Environment.GetEnvironmentVariable("MISOLA_GUCLU") == "1";
#else
            var b = new Bellek(); b.boy = (uint)Marshal.SizeOf(b);
            return GlobalMemoryStatusEx(ref b) && b.top / 1073741824.0 >= 15 && Environment.ProcessorCount >= 8;
#endif
        }

        static Stream Kaynak(string ad)
        {
            var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(ad);
            if (s == null) throw new Sorun(EKSIK);
            return s;
        }

        /// Bu bilgisayara gereken dosyalar.
        static List<Parca> Parcalar()
        {
            bool kart = Kart(), buyuk = kart || Guclu(); var L = new List<Parca>();
            using (var r = new StreamReader(Kaynak("indirilecek.txt"), Encoding.UTF8))
                for (string s; (s = r.ReadLine()) != null; )
                {
                    if (s.Length == 0) continue;
                    var q = s.Split('\t');
                    var p = new Parca { Yer = q[0], Boy = long.Parse(q[1], CultureInfo.InvariantCulture), Ozet = q[2], Kosul = q[3], Adres = q[4] };
                    if (!Regex.IsMatch(p.Ozet, "^[0-9a-f]{64}$") || p.Boy <= 0) throw new Sorun(EKSIK);
                    if (!p.Arsiv) Yol(Hedef, p.Yer);
                    if (p.Kosul == "hep" || p.Kosul == "kart" && kart || p.Kosul == "buyuk" && buyuk) L.Add(p);
                    else if (p.Kosul != "kart" && p.Kosul != "buyuk") throw new Sorun(EKSIK);
                }
            return L;
        }

        static bool Boyu(string yol, long boy) { var f = new FileInfo(yol); return f.Exists && f.Length == boy; }

        static string OzetAl(string yol)
        {
            using (var oz = new SHA256CryptoServiceProvider())
            using (var f = new FileStream(yol, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete, 1 << 20))
            {
                var b = new byte[1 << 20];
                for (int n; (n = f.Read(b, 0, b.Length)) > 0; ) { if (Vazgec) throw new Vazgecildi(); oz.TransformBlock(b, 0, n, null, 0); }
                oz.TransformFinalBlock(b, 0, 0);
                return BitConverter.ToString(oz.Hash).Replace("-", "").ToLowerInvariant();
            }
        }

        static bool Izinli(Uri u)
        {
#if DENEME
            if (u.Scheme == "http" && u.Host == "127.0.0.1") return true;
#endif
            return u.Scheme == "https";
        }

        /// Pencerenin ilk satırı için. Eski kurulumda duran dosya bir daha inmez; burada yalnız boyuna bakılır, özeti kurarken denetlenir.
        public static void Bak()
        {
            long top; using (var z = new ZipArchive(Kaynak("Misola.paket"), ZipArchiveMode.Read)) top = z.Entries.Sum(q => q.Length);
            var L = Parcalar();
            var yok = L.Where(q => !q.Arsiv && !Boyu(Yol(Hedef, q.Yer), q.Boy)).ToList();
            Inecek = yok.Where(q => q.Kap == null).Sum(q => q.Boy) + L.Where(q => q.Arsiv && yok.Any(w => w.Kap == q.Yer)).Sum(q => q.Boy);
            Kaplar = top + L.Where(q => !q.Arsiv).Sum(q => q.Boy);
        }

        public static void Dur()
        {
            Vazgec = true;
            var r = suren; if (r != null) try { r.Abort(); } catch (Exception) { }       // cevap bekleyen indirme de hemen kesilsin
        }

        /// Yönlendirmeyi kendisi izler: her adım istek gitmeden denetlenir, şifresiz adrese hiç bağlanılmaz.
        static HttpWebResponse Iste(Uri u, long bas)
        {
            for (int i = 0; i < 9; i++)
            {
                if (!Izinli(u)) throw new Sorun("İndirme adresi güvenli değil.");
                var r = (HttpWebRequest)WebRequest.Create(u); suren = r;
                r.UserAgent = "Misola-Kurulum"; r.Timeout = r.ReadWriteTimeout = 30000; r.AllowAutoRedirect = false;
                if (r.Proxy != null) r.Proxy.Credentials = CredentialCache.DefaultCredentials;      // iş yerindeki vekil sunucu
                if (bas > 0) r.AddRange(bas);
                var c = (HttpWebResponse)r.GetResponse(); int k = (int)c.StatusCode; string yer = c.Headers["Location"];
                if (k != 301 && k != 302 && k != 303 && k != 307 && k != 308) return c;
                c.Close();
                if (string.IsNullOrEmpty(yer) || !Uri.TryCreate(u, yer, out u)) throw new IOException("Location");
            }
            throw new IOException("Location");
        }

        static void Bekle(int ms) { for (int i = 0; i < ms; i += 100) { if (Vazgec) throw new Vazgecildi(); Thread.Sleep(100); } }

        /// Bir dosyayı indirir, yarım kalanı sürdürür. Dönen: özeti tutan dosya.
        static string Indir(Parca p, string dizin)
        {
            string tam = Path.Combine(dizin, p.Ozet), yarim = tam + ".yarim"; bool bastan = false; int bos = 0; long onceki = Indi, enIleri = File.Exists(yarim) ? new FileInfo(yarim).Length : 0;
            if (Boyu(tam, p.Boy) && OzetAl(tam) == p.Ozet) { Indi = onceki + p.Boy; return tam; }
            if (File.Exists(tam)) Dene(() => File.Delete(tam));
            var b = new byte[1 << 17];
            for (;;)
            {
                if (Vazgec) throw new Vazgecildi();
                long var_ = File.Exists(yarim) ? new FileInfo(yarim).Length : 0;
                if (var_ >= p.Boy)
                {
                    if (var_ == p.Boy && OzetAl(yarim) == p.Ozet) { Dene(() => File.Move(yarim, tam)); Indi = onceki + p.Boy; return tam; }
                    Dene(() => File.Delete(yarim)); Indi = onceki;
                    if (bastan) throw new Sorun("İnen dosya beklenenle aynı değil. Kurulum yarıda kesildi, biraz sonra yeniden dene.");
                    bastan = true; enIleri = 0; continue;
                }
                Indi = onceki + var_;
                bool kalici = false; string neden = "";
                try
                {
                    using (var c = Iste(new Uri(p.Adres), var_))
                    {
                        if (var_ > 0 && !(c.StatusCode == HttpStatusCode.PartialContent && (c.Headers["Content-Range"] ?? "").StartsWith("bytes " + var_.ToString(CultureInfo.InvariantCulture) + "-")))
                            if (c.StatusCode == HttpStatusCode.OK) { var_ = 0; Indi = onceki; } else throw new IOException("Range");
                        using (var i = c.GetResponseStream())
                        using (var o = Ac(yarim, var_ > 0))
                            for (int n; var_ <= p.Boy && (n = i.Read(b, 0, b.Length)) > 0; )
                            {
                                if (Vazgec) throw new Vazgecildi();
                                try { o.Write(b, 0, n); } catch (IOException e) { throw new Sorun("Dosya yazılamadı. " + e.Message); }
                                var_ += n; Indi = onceki + Math.Min(var_, p.Boy);
                            }
                    }
                }
                catch (WebException e)
                {
                    var c = e.Response as HttpWebResponse; int k = c == null ? 0 : (int)c.StatusCode; neden = k > 0 ? k.ToString(CultureInfo.InvariantCulture) : e.Status.ToString();
                    if (c != null) c.Close();
                    if (k == 416) Dene(() => File.Delete(yarim));        // elimizdeki parça sunucudakine uymuyor
                    kalici = k >= 400 && k < 500 && k != 408 && k != 416 && k != 429;
                }
                catch (IOException e) { neden = e.GetType().Name; }
                finally { suren = null; }
                if (Vazgec) throw new Vazgecildi();
                if (neden == "407") throw new Sorun("İnternete çıkan vekil sunucu giriş istiyor. Başka bir ağdan dene.");
                if (kalici) throw new Sorun("İndirilecek dosya yerinde bulunamadı (" + neden + "). Misola'nın GitHub sayfasında yeni bir kurulum dosyası olabilir.");
                if (var_ >= p.Boy) continue;
                bos = var_ > enIleri ? 0 : bos + 1; enIleri = Math.Max(enIleri, var_);      // hep aynı yerde kopan sunucuyla sonsuza dek uğraşmasın
                if (bos > (Indi > 0 ? 5 : 2)) throw new Sorun("İnternete ulaşılamadı (" + neden + "). İnen kısım duruyor, yeniden denersen kaldığı yerden sürer.");
                Bekle(bos == 0 ? 500 : 1000 << Math.Min(3, bos - 1));
            }
        }

        static FileStream Ac(string yol, bool ekle)
        {
            try { return new FileStream(yol, ekle ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.Read, 1 << 20); }
            catch (IOException e) { throw new Sorun("Dosya yazılamadı. " + e.Message); }
        }

        /// Arşivden tek dosya. Yarım kalırsa adı değişmez, sonraki sefer baştan çıkar.
        static void Cikar(string arsiv, Parca p, string tam)
        {
            using (var z = ZipFile_(arsiv))
            {
                var g = z.GetEntry(p.Ic); if (g == null || g.Length != p.Boy) throw new Sorun(EKSIK);
                using (var i = g.Open()) using (var o = Ac(tam + ".yarim", false)) Akit(i, o, null);
            }
            if (OzetAl(tam + ".yarim") != p.Ozet) throw new Sorun("İnen dosya beklenenle aynı değil. Kurulum yarıda kesildi, biraz sonra yeniden dene.");
            if (File.Exists(tam)) Dene(() => File.Delete(tam));
            Dene(() => File.Move(tam + ".yarim", tam));
        }

        static ZipArchive ZipFile_(string yol) { return new ZipArchive(new FileStream(yol, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20), ZipArchiveMode.Read); }

        static void Akit(Stream i, Stream o, Action<byte[], int> gor)
        {
            var b = new byte[1 << 20];
            for (int n; (n = i.Read(b, 0, b.Length)) > 0; )
            {
                if (Vazgec) throw new Vazgecildi();
                try { o.Write(b, 0, n); } catch (IOException e) { throw new Sorun("Dosya yazılamadı. " + e.Message); }
                if (gor != null) gor(b, n);
            }
        }

        static string Yol(string kok, string ad)
        {
            var y = Path.GetFullPath(Path.Combine(kok, ad.Replace('/', '\\')));
            if (!y.StartsWith(kok + "\\", StringComparison.OrdinalIgnoreCase)) throw new Sorun("Kurulum dosyası bozuk.");
            return y;
        }

        /// Bir iki saniye süren virüs taramaları yüzünden hemen vazgeçmez.
        static void Dene(Action f)
        {
            for (int i = 0; ; i++)
                try { f(); return; }
                catch (Exception e) { if (i > 24 || !(e is IOException || e is UnauthorizedAccessException)) throw; Thread.Sleep(250); }
        }

        public static void Kur(bool acilis, bool masa)
        {
            SetThreadExecutionState(0x80000001);                    // uzun indirmede bilgisayar uyumasın
            try { Kur_(acilis, masa); }
            catch (Vazgecildi) { try { Temizle(Hedef + ".inen", INEN); } catch (Exception) { } throw; }      // vazgeçince geride dosya kalmaz; kopan bağlantıda kalır
            finally { Iniyor = false; SetThreadExecutionState(0x80000000); }
        }

        static void Kur_(bool acilis, bool masa)
        {
            string yeni = Hedef + ".yeni", eski = Hedef + ".eski", inen = Hedef + ".inen";
            Iniyor = Yerlesiyor = false; Oran = 0; Indi = Inecek = 0;
            if (Directory.Exists(Hedef) && !File.Exists(Path.Combine(Hedef, LISTE)) && Directory.EnumerateFileSystemEntries(Hedef).Any())
                throw new Sorun("Bu klasörde başka dosyalar var:\n" + Hedef);
            foreach (var y in new[] { yeni, eski, eski + ".misola", inen })
                if (Directory.Exists(y) && File.GetAttributes(y).HasFlag(FileAttributes.ReparsePoint)) throw new Sorun("Bu klasör başka bir yere bağlı, onu kaldırıp yeniden dene:\n" + y);
            if (Directory.Exists(eski) && !Bizim(eski)) eski += ".misola";
            if (!Directory.Exists(Hedef) && Bizim(eski)) Dene(() => Directory.Move(eski, Hedef));      // önceki kurulum yer değiştirirken kesilmiş
            Sil(yeni); if (Bizim(eski)) { Sil(eski); Topla(eski); }
            if (Directory.Exists(eski)) throw new Sorun("Bu klasörde başka dosyalar var:\n" + eski);
            if (Directory.Exists(yeni)) yeni += "-" + Guid.NewGuid().ToString("N").Substring(0, 8);      // bizim olmayan bir klasör, dokunma
            string surum; long toplam;
            try
            {
                using (var z = new ZipArchive(Kaynak("Misola.paket"), ZipArchiveMode.Read))
                {
                    var g0 = z.GetEntry(LISTE); if (g0 == null) throw new Sorun(EKSIK);
                    string liste; using (var r = new StreamReader(g0.Open(), Encoding.UTF8)) liste = r.ReadToEnd();
                    var L = liste.Split(new[] { '\n' }, StringSplitOptions.RemoveEmptyEntries).Select(q => q.TrimEnd('\r').Split('\t')).ToList();
                    surum = L[0][0]; long paket = long.Parse(L[0][1], CultureInfo.InvariantCulture);
                    var exe = z.GetEntry("Misola.exe");
                    if (!L.Skip(1).Any(q => q[0] == "Misola.exe") || exe == null || exe.Length == 0) throw new Sorun(EKSIK);
                    Directory.CreateDirectory(Path.GetDirectoryName(Hedef));

                    // Eski kurulumda özeti tutan dosya bir daha inmez, yeni klasöre bağlanır.
                    var P = Parcalar(); var dosya = P.Where(q => !q.Arsiv).ToList(); var var_ = new HashSet<Parca>();
                    foreach (var p in dosya) { string y = Yol(Hedef, p.Yer); if (Boyu(y, p.Boy) && OzetAl(y) == p.Ozet) var_.Add(p); }
                    var yok = dosya.Where(q => !var_.Contains(q)).ToList();
                    var cikan = yok.Where(q => q.Kap != null && !(Boyu(Path.Combine(inen, q.Ozet), q.Boy) && OzetAl(Path.Combine(inen, q.Ozet)) == q.Ozet)).ToList();
                    var agdan = P.Where(q => q.Arsiv && cikan.Any(w => w.Kap == q.Yer)).Concat(yok.Where(q => q.Kap == null)).ToList();
                    if (cikan.Any(q => !agdan.Any(w => w.Yer == q.Kap))) throw new Sorun(EKSIK);
                    toplam = paket + dosya.Sum(q => q.Boy); Inecek = agdan.Sum(q => q.Boy);
                    // Arşiv açılınca silinir, ondan sonra ötekiler iner: iki aşamadan hangisi büyükse o kadar yer gerekir.
                    var surucu = new DriveInfo(Path.GetPathRoot(Hedef)); long kopya = surucu.DriveFormat == "NTFS" ? 0 : var_.Sum(q => q.Boy);
                    Func<Parca, long> kalan = q => q.Boy - new[] { "", ".yarim" }.Select(w => new FileInfo(Path.Combine(inen, q.Ozet + w))).Where(w => w.Exists).Select(w => Math.Min(w.Length, q.Boy)).DefaultIfEmpty(0).Max();
                    long gerek = PAY + cikan.Sum(q => q.Boy) + Math.Max(agdan.Where(q => q.Arsiv).Sum(kalan), paket + kopya + agdan.Sum(q => q.Arsiv ? kalan(q) - q.Boy : kalan(q))), bos = surucu.AvailableFreeSpace;
                    if (bos < gerek) throw new Sorun(string.Format("Diskte yer yok. {0:0.0} GB boş yer gerekiyor, {1:0.0} GB var.", gerek / 1073741824.0, bos / 1073741824.0));

                    double pay = Inecek > 0 ? .88 : 0;               // telin indirmeye ayrılan kısmı
                    if (yok.Count > 0) Directory.CreateDirectory(inen);
                    Iniyor = Inecek > 0;
                    using (var saat = new Timer(q => { if (Iniyor && Inecek > 0) Oran = pay * Indi / Inecek; }, null, 0, 40))
                        foreach (var a in agdan)
                        {
                            string y = Indir(a, inen);
                            if (!a.Arsiv) continue;
                            foreach (var p in cikan.Where(q => q.Kap == a.Yer)) Cikar(y, p, Path.Combine(inen, p.Ozet));
                            Dene(() => File.Delete(y));
                        }
                    Iniyor = false; Oran = pay;

                    Directory.CreateDirectory(yeni);
                    File.WriteAllText(Path.Combine(yeni, LISTE), string.Join("\n", new[] { surum + "\t" + toplam.ToString(CultureInfo.InvariantCulture) }
                        .Concat(L.Skip(1).Select(q => string.Join("\t", q))).Concat(dosya.Select(q => q.Yer + "\t" + q.Boy.ToString(CultureInfo.InvariantCulture) + "\t" + q.Ozet))) + "\n", new UTF8Encoding(false));      // yarım kalırsa ne silineceği belli olsun
                    long is_ = 0;
                    foreach (var q in L.Skip(1))
                    {
                        string h = Yol(yeni, q[0]);
                        Directory.CreateDirectory(Path.GetDirectoryName(h));
                        var g = z.GetEntry(q[0]);
                        if (g == null) throw new Sorun(EKSIK);
                        using (var oz = new SHA256CryptoServiceProvider())
                        {
                            using (var i = g.Open()) using (var o = Ac(h, false))
                                Akit(i, o, (b, n) => { oz.TransformBlock(b, 0, n, null, 0); is_ += n; Oran = pay + (.98 - pay) * is_ / paket; });
                            oz.TransformFinalBlock(new byte[0], 0, 0);
                            if (BitConverter.ToString(oz.Hash).Replace("-", "").ToLowerInvariant() != q[2]) throw new Sorun(EKSIK);
                        }
                    }
                    foreach (var p in dosya)
                    {
                        string h = Yol(yeni, p.Yer), k = var_.Contains(p) ? Yol(Hedef, p.Yer) : Path.Combine(inen, p.Ozet);
                        Directory.CreateDirectory(Path.GetDirectoryName(h));
                        if (!var_.Contains(p)) Dene(() => File.Move(k, h));
                        else if (!CreateHardLink(h, k, IntPtr.Zero)) File.Copy(k, h);       // aynı dosya diskte iki kez yer tutmasın
                    }
                }
                if (Vazgec) throw new Vazgecildi();
                Kapat();
                Yerlesiyor = true;                                  // düğme önce kaybolsun, sonra son kez bakılsın
                if (Vazgec) throw new Vazgecildi();
                if (Directory.Exists(Hedef)) Dene(() => Directory.Move(Hedef, eski));
                try { Dene(() => Directory.Move(yeni, Hedef)); }
                catch { if (Directory.Exists(eski)) Dene(() => Directory.Move(eski, Hedef)); throw; }
            }
            catch (InvalidDataException) { Sil(yeni); throw new Sorun(EKSIK); }      // yarım zip
            catch { try { Sil(yeni); } catch (IOException) { } throw; }
            try { Sil(eski); Topla(eski); } catch (Exception) { }   // eski sürümden kalan dosya sonraki kurulumda silinir
            try { Temizle(inen, INEN); } catch (Exception) { }
            Kaydet(surum, toplam);                                  // önce bu: aşağıdaki bir şey takılsa da kaldırılabilsin
            if (!Kisayol.Dene(Menu, Uygulama, Hedef)) masa = true;  // menü kapalıysa uygulama masaüstünden bulunsun
            if (masa) Kisayol.Dene(Masa, Uygulama, Hedef); else try { File.Delete(Masa); } catch (Exception) { }
            using (var k = Registry.CurrentUser.CreateSubKey(ACILIS))
                if (acilis) k.SetValue("Misola", "\"" + Uygulama + "\" --arka"); else k.DeleteValue("Misola", false);
            Oran = 1;
        }

        static void Kaydet(string surum, long toplam)
        {
            using (var k = Registry.CurrentUser.CreateSubKey(KALDIR))
            {
                string kal = "\"" + Path.Combine(Hedef, "Kaldir.exe") + "\"";
                k.SetValue("DisplayName", "Misola"); k.SetValue("DisplayVersion", surum); k.SetValue("DisplayIcon", Uygulama); k.SetValue("Publisher", "Misola");
                k.SetValue("InstallLocation", Hedef); k.SetValue("InstallDate", DateTime.Now.ToString("yyyyMMdd", CultureInfo.InvariantCulture));
                k.SetValue("UninstallString", kal); k.SetValue("QuietUninstallString", kal + " /sessiz");
                k.SetValue("EstimatedSize", (int)(toplam >> 10), RegistryValueKind.DWord); k.SetValue("NoModify", 1, RegistryValueKind.DWord); k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }
        }

        static List<Process> Acik()
        {
            return Process.GetProcessesByName("Misola").Where(p =>
            {
                try { return string.Equals(p.MainModule.FileName, Uygulama, StringComparison.OrdinalIgnoreCase); }
                catch (Exception) { return false; }
            }).ToList();
        }

        /// Yazının bitmesini bekler, süren kaydı kesmez.
        static void Kapat()
        {
            if (Acik().Count == 0) return;
            var saat = Stopwatch.StartNew(); long son = 0; Process p = null;
            try
            {
                while (saat.ElapsedMilliseconds < 45000 && Acik().Count > 0)
                {
                    if (Vazgec) throw new Vazgecildi();
                    // Not söylenirken uygulama kapanmaz, bitince yeniden sorulsun. Önceki soru bitmeden yenisi açılmaz: o da Misola.exe, yavaş bilgisayarda hiç bitmemiş görünürdü.
                    if (p == null || p.HasExited && saat.ElapsedMilliseconds - son > 3000)
                    { son = saat.ElapsedMilliseconds; try { p = Process.Start(new ProcessStartInfo(Uygulama, "--kapat") { UseShellExecute = false }); } catch (Exception) { } }
                    Thread.Sleep(250);
                }
            }
            finally { try { if (p != null && !p.HasExited) p.Kill(); } catch (Exception) { } }      // vazgeçilince geç kalan soru uygulamayı kapatmasın
            if (Acik().Count > 0) throw new Sorun("Misola kapanamadı. Saatin yanındaki simgesinden Çık de, sonra yeniden dene.");
        }

        /// Adı uyan ama bizim koymadığımız klasöre dokunulmaz.
        static bool Bizim(string kok)
        {
            string l = Path.Combine(kok, LISTE); if (!File.Exists(l)) return false;
            var ad = File.ReadAllLines(l, Encoding.UTF8).Skip(1).Select(q => q.Split('\t')).Where(q => q.Length == 3).Select(q => q[0]).ToList();
            return ad.Contains("Misola.exe") && ad.Contains("Kaldir.exe");
        }

        /// Klasörün kendisi ve alt klasörleri. Başka yere bağlanan klasörün (junction) içine girmez: oradaki dosyalar bizim değil.
        static List<string> Klasorler(string kok)
        {
            var L = new List<string> { kok };
            for (int i = 0; i < L.Count; i++) L.AddRange(Directory.GetDirectories(L[i]).Where(q => (File.GetAttributes(q) & FileAttributes.ReparsePoint) == 0));
            return L;
        }

        /// Yalnız kurulumun koyduğu dosyaları siler. Listede olmayan dosya ve onun klasörü kalır.
        static void Sil(string kok)
        {
            if (!Bizim(kok)) return;
            string l = Path.Combine(kok, LISTE);
            var K = Klasorler(kok); var bizim = new HashSet<string>(K, StringComparer.OrdinalIgnoreCase);
            // Kaldırıcı en son: arada elektrik giderse yeniden başlatılabilsin.
            foreach (var y in File.ReadAllLines(l, Encoding.UTF8).Skip(1).Where(q => q.Length > 0).Select(q => Yol(kok, q.Split('\t')[0])).OrderBy(q => Path.GetFileName(q) == "Kaldir.exe"))
                if (bizim.Contains(Path.GetDirectoryName(y)) && File.Exists(y)) { string q = y; Dene(() => File.Delete(q)); }
            Dene(() => File.Delete(l));
            foreach (var d in K.OrderByDescending(q => q.Length))
                try { if (!Directory.EnumerateFileSystemEntries(d).Any()) Directory.Delete(d); } catch (IOException) { }
        }

        /// Kurulum klasörüne sonradan konmuş dosyaları yeni sürümün yanına taşır.
        static void Topla(string eski)
        {
            if (!Directory.Exists(eski)) return;
            var K = Klasorler(eski);
            foreach (var y in K.SelectMany(q => Directory.GetFiles(q)))
            {
                string h = Yol(Hedef, y.Substring(eski.Length + 1));
                if (File.Exists(h)) h += "." + DateTime.Now.Ticks;
                Directory.CreateDirectory(Path.GetDirectoryName(h)); File.Move(y, h);
            }
            foreach (var d in K.OrderByDescending(q => q.Length)) try { if (!Directory.EnumerateFileSystemEntries(d).Any()) Directory.Delete(d); } catch (IOException) { }
        }

        static bool Paylasim(string yol)
        {
            // aktar.metin tek notta tarihi başlığa, çok notta ilk maddeye yazar.
            const string tarih = @"[0-9]{1,2} (Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık) [0-9]{4} [0-9]{2}\.[0-9]{2}";
            using (var r = File.OpenText(yol))
            {
                string bas = r.ReadLine();
                if (bas == null || r.ReadLine() != "") return false;
                return Regex.IsMatch(bas, "^.+, " + tarih + "$") ||
                    (bas.StartsWith("## ") && Regex.IsMatch(r.ReadLine() ?? "", "^- " + tarih + ": "));
            }
        }

        static void Temizle(string d, string desen, Func<string, bool> tani = null)
        {
            if (!Directory.Exists(d) || File.GetAttributes(d).HasFlag(FileAttributes.ReparsePoint)) return;
            foreach (var y in Directory.GetFiles(d))
                if (Regex.IsMatch(Path.GetFileName(y), desen) && !File.GetAttributes(y).HasFlag(FileAttributes.ReparsePoint)
                    && (tani == null || tani(y)))
                    Dene(() => File.Delete(y));
            if (!Directory.EnumerateFileSystemEntries(d).Any()) Directory.Delete(d);
        }

        /// Çöpteki notlar ve eşitleme anahtarı burada kalır: biri yazının, öteki kasanın tek kopyası olabilir.
        static void VeriyiSil()
        {
            if (!Directory.Exists(Veri) || File.GetAttributes(Veri).HasFlag(FileAttributes.ReparsePoint)) return;
            const string kimlik = @"^[0-9a-f]{16,32}\.";
            Temizle(Path.Combine(Veri, "ses"), kimlik + "(opus|tmp)$");
            Temizle(Path.Combine(Veri, "kayit"), kimlik + "(pcm|adli|sor)$");
            Temizle(Path.Combine(Veri, "cop"), "$^");               // yalnız boşsa klasörü
            Temizle(Path.Combine(Veri, "paylas"), @"^.+\.md$", Paylasim);
            Temizle(Veri, @"^(ayar\.json|(misola|anlam)\.db(-wal|-shm)?|nota\.wav|misola\.log|misola-.+\.lock)$");
        }

        public static void Kaldir(bool veriyi)
        {
            Oran = 0; Kapat(); Oran = .3; Sil(Hedef); Oran = .8;
            foreach (var y in new[] { Menu, Masa }) try { File.Delete(y); } catch (Exception) { }      // biri kilitliyse ötekiler yine silinsin
            using (var k = Registry.CurrentUser.CreateSubKey(ACILIS)) k.DeleteValue("Misola", false);
            Registry.CurrentUser.DeleteSubKeyTree(KALDIR, false);
            Temizle(Hedef + ".inen", INEN);
            if (veriyi) VeriyiSil();
            Oran = 1;
        }

        /// Kaldırıcı kendi klasörünü silebilsin diye geçici klasörden çalışır.
        public static int Tasin(string[] a)                     // beklemez: açık kalan exe silinemez
        {
            string g = Path.Combine(Path.GetTempPath(), "Misola-kaldir-" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".exe");
            File.Copy(Kendi, g);
            Process.Start(new ProcessStartInfo(g, "/kaldir \"/hedef:" + Path.GetDirectoryName(Kendi) + "\" " + string.Join(" ", a)) { UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
            return 0;
        }

        public static void KendiniSil()
        {
#if !DENEME
            Process.Start(new ProcessStartInfo("cmd.exe", "/c ping -n 3 127.0.0.1 >nul & del /q \"" + Kendi + "\"") { UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = Path.GetTempPath() });
#endif
        }
    }

    static class Kisayol
    {
        [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class Baglanti { }
        [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
        interface IShellLinkW
        {
            void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int n, IntPtr d, int b);
            void GetIDList(out IntPtr p); void SetIDList(IntPtr p);
            void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int n); void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
            void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int n); void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
            void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int n); void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
            void GetHotkey(out short k); void SetHotkey(short k); void GetShowCmd(out int k); void SetShowCmd(int k);
            void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int n, out int i); void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
            void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, int r); void Resolve(IntPtr h, int b); void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
        }
        public static void Yaz(string yer, string exe, string klasor)
        {
            var k = (IShellLinkW)new Baglanti();
            k.SetPath(exe); k.SetWorkingDirectory(klasor); k.SetIconLocation(exe, 0); k.SetDescription("Misola");
            ((System.Runtime.InteropServices.ComTypes.IPersistFile)k).Save(yer, true);
        }

        public static bool Dene(string yer, string exe, string klasor) { try { Yaz(yer, exe, klasor); return true; } catch (Exception) { return false; } }
    }

    enum Hal { Bas, Calis, Bitti, Hata }

    class Ekran : FrameworkElement
    {
        const double EN = 640, BOY = 408, K = 46, TEL = 186;
        static readonly Color Zemin = R("#08090D"), Yazi = R("#ECEEF3"), Ikinci = R("#AEB4BF"), Cizgi = R("#2A2E37"), Belirsiz = R("#A9C8FF"), Uc = R("#E4F5FF"), Yesil = R("#7CE0B8");
        readonly Dictionary<string, KeyValuePair<Geometry, double>> yazi = new Dictionary<string, KeyValuePair<Geometry, double>>();
        readonly List<KeyValuePair<Rect, Action>> bolge = new List<KeyValuePair<Rect, Action>>();
        readonly Stopwatch saat = Stopwatch.StartNew();
        readonly bool kaldir, sakin = !SystemParameters.ClientAreaAnimation;
        readonly double[] gur = new double[97]; int odak = -1;
        public Hal hal; public string hata = ""; public bool guncel; public bool[] sec;
        double halAn, sonKare, gorunen; Point fare = new Point(-1, -1); public Action birinci, basla = delegate { }, bitir = delegate { };

        static Color R(string h) { return (Color)ColorConverter.ConvertFromString(h); }
        static Brush F(Color c, double o) { var b = new SolidColorBrush(Color.FromArgb((byte)Math.Round(255 * Math.Max(0, Math.Min(1, o))), c.R, c.G, c.B)); b.Freeze(); return b; }
        static double Gec(double a, double b, double x) { x = Math.Max(0, Math.Min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
        static Color Karis(Color a, Color b, double t) { return Color.FromRgb((byte)(a.R + (b.R - a.R) * t), (byte)(a.G + (b.G - a.G) * t), (byte)(a.B + (b.B - a.B) * t)); }

        public Ekran(bool kaldir)
        {
            this.kaldir = kaldir; Width = EN; Height = BOY; guncel = !kaldir && Is.Kurulu;
            sec = kaldir ? new[] { false } : guncel ? new[] { Is.AcilistaVar, Is.MasadaVar } : new[] { true, true };
            using (var r = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("yazi.txt"), Encoding.UTF8))
                for (string s; (s = r.ReadLine()) != null; )
                {
                    var q = s.Split('\t'); var g = Geometry.Parse(q[2]); g.Freeze();
                    yazi[q[0]] = new KeyValuePair<Geometry, double>(g, double.Parse(q[1], CultureInfo.InvariantCulture));
                }
            // Adın üç notası: mi, sol, la. Tel onların gerçek gürlüğünü çizer.
            for (int j = 0; j < gur.Length; j++)
            {
                double t = -.02 + .36 * j / (gur.Length - 1), e = 0;
                for (int k = 0; k < 3; k++) { double q = t - k * .075; if (q > -.018) e = Math.Max(e, Math.Exp(-Math.Max(0, q) * 17) * Gec(-.018, .012, q)); }
                gur[j] = e;
            }
        }

        public void Gec(Hal h) { hal = h; halAn = saat.Elapsed.TotalSeconds; if (h == Hal.Calis) gorunen = 0; Kare(true); }

        /// Klavye: Sekme ya da oklar seçeneklerde gezer, boşluk değiştirir. Enter büyük düğmeye basar.
        public bool Tus(Key k, bool geri)
        {
            if (hal != Hal.Bas) return false;
            int n = sec.Length + 1;
            if (k == Key.Up || k == Key.Tab && geri) odak = (odak + n) % n - 1;
            else if (k == Key.Down || k == Key.Tab) odak = (odak + 2) % n - 1;
            else if (k == Key.Space && odak >= 0) sec[odak] = !sec[odak];
            else return false;
            Kare(true); return true;
        }

        public void Kare(bool simdi)
        {
            double t = saat.Elapsed.TotalSeconds;
            if (!simdi && t - sonKare < .024) return;
            sonKare = t; gorunen += (Is.Oran - gorunen) * .22; InvalidateVisual();
        }

#if DENEME
        public void Resim(string yol, double oran, double an) { gorunen = oran; halAn = saat.Elapsed.TotalSeconds - an; Measure(new Size(EN, BOY)); Arrange(new Rect(0, 0, EN, BOY)); InvalidateVisual(); UpdateLayout();
            var b = new RenderTargetBitmap((int)(EN * 1.5), (int)(BOY * 1.5), 144, 144, PixelFormats.Pbgra32); b.Render(this); var k = new PngBitmapEncoder(); k.Frames.Add(BitmapFrame.Create(b)); using (var f = File.Create(yol)) k.Save(f); }
#endif

        double Yaz(DrawingContext d, string ad, double x, double y, double px, Color c, double o, double yasla = 0)
        {
            var g = yazi[ad]; double b = px / 100, en = g.Value * b;
            d.PushTransform(new MatrixTransform(b, 0, 0, b, x - en * yasla, y)); d.DrawGeometry(F(c, o), null, g.Key); d.Pop();
            return en;
        }

        static string Gb(long n) { return (n / 1073741824.0).ToString("0.0", CultureInfo.InvariantCulture).Replace('.', ','); }

        double Rakam(DrawingContext d, string s, double x, double y, double px) { double b = x; foreach (char q in s) x += Yaz(d, q.ToString(), x, y, px, Ikinci, 1); return x - b; }

        double Boy(DrawingContext d, long n, string soz, double x, double y, double px) { double b = Rakam(d, Gb(n), x, y, px) + px * .3; return b + Yaz(d, soz, x + b, y, px, Ikinci, 1); }

        void Dugme(DrawingContext d, string ad, double sag, double y, bool dolu, Action f)
        {
            double en = Math.Max(118, yazi["d:" + ad].Value * .16 + 56); var r = new Rect(sag - en, y, en, 48); bool u = r.Contains(fare);
            d.DrawRoundedRectangle(dolu ? F(u ? Uc : Yazi, 1) : F(Colors.White, u ? .1 : .05), dolu ? null : new Pen(F(Cizgi, 1), 1), r, 12, 12);
            Yaz(d, "d:" + ad, r.X + en / 2, y + 29.5, 16, dolu ? Zemin : Yazi, 1, .5);
            bolge.Add(new KeyValuePair<Rect, Action>(r, f));
        }

        void Secenek(DrawingContext d, int i, string ad, double y)
        {
            var r = new Rect(K - 12, y - 8, 330, 42); bool a = sec[i];
            if (r.Contains(fare) || odak == i) d.DrawRoundedRectangle(F(Colors.White, .035), odak == i ? new Pen(F(Uc, .55), 1) : null, r, 12, 12);
            d.DrawRoundedRectangle(a ? F(Yesil, .9) : F(R("#232833"), 1), null, new Rect(K, y, 46, 26), 13, 13);
            d.DrawEllipse(F(a ? Zemin : R("#8C93A0"), 1), null, new Point(K + (a ? 33 : 13), y + 13), 10, 10);
            Yaz(d, ad, K + 60, y + 18.5, 16, Yazi, 1);
            bolge.Add(new KeyValuePair<Rect, Action>(r, () => { sec[i] = !sec[i]; Kare(true); }));
        }

        void Tel(DrawingContext d, double an, double guc, double topla, Color uc, Color c, double o)
        {
            const int N = 30, A = 96; double kis = 1 - topla;
            for (int k = 0; k < N; k++)
            {
                double u = k / (N - 1.0); var g = new StreamGeometry();
                using (var s = g.Open())
                    for (int j = 0; j <= A; j++)
                    {
                        double t = j / (double)A, a = u * 3.3 + t * 2.1 * 2 * Math.PI - an * 1.5, E = Gec(0, .14, t) * Gec(0, .14, 1 - t);
                        double w = (guc * (.16 + .84 * gur[j]) * (.78 * Math.Sin(a) + .34 * Math.Sin(a * 1.7 + t * 5 - an * 2.3 + u * 2.2)) + (u - .5) * 3) * E;
                        var p = new Point(EN / 2 + (t - .5) * EN * kis, TEL + w * kis);
                        if (j == 0) s.BeginFigure(p, false, false); else s.LineTo(p, true, true);
                    }
                g.Freeze();
                bool parlak = k == N / 2 || k == (int)(N * .12);
                if (k == N / 2) foreach (var q in new[] { new[] { 12, .07 }, new[] { 5, .12 } }) d.DrawGeometry(null, new Pen(F(c, q[1] * o), q[0]) { LineJoin = PenLineJoin.Round }, g);
                Brush b = F(c, (.14 + .4 * Math.Pow(Math.Sin(u * Math.PI), 1.5)) * o);
                if (parlak) b = new LinearGradientBrush(new GradientStopCollection { new GradientStop(uc, 0), new GradientStop(c, .45), new GradientStop(c, 1) }, new Point(0, 0), new Point(1, 0)) { Opacity = (k == N / 2 ? 1 : .7) * o };
                d.DrawGeometry(null, new Pen(b, parlak ? 1.8 : 1) { LineJoin = PenLineJoin.Round }, g);
            }
        }

        protected override void OnRender(DrawingContext d)
        {
            bolge.Clear(); birinci = null;
            double t = saat.Elapsed.TotalSeconds, h = sakin ? 9 : t - halAn, an = sakin ? 2.3 : t;
            d.DrawRoundedRectangle(F(Zemin, 1), new Pen(F(Cizgi, 1), 1), new Rect(.5, .5, EN - 1, BOY - 1), 26, 26);
            d.PushClip(new RectangleGeometry(new Rect(1, 1, EN - 2, BOY - 2), 25.5, 25.5));
            Yaz(d, "b:Misola", K - 2, 84, 40, Yazi, 1);
            var kap = new Rect(EN - 62, 22, 40, 40);
            if (kap.Contains(fare)) d.DrawRoundedRectangle(F(Colors.White, .07), null, kap, 12, 12);
            var kp = new Pen(F(Ikinci, 1), 1.6) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
            d.DrawLine(kp, new Point(kap.X + 14, kap.Y + 14), new Point(kap.X + 26, kap.Y + 26)); d.DrawLine(kp, new Point(kap.X + 26, kap.Y + 14), new Point(kap.X + 14, kap.Y + 26));
            bolge.Add(new KeyValuePair<Rect, Action>(kap, () => Window.GetWindow(this).Close()));

            double sag = EN - K, alt = 314;
            if (hal == Hal.Bas)
            {
                Tel(d, an, 34, 0, Uc, kaldir ? R("#8C93A0") : Belirsiz, 1);
                if (kaldir) { Yaz(d, sec[0] ? "Yazıya dönmemiş ses notların da silinir." : "Kaldırılsın mı? Notların silinmez.", K, 284, 16, Ikinci, 1); Secenek(d, 0, "Ayarları ve ses kayıtlarını da sil", 325); }
                else
                {
                    double x = K;                                   // ne kadar ineceği bilgisayara göre değişir, bakınca yazılır
                    if (Is.Kaplar > 0) { if (Is.Inecek > 0) x += Boy(d, Is.Inecek, "GB indirir,", x, 110, 15) + 5; Boy(d, Is.Kaplar, "GB yer kaplar", x, 110, 15); }
                    Secenek(d, 0, "Bilgisayar açılınca başlasın", 288); Secenek(d, 1, "Masaüstüne kısayol koy", 330);
                }
                birinci = basla;
                Dugme(d, kaldir ? "Kaldır" : guncel ? "Güncelle" : "Kur", sag, alt, true, birinci);
            }
            else if (hal == Hal.Calis)
            {
                Tel(d, an, 34, 0, Cizgi, R("#3A404C"), .8);
                double x = EN * (.04 + .92 * (kaldir ? 1 - gorunen : gorunen));      // kaldırırken tel boşalır
                d.PushClip(new RectangleGeometry(new Rect(0, 0, x, BOY))); Tel(d, an, 34, 0, Uc, kaldir ? R("#8C93A0") : Karis(Belirsiz, Yesil, gorunen), 1); d.Pop();
                var g = new RadialGradientBrush(Color.FromArgb(70, Uc.R, Uc.G, Uc.B), Color.FromArgb(0, Uc.R, Uc.G, Uc.B)); d.DrawEllipse(g, null, new Point(x, TEL), 46, 46);
                string ne = kaldir ? "Kaldırılıyor" : Is.Iniyor ? "İndiriliyor" : "Kuruluyor"; bool iki = Is.Iniyor && Is.Inecek > 0; double ust = alt + (iki ? 20 : 30);
                double r = K + Yaz(d, ne, K, ust, 18, Yazi, 1) + 14; r += Yaz(d, "%", r, ust, 18, Ikinci, 1);
                Rakam(d, ((int)Math.Round(100 * gorunen)).ToString(CultureInfo.InvariantCulture), r, ust, 18);
                if (iki) { r = K + Rakam(d, Gb(Is.Indi), K, ust + 25, 15); r += Yaz(d, "/", r + 5, ust + 25, 15, Ikinci, 1) + 10; Boy(d, Is.Inecek, "GB", r, ust + 25, 15); }
                if (!kaldir && !Is.Yerlesiyor) Dugme(d, "Vazgeç", sag, alt, false, Is.Dur);
            }
            else if (hal == Hal.Bitti)
            {
                double e = Gec(0, .8, h); Color c = kaldir ? R("#8C93A0") : Yesil;
                if (e < 1) Tel(d, an, 34, e, Uc, c, 1 - .6 * e);
                double n = Gec(.55, 1.05, h); var o = new Point(EN / 2, TEL);
                d.DrawEllipse(new RadialGradientBrush(Color.FromArgb((byte)(90 * n), c.R, c.G, c.B), Color.FromArgb(0, c.R, c.G, c.B)), null, o, 90 * n, 90 * n); d.DrawEllipse(F(c, n), null, o, 7 * n, 7 * n);
                Yaz(d, kaldir ? "b:Kaldırıldı" : guncel ? "b:Güncellendi" : "b:Hazır", K, alt + 8, 26, Yazi, 1);
                Yaz(d, kaldir && sec[0] ? "Yazılı notların yerinde duruyor" : kaldir || guncel ? "Notların yerinde duruyor" : "Ctrl+Alt+M’ye bas, konuş", K, alt + 38, 16, Ikinci, 1);
                birinci = bitir; Dugme(d, kaldir ? "Kapat" : "Aç", sag, alt, true, birinci);
            }
            else
            {
                Tel(d, 2.3, 8, 0, Cizgi, R("#FF9E8A"), .8);
                Yaz(d, "b:Olmadı", K, alt - 26, 26, Yazi, 1);
                var f = new FormattedText(hata, CultureInfo.CurrentUICulture, FlowDirection.LeftToRight, new Typeface("Segoe UI"), 15, F(Ikinci, 1), 1.5) { MaxTextWidth = 350, MaxTextHeight = 84, Trimming = TextTrimming.CharacterEllipsis };
                d.DrawText(f, new Point(K, alt - 12)); birinci = basla; Dugme(d, "Yeniden dene", sag, alt, true, birinci);
            }
            d.Pop();
        }

        protected override void OnMouseMove(MouseEventArgs e) { fare = e.GetPosition(this); Cursor = bolge.Any(q => q.Key.Contains(fare)) ? Cursors.Hand : null; }
        protected override void OnMouseLeave(MouseEventArgs e) { fare = new Point(-1, -1); }
        protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e)
        {
            fare = e.GetPosition(this);
            foreach (var q in bolge) if (q.Key.Contains(fare)) { q.Value(); return; }
            Window.GetWindow(this).DragMove();
        }
    }

    class Pencere : Window
    {
        readonly Ekran ekran; readonly bool kaldir; bool kapan;

        public Pencere(bool kaldir)
        {
            this.kaldir = kaldir;
            Title = Program.Baslik; WindowStyle = WindowStyle.None; AllowsTransparency = true; Background = Brushes.Transparent; ResizeMode = ResizeMode.CanMinimize;
            SizeToContent = SizeToContent.WidthAndHeight; WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Content = ekran = new Ekran(kaldir) { basla = Basla, bitir = Bitir };
            var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("misola.ico");
            Icon = BitmapFrame.Create(s, BitmapCreateOptions.None, BitmapCacheOption.OnLoad);
            CompositionTarget.Rendering += (a, b) => { if (WindowState != WindowState.Minimized) ekran.Kare(false); };
            Loaded += (a, b) => Activate();
            KeyDown += (a, e) => { if (ekran.Tus(e.Key, (Keyboard.Modifiers & ModifierKeys.Shift) != 0)) e.Handled = true; else if (e.Key == Key.Escape) Close(); else if (e.Key == Key.Enter && ekran.birinci != null) ekran.birinci(); };
            Closing += (a, e) => { if (ekran.hal == Hal.Calis) { e.Cancel = true; if (!kaldir) { kapan = true; Is.Dur(); } } };
            if (!kaldir) new Thread(() => { try { Is.Bak(); } catch (Exception) { } }) { IsBackground = true }.Start();      // ekran kartına bakmak bir saniye sürebiliyor, pencere beklemesin
        }

        void Basla()
        {
            if (ekran.hal == Hal.Calis) return;
            bool a = ekran.sec[0], b = !kaldir && ekran.sec[1];
            Is.Oran = 0; Is.Vazgec = false; ekran.Gec(Hal.Calis);
            new Thread(() =>
            {
                Hal h = Hal.Bitti; string m = "";
                try { if (kaldir) Is.Kaldir(a); else Is.Kur(a, b); }
                catch (Vazgecildi) { h = Hal.Bas; }
                catch (Exception e) { h = Hal.Hata; m = e is Sorun ? e.Message : e.Message + "\n(" + e.GetType().Name + ")"; }
                if (h == Hal.Bitti) Thread.Sleep(350);              // tel sonuna kadar dolsun
                Dispatcher.BeginInvoke(new Action(() => { ekran.hata = m; ekran.Gec(h); if (kapan) Close(); }));
            }) { IsBackground = false }.Start();
        }

        void Bitir()
        {
            if (!kaldir) Process.Start(new ProcessStartInfo(Is.Uygulama) { UseShellExecute = true, WorkingDirectory = Is.Hedef });
            Close();
        }
    }

    static class Program
    {
        public const string Baslik = "Misola kurulumu";
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr FindWindow(string s, string b);
        [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
        [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int n);

        [STAThread]
        static int Main(string[] a)
        {
            bool sessiz = a.Contains("/sessiz"), kaldir = a.Contains("/kaldir");
#if DENEME
            if (string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable("MISOLA_DENEME"))) return 2;
            if (a.Length > 0 && a[0] == "/resim")
            {
                var o = new Application();
                foreach (bool k in new[] { false, true })
                    foreach (Hal h in Enum.GetValues(typeof(Hal)))
                    { Is.Kaplar = 3435973836; Is.Inecek = 2791728742; Is.Indi = 966367641; Is.Iniyor = !k; var e = new Ekran(k) { hal = h, hata = "İnternete ulaşılamadı (Timeout). İnen kısım duruyor, yeniden denersen kaldığı yerden sürer." }; e.Resim(Path.Combine(a[1], (k ? "kaldir-" : "kur-") + h + ".png"), .46, 2); }
                return 0;
            }
#else
            foreach (var q in a) if (kaldir && q.StartsWith("/hedef:")) Is.Hedef = Path.GetFullPath(q.Substring(7)).TrimEnd('\\');
#endif
            if (!kaldir && string.Equals(Path.GetFileName(Is.Kendi), "Kaldir.exe", StringComparison.OrdinalIgnoreCase)) return Is.Tasin(a);
            string ad = "MisolaKurulum";
#if DENEME
            ad += Math.Abs(Environment.GetEnvironmentVariable("MISOLA_DENEME").ToLowerInvariant().GetHashCode());      // denemeler birbirini beklemesin
#endif
            bool tek; var kilit = new Mutex(true, ad, out tek);
            if (!tek)                                               // zaten açık: onu öne getir
            {
                IntPtr w = FindWindow(null, Baslik);
                if (w != IntPtr.Zero) { ShowWindow(w, 9); SetForegroundWindow(w); }
                if (kaldir) Is.KendiniSil();
                return 3;
            }
            int s = 0;
            if (sessiz)
                try { if (kaldir) Is.Kaldir(a.Contains("/veriyi")); else Is.Kur(!a.Contains("/acilissiz"), !a.Contains("/masasiz")); }
                catch (Exception e) { s = 1; File.WriteAllText(Path.Combine(Path.GetTempPath(), "misola-kurulum.log"), e.ToString()); }
            else new Application().Run(new Pencere(kaldir));
            if (kaldir) Is.KendiniSil();
            GC.KeepAlive(kilit);
            return s;
        }
    }
}
