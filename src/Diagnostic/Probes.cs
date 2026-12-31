using System;
using System.Runtime.InteropServices;

namespace VP2
{
    // Only CoreDLL is called. Do not activate optional drivers to probe for them.
    internal static class Probes
    {
        const string Core = "coredll.dll";
        [DllImport(Core)] static extern int GetVersionExW([In, Out] byte[] data);
        [DllImport(Core)] static extern void GetSystemInfo([Out] byte[] data);
        [DllImport(Core)] static extern void GlobalMemoryStatus([In, Out] byte[] data);
        [DllImport(Core)] static extern IntPtr GetDC(IntPtr window);
        [DllImport(Core)] static extern int ReleaseDC(IntPtr window, IntPtr dc);
        [DllImport(Core)] static extern int GetDeviceCaps(IntPtr dc, int index);
        [DllImport(Core)] static extern uint GetNearestColor(IntPtr dc, uint rgb);
        [DllImport(Core, CharSet=CharSet.Unicode)] static extern IntPtr GetModuleHandleW(string name);
        [DllImport(Core, CharSet=CharSet.Unicode)] static extern IntPtr GetProcAddressW(IntPtr module, string name);
        [DllImport(Core, CharSet=CharSet.Unicode)] static extern uint GetFileAttributesW(string path);
        [DllImport(Core, CharSet=CharSet.Unicode)]
        static extern IntPtr FindFirstDevice(int search, string name, [In, Out] byte[] info);
        [DllImport(Core)] static extern int FindClose(IntPtr search);

        static string Device(string pattern)
        {
            // CE32 DEVMGR_DEVICE_INFORMATION. Only retain the search result.
            byte[] info = new byte[12 + 2 * (6 + 3 * 260)];
            BitConverter.GetBytes(info.Length).CopyTo(info, 0);
            IntPtr search = FindFirstDevice(0, pattern, info); // DeviceSearchByLegacyName
            if (search == new IntPtr(-1) || search == IntPtr.Zero) return "unseen / ?";
            return FindClose(search) != 0 ? "listed" : "close error";
        }

        internal static readonly string[] Titles = {
            "System", "System libraries", "Graphics API", "USB", "Audio",
            "DSP", "DirectShow / video", "Apple accessory", "Device Manager"
#if P05C
            , "Apple media", "Connection evidence"
#endif
#if UKW_LAB
            , "USB lab only"
#endif
        };
        static readonly string[][] Catalog = {
            new string[] { "Windows CE", "CPU", "RAM free / total", "Display DC", "GDI levels R/G/B" },
            new string[] { Core, "gwes.dll", "ole32.dll", "mscoree3_5.dll", "ddi_jacinto_conti.dll" },
            new string[] { "BitBlt", "StretchBlt", "StretchDIBits", "CreateDIBSection", "AlphaBlend" },
            new string[] { "usbd.dll", "usbh_jacinto.dll", "usbhid.dll", "autousbmsc.dll", "MtpHostUsbCdd.dll" },
            new string[] { "waveapi.dll", "wavedev2_champ.dll", "entAudioCore.dll", "entAudioRouter.dll", "msdmo.dll" },
            new string[] { "dsplinkapi.dll", "dspbioslink.dll", "dspload_jacinto.dll", "dspmanager.dll", "entVideoSink.dll" },
            new string[] { "quartz.dll", "mp4parser.dll", "entVideoAppCE.dll", "adeaacdecoder.dll", "adesbcdmo.dll" },
            new string[] { "IPDACPAPI.dll", "ENTIPODDRM.dll", "IPDSVC.dll", "IPDApi.dll", "IPDHID.dll" },
            new string[] { "IPD1:", "ICI1:", "IHD*", "HID*", "UKW0:" }
#if P05C
            , new string[] { "IHDAPI.dll", "MediaCore.dll", "entAudioSDK_API.dll", "HFPSvc.dll", "entMediaApp.dll" }
            , new string[] { "IHD* registration", "iPhone link", "USB config / alt", "USB transport", "ACP version / status" }
#endif
#if UKW_LAB
            , new string[] { "Stock model", "Active value", "Active offers", "Mux + NCM", "Interfaces" }
#endif
        };

