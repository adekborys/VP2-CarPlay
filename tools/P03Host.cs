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
        if (String.Join(",",a) != "1234,2,2,6,1/2/3 alt 1,2 no link A+H,no") throw new Exception("profile");
        byte[][] reversed = { link, Audio };
        a = UsbSnapshot.Analyze(Device,6,reversed);
        if (a[5] != "2 no link A+H" || a[6] != "alt 1") throw new Exception("value vs index");
        link[5] = 7;
        byte[] other = (byte[])Audio.Clone();
        other[5] = 4;
        if (UsbSnapshot.Analyze(Device,0,new byte[][] {link,other})[5] != "7 link")
            throw new Exception("fallback");
        link[5] = 6;
        byte[] combined = new byte[link.Length+18];
        Array.Copy(link,combined,link.Length);
        Array.Copy(Audio,9,combined,link.Length,18);
        combined[2] = (byte)combined.Length;
        combined[4] = 5;
        combined[5] = 2;
        combined[link.Length+11] = 4;
        a = UsbSnapshot.Analyze(Device,2,new byte[][] {other,combined});
        if (a[5] != "2 link A+H" || a[6] != "alt 1") throw new Exception("coexistence");
        byte[] conflict = new byte[combined.Length+7];
        Array.Copy(combined,conflict,combined.Length);
        conflict[2] = (byte)conflict.Length;
        conflict[5] = 6;
        conflict[link.Length+13] = 1;
        Array.Copy(new byte[] {7,5,130,3,8,0,1},0,conflict,combined.Length,7);
        Reject(conflict); // HID interrupt IN collides with NCM data alternate IN.
        conflict[combined.Length+2] = 131;
        if (UsbSnapshot.Analyze(Device,6,new byte[][] {Audio,conflict})[6] != "alt 1")
            throw new Exception("distinct HID endpoint");
        link[74] = 129;
        Reject(link);
        link[74] = 130;
        Console.WriteLine("PASS VP2 value 2, index fallback, coexistence, endpoint conflict and active alternate offer");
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
