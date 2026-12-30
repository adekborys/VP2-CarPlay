"""Read-only XIP/PE evidence, plus optional import checks for locally built DLLs."""
import hashlib
import io
from pathlib import Path
import struct
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p01
import p02b_bindings as rom


def check(ok, message):
    if not ok:
        raise ValueError(message)


def xip_text(data, region, mod):
    delta = int(region["start"], 16) - int(region["base"], 16)
    o = p01.uint(data, int(mod["toc"], 16)+24)+delta
    _, rva, size, raw, _, flags = struct.unpack_from("<6I", data, o)
    check(flags & 0x20000000 and not flags & 0x2000, "expected plain text")
    text = data[raw+delta:raw+delta+size]
    exp = p01.uint(data, int(mod["e32"], 16)+36)-rva
    base, _, _, funcs = struct.unpack_from("<4I", text, exp+16)
    return text, {name: p01.uint(text, funcs-rva+4*(i-base))-rva
                  for i, name in mod["exports"].items()}


def direct_calls(b, dll, names):
    # Both inspected PEs keep imports and code in the first section.
    h = p01.uint(b, 60)
    size, rva, _, raw = struct.unpack_from("<4I", b, h+256)
    delta = rva-raw
    directory, length = struct.unpack_from("<II", b, h+128)
    sites = {}
    for pos in range(directory-delta, directory-delta+length, 20):
        addr = p01.uint(b, pos+12)
        if addr and p01.string(b, addr-delta).lower() == dll:
            for i, name in names.items():
                slot = p01.uint(b, h+52)+p01.uint(b, pos+16)+4*i
                thunk = struct.pack("<4I", 0xe59fc004, 0xe59cc000, 0xe12fff1c, slot)
                check(b.count(thunk) == 1, "review veneer")
                sites[b.index(thunk)] = name
    check(len(sites) == len(names), "missing veneers")
    calls = {name: [] for name in sites.values()}
    for pos in range(raw, raw+size-3, 4):
        op = p01.uint(b, pos)
        if op >> 24 != 0xeb:
            continue
        target = pos+8+4*(((op & 0xffffff) ^ 0x800000)-0x800000)
        if target in sites:
            calls[sites[target]].append(pos)
    return calls


def apple_calls(b):
    dll = "ipdacpapi.dll"
    calls = direct_calls(b, dll, dict(enumerate(p01.pe(b)["imports"][dll])))
    print("IPDSvc ARM direct BL counts", {k: len(v) for k, v in calls.items()})
    check(0x4a3b8 in calls["ICIReset"] and set((0x4a3dc, 0x4a42c, 0x4a444, 0x4a47c))
          <= set(calls["ICIRead"]), "review version path")
    check(hashlib.sha256(b[0x4a3b8:0x4a480]).hexdigest() ==
          "c7017a63098d07f48a3315cc2a0236245937ce111049b5630d52da1b357b3ea3", "ICI sequence")
    print("Reviewed device comparisons", [p01.uint(b, p) & 255 for p in
          (0x4a3e4, 0x4a3f0, 0x4a3fc, 0x4a408)], "protocol",
          [p01.uint(b, p) & 255 for p in (0x4a44c, 0x4a458)])


def audit(b, mods, required):
    meta = p01.pe(b)
    check((meta["machine"], meta["target"], meta["subsystem"], meta["cli"]) ==
          ("0x1c2", "6.0", 9, False), "CE ARM/Thumb PE")
    check(required <= set(meta["exports"].values()), "missing exports")
    for dep, imports in meta["imports"].items():
        exports = mods[dep.lower()]["exports"]
        for symbol in imports:
            check(symbol in (exports if isinstance(symbol, int) else exports.values()),
                  f"Unresolved {dep}!{symbol}")
    print("PE32 01c2 CE6, static imports resolved", {d: len(i) for d, i in meta["imports"].items()})


