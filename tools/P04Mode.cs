using System;
using System.Collections.Generic;
using VP2;
using Step = VP2.UsbModePlan.Step;

class ModeCheck
{
    static void Check(bool ok) { if (!ok) throw new Exception("offline mode"); }
    // Reproduce only the measured topology. All other fields including EPs are synthetic.
    static byte[] Config(int value, int packet)
    {
        List<byte> b = new List<byte>(new byte[]{9,2,0,0,0,(byte)value,0,128,50});
        if (value==2)
        {
            b.AddRange(new byte[]{9,4,0,0,0,1,1,0,0, 9,4,1,0,0,1,2,0,0,
                9,4,1,1,1,1,2,0,0, 7,5,129,1,64,0,1, 9,4,2,0,1,3,0,0,0, 7,5,131,3,8,0,4});
            b[4]=3;
        }
        else
        {
            b.AddRange(new byte[]{9,4,0,0,3,6,1,1,0, 7,5,129,2,64,0,0, 7,5,2,2,64,0,0, 7,5,131,3,8,0,1});
            b[4]=1;
            if (value>=3)
            {
                b.AddRange(new byte[]{9,4,1,0,2,255,254,2,0});
                Pair(b,133,4,packet);
                b[4]++;
            }
            if (value==4 || value==6)
            {
                b.AddRange(new byte[]{9,4,2,0,0,255,253,1,0});
                for (byte a=1;a<=2;a++)
                {
                    b.AddRange(new byte[]{9,4,2,a,2,255,253,1,0});
                    Pair(b,134,5,packet);
                }
                b[4]++;
            }
            if (value>=5)
            {
                byte c=b[4], d=(byte)(c+1);
                b.AddRange(new byte[]{9,4,c,0,0,2,13,0,0, 5,36,6,c,d,
                    9,4,d,0,0,10,0,1,0, 9,4,d,1,2,10,0,1,0});
                Pair(b,135,6,packet);
                b[4]+=2;
            }
        }
        b[2]=checked((byte)b.Count);
        return b.ToArray();
    }
    static void Pair(List<byte> b,byte rx,byte tx,int n)
    {
        foreach (byte a in new byte[]{rx,tx})
            b.AddRange(new byte[]{7,5,a,2,(byte)n,(byte)(n>>8),0});
    }
    static void Main()
    {
        byte[] bos={5,15,25,0,1,20,16,4,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};
        Check(Hub.Bos(bos)=="BOS bytes 25, capability types 04/20");
        bos[5]=0;
        try { Hub.Bos(bos); throw new Exception("BOS"); }
        catch (InvalidOperationException) {}
        byte[] dev = {18,1,1,2,0,0,0,64,172,5,168,18,0,1,0,0,0,4};
        foreach (int packet in new int[]{64,512})
        {
            byte[][] all = new byte[6][];
            for (int i=0;i<6;i++) all[i]=Config(i+1,packet);
            byte[][] initial={all[0],all[1],all[2],all[3]};
            dev[17]=4;
            string[] a=UsbSnapshot.Analyze(dev,4,initial);
            Check(a[2]=="2" && a[3]=="-" && a[5]=="2 no link A+H");
            System.IO.TextWriter output=Console.Out;
            System.IO.StringWriter report=new System.IO.StringWriter();
            Console.SetOut(report);
            Hub.Detail(dev,initial,"BOS unavailable");
            Console.SetOut(output);
            Check(report.ToString().Contains("alt 2 class FF/FD/01 endpoints 2") &&
                  report.ToString().Contains("EP 85 IN bulk maxPacket "+packet));
            UsbModePlan p=new UsbModePlan();
            p.Observe(1,0,true,dev,4,initial,-1);
            Check(p.State==Step.AwaitRemoval && BitConverter.ToString(p.Setup)=="C0-52-00-00-04-00-01-00");
            p.Removed(1,10);
            Check(p.State==Step.AwaitArrival && p.Setup==null);
            dev[17]=6;
            p.Observe(2,100,true,dev,2,all,-1);
            Check(p.State==Step.SelectConfig && p.Setup[2]==6);
            p.Observe(2,200,true,dev,6,all,0);
            Check(p.State==Step.Parameters && p.Setup[4]==3);
            byte[] ntb={28,0,3,0,0,128,0,0,4,0,0,0,4,0,0,0,0,64,0,0,4,0,0,0,4,0,1,0};
            p.Complete(2,210,true,ntb);
            Check(p.State==Step.Format && p.Setup[1]==0x84);
            p.Complete(2,220,true,null);
            Check(p.State==Step.Size && BitConverter.ToInt32(p.Payload,0)==16384);
            p.Complete(2,230,true,null);
            Check(p.State==Step.SelectAlt && p.Setup[4]==4);
            p.Observe(2,300,true,dev,6,all,1);
            Check(p.State==Step.Ready && p.Link.Mux==1 && p.Link.Control==3 &&
                  p.Link.MuxIn==133 && p.Link.MuxOut==4 && p.Link.DataIn==135 && p.Link.DataOut==6);
            Console.WriteLine("READY {0} {1}",p.Link.MuxPacket,p.Link.DataPacket);
            p.Removed(2,400);
            Check(p.State==Step.Hold && p.Link==null);
            p=new UsbModePlan();
            p.Observe(3,0,true,dev,6,all,0);
            Check(p.State==Step.Parameters && p.Setup[1]==0x80);
            ntb[2]=2;
            p.Complete(3,10,true,ntb);
            Check(p.State==Step.Hold && p.Setup==null);
            all[4][all[4].Length-1-14-18]=99;
            dev[17]=5;
            p=new UsbModePlan();
            p.Observe(3,0,true,dev,2,new byte[][]{all[0],all[1],all[2],all[3],all[4]},0);
            Check(p.State==Step.Hold);
            dev[17]=4;
            for(int i=0;i<4;i++)
            {
                p=new UsbModePlan();
                p.Observe(1,0,i!=0,dev,4,initial,-1);
                if (i==1) p.Tick(3000);
                if (i>=2) { p.Removed(1,200); p.Observe(i==2?1:2,300,true,dev,4,initial,0); }
                Check(p.State==Step.Hold && p.Setup==null);
            }
        }
        Console.WriteLine("PASS simulated mode, busy, timeout, stale generation, missing NCM, bad Union, removal");
    }
}
