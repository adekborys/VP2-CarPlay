"""Offline ARM call map for the pinned 13.00.80.01 image. Never load OEM modules."""
from pathlib import Path
import re
import struct
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p03_factory import p01, rom, xip_text
from p04_factory import span

PE = ("ipdsvc", "entipoddrm", "mediacore", "entmediaapp", "cvtopcfiap", "usbhid",
      "entaudiosdk_api", "hfpsvc", "hs_vp2hmi")
XIP = ("ipdapi", "ipdacpapi", "ihdapi", "ipdhid", "entaudiocore", "entaudiorouter",
       "entprodaudioapp")


def modules():
    data = rom.image()  # verifies SHA-256 before parsing
    mods = {n.lower(): (r, m) for r in p01.xip(data, 0) for n, m in r["modules"].items()}
    exports = {n: m.get("exports", {}) for n, (_, m) in mods.items()}
    for name in XIP:
        r, m = mods[name+".dll"]
        t, entries = xip_text(data, r, m)
        delta = int(r["start"], 16) - int(r["base"], 16)
        o = p01.uint(data, int(m["toc"], 16)+24) + delta
        _, rva, _, _, base, _ = struct.unpack_from("<6I", data, o)
        imp = p01.uint(data, int(m["e32"], 16)+44) - rva
        yield name, t, entries, edges(t, 0, len(t), base-rva, imp, m, exports, rva)
    with zipfile.ZipFile(p01.ZIP) as z:
        path, = (p for p in z.namelist() if p.endswith("/4010107.FRG"))
        f = p01.load_parser()(zipfile.Path(z, path))
        for name in PE:
            item, = (r for r in f.records if (r.name or "").lower() == name+".dll")
            b = f.data[item.body_offset:item.body_offset+item.size]
            m = p01.pe(b)
            h = p01.uint(b, 60)
            rva, size, raw = struct.unpack_from("<3I", b, h+260)
            delta = rva-raw
            imp = p01.uint(b, h+128)-delta
            e = p01.uint(b, h+120)-delta
            base, _, _, funcs = struct.unpack_from("<4I", b, e+16)
            entries = {v: p01.uint(b, funcs-delta+4*(i-base))-delta
                       for i, v in m["exports"].items() if v}
            yield name, b, entries, edges(b, raw, raw+size, p01.uint(b, h+52), imp,
                                           m, exports, delta)


def edges(code, start, stop, base, imp, meta, exports, delta=0):
    # These modules keep the import descriptors and code in the first section.
    slots = {}
    for pos in range(imp, imp+20*len(meta["imports"]), 20):
        dll = p01.string(code, p01.uint(code, pos+12)-delta)
        for i, symbol in enumerate(meta["imports"][dll]):
            if isinstance(symbol, int):
                symbol = exports.get(dll.lower(), {}).get(symbol) or "#"+str(symbol)
            slots[base+p01.uint(code, pos+16)+4*i] = dll+"!"+symbol
    veneers = {}
    for match in re.finditer(re.escape(struct.pack("<3I", 0xe59fc004, 0xe59cc000, 0xe12fff1c)), code):
        at = match.start()
        if at % 4 == 0 and (slot := p01.uint(code, at+12)) in slots:
            veneers[at] = slots[slot]
    result = {}
    for pos in range(start, stop-3, 4):
        op = p01.uint(code, pos)
        if op >> 24 == 0xeb:
            target = pos+8+4*(((op & 0xffffff) ^ 0x800000)-0x800000)
            result[pos] = veneers.get(target, target)
    return result