def main():
    data = rom.image()
    regions = list(p01.xip(data, 0))
    mods = {k.lower(): v for r in regions for k, v in r["modules"].items()}
    core = mods["coredll.dll"]["exports"]
    check({"FindFirstDevice", "FindClose"} <= set(core.values()), "Device Manager")
    lzx = rom.load_tool("upstream/wince-decompr/wincedecompr.py",
                        "42693ba5e756f664d2405bdaa2f6f9bc5671b5956439aeed581c8e7e89f2e72d")
    hive = rom.load_tool("upstream/window-ce-mips-carplay-starter/tools/hive.py",
                         "3a4e209aff9bb2bd0f8ee59911851c4e4ced9f382c7f54c83a8e0ff040b3379e")
    item, = (r["files"]["default.hv"] for r in regions if "default.hv" in r["files"])
    raw = rom.decode(data, item, lzx)
    hive.open = lambda path, mode: io.BytesIO(raw)
    h = hive.Hive("default.hv")
    for path in (r"Drivers\HID\LoadClients\1452\Default\Default\iPod", r"Drivers\HID\ClientDrivers\iPod"):
        key = h.find_key(path)
        print(path, [hive.show(*v) for name in ("DLL", "Prefix") if (v := h.value(key, name))])
    for key, (name, *_) in h.keys.items():
        if name.lower() in ("ssw_autolauncher", "ipdsvc1", "entipoddrm"):
            print(name, {k: hive.show(*v) for k in ("DLL", "Order", "Flags", "Prefix", "Index")
                         if (v := h.value(key, k))})
    for name in ("ipdapi.dll", "ihdapi.dll", "ipdacpapi.dll", "ipdhid.dll"):
        mod = mods[name]
        print(name, len(mod["exports"]), "exports", *mod["imports"].keys(),
              [core[i] for i in mod["imports"]["COREDLL.dll"] if core[i] in
               ("CreateFileW", "DeviceIoControl", "ActivateDeviceEx", "DeactivateDevice")])
    mod = mods["ipdhid.dll"]
    region, = (r for r in regions if mod in r["modules"].values())
    code, offsets = xip_text(data, region, mod)
    start = offsets["USBCheckConfiguration"]
    check(hashlib.sha256(code[start:start+236]).hexdigest() ==
          "13da48112bbcca598c328d846e3ad15b73513ac4941372eeb5b3a96444a7ba6e", "review selector")
    print("IPDHID reviewed selector text offset", hex(start), "Audio + HID alt 0")
    with p01.ZIP.open("rb") as stream:
        check(hashlib.file_digest(stream, "sha256").hexdigest() == p01.SHA, "firmware")
        with zipfile.ZipFile(stream) as z:
            path, = (p for p in z.namelist() if p.endswith("/4010107.FRG"))
            f = p01.load_parser()(zipfile.Path(z, path))
            markers = {"usbhid.dll": [r"Drivers\HID\LoadClients"],
                       "entipoddrm.dll": ["I2CReadRegister", "I2CWriteRegister", "IOCTL_ICIRW"],
                       "ipdsvc.dll": ["CPGUSB_GetAuthResponse", "ICI1:", "v2 chip"],
                       "ssw_autolauncher.dll": ["COUNT", "AutoLaunch", "Autolaunch.txt",
                                                "Storage Card", "Hard Disk"],
                       "ssw_autolauncher.exe": []}
            for name, terms in markers.items():
                r, = (r for r in f.records if (r.name or "").lower() == name)
                b = f.data[r.body_offset:r.body_offset+r.size]
                m = p01.pe(b)
                print(name, m["machine"], m["target"], {s: hex(b.index(s.encode("utf-16le"))) for s in terms})
                if name == "ipdsvc.dll":
                    apple_calls(b)
                if name.startswith("ssw_"):
                    targets = {j: core.get(i, i) for j, i in enumerate(m["imports"]["COREDLL.dll"])
                               if core.get(i, i) in
                           ("LoadDriver", "LoadLibraryW", "ReadFile", "WriteFile", "CreateProcessW",
                            "WaitForSingleObject", "GetExitCodeProcess", "RequestDeviceNotifications")}
                    if name.endswith(".dll"):
                        calls = direct_calls(b, "coredll.dll", targets)
                        print("Launcher ARM BL file offsets", {k: list(map(hex, v)) for k, v in calls.items()})
                    else:
                        print(list(targets.values()))
    for path in map(Path, sys.argv[1:]):
        b = path.read_bytes()
        if path.name.lower() == "vp2nativelab.exe":
            audit(b, mods, set())
        else:
            sub = {"ceusbkwrapperdrv.dll": "drv", "ceusbkwrapper.dll": "lib"}[path.name.lower()]
            check(p01.word(b, p01.uint(b, 60)+22) & 0x2000, "expected DLL")
            definition = Path("upstream/CEUSBKWrapper")/sub/(path.stem+".def")
            audit(b, mods, set(definition.read_text().split("EXPORTS")[1].split()))


if __name__ == "__main__":
    main()
