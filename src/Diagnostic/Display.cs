using System;
using System.Drawing;

namespace VP2
{
    internal static class Layout
    {
        internal static Rectangle Fit(int w, int h)
        {
            int width = Math.Min(w, h * 5 / 3);
            int height = Math.Min(h, w * 3 / 5);
            return new Rectangle((w - width) / 2, (h - height) / 2, width, height);
        }

        internal static Point Map(Rectangle frame, int x, int y)
        {
            if (frame.Width < 2 || frame.Height < 2 || !frame.Contains(x, y))
                return new Point(-1, -1);
            return new Point((x - frame.X) * 399 / (frame.Width - 1),
                             (y - frame.Y) * 239 / (frame.Height - 1));
        }

        internal static bool Exit(Point p) { return p.X >= 314 && p.Y < 46; }
        internal static bool Expired(int now, int lastActivity)
        {
            return unchecked((uint)(now - lastActivity)) >= 90000;
        }
        internal static int Step(int page, int delta)
        {
            int count = Probes.Titles.Length;
            return (page + delta + count) % count;
        }
    }

    internal sealed class Display : IDisposable
    {
        readonly Bitmap buffer = new Bitmap(400, 240);
        readonly Bitmap tile = new Bitmap(48, 48);
        readonly SolidBrush ink = new SolidBrush(Color.White);
        readonly Font normal;
        readonly Font bold;
        static readonly Color Navy = Color.FromArgb(12, 24, 38);
        static readonly Color Panel = Color.FromArgb(26, 46, 64);
        static readonly Color Mint = Color.FromArgb(100, 238, 209);
        static readonly Color[] Bars = { Color.White, Color.Yellow, Color.Cyan, Color.Lime,
                                         Color.Magenta, Color.Red, Color.Blue, Color.Black };

        internal Display()
        {
            using (Graphics g = Graphics.FromImage(tile))
            {
                normal = FitFont(g, FontStyle.Regular);
                bold = FitFont(g, FontStyle.Bold);
                for (int y = 0; y < 6; y++)
                    for (int x = 0; x < 6; x++)
                        Box(g, (x + y) % 2 == 0 ? Color.White : Color.Black, x * 8, y * 8, 8, 8);
            }
        }

        static Font FitFont(Graphics g, FontStyle style)
        {
            for (int pt = 13; pt > 5; pt--)
            {
                Font font = new Font("Tahoma", pt, style);
                SizeF size = g.MeasureString("VP2 Diagnostic Tool v0.2", font);
                if (size.Height <= 21 && size.Width <= 225) return font;
                font.Dispose();
            }
            return new Font("Tahoma", 5, style);
        }

        void Box(Graphics g, Color color, int x, int y, int w, int h)
        {
            ink.Color = color;
            g.FillRectangle(ink, x, y, w, h);
        }

        void Text(Graphics g, string value, Font font, Color color, int x, int y)
        {
            ink.Color = color;
            g.DrawString(value, font, ink, x, y);
        }

        internal Bitmap Draw(int page, string[] values, bool test, int frame, int rate, Point point, string phase)
        {
            using (Graphics g = Graphics.FromImage(buffer))
            {
                g.Clear(Navy);
#if UKW_LAB
                Text(g, "USB LAB ONLY", bold, Color.White, 9, 1);
#elif P05C
                Text(g, "P05C LAB / CF", bold, Color.White, 9, 1);
#else
                Text(g, "VP2 Diagnostic Tool v0.2", bold, Color.White, 9, 1);
#endif
                Box(g, Color.FromArgb(184, 42, 48), 314, 0, 86, 46);
                Text(g, "EXIT", bold, Color.White, 336, 12);
                if (test)
                {
                    Text(g, "Screen   /   " + rate + " paints/s", normal, Mint, 9, 23);
                    for (int i = 0; i < Bars.Length; i++)
                        Box(g, Bars[i], i * 50, 48, 50, 58);
                    g.DrawImage(tile, 8, 112);
                    Box(g, Panel, 64, 112, 328, 48);
                    Box(g, Mint, 64 + (frame % 40) * 8, 112, 16, 48);
                    Text(g, point.X < 0 ? "Tap or drag on the pattern" :
                        phase + "    x " + point.X + "    y " + point.Y, bold, Color.White, 10, 168);
                    if (point.X >= 0)
                    {
                        Box(g, Color.Black, point.X - 11, point.Y - 3, 23, 7);
                        Box(g, Color.Yellow, point.X - 10, point.Y - 1, 21, 3);
                        Box(g, Color.Yellow, point.X - 1, point.Y - 10, 3, 21);
                    }
                }
                else
                {
                    Text(g, (page + 1) + "/" + Probes.Titles.Length + "   " + Probes.Titles[page],
                        normal, Mint, 9, 23);
                    for (int i = 0; i < values.Length; i++)
                    {
                        int y = 48 + 29 * i;
                        if (i % 2 == 0) Box(g, Panel, 0, y, 400, 29);
                        Text(g, Probes.Label(page, i), normal, Color.White, 9, y + 4);
                        int left = Math.Max(187, 391 - (int)g.MeasureString(values[i], normal).Width);
                        Text(g, values[i], normal, Mint, left, y + 4);
                    }
                }
                Box(g, Panel, 0, 196, 129, 44);
                Box(g, Mint, 132, 196, 136, 44);
                Box(g, Panel, 271, 196, 129, 44);
                Text(g, "< Prev", bold, Color.White, 30, 206);
                Text(g, test ? "Report" : "Test", bold, Navy, test ? 168 : 180, 206);
                Text(g, "Next >", bold, Color.White, 305, 206);
            }
            return buffer;
        }

        public void Dispose()
        {
            tile.Dispose();
            buffer.Dispose();
            ink.Dispose();
            normal.Dispose();
            bold.Dispose();
        }
    }
}
