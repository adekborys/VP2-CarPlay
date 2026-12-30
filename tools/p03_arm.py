"""Private CE ARM/Thumb build. Only generated Ethernet and video enter this image."""
import hashlib
import ipaddress
import plistlib
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02c_replay as replay

nbt, arm, lab = replay.nbt, replay.arm, replay.lab
out = lab.ROOT/"local/p03"
src = replay.src


def packet(payload):
    # Lab envelope only. AirPlay setup ordinarily uses a negotiated control stream.
    addresses = b"".join(ipaddress.IPv6Address("fe80::"+s).packed for s in ("2", "1"))
    size = 8+len(payload)
    udp = struct.pack(">4H", 49152, 49153, size, 0)+payload
    data = addresses+struct.pack(">II", size, 17)+udp+bytes(size % 2)
    total = sum(x for x, in struct.iter_unpack(">H", data))
    while total >> 16:
        total = (total & 65535)+(total >> 16)
    udp = udp[:6]+struct.pack(">H", 65535-total or 65535)+payload
    eth = bytes.fromhex("02000000000102000000000286dd")
    frame = eth+struct.pack(">IHBB", 6 << 28, size, 17, 64)+addresses+udp
    return (struct.pack("<4s4H4s6H", b"NCMH", 12, 0, len(frame)+28, 12, b"NCM0",
                        16, 0, 28, len(frame), 0, 0)+frame)


def inputs():
    nbt.OUT.mkdir(parents=True, exist_ok=True)
    replay.fixture()
    frames, params = [], {}
    for unit in re.split(b"\x00\x00+\x01", (nbt.OUT/"direct.h264").read_bytes()):
        if not unit:
            continue
        kind = unit[0] & 31
        if kind in (7, 8):
            params[kind] = unit
            continue
        if kind == 9:
            frames.append(bytearray())
        frames[-1].extend(struct.pack(">I", len(unit))+unit)
    sps, pps = params[7], params[8]
    avcc = (b"\x01"+sps[1:4]+b"\xff\xe1"+struct.pack(">H", len(sps))+sps+
            b"\x01"+struct.pack(">H", len(pps))+pps)
    plist = plistlib.dumps(dict(width=800, height=480, avcC=avcc), fmt=plistlib.FMT_BINARY)
    fixture = b"".join(struct.pack(">I", len(f))+f for f in frames)
    (out/"stream.dat").write_bytes(fixture)
    def array(name, raw):
        return "static const unsigned char "+name+"[] = {"+",".join(map(str, raw))+"};\n"
    (out/"payload.h").write_text(array("expected_sha", hashlib.sha256(fixture).digest())+
        array("ntb", packet(plist))+f"#define EXPECTED_PARAMS {8+len(sps)+len(pps)}\n", "ascii")
    return avcc, fixture


def stage():
    # Pin, retain upstream notices and keep POSIX I/O, logging and QNX services out.
    def part(name, start, end=None):
        s = (nbt.CP/("cp_"+name+".c")).read_text("utf8")
        a = s.index(start)
        return s[:s.index("#include")]+s[a:s.index(end, a) if end else None]
    screen = part("screen", "static void config(", "static int read_all")
    parts = ["/* VP2-CarPlay P03, modified 2026-12-30 for RAM-only replay. */\n",
             part("util", "void put16(", "void tohex("),
             part("lockdown", "static int mux_send(", "/* one whole frame"),
             part("iap2", "static unsigned char csum(", "static int outstanding"),
             part("iap2", "static unsigned prm(", "static unsigned prm_str"),
             part("iap2", "static const unsigned char* prm_find", "/* The one link"),
             part("airplay", "static int tlv_get(", "static void tlv_byte"),
             part("ncm", "#define NTH16", "static struct netif"),
             part("ncm", "static unsigned char g_rx", "static FILE* g_pcap"),
             part("ncm", "static void frame_in("),
             part("screen", "static unsigned char g_params", "static unsigned long long g_frames"),
             screen.replace("hexdump(\"configuration\", b, n < 64 ? n : 64);", "")
                   .replace("fifo_write(g_params, g_params_n);", "")]
    (out/"nbt_parts.inc").write_text("\n".join(parts), "utf8")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    for tree in nbt.PINS:
        nbt.verify(tree)
    out.mkdir(parents=True, exist_ok=True)
    stage()
    inputs()
    lw = nbt.LWIP/"src"
    tls = nbt.TLS/"library"
    inc = ["-DBATCH=4", "-DVP2_DIRECT", "-DVP2_NTB", '-DMBEDTLS_CONFIG_FILE="vp2_mbed.h"']
    inc += ["-I"+str(p) for p in (
        out, src, nbt.CP, lab.SANTA/"include", lab.SANTA/"decoder", lw/"include", nbt.TLS/"include")]
    units = "init def inet_chksum ip mem memp netif pbuf stats udp ipv6/ip6 ipv6/ip6_addr ipv6/nd6 ipv6/ethip6 ipv6/icmp6"
    sources = [src/"direct.c", src/"offline.c", lab.SANTA/"decoder/h264sw.c",
               lab.SANTA/"decoder/yuv565.c", tls/"sha256.c", tls/"platform_util.c",
               lw/"netif/ethernet.c"]+[lw/"core"/(n+".c") for n in units.split()]
    image, symbols = arm.build(output=out, fixture="stream.dat", includes=inc, sources=sources,
        thumb_source=nbt.CP/"cp_bplist.c", target="VP2NativeLab.exe")
    print("PE ARM/Thumb", hashlib.sha256(image).hexdigest(), flush=True)
    for name in ("fixture", "ntb"):
        # Corrupt one byte in a private memory copy. The embedded video digest
        # and lwIP UDP checksum must independently stop setup before window creation.
        pos = symbols[name]-arm.BASE-4096+512
        if name == "ntb":
            pos += 28+14+40+8
        damaged = bytearray(image)
        damaged[pos] ^= 1
        replay.emulator.emulate(bytes(damaged), symbols, 400, 240, "reject", direct=True)
        print("Rejected corrupted", name)
    for stop, w, h in (("tap",400,240), ("focus",800,480), ("esc",480,272), ("timeout",400,300)):
        result = replay.emulator.emulate(image, symbols, w, h, stop, direct=True)
        if stop != "timeout":
            assert result == 0x43d31801


if __name__ == "__main__":
    main()
