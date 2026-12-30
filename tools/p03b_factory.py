"""Check the stock selection path, USBD slots and PE shapes without executing OEM code."""
import hashlib
import io
from pathlib import Path
import struct
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p03_factory import audit, check, p01, rom, xip_text


def usb(data, regions):
    def module(name):
        return next((reg, mod) for reg in regions for n, mod in reg["modules"].items()
                    if n.lower() == name)

    lzx = rom.load_tool("upstream/wince-decompr/wincedecompr.py",
                        "42693ba5e756f664d2405bdaa2f6f9bc5671b5956439aeed581c8e7e89f2e72d")
    hive = rom.load_tool("upstream/window-ce-mips-carplay-starter/tools/hive.py",
                         "3a4e209aff9bb2bd0f8ee59911851c4e4ced9f382c7f54c83a8e0ff040b3379e")
    value = "bConfigurationValue"
    key = r"Drivers\USB\LoadClients\1452\Default\Default"
    for name in ("boot.hv", "default.hv"):
        item, = (r["files"][name] for r in regions if name in r["files"])
        raw = rom.decode(data, item, lzx)
        hive.open = lambda path, mode: io.BytesIO(raw)
        h = hive.Hive(name)
        hits = [(k, v) for k in h.keys if (v := h.value(k, value))]
        expected = [] if name == "boot.hv" else [(h.find_key(key), (4, struct.pack("<I", 2)))]
        check(hits == expected, "review USB configuration overrides")
        print(name, value, len(hits), "entries", key+" = 2" if hits else "")

    r, m = module("usbd.dll")
    t, exports = xip_text(data, r, m)
    host, _ = xip_text(data, *module("usbh_jacinto.dll"))
    for code, start, end, digest in (
        (host, 0x8cf0, 0x8db0, "9734016e3635bb559cda8013e43cfc547714e9aec234692077e4b9e210722d51"),
        (host, 0xd1a0, 0xd23c, "76fd563de60a6e0d834d0dc1c2da15bcef24159af03ad9d3361f046d4eae54c5"),
        (t, 0xf10, 0x1194, "349c8d207866b9c8e2fdeae6a4946c8f2f92382bb5bae60b90f2d9cb962fbcc4")):
        check(hashlib.sha256(code[start:end]).hexdigest() == digest, "review selector code")
    check(exports["HcdSelectConfiguration"] == 0xf10 and
          host.index("HcdSelectConfiguration".encode("utf-16le")) == 0xc08, "selector lookup")
    delta = int(r["start"], 16)-int(r["base"], 16)
    o = p01.uint(data, int(m["toc"], 16)+24)+delta
    base = p01.uint(data, o+16)
    size, _, stored, addr, va, flags = struct.unpack_from("<6I", data, o+24)
    check(flags & 0x2000, "compressed USBD data")
    d = rom.decode(data, dict(offset=hex(addr+delta), size=size, stored=stored), lzx)
    check(p01.uint(t, 0x118c) == va+0xc8 and
          p01.uint(d, 0xc8) == base+t.index(value.encode("utf-16le")), "queried value")
    count, *pointers = struct.unpack_from("<43I", d, 0xf0)
    check(count == 172 and len(set(pointers)) == 42 and
          all(base <= p < base+len(t) and not p%4 for p in pointers), "USBD table")
    for slot, name in [(4, "GetUSBDVersion"), (8, "OpenClientRegistryKey"), (168, "GetClientRegistryPath")]:
        check(p01.uint(d, 0xf0+slot) == base+exports[name], name)
    print("USBD table bytes", count, "slot -> text offset",
          {i: hex(p01.uint(d, 0xf0+i)-base) for i in (4,8,52,68,116,132,144,168)})


def describe(name, b):
    m = p01.pe(b)
    h = p01.uint(b, 60)
    imports = sum(m["imports"].values(), [])
    print(name, m["machine"], m["target"], m["subsystem"], "sections", p01.word(b,h+6),
          "DLL", bool(p01.word(b,h+22) & 0x2000), "reloc bytes", p01.uint(b,h+164),
          "named/ordinal", sum(isinstance(x,str) for x in imports),
          sum(isinstance(x,int) for x in imports), "exports", len(m["exports"]))


def main():
    data = rom.image()  # verifies P01 ZIP digest
    regions = list(p01.xip(data, 0))
    usb(data, regions)
    mods = {n.lower(): m for r in regions for n,m in r["modules"].items()}
    for lib, names in (("coredll.dll", ["CeOpenCallerBuffer", "CeCloseCallerBuffer",
                                       "CeAllocAsynchronousBuffer", "CeFreeAsynchronousBuffer",
                                       "CeFlushAsynchronousBuffer"]),
                       ("ws2.dll", ["htonl", "htons"])):
        found = {s: i for i,s in mods[lib]["exports"].items() if s in names}
        check(len(found) == len(names), "missing wrapper API")
        print(lib, found)
    with zipfile.ZipFile(p01.ZIP) as archive:
        path, = (p for p in archive.namelist() if p.endswith("/4010107.FRG"))
        frag = p01.load_parser()(zipfile.Path(archive,path))
        def record(name):
            entry, = (r for r in frag.records if (r.name or "").lower() == name)
            return frag.data[entry.body_offset:entry.body_offset+entry.size]
        for dep in ("hidparse.dll", "btpairapi.dll"):
            check(dep not in mods, "ambiguous provider")
            mods[dep] = p01.pe(record(dep))
        for name in ("usbhid.dll", "ipdsvc.dll", "entipoddrm.dll"):
            b = record(name)
            describe(name,b)
            audit(b, mods, {"USBDeviceAttach"} if name == "usbhid.dll" else set())
    for file in ("local/p02/arm/Pixel.dll", "local/p03/VP2NativeLab.exe"):
        b = Path(file).read_bytes()
        describe(file,b)
        if file.endswith(".exe"):
            audit(b,mods,set())
    for sub, name in (("drv","ceusbkwrapperdrv"), ("lib","ceusbkwrapper")):
        path = Path("upstream/CEUSBKWrapper")/sub/(name+".def")
        required = set(path.read_text().split("EXPORTS")[1].split())
        print(name, "declared exports", len(required))
        if len(sys.argv) == 3:
            file = Path(sys.argv[1 if sub == "drv" else 2])
            check(file.name.lower() == name+".dll", "wrapper pair")
            b = file.read_bytes()
            describe(name,b)
            h = p01.uint(b,60)
            check(p01.word(b,h+22) & 0x2000 and p01.uint(b,h+164), "relocatable DLL")
            audit(b,mods,required)
    if len(sys.argv) == 1:
        print("No wrapper binaries supplied. Skipped DLL audit.")


if __name__ == "__main__":
    if len(sys.argv) not in (1,3):
        raise SystemExit("optional arguments: ceusbkwrapperdrv.dll ceusbkwrapper.dll")
    main()
