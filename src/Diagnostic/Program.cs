using System;
using System.Drawing;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyVersion("0.1.0.0")]

namespace VP2
{
    internal sealed class Diagnostic : Form
    {
        readonly Display display = new Display();
        readonly Timer timer = new Timer();
        int page, frames, paints, rate, since, lastActivity;
        bool test, touching;
        Point point = new Point(-1, -1);
        string phase = "";
        string[] values = Probes.Read(0);

        static void Main()
        {
            using (Diagnostic form = new Diagnostic()) Application.Run(form);
        }

        Diagnostic()
        {
            Text = "VP2 Diagnostic Tool v0.1";
            FormBorderStyle = FormBorderStyle.None;
            Bounds = Screen.PrimaryScreen.Bounds;
            KeyDown += OnKey;
            Deactivate += LeaveApp;
            MouseDown += Down;
            MouseUp += Up;
            MouseMove += MoveContact;
            timer.Tick += Tick;
            timer.Interval = 1000;
            lastActivity = Environment.TickCount;
            timer.Enabled = true;
        }

        void LeaveApp(object sender, EventArgs e) { Close(); }
        void OnKey(object sender, KeyEventArgs e)
        {
            if (e.KeyCode == Keys.Escape || e.KeyCode == Keys.Back) Close();
        }

        void Tick(object sender, EventArgs e)
        {
            int now = Environment.TickCount;
            if (Layout.Expired(now, lastActivity)) { Close(); return; }
            if (!test) return;
            int elapsed = unchecked(now - since);
            if (elapsed >= 1000)
            {
                rate = paints * 1000 / elapsed;
                since = now;
                paints = 0;
            }
            Invalidate();
        }

        Point Map(MouseEventArgs e)
        {
            return Layout.Map(Layout.Fit(ClientSize.Width, ClientSize.Height), e.X, e.Y);
        }

        void Down(object sender, MouseEventArgs e)
        {
            Point p = Map(e);
            if (p.X < 0) return;
            lastActivity = Environment.TickCount;
            if (Layout.Exit(p)) { Close(); return; }
            if (p.Y >= 196)
            {
                touching = false;
                point = new Point(-1, -1);
                if (p.X >= 132 && p.X < 268) test = !test;
                else
                {
                    page = Layout.Step(page, p.X < 132 ? -1 : 1);
                    test = false;
                }
                if (!test) values = Probes.Read(page);
                since = lastActivity;
                frames = paints = rate = 0;
                timer.Interval = test ? 50 : 1000;
                Invalidate();
            }
            else if (test)
            {
                touching = true;
                Contact(p, "Down");
            }
        }

        void Contact(Point p, string state)
        {
            lastActivity = Environment.TickCount;
            if (p.X >= 0 && p.Y < 196 && !Layout.Exit(p)) point = p;
            phase = state;
            Invalidate();
        }

        void MoveContact(object sender, MouseEventArgs e)
        {
            if (touching) Contact(Map(e), "Move");
        }

        void Up(object sender, MouseEventArgs e)
        {
            if (touching) Contact(Map(e), "Up");
            touching = false;
        }

        protected override void OnPaintBackground(PaintEventArgs e) { }

        protected override void OnPaint(PaintEventArgs e)
        {
            Rectangle area = Layout.Fit(ClientSize.Width, ClientSize.Height);
            if (area.Width < 2 || area.Height < 2) return;
            if (area.Width != ClientSize.Width || area.Height != ClientSize.Height)
                e.Graphics.Clear(Color.Black);
            Bitmap b = display.Draw(page, values, test, frames, rate, point, phase);
            if (area.Width == 400 && area.Height == 240) e.Graphics.DrawImage(b, area.X, area.Y);
            else e.Graphics.DrawImage(b, area, new Rectangle(0, 0, 400, 240), GraphicsUnit.Pixel);
            if (test) { frames++; paints++; }
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing && !IsDisposed)
            {
                timer.Enabled = false;
                timer.Dispose();
                display.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}
