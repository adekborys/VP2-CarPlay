// SPDX-License-Identifier: GPL-3.0-only
// Offline event model of NBT find_carplay/carplay_request. No USB or OS backend.
namespace VP2
{
    internal sealed class UsbModePlan
    {
        internal enum Step { Scan, AwaitRemoval, AwaitArrival, SelectConfig, Parameters, Format, Size, SelectAlt, Ready, Hold }
        internal Step State = Step.Scan;
        internal UsbSnapshot.Link Link;
        internal byte[] Setup;
        internal byte[] Payload;
        int generation;
        long deadline;
        bool requested;

        internal void Stop()
        {
            State = Step.Hold;
            Link = null;
            Setup = null;
            Payload = null;
        }
        internal void Tick(long now)
        {
            if (State != Step.Scan && State != Step.Ready && now >= deadline) Stop();
        }
        internal void Removed(int id, long now)
        {
            Tick(now);
            if (id != generation) return;
            Setup = null;
            Payload = null;
            Link = null;
            if (State == Step.AwaitRemoval) State = Step.AwaitArrival;
            else Stop();
        }
        internal void Observe(int id, long now, bool exclusive, byte[] device, byte active,
                              byte[][] configurations, int currentAlt)
        {
            Tick(now);
            if (State == Step.Hold) return;
            bool scanning = State == Step.Scan || State == Step.AwaitArrival;
            if (!exclusive || id <= 0 || (State == Step.AwaitArrival ? id <= generation :
                State != Step.Scan && id != generation) || (!scanning && State != Step.SelectConfig && State != Step.SelectAlt))
            { Stop(); return; }
            UsbSnapshot.Link link = new UsbSnapshot.Link();
            try { UsbSnapshot.Analyze(device, active, configurations, link); }
            catch (System.InvalidOperationException) { Stop(); return; }
            if (State == Step.Scan || State == Step.AwaitArrival) deadline = now + 3000;
            generation = id;
            if (link.Value == 0)
            {
                if (requested || !link.SawMux || link.SawNcm || State != Step.Scan) { Stop(); return; }
                requested = true;
                Setup = new byte[] { 0xc0,0x52,0,0,4,0,1,0 };
                State = Step.AwaitRemoval;
                return;
            }
            if (link.Alt != 1 || (link.MuxPacket != 64 && link.MuxPacket != 512) ||
                (link.DataPacket != 64 && link.DataPacket != 512))
            { Stop(); return; }
            if (!scanning && (active != link.Value || link.Value != Link.Value ||
                link.Control != Link.Control || link.Data != Link.Data || link.Mux != Link.Mux ||
                link.MuxIn != Link.MuxIn || link.MuxOut != Link.MuxOut ||
                link.DataIn != Link.DataIn || link.DataOut != Link.DataOut ||
                link.MuxPacket != Link.MuxPacket || link.DataPacket != Link.DataPacket))
            { Stop(); return; }
            Link = link;
            if (active != link.Value)
            {
                Setup = new byte[] { 0,9,(byte)link.Value,0,0,0,0,0 };
                State = Step.SelectConfig;
            }
            else if (State == Step.SelectAlt)
            {
                if (currentAlt != link.Alt) { Stop(); return; }
                Setup = null;
                State = Step.Ready;
            }
            else if (currentAlt == 0)
            {
                Setup = new byte[] { 0xa1,0x80,0,0,(byte)link.Control,0,28,0 };
                State = Step.Parameters;
            }
            else Stop(); // Unknown or already streaming. Never displace an existing owner.
        }
        int inputSize;
        internal void Complete(int id, long now, bool ok, byte[] reply)
        {
            Tick(now);
            if (!ok || id != generation || Link == null) { Stop(); return; }
            if (State == Step.Parameters)
            {
                if (reply == null || reply.Length != 28 || System.BitConverter.ToUInt16(reply,0)!=28 ||
                    (reply[2]&1)==0 || System.BitConverter.ToUInt32(reply,4)<2048 ||
                    System.BitConverter.ToUInt32(reply,16)<2048 ||
                    !Layout(reply,8) || !Layout(reply,20))
                { Stop(); return; }
                inputSize = (int)System.Math.Min(16384u,System.BitConverter.ToUInt32(reply,4));
                if ((reply[2]&2)!=0)
                {
                    Setup = new byte[] { 0x21,0x84,0,0,(byte)Link.Control,0,0,0 };
                    State = Step.Format;
                    return;
                }
            }
            else if (State == Step.Size)
            {
                Payload = null;
                Setup = new byte[] { 1,11,(byte)Link.Alt,0,(byte)Link.Data,0,0,0 };
                State = Step.SelectAlt;
                return;
            }
            else if (State != Step.Format) { Stop(); return; }
            Setup = new byte[] { 0x21,0x86,0,0,(byte)Link.Control,0,4,0 };
            Payload = System.BitConverter.GetBytes(inputSize);
            State = Step.Size;
        }
        // Restrict the lab peer to the NBT fixture's NDP at 12, payload at 28.
        static bool Layout(byte[] reply, int offset)
        {
            return System.BitConverter.ToUInt16(reply,offset)==4 &&
                   System.BitConverter.ToUInt16(reply,offset+2)==0 &&
                   System.BitConverter.ToUInt16(reply,offset+4)==4;
        }
    }
}
