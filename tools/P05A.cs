// SPDX-License-Identifier: GPL-3.0-only
// Windows adaptation (2026-12-30) of carplay_request in valinet/nbt-aacp
// 8335a3a701dc3208a65b350b2723714e38d8bf9a, src/carplay/cp_usb.c
// Copyright (C) 2026 Valentin Radu
// Required Notice: Copyright (c) 2026 the NBT Android Auto contributors
// See research/P05A-results.md and src/Direct/COPYING.
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using Microsoft.Win32.SafeHandles;
using VP2;

public static class P05A
{
    [DllImport("cfgmgr32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    static extern int CM_Get_Device_Interface_ListW(ref Guid cls, string id,
        [Out] char[] paths, int length, int flags);
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern SafeFileHandle CreateFileW(string path, uint access, uint share,
        IntPtr security, uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool DeviceIoControl(SafeFileHandle file, uint code, byte[] input,
        int size, [Out] byte[] output, int capacity, out int used, IntPtr async);
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    [DllImport("winusb.dll", SetLastError=true)]
    static extern bool WinUsb_Initialize(SafeFileHandle file, out IntPtr usb);
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    [DllImport("winusb.dll", SetLastError=true)]
    static extern bool WinUsb_QueryInterfaceSettings(IntPtr usb, byte alt, [Out] byte[] descriptor);
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    [DllImport("winusb.dll", SetLastError=true)]
    static extern bool WinUsb_ControlTransfer(IntPtr usb, Setup request, [Out] byte[] data,
        uint size, out uint used, IntPtr async);
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    [DllImport("winusb.dll")]
    static extern bool WinUsb_Free(IntPtr usb);

    [StructLayout(LayoutKind.Sequential, Pack=1)]
    struct Setup
    {
        public byte Type, Request;
        public ushort Value, Index, Length;
    }

    static void Require(bool ok, string reason)
    {
        if (!ok) throw new InvalidOperationException("STOP. " + reason);
    }

    static string[] Paths(string guid, string id)
    {
        Guid cls = new Guid(guid);
        char[] list = new char[32768];
        // PRESENT only. Never log instance IDs or symbolic links.
        Require(CM_Get_Device_Interface_ListW(ref cls, id, list, list.Length, 0) == 0, "PnP enumeration");
        return new string(list).Split(new char[]{'\0'}, StringSplitOptions.RemoveEmptyEntries);
    }

    // Hub reads only. Packed USB_NODE_CONNECTION_INFORMATION_EX, as in P03Hub.
    static void Read(SafeFileHandle hub, uint function, byte[] data, int minimum)
    {
        int used;
        Require(DeviceIoControl(hub, 0x220000 | (function << 2), data, data.Length,
            data, data.Length, out used, IntPtr.Zero) && used >= minimum, "Incomplete hub read");
    }

    static byte[] Connection(SafeFileHandle hub, byte port)
    {
        byte[] info = new byte[4096];
        info[0] = port;
        Read(hub, 274, info, 35);
        return info;
    }

    static byte[] Config(SafeFileHandle hub, byte port, byte index, int length)
    {
        Require(length >= 9 && length <= 8192, "Configuration length");
        byte[] buf = new byte[12 + length];
        buf[0] = port;
        buf[4] = 0x80;
        buf[5] = 6;
        buf[6] = index;
        buf[7] = 2;
        BitConverter.GetBytes((ushort)length).CopyTo(buf, 10);
        Read(hub, 260, buf, buf.Length);
        byte[] result = new byte[length];
        Array.Copy(buf, 12, result, 0, length);
        return result;
    }

    static void Same(byte[] a, byte[] b)
    {
        Require(BitConverter.ToInt32(b, 31) == 1, "Phone unavailable");
        for (int i = 4; i <= 26; i++) Require(a[i] == b[i], "Connection changed");
    }

    static void Snapshot(SafeFileHandle hub, byte port, byte[] info, bool before)
    {
        byte[] dev = new byte[18];
        Array.Copy(info, 4, dev, 0, 18);
        Require(BitConverter.ToUInt16(dev, 8) == 0x05ac && BitConverter.ToUInt16(dev, 10) == 0x12a8 &&
            BitConverter.ToUInt16(dev, 2) == 0x0210 && BitConverter.ToUInt16(dev, 12) == 0x1602 &&
            dev[7] == 64 && dev[17] > 0 && dev[17] <= 16, "Unexpected phone profile");
        byte[][] configs = new byte[dev[17]][];
        for (byte i = 0; i < configs.Length; i++)
        {
            byte[] header = Config(hub, port, i, 9);
            configs[i] = Config(hub, port, i, BitConverter.ToUInt16(header, 2));
        }
        Same(info, Connection(hub, port));
        UsbSnapshot.Analyze(dev, info[22], configs);
        Console.WriteLine("{0} count={1} active={2}", before ? "BEFORE" : "AFTER", dev[17], info[22]);
        int mask = 0;
        bool control = false, added = false;
        foreach (byte[] b in configs)
        {
            var link = new UsbSnapshot.Link();
            byte[] single = (byte[])dev.Clone();
            single[17] = 1;
            UsbSnapshot.Analyze(single, 0, new byte[][] {b}, link);
            bool extra = b[5] > 4;
            if (!extra) mask |= 1 << b[5];
            Console.WriteLine("cfg={0} new={1} mux={2} NCM-control={3} mux+Union+data={4}",
                b[5], extra, link.SawMux, link.SawNcm, link.Value != 0);
            if (before)
                Require(!link.SawNcm && (b[5] < 3 || link.SawMux), "Baseline differs from P05A");
            if (extra && link.SawNcm) control = true;
            if (extra && link.Value != 0)
            {
                added = true;
                Console.WriteLine("mux IF {0}, Union {1}->{2}, data alt {3}, OUT {4:X2} IN {5:X2}",
                    link.Mux, link.Control, link.Data, link.Alt, link.DataOut, link.DataIn);
            }
        }
        if (before)
            Require(mask == 30 && dev[17] == 4 && info[22] == 4, "Expected configurations 1-4, active 4");
        else
        {
            Console.WriteLine("New CDC-NCM control (02/0D): {0}", control);
            Console.WriteLine("New mux + CDC-NCM candidate: {0}", added);
        }
    }

    static void Request(string path, SafeFileHandle hub, byte port, byte[] initial)
    {
        // Exclusive access to MI_01 only. No fallback, detach, pipe or configuration changes.
        using (var file = CreateFileW(path, 0xc0000000, 0, IntPtr.Zero, 3, 0x40000000, IntPtr.Zero))
        {
            Require(!file.IsInvalid, "WinUSB open, Win32 " + Marshal.GetLastWin32Error());
            IntPtr usb;
            Require(WinUsb_Initialize(file, out usb), "WinUSB init, Win32 " + Marshal.GetLastWin32Error());
            try
            {
                byte[] d = new byte[9];
                Require(WinUsb_QueryInterfaceSettings(usb, 0, d) && d[0] == 9 && d[1] == 4 &&
                    d[2] == 1 && d[3] == 0 && d[4] == 2 && d[5] == 255 && d[6] == 254 && d[7] == 2,
                    "Expected usbmux MI_01");
                Require(!Console.IsInputRedirected && !Console.IsOutputRedirected, "Interactive console only");
                Console.WriteLine("One device-wide mode request may disconnect or hang the iPhone.");
                Console.Write("Owner only, all transfers idle. Type MODE4 to send once, Enter to cancel: ");
                Require(Console.ReadLine() == "MODE4", "Cancelled before transfer");
                Same(initial, Connection(hub, port));
                var setup = new Setup {Type=0xc0, Request=0x52, Value=0, Index=4, Length=1};
                uint used;
                bool ok = WinUsb_ControlTransfer(usb, setup, new byte[1], 1, out used, IntPtr.Zero);
                int error = Marshal.GetLastWin32Error();
                Console.WriteLine(ok ? "EP0 bytes=" + used : "EP0 Win32=" + error);
            }
            finally { WinUsb_Free(usb); }
        }
    }

    public static void Run(string muxId)
    {
        string[] mux = Paths("664be590-54bd-4964-8a8c-6cd1314f6dc2", muxId);
        Require(mux.Length == 1, "No unique Apple WinUSB path");
        string target = null;
        byte port = 0;
        byte[] initial = null;
        foreach (string path in Paths("f18a0e88-c30c-11d0-8815-00a0c906bed8", null))
        using (var hub = CreateFileW(path, 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero))
        {
            byte[] node = new byte[512];
            Read(hub, 258, node, 7);
            for (int i = 1; i <= node[6]; i++)
            {
                byte[] info = Connection(hub, (byte)i);
                if (BitConverter.ToInt32(info, 31) != 1 || BitConverter.ToUInt16(info, 12) != 0x05ac) continue;
                Require(target == null, "Multiple Apple devices");
                target = path;
                port = (byte)i;
                initial = info;
            }
        }
        Require(target != null, "No Apple device");
        using (var hub = CreateFileW(target, 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero))
        {
            Snapshot(hub, port, initial, true);
            Request(mux[0], hub, port, initial);
            // Removal may interrupt the transfer. Never resend, even on a timeout.
            var timer = Stopwatch.StartNew();
            bool gone = false;
            while (timer.ElapsedMilliseconds < 15000)
            {
                byte[] now = Connection(hub, port);
                int status = BitConverter.ToInt32(now, 31);
                if (status == 0) gone = true;
                if (status == 1 && now[22] != 0 && (gone ||
                    BitConverter.ToUInt16(now, 25) != BitConverter.ToUInt16(initial, 25)))
                {
                    Snapshot(hub, port, now, false);
                    return;
                }
                Thread.Sleep(50);
            }
            throw new InvalidOperationException("Inconclusive. No confirmed re-enumeration. Do not retry.");
        }
    }
}
