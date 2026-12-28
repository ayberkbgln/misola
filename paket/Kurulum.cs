// Misola'nın kurulum ve kaldırma programı. Windows'ta hazır gelen .NET ile derlenir, ek bir şey istemez.
// Kuracağı dosyalar yanındaki Misola.paket içindedir (zip). Kendi içinde dursaydı Windows her açılışta 2,7 GB tarar, pencere 20 saniye geç gelirdi.
// Kaldir.exe adıyla açılınca kaldırır. Yalnız bu kullanıcıya kurulur, yönetici izni istemez.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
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

    static class Is
    {
        const string LISTE = "dosyalar.txt", EKSIK = "Misola.paket eksik ya da yarım kopyalanmış. Kurulum klasörünü yeniden kopyala.";
        public static readonly string Kendi = Process.GetCurrentProcess().MainModule.FileName;
        public static volatile bool Vazgec;
        public static double Oran;                                  // 0..1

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
            string yeni = Hedef + ".yeni", eski = Hedef + ".eski";
            Vazgec = false; Oran = 0;
            if (Directory.Exists(Hedef) && !File.Exists(Path.Combine(Hedef, LISTE)) && Directory.EnumerateFileSystemEntries(Hedef).Any())
                throw new Sorun("Bu klasörde başka dosyalar var:\n" + Hedef);
            if (!Directory.Exists(Hedef) && Directory.Exists(eski)) Dene(() => Directory.Move(eski, Hedef));      // önceki kurulum yer değiştirirken kesilmiş
            Sil(yeni); Sil(eski); Topla(eski);
            if (Directory.Exists(yeni)) yeni += "-" + Guid.NewGuid().ToString("N").Substring(0, 8);      // bizim olmayan bir klasör, dokunma
            string surum; long toplam;
            try
            {
                string paket = Path.Combine(Path.GetDirectoryName(Kendi), "Misola.paket");
                if (!File.Exists(paket)) throw new Sorun(EKSIK);
                using (var y = new FileStream(paket, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
                using (var z = new ZipArchive(y, ZipArchiveMode.Read))
                {
                    string liste;
                    using (var r = new StreamReader(z.GetEntry(LISTE).Open(), Encoding.UTF8)) liste = r.ReadToEnd();
                    var L = liste.Split(new[] { '\n' }, StringSplitOptions.RemoveEmptyEntries).Select(q => q.TrimEnd('\r').Split('\t')).ToList();
                    surum = L[0][0]; toplam = long.Parse(L[0][1], CultureInfo.InvariantCulture);
                    var exe = z.GetEntry("Misola.exe");
                    if (!L.Skip(1).Any(q => q[0] == "Misola.exe") || exe == null || exe.Length == 0)
                        throw new Sorun(EKSIK);
                    Directory.CreateDirectory(Path.GetDirectoryName(Hedef));
                    long bos = new DriveInfo(Path.GetPathRoot(Hedef)).AvailableFreeSpace;
                    if (bos < toplam + (300L << 20))
                        throw new Sorun(string.Format("Diskte yer yok. {0:0.0} GB boş yer gerekiyor, {1:0.0} GB var.", (toplam + (300L << 20)) / 1073741824.0, bos / 1073741824.0));
                    Directory.CreateDirectory(yeni);
                    File.WriteAllText(Path.Combine(yeni, LISTE), liste, new UTF8Encoding(false));      // yarım kalırsa ne silineceği belli olsun
                    var b = new byte[1 << 20]; long is_ = 0;
                    foreach (var q in L.Skip(1))
                    {
                        string h = Yol(yeni, q[0]);
                        Directory.CreateDirectory(Path.GetDirectoryName(h));
                        var g = z.GetEntry(q[0]);
                        if (g == null) throw new Sorun(EKSIK);
                        using (var oz = SHA256.Create())
                        {
                            using (var i = g.Open())
                            using (var o = new FileStream(h, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16))
                                for (int n; (n = i.Read(b, 0, b.Length)) > 0; )
                                {
                                    if (Vazgec) throw new Vazgecildi();
                                    o.Write(b, 0, n); oz.TransformBlock(b, 0, n, null, 0);
                                    is_ += n; Oran = .98 * is_ / toplam;
                                }
                            oz.TransformFinalBlock(b, 0, 0);
                            if (BitConverter.ToString(oz.Hash).Replace("-", "").ToLowerInvariant() != q[2]) throw new Sorun("Misola.paket bozulmuş. Kurulum klasörünü yeniden kopyala.");
                        }
                    }
                }
                Kapat();
                if (Directory.Exists(Hedef)) Dene(() => Directory.Move(Hedef, eski));
                try { Dene(() => Directory.Move(yeni, Hedef)); }
                catch { if (Directory.Exists(eski)) Dene(() => Directory.Move(eski, Hedef)); throw; }
            }
            catch (InvalidDataException) { Sil(yeni); throw new Sorun(EKSIK); }      // yarım zip
            catch { try { Sil(yeni); } catch (IOException) { } throw; }
            try { Sil(eski); Topla(eski); } catch (Exception) { }   // eski sürümden kalan dosya sonraki kurulumda silinir
            Kisayol.Yaz(Menu, Uygulama, Hedef);
            if (masa) Kisayol.Yaz(Masa, Uygulama, Hedef); else if (File.Exists(Masa)) File.Delete(Masa);
            using (var k = Registry.CurrentUser.CreateSubKey(ACILIS))
                if (acilis) k.SetValue("Misola", "\"" + Uygulama + "\" --arka"); else k.DeleteValue("Misola", false);
            using (var k = Registry.CurrentUser.CreateSubKey(KALDIR))
            {
                string kal = "\"" + Path.Combine(Hedef, "Kaldir.exe") + "\"";
                k.SetValue("DisplayName", "Misola"); k.SetValue("DisplayVersion", surum); k.SetValue("DisplayIcon", Uygulama); k.SetValue("Publisher", "Misola");
                k.SetValue("InstallLocation", Hedef); k.SetValue("InstallDate", DateTime.Now.ToString("yyyyMMdd", CultureInfo.InvariantCulture));
                k.SetValue("UninstallString", kal); k.SetValue("QuietUninstallString", kal + " /sessiz");
                k.SetValue("EstimatedSize", (int)(toplam >> 10), RegistryValueKind.DWord); k.SetValue("NoModify", 1, RegistryValueKind.DWord); k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }
            Oran = 1;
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
            try { Process.Start(new ProcessStartInfo(Uygulama, "--kapat") { UseShellExecute = false }); } catch (Exception) { }
            var saat = Stopwatch.StartNew();
            while (saat.ElapsedMilliseconds < 45000 && Acik().Count > 0) Thread.Sleep(250);
            if (Acik().Count > 0) throw new Sorun("Misola kapanamadı. Saatin yanındaki simgesinden Çık de, sonra yeniden dene.");
        }

        /// Yalnız kurulumun koyduğu dosyaları siler. Listede olmayan dosya ve onun klasörü kalır.
        static void Sil(string kok)
        {
            string l = Path.Combine(kok, LISTE);
            if (!File.Exists(l)) return;
            var ad = File.ReadAllLines(l, Encoding.UTF8).Skip(1).Where(q => q.Length > 0).Select(q => Yol(kok, q.Split('\t')[0])).ToList();
            for (int i = 0; i < ad.Count; i++) { string y = ad[i]; if (File.Exists(y)) Dene(() => File.Delete(y)); }
            Dene(() => File.Delete(l));
            foreach (var d in Directory.GetDirectories(kok, "*", SearchOption.AllDirectories).OrderByDescending(q => q.Length).Concat(new[] { kok }))
                try { if (!Directory.EnumerateFileSystemEntries(d).Any()) Directory.Delete(d); } catch (IOException) { }
        }

        /// Kurulum klasörüne sonradan konmuş dosyaları yeni sürümün yanına taşır.
        static void Topla(string eski)
        {
            if (!Directory.Exists(eski)) return;
            foreach (var y in Directory.GetFiles(eski, "*", SearchOption.AllDirectories))
            {
                string h = Yol(Hedef, y.Substring(eski.Length + 1));
                if (File.Exists(h)) h += "." + DateTime.Now.Ticks;
                Directory.CreateDirectory(Path.GetDirectoryName(h)); File.Move(y, h);
            }
            Directory.Delete(eski, true);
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

        static void VeriyiSil()
        {
            if (!Directory.Exists(Veri) || File.GetAttributes(Veri).HasFlag(FileAttributes.ReparsePoint)) return;
            const string kimlik = @"^[0-9a-f]{16,32}\.";
            Temizle(Path.Combine(Veri, "ses"), kimlik + "(opus|tmp)$");
            Temizle(Path.Combine(Veri, "kayit"), kimlik + "(pcm|adli|sor)$");
            Temizle(Path.Combine(Veri, "cop"), kimlik + "md$");
            Temizle(Path.Combine(Veri, "paylas"), @"^.+\.md$", Paylasim);
            Temizle(Veri, @"^(ayar\.json|(misola|anlam)\.db(-wal|-shm)?|nota\.wav|misola\.log|misola-.+\.lock|esit\.anahtar)$");
        }

        public static void Kaldir(bool veriyi)
        {
            Oran = 0; Kapat(); Oran = .3; Sil(Hedef); Oran = .8;
            foreach (var y in new[] { Menu, Masa }) if (File.Exists(y)) File.Delete(y);
            using (var k = Registry.CurrentUser.CreateSubKey(ACILIS)) k.DeleteValue("Misola", false);
            Registry.CurrentUser.DeleteSubKeyTree(KALDIR, false);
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
        readonly double[] gur = new double[97];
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
            if (r.Contains(fare)) d.DrawRoundedRectangle(F(Colors.White, .035), null, r, 12, 12);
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
                if (kaldir) { Yaz(d, "Kaldırılsın mı? Notların silinmez.", K, 284, 16, Ikinci, 1); Secenek(d, 0, "Ayarları ve ses kayıtlarını da sil", 325); }
                else { Yaz(d, "yer", K, 110, 15, Ikinci, 1); Secenek(d, 0, "Bilgisayar açılınca başlasın", 288); Secenek(d, 1, "Masaüstüne kısayol koy", 330); }
                birinci = basla;
                Dugme(d, kaldir ? "Kaldır" : guncel ? "Güncelle" : "Kur", sag, alt, true, birinci);
            }
            else if (hal == Hal.Calis)
            {
                Tel(d, an, 34, 0, Cizgi, R("#3A404C"), .8);
                double x = EN * (.04 + .92 * (kaldir ? 1 - gorunen : gorunen));      // kaldırırken tel boşalır
                d.PushClip(new RectangleGeometry(new Rect(0, 0, x, BOY))); Tel(d, an, 34, 0, Uc, kaldir ? R("#8C93A0") : Karis(Belirsiz, Yesil, gorunen), 1); d.Pop();
                var g = new RadialGradientBrush(Color.FromArgb(70, Uc.R, Uc.G, Uc.B), Color.FromArgb(0, Uc.R, Uc.G, Uc.B)); d.DrawEllipse(g, null, new Point(x, TEL), 46, 46);
                Yaz(d, kaldir ? "Kaldırılıyor" : "Kuruluyor", K, alt + 30, 18, Yazi, 1);
                string s = ((int)Math.Round(100 * gorunen)).ToString(CultureInfo.InvariantCulture); double r = K + yazi[kaldir ? "Kaldırılıyor" : "Kuruluyor"].Value * .18 + 14;
                r += Yaz(d, "%", r, alt + 30, 18, Ikinci, 1); foreach (char q in s) r += Yaz(d, q.ToString(), r, alt + 30, 18, Ikinci, 1);
                if (!kaldir) Dugme(d, "Vazgeç", sag, alt, false, () => Is.Vazgec = true);
            }
            else if (hal == Hal.Bitti)
            {
                double e = Gec(0, .8, h); Color c = kaldir ? R("#8C93A0") : Yesil;
                if (e < 1) Tel(d, an, 34, e, Uc, c, 1 - .6 * e);
                double n = Gec(.55, 1.05, h); var o = new Point(EN / 2, TEL);
                d.DrawEllipse(new RadialGradientBrush(Color.FromArgb((byte)(90 * n), c.R, c.G, c.B), Color.FromArgb(0, c.R, c.G, c.B)), null, o, 90 * n, 90 * n); d.DrawEllipse(F(c, n), null, o, 7 * n, 7 * n);
                Yaz(d, kaldir ? "b:Kaldırıldı" : guncel ? "b:Güncellendi" : "b:Hazır", K, alt + 8, 26, Yazi, 1);
                Yaz(d, kaldir || guncel ? "Notların yerinde duruyor" : "Ctrl+Alt+M’ye bas, konuş", K, alt + 38, 16, Ikinci, 1);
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
            KeyDown += (a, e) => { if (e.Key == Key.Escape) Close(); else if (e.Key == Key.Enter && ekran.birinci != null) ekran.birinci(); };
            Closing += (a, e) => { if (ekran.hal == Hal.Calis) { e.Cancel = true; if (!kaldir) { kapan = true; Is.Vazgec = true; } } };
        }

        void Basla()
        {
            if (ekran.hal == Hal.Calis) return;
            bool a = ekran.sec[0], b = !kaldir && ekran.sec[1];
            Is.Oran = 0; ekran.Gec(Hal.Calis);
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
                    { var e = new Ekran(k) { hal = h, hata = "Misola.paket eksik ya da yarım kopyalanmış. Kurulum klasörünü yeniden kopyala." }; e.Resim(Path.Combine(a[1], (k ? "kaldir-" : "kur-") + h + ".png"), .46, 2); }
                return 0;
            }
#else
            foreach (var q in a) if (q.StartsWith("/hedef:")) Is.Hedef = Path.GetFullPath(q.Substring(7)).TrimEnd('\\');
#endif
            if (!kaldir && string.Equals(Path.GetFileName(Is.Kendi), "Kaldir.exe", StringComparison.OrdinalIgnoreCase)) return Is.Tasin(a);
            bool tek; var kilit = new Mutex(true, "MisolaKurulum", out tek);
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