# Short, reviewed spans only. Preserve the two offset conventions above.
RANGES = {
    "ipdsvc": [(0x17e08, 0x17ebc), (0x18bd8, 0x18bec), (0x18c3c, 0x18c50),
               (0x195f8, 0x19628), (0x19648, 0x19658), (0x19bf0, 0x19c14),
               (0x1ef14, 0x1efb4), (0x21414, 0x214a4), (0x215ec, 0x2163c),
               (0x2fc9c, 0x2fcc8), (0x31de0, 0x31e48), (0x32100, 0x32124),
               (0x36e54, 0x36e90), (0x36f74, 0x36fac), (0x3ef74, 0x3f030),
               (0x3f1c8, 0x3f1f0), (0x3f354, 0x3f3b8), (0x3f640, 0x3f668),
               (0x3fb90, 0x3fc94), (0x3fd9c, 0x3fdac), (0x3fe50, 0x3fe60),
               (0x408c0, 0x409a0), (0x41a38, 0x41a44), (0x42618, 0x426bc),
               (0x4a280, 0x4a350), (0x4a3a8, 0x4a480), (0x4a734, 0x4a788)],
    "ipdapi": [(0x190, 0x22c), (0x3554, 0x356c), (0x38e4, 0x392c),
               (0x489c, 0x48ac), (0x49b8, 0x49d8)],
    "ipdacpapi": [(0x178, 0x204), (0x218, 0x25c), (0x37c, 0x3cc), (0x4b0, 0x614)],
    "entipoddrm": [(0x1af0, 0x1b58), (0x1b80, 0x1c04), (0x1d5c, 0x1d94), (0x1e00, 0x1e28),
                   (0x1e78, 0x1ec0), (0x2040, 0x2080), (0x20f0, 0x21fc)],
    "ihdapi": [(0x1400, 0x1444), (0x158c, 0x1604), (0x18c4, 0x18d8)],
    "ipdhid": [(0x1ad4, 0x1af4), (0x2bcc, 0x2bec), (0x3274, 0x3284), (0x336c, 0x33ac),
               (0x3ce0, 0x3d90), (0x3e68, 0x3ee4), (0x6004, 0x6034),
               (0x6190, 0x61e8), (0x62c8, 0x6324), (0x6454, 0x6498),
               (0x73e8, 0x7418), (0x7644, 0x7678)],
    "entaudiosdk_api": [(0x3280, 0x32c0), (0x35e0, 0x3668)],
}

# Additional call sites discussed in the report, outside the displayed spans.
SITES = {
    "ipdsvc": {0x28148, 0x2dd0c, 0x37f88, 0x38038, 0x444c8, 0x44504},
    "ipdapi": {0x39e4, 0x4918},
    "ipdhid": {0x2ce8, 0x2db0},
    "entipoddrm": {0x1d74, 0x1d88, 0x1f38, 0x1f6c, 0x318c, 0x3424},
}


def commands(b):
    # IPDSvc: halfword jump table, PC+8 for the final ADD. The literal at
    # 40afc points into section 2. Print decoded fields, never payloads.
    h = p01.uint(b, 60)
    rva, _, raw = struct.unpack_from("<3I", b, h+300)
    table = p01.uint(b, 0x40afc) - p01.uint(b, h+52) - rva + raw
    for cmd, offset in [(16, 1280+145), (28, 190), (30, 209),
                        (32, 768+106), (34, 768+125), (36, 912),
                        (41, 38), (41, 57), (41, 76)]:
        case = 0x3f66c + p01.word(b, 0x3f668 + 2*(cmd-2))
        pos = table + offset
        sync, length, lingo, wire = struct.unpack_from(">HBBH", b, pos)
        print(f"  case {cmd} -> {case:x}, template {pos:x}, sync {sync:04x}, "
              f"length {length}, lingo {lingo}, command {wire:04x}")
    for marker in ("ff550200ee10", "ff5a"):
        print("  contiguous literal", marker, "count", b.count(bytes.fromhex(marker)))


if __name__ == "__main__":
    for name, code, entries, calls in modules():
        print(name, "PE file" if name in PE else "XIP text")
        for symbol, value in entries.items():
            if re.search("Play|Track|Art|ICI|Attach|Control|Report|Audio|Volume", symbol):
                print(f"  {value:x} {symbol}")
        if name == "ipdsvc":
            commands(code)
        for site, dest in calls.items():
            if site in SITES.get(name, ()):
                print(f"  {site:x} -> {hex(dest) if isinstance(dest, int) else dest}")
            elif isinstance(dest, int):
                if any(a <= site < z for a, z in RANGES.get(name, ())):
                    print(f"  {site:x} -> internal {dest:x}")
            elif re.search(r"^(ipd|ihd|entAudio|hs_entAudio|entAVconnection)|!"
                           r"(wave|ActivateDeviceEx|LoadDriver|CreateMutexW|ReleaseMutex)", dest, re.I) or (
                    name in ("ipdapi", "ipdacpapi", "ihdapi", "entipoddrm") and
                    dest.endswith(("!DeviceIoControl", "!CreateFileW", "!KernelIoControl"))):
                print(f"  {site:x} -> {dest}")
        for a, z in RANGES.get(name, ()):
            span(code, a, z)
