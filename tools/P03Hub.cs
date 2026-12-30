// Desktop Windows only. Query the hub stack, never open or reconfigure a phone.
using System;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
using VP2;

internal static class Hub
{
    [StructLayout(LayoutKind.Sequential)]
    struct Interface { public int size; public Guid guid; public int flags; public IntPtr reserved; }
    [DllImport("setupapi.dll", CharSet=CharSet.Unicode)]
    static extern IntPtr SetupDiGetClassDevsW(ref Guid guid, IntPtr name, IntPtr parent, int flags);
    [DllImport("setupapi.dll", SetLastError=true)]
    static extern bool SetupDiEnumDeviceInterfaces(IntPtr set, IntPtr dev, ref Guid guid, int i, ref Interface item);
    [DllImport("setupapi.dll", CharSet=CharSet.Unicode)]
    static extern bool SetupDiGetDeviceInterfaceDetailW(IntPtr set, ref Interface item, IntPtr path,
        int size, out int needed, IntPtr dev);
    [DllImport("setupapi.dll")] static extern bool SetupDiDestroyDeviceInfoList(IntPtr set);
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode)]
    static extern SafeFileHandle CreateFileW(string path, uint access, uint share, IntPtr sa,
        uint create, uint flags, IntPtr template);
    [DllImport("kernel32.dll")]
    static extern bool DeviceIoControl(SafeFileHandle h, uint code, byte[] input, int ilen,
        [Out] byte[] output, int olen, out int bytes, IntPtr async);

    static void Require(bool ok) { if (!ok) throw new InvalidOperationException(); }
    static int Query(SafeFileHandle h, uint function, byte[] data)
    {
        int bytes;
        Require(DeviceIoControl(h, 0x220000 | (function << 2), data, data.Length,
            data, data.Length, out bytes, IntPtr.Zero));
        return bytes;
    }
    static byte[] Connection(SafeFileHandle h, int port)
    {
        byte[] info = new byte[4096]; // packed USB_NODE_CONNECTION_INFORMATION_EX plus pipes
        info[0] = (byte)port;
        Require(Query(h, 274, info) >= 35);
        return info;
    }
    static byte[] Descriptor(SafeFileHandle h, int port, int type, int index, int size)
    {
        Require((type == 2 && size >= 9 || type == 15 && index == 0 && size >= 5) && size <= 8192);
        byte[] request = new byte[12+size]; // GET_DESCRIPTOR CONFIGURATION or BOS only
        request[0] = (byte)port;
        request[4] = 128;
        request[5] = 6;
        request[6] = (byte)index;
        request[7] = (byte)type;
        BitConverter.GetBytes((ushort)size).CopyTo(request,10);
        Require(Query(h, 260, request) == request.Length);
        byte[] config = new byte[size];
        Array.Copy(request, 12, config, 0, size);
        return config;
    }
    internal static string Bos(byte[] b)
    {
        Require(b.Length >= 5 && b[0] == 5 && b[1] == 15 && BitConverter.ToUInt16(b,2) == b.Length);
        string result = "BOS bytes " + b.Length + ", capability types";
        int count = 0;
        for (int p=5; p<b.Length; p+=b[p])
        {
            Require(p+3<=b.Length && b[p]>=3 && p+b[p]<=b.Length && b[p+1]==16);
            result += " " + b[p+2].ToString("X2") + "/" + b[p];
            count++; // Never print ContainerID, platform UUIDs or arbitrary payloads.
        }
        Require(count == b[4]);
        return result;
    }
    internal static void Detail(byte[] device, byte[][] configs, string bos)
    {
        Console.WriteLine("Device {0}",BitConverter.ToString(device));
        Console.WriteLine("VID 05AC bcdUSB {0:X4} bcdDevice {1:X4} EP0 field {2}, configurations {3}",
            BitConverter.ToUInt16(device,2),BitConverter.ToUInt16(device,12),device[7],device[17]);
        Console.WriteLine(bos);
        string[] types = {"control","isochronous","bulk","interrupt"};
        foreach (byte[] b in configs) // already validated by UsbSnapshot
        {
            int cls = -1;
            for (int p=0; p<b.Length; p+=b[p])
            {
                int n=b[p], type=b[p+1];
                if (type==2) Console.WriteLine("config {0} interfaces {1} bytes {2}",b[5],b[4],b.Length);
                if (type==4)
                {
                    cls=b[p+5];
                    Console.WriteLine("  if {0} alt {1} class {2:X2}/{3:X2}/{4:X2} endpoints {5}",
                        b[p+2],b[p+3],cls,b[p+6],b[p+7],b[p+4]);
                }
                if (type==5)
                    Console.WriteLine("    EP {0:X2} {1} {2} maxPacket {3} interval {4}",b[p+2],
                        b[p+2]>=128?"IN":"OUT",types[b[p+3]&3],BitConverter.ToUInt16(b,p+4)&2047,b[p+6]);
                bool safe = type==2 || type==4 || type==5 || type==11 || type==48 ||
                    (type==33 && cls==3) || ((type==36 || type==37) && (cls==1 || cls==2 || cls==10));
                Console.WriteLine("    @{0} type {1:X2} len {2} {3}",p,type,n,
                    safe ? BitConverter.ToString(b,p,n) : "[payload omitted]");
            }
        }
    }
    static int Inspect(string path, bool detail)
    {
        using (SafeFileHandle h = CreateFileW(path, 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero))
        {
            Require(!h.IsInvalid);
            byte[] hub = new byte[512];
            Require(Query(h, 258, hub) >= 7);
            int matches = 0;
            for (int i = 1; i <= hub[6]; i++)
            {
                byte[] info = Connection(h, i);
                if (BitConverter.ToInt32(info,31) != 1 || info[24] != 0 ||
                    BitConverter.ToUInt16(info,12) != 0x05ac) continue;
                byte[] device = new byte[18];
                Array.Copy(info,4,device,0,18);
                Require(device[17] > 0 && device[17] <= 16);
                byte[][] configs = new byte[device[17]][];
                for (int j = 0; j < configs.Length; j++)
                {
                    byte[] header = Descriptor(h,i,2,j,9);
                    configs[j] = Descriptor(h,i,2,j,BitConverter.ToUInt16(header,2));
                }
                string bos = "BOS not advertised";
                if (detail && BitConverter.ToUInt16(device,2) >= 0x0201)
                    try
                    {
                        byte[] header = Descriptor(h,i,15,0,5);
                        bos = Bos(Descriptor(h,i,15,0,BitConverter.ToUInt16(header,2)));
                    }
                    catch (InvalidOperationException) { bos = "BOS unavailable or invalid"; }
                byte[] end = Connection(h,i);
                for (int j = 4; j <= 26; j++) Require(info[j] == end[j]);
                Require(BitConverter.ToInt32(end,31) == 1);
                string[] report = UsbSnapshot.Analyze(device, info[22], configs);
                Console.WriteLine("Apple PID, PC active, first Audio+HID, mux+NCM, interfaces, VP2 model, PC active offers = " + String.Join(" | ", report));
                if (detail) Detail(device,configs,bos);
                else foreach (byte[] b in configs)
                {
                    Console.WriteLine("config {0} interfaces {1}", b[5], b[4]);
                    for (int p = 9; p < b.Length; p += b[p])
                        if (b[p+1] == 4) Console.WriteLine("  if {0} alt {1} class {2:X2}/{3:X2}/{4:X2} endpoints {5}",
                            b[p+2], b[p+3], b[p+5], b[p+6], b[p+7], b[p+4]);
                }
                matches++;
            }
            return matches;
        }
    }
    static int Main(string[] args)
    {
        if (args.Length != 1 || (args[0] != "--apple-pc" && args[0] != "--apple-detail")) return 2;
        Guid guid = new Guid("f18a0e88-c30c-11d0-8815-00a0c906bed8");
        IntPtr set = SetupDiGetClassDevsW(ref guid, IntPtr.Zero, IntPtr.Zero, 18);
        if (set == new IntPtr(-1)) return 3;
        int hubs = 0, matches = 0, failures = 0;
        IntPtr buffer = Marshal.AllocHGlobal(4096);
        try
        {
            for (int i = 0; ; i++)
            {
                Interface item = new Interface();
                item.size = Marshal.SizeOf(item);
                if (!SetupDiEnumDeviceInterfaces(set,IntPtr.Zero,ref guid,i,ref item))
                {
                    if (Marshal.GetLastWin32Error() != 259) failures++;
                    break;
                }
                hubs++;
                int needed;
                Marshal.WriteInt32(buffer, IntPtr.Size == 8 ? 8 : 6);
                if (!SetupDiGetDeviceInterfaceDetailW(set,ref item,buffer,4096,out needed,IntPtr.Zero))
                { failures++; continue; }
                try { matches += Inspect(Marshal.PtrToStringUni(new IntPtr(buffer.ToInt64()+4)),args[0]=="--apple-detail"); }
                catch (InvalidOperationException) { failures++; }
            }
        }
        finally { Marshal.FreeHGlobal(buffer); SetupDiDestroyDeviceInfoList(set); }
        Console.WriteLine("PC hubs {0}, Apple devices parsed {1}, incomplete hubs {2}", hubs, matches, failures);
        return failures == 0 && hubs > 0 ? 0 : 4;
    }
}
