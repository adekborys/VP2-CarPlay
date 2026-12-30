using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Reflection;
using VP2;

internal class Host
{
    static void Check(bool ok, string name)
    {
        if (!ok) throw new Exception(name);
    }

    static void Main(string[] args)
    {
        if (args.Length > 0)
        {
            Assembly image = Assembly.ReflectionOnlyLoadFrom(args[0]);
            AssemblyName[] refs = image.GetReferencedAssemblies();
            Check(refs.Length == 4, "unexpected reference count");
            foreach (AssemblyName a in refs)
            {
                Check(Array.IndexOf(new string[] { "mscorlib", "System", "System.Drawing",
                    "System.Windows.Forms" }, a.Name) >= 0, a.Name);
                Check(a.Version.ToString() == "3.5.0.0" &&
                    BitConverter.ToString(a.GetPublicKeyToken()) == "96-9D-B8-05-3D-33-22-AC", a.Name);
            }
            PortableExecutableKinds kinds;
            ImageFileMachine machine;
            image.ManifestModule.GetPEKind(out kinds, out machine);
            Check(kinds == PortableExecutableKinds.ILOnly, "expected portable IL");
            Console.WriteLine("PASS CF references and IL-only image");
        }
        foreach (Size size in new Size[] { new Size(400,240), new Size(800,480),
                 new Size(640,480), new Size(854,480), new Size(320,240), new Size(479,271) })
        {
            Rectangle f = Layout.Fit(size.Width, size.Height);
            Check(Layout.Map(f, f.X, f.Y) == Point.Empty, "origin");
            Check(Layout.Map(f, f.Right-1, f.Bottom-1) == new Point(399,239), "far corner");
            Check(Layout.Exit(Layout.Map(f, f.Right-1, f.Y)), "exit");
            Check(Layout.Map(f, f.X-1, f.Y).X < 0 && Layout.Map(f, f.Right, f.Y).X < 0, "margin");
            for (int i = 0; i < f.Width; i++)
                Check(Math.Abs(Layout.Map(f, f.X+i, f.Y).X - i*399.0/(f.Width-1)) < 1, "x scale");
        }
        Check(Layout.Map(Rectangle.Empty, 0, 0).X < 0, "empty");
        Check(!Layout.Exit(new Point(313,0)) && !Layout.Exit(new Point(314,46)), "exit boundary");
        int last = Probes.Titles.Length - 1;
        Check(Layout.Step(0,-1) == last && Layout.Step(last,1) == 0, "navigation");
        Check(!Layout.Expired(89999, 0) && Layout.Expired(90000, 0), "idle deadline");
        Check(Layout.Expired(Int32.MinValue + 89999, Int32.MaxValue), "tick wrap");
        byte[] mock = new byte[36];
        mock[0] = 5;
        mock[24] = 1;
        Check(Probes.Cpu(mock) == "ARM / type 1", "SYSTEM_INFO");
        mock[11] = 8;
        mock[15] = 2;
        Check(Probes.Memory(mock) == "32768 / 131072 KiB", "MEMORYSTATUS");
        mock[15] = 9;
        Check(Probes.Memory(mock) == "?", "invalid RAM");
        Console.WriteLine("PASS 6 viewports, navigation, CPU and RAM fixtures");

        using (Display d = new Display())
        {
            for (int i = 0; i < Probes.Titles.Length; i++)
            {
                string[] sample = i == 0 ? new string[] { "6.0 build 12345", "ARM / type 2577",
                    "131072 / 262144 KiB", "800x480 / 16b x 1pl", "32 / 64 / 32" } :
                    new string[] { "mapped", "file", "unseen", "?", "unresolved" };
                Bitmap b = d.Draw(i, sample, false, 0, 0, Point.Empty, "");
                Check(b.Size == new Size(400,240) && b.GetPixel(399,0).R == 184, "report and exit");
                b.Save("mock-" + i + ".png", ImageFormat.Png);
            }
            Bitmap t = d.Draw(0, null, true, 0, 20, new Point(120,80), "Move");
            Check(t.GetPixel(120,80).ToArgb() == Color.Yellow.ToArgb(), "contact");
            Check(t.GetPixel(255,60).ToArgb() == Color.Red.ToArgb(), "red bar");
            Check(t.GetPixel(8,112).R == 255 && t.GetPixel(16,112).R == 0, "bitmap");
            int before = t.GetPixel(66,130).R;
            t.Save("pattern.png", ImageFormat.Png);
            t = d.Draw(0, null, true, 4, 20, new Point(-1,-1), "");
            Check(before != t.GetPixel(66,130).R, "refresh");
            Console.WriteLine("PASS {0} reports, exit paint, contact, bars, bitmap and motion", last + 1);
        }
    }
}