        internal static string Label(int page, int row) { return Catalog[page][row]; }

        internal static string Cpu(byte[] info)
        {
            ushort arch = BitConverter.ToUInt16(info, 0);
            string name = arch == 5 ? "ARM" : arch == 0 ? "x86" : "arch " + arch;
            return name + " / type " + BitConverter.ToUInt32(info, 24);
        }

        internal static string Memory(byte[] data)
        {
            uint total = BitConverter.ToUInt32(data, 8), free = BitConverter.ToUInt32(data, 12);
            if (total == 0 || free > total) return "?";
            return (free / 1024) + " / " + (total / 1024) + " KiB";
        }

        static string Levels(IntPtr dc)
        {
            // Sample the DC's quantization. This cannot identify memory channel order.
            int[] count = new int[3];
            uint last = 0;
            for (uint i = 0; i < 256; i++)
            {
                uint c = GetNearestColor(dc, i * 0x010101);
                if (c == UInt32.MaxValue) return "?";
                for (int j = 0; j < 3; j++)
                    if (i == 0 || ((last ^ c) & (255u << (8 * j))) != 0) count[j]++;
                last = c;
            }
            return count[0] + " / " + count[1] + " / " + count[2];
        }

        static string SystemValue(int row)
        {
            // 32-bit CE, little endian. OSVERSIONINFOW includes 128 WCHARs.
            if (row == 0)
            {
                byte[] os = new byte[276];
                os[0] = 20;
                os[1] = 1;
                if (GetVersionExW(os) == 0) return "?";
                return BitConverter.ToUInt32(os, 4) + "." + BitConverter.ToUInt32(os, 8)
                    + " build " + BitConverter.ToUInt32(os, 12);
            }
            if (row == 1)
            {
                byte[] info = new byte[36];
                GetSystemInfo(info);
                return Cpu(info);
            }
            if (row == 2)
            {
                byte[] mem = new byte[32];
                mem[0] = 32;
                GlobalMemoryStatus(mem);
                return Memory(mem);
            }
            IntPtr dc = GetDC(IntPtr.Zero);
            if (dc == IntPtr.Zero) return "?";
            try
            {
                if (row == 4) return Levels(dc);
                int w = GetDeviceCaps(dc, 8), h = GetDeviceCaps(dc, 10);
                int bits = GetDeviceCaps(dc, 12), planes = GetDeviceCaps(dc, 14);
                if (w <= 0 || h <= 0 || bits <= 0 || planes <= 0) return "?";
                return w + "x" + h + " / " + bits + "b x " + planes + "pl";
            }
            finally { ReleaseDC(IntPtr.Zero, dc); }
        }

        internal static string[] Read(int page)
        {
#if UKW_LAB
            if (page == 9) return UsbSnapshot.Read();
#endif
            string[] results = new string[Catalog[page].Length];
            for (int i = 0; i < results.Length; i++)
            {
                string name = Label(page, i);
                try
                {
#if P05C
                    if (page == 10) results[i] = i == 0 ? Device("IHD*") : "unknown";
                    else
#endif
                    if (page == 8) results[i] = Device(name);
                    else if (page == 0) results[i] = SystemValue(i);
                    else if (page == 2)
                    {
                        IntPtr module = GetModuleHandleW(Core);
                        results[i] = module == IntPtr.Zero ? "?" :
                            GetProcAddressW(module, name) == IntPtr.Zero ? "unresolved" : "export";
                    }
                    else if (GetModuleHandleW(name) != IntPtr.Zero) results[i] = "mapped";
                    else
                    {
                        uint flags = GetFileAttributesW(@"\Windows\" + name);
                        results[i] = flags == UInt32.MaxValue || (flags & 16) != 0 ? "unseen" : "file";
                    }
                }
                catch (Exception) { results[i] = "?"; }
            }
            return results;
        }
    }
}
