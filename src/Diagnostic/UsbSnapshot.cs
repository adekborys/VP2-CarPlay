// Shared offline descriptor parser. Only the isolated CE lab can reference RealVNC.
using System;
using System.Runtime.InteropServices;

namespace VP2
{
    internal static class UsbSnapshot
    {
#if UKW_LAB
        const string Library = "ceusbkwrapper.dll";
        [DllImport(Library)] static extern IntPtr UkwOpenDriver();
        [DllImport(Library)] static extern void UkwCloseDriver(IntPtr h);
        [DllImport(Library)] static extern int UkwGetDeviceList(IntPtr h, [Out] IntPtr[] list, int size, out int n);
        [DllImport(Library)] static extern void UkwReleaseDeviceList(IntPtr h, [In] IntPtr[] list, int n);
        [DllImport(Library)] static extern int UkwGetDeviceDescriptor(IntPtr dev, [Out] byte[] data);
        [DllImport(Library)] static extern int UkwGetConfig(IntPtr dev, out byte active);
        [DllImport(Library)] static extern int UkwGetConfigDescriptor(IntPtr dev, int index,
            [Out] byte[] data, int size, out int used);
#endif

        static void Require(bool ok) { if (!ok) throw new InvalidOperationException(); }

        // Numeric descriptors only. Match control to data by CDC Union, including
        // an inactive data alternate with a pair of bulk endpoints.
        internal static string[] Analyze(byte[] device, byte active, byte[][] configs)
        {
            return Analyze(device, active, configs, null);
        }

        // Optional typed results for offline planning. Never infer a selected alternate.
        internal sealed class Link
        {
            internal int Value, Mux, Control, Data, Alt, MuxPacket, DataPacket;
            internal int MuxIn, MuxOut, DataIn, DataOut;
            internal bool SawNcm, SawMux;
        }

