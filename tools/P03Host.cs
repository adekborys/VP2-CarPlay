using System;
using VP2;

internal class UsbHost
{
    static readonly byte[] Device = { 18,1,0,2,0,0,0,64,172,5,52,18,0,1,0,0,0,2 };
    static void Reject(byte[] config)
    {
        try { UsbSnapshot.Analyze(Device, 6, new byte[][] { Audio, config }); }
        catch (InvalidOperationException) { return; }
        throw new Exception("invalid configuration accepted");
    }
    static readonly byte[] Audio = { 9,2,27,0,2,2,0,128,25, 9,4,0,0,0,1,0,0,0, 9,4,1,0,0,3,0,0,0 };
    static void Main()
    {
        byte[] link = { 9,2,86,0,3,6,0,128,25,
            9,4,1,0,2,255,254,2,0, 7,5,129,2,0,2,0, 7,5,1,2,0,2,0,
            8,11,2,2,2,13,0,0, 9,4,2,0,0,2,13,0,0, 5,36,6,2,3,
            9,4,3,0,0,10,0,0,0, 9,4,3,1,2,10,0,0,0, 7,5,130,2,0,2,0, 7,5,2,2,0,2,0 };
        byte[][] configs = { Audio, link };
        string[] a = UsbSnapshot.Analyze(Device, 2, configs);
        if (String.Join(",",a) != "1234,2,2,6,1/2/3 alt 1") throw new Exception("profile");
        for (int i = 0; i < link.Length; i++)
        {
            byte[] cut = new byte[i];
            Array.Copy(link, cut, i);
            Reject(cut);
        }
        link[53] = 4;
        if (UsbSnapshot.Analyze(Device,6,configs)[3] != "-") throw new Exception("union");
        link[53] = 3;
        link[72] = 0;
        Reject(link);
        link[72] = 7;
        link[5] = 2;
        Reject(link);
        Console.WriteLine("PASS USB profile, union, truncations, zero length and duplicate value");
    }
}