        internal static string[] Analyze(byte[] device, byte active, byte[][] configs, Link best)
        {
            if (best != null) { best.Value = 0; best.SawNcm = best.SawMux = false; }
            Require(device.Length == 18 && device[0] == 18 && device[1] == 1 &&
                BitConverter.ToUInt16(device, 8) == 0x05ac && configs.Length > 0 &&
                configs.Length <= 16 && device[17] == configs.Length);
            bool[] values = new bool[256];
            string oem = "-", candidate = "-", ids = "-";
            // Stock 13.00.80.01 requests value 2. The Jacinto fallback is index 0.
            string stock = "?", activeLink = "no";
            foreach (byte[] b in configs)
            {
                Require(b.Length >= 9 && b.Length <= 8192 && b[0] == 9 && b[1] == 2 &&
                    BitConverter.ToUInt16(b, 2) == b.Length && b[4] > 0 && b[4] <= 32 &&
                    b[5] != 0 && !values[b[5]]);
                values[b[5]] = true;
                bool audio = false, hid = false;
                int mux = -1, ctrl = -1, slave = -1, count = 0;
                bool[] zero = new bool[256];
                bool[] data = new bool[256];
                bool[] seen = new bool[65536];
                int[] pairs = new int[256];
                int[] alts = new int[256];
                int[] packet = new int[256];
                int[] input = new int[256], output = new int[256];
                int[] owner = new int[256];
                int p = 9, rows = 0;
                while (p < b.Length)
                {
                    Require(p + 2 <= b.Length && b[p] >= 2 && p + b[p] <= b.Length);
                    if (b[p+1] == 11 && b[p] == 8) { p += 8; continue; }
                    Require(++rows <= 128 && p + 9 <= b.Length && b[p] == 9 && b[p+1] == 4);
                    int id = b[p+2], alt = b[p+3], ep = b[p+4], cls = b[p+5];
                    Require(!seen[256*id+alt] && (alt == 0 || zero[id]));
                    seen[256*id+alt] = true;
                    bool ncm = cls == 2 && b[p+6] == 13 && alt == 0;
                    if (alt == 0)
                    {
                        Require(!zero[id]);
                        zero[id] = true;
                        data[id] = cls == 10;
                        count++;
                        audio |= cls == 1;
                        hid |= cls == 3;
                        if (ncm) { Require(ctrl < 0); ctrl = id; if (best != null) best.SawNcm = true; }
                        if (cls == 255 && b[p+6] == 254 && b[p+7] == 2)
                        { Require(mux < 0); mux = id; }
                    }
                    p += 9;
                    int rx = 0, tx = 0, outSize = 0, inSize = 0, epIn = 0, epOut = 0;
                    bool[] endpoints = new bool[256];
                    while (p < b.Length)
                    {
                        Require(p + 2 <= b.Length && b[p] >= 2 && p + b[p] <= b.Length);
                        int type = b[p+1];
                        if (type == 4 || type == 11) break;
                        if (type == 5)
                        {
                            Require(b[p] >= 7 && --ep >= 0 && (b[p+2] & 15) != 0 &&
                                (b[p+2] & 112) == 0);
                            int address = b[p+2];
                            Require(!endpoints[address] && (owner[address] == 0 || owner[address] == id+1));
                            endpoints[address] = true;
                            owner[address] = id+1;
                            if ((b[p+3] & 3) == 2)
                            {
                                Require(BitConverter.ToUInt16(b, p+4) != 0);
                                if (address >= 128) { rx++; epIn = address; inSize = BitConverter.ToUInt16(b,p+4); }
                                else { tx++; epOut = address; outSize = BitConverter.ToUInt16(b,p+4); }
                            }
                        }
                        if (ncm && type == 36 && b[p] >= 3 && b[p+2] == 6)
                        {
                            Require(b[p] == 5 && b[p+3] == id && slave < 0);
                            slave = b[p+4];
                        }
                        p += b[p];
                    }
                    Require(ep == 0);
                    if (rx == 1 && tx == 1 && (cls == 10 || (id == mux && alt == 0)))
                    {
                        pairs[id]++; alts[id] = alt;
                        input[id] = epIn; output[id] = epOut;
                        packet[id] = inSize == outSize ? outSize : 0;
                    }
                }
                Require(count == b[4]);
                if (best != null && mux >= 0 && pairs[mux] == 1 && packet[mux] != 0) best.SawMux = true;
                if (audio && hid && oem == "-") oem = b[5].ToString();
                bool link = mux >= 0 && ctrl >= 0 && slave == ctrl + 1 && slave != mux &&
                    data[slave] && pairs[mux] == 1 && alts[mux] == 0 && pairs[slave] == 1;
                if (b[5] == 2 || stock == "?")
                    stock = b[5] + (link ? " link" : " no link") + (audio && hid ? " A+H" : "");
                if (b[5] == active && link) activeLink = "alt " + alts[slave];
                if (link)
                {
                    if (best != null && b[5] > best.Value)
                    {
                        best.Value = b[5]; best.Mux = mux; best.Control = ctrl;
                        best.Data = slave; best.Alt = alts[slave];
                        best.MuxPacket = packet[mux]; best.DataPacket = packet[slave];
                        best.MuxIn = input[mux]; best.MuxOut = output[mux];
                        best.DataIn = input[slave]; best.DataOut = output[slave];
                    }
                    ids = candidate == "-" ? mux + "/" + ctrl + "/" + slave + " alt " + alts[slave] : "?";
                    candidate = candidate == "-" ? b[5].ToString() : "multiple";
                }
            }
            Require(active == 0 || values[active]);
            return new string[] { BitConverter.ToUInt16(device,10).ToString("X4"), active.ToString(),
                oem, candidate, ids, stock, active == 0 ? "unknown" : activeLink };
        }

#if UKW_LAB
        internal static string[] Read()
        {
            try
            {
                IntPtr[] list = new IntPtr[8];
                IntPtr h = UkwOpenDriver();
                Require(h != IntPtr.Zero && h != new IntPtr(-1));
                try
                {
                    int n;
                    Require(UkwGetDeviceList(h, list, list.Length, out n) != 0);
                    try
                    {
                        Require(n == 1 && list[0] != IntPtr.Zero);
                        byte[] device = new byte[18];
                        byte active, after;
                        Require(UkwGetDeviceDescriptor(list[0], device) != 0 && device[17] <= 16);
                        Require(UkwGetConfig(list[0], out active) != 0);
                        byte[][] configs = new byte[device[17]][];
                        byte[] buffer = new byte[8192];
                        for (int i = 0; i < configs.Length; i++)
                        {
                            int used;
                            Require(UkwGetConfigDescriptor(list[0], i, buffer, buffer.Length, out used) != 0
                                && used >= 9 && used <= buffer.Length);
                            configs[i] = new byte[used];
                            Array.Copy(buffer, configs[i], used);
                        }
                        Require(UkwGetConfig(list[0], out after) != 0 && active == after);
                        string[] a = Analyze(device, active, configs);
                        return new string[] { a[5], a[1], a[6], a[3], a[4] };
                    }
                    finally { if (n > 0 && n <= list.Length) UkwReleaseDeviceList(h, list, n); }
                }
                finally { UkwCloseDriver(h); }
            }
            catch (Exception) { return new string[] { "unavailable", "?", "?", "?", "?" }; }
        }
#endif
    }
}
