"""Offline, metadata only. Reuse the pinned P01 and P02B readers."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02b_bindings as rom
import p01


def main():
    data = rom.image()
    regions = list(p01.xip(data, 0))
    lzx = rom.load_tool("upstream/wince-decompr/wincedecompr.py",
                        "42693ba5e756f664d2405bdaa2f6f9bc5671b5956439aeed581c8e7e89f2e72d")
    hive = rom.load_tool("upstream/window-ce-mips-carplay-starter/tools/hive.py",
                         "3a4e209aff9bb2bd0f8ee59911851c4e4ced9f382c7f54c83a8e0ff040b3379e")
    for name in ("boot.hv", "default.hv"):
        item, = (x["files"][name] for x in regions if name in x["files"])
        raw = rom.decode(data, item, lzx)
        hive.open = lambda path, mode: io.BytesIO(raw)
        h = hive.Hive(name)
        rows = rom.bindings(h)
        print(name, len(rows), "USB bindings")
        for vendor, dev, interface, dll in rows:
            if vendor.split("_")[0] in ("1452", "default"):
                print(" ", vendor, dev, interface, dll)
        for key, (subkey, *_) in h.keys.items():
            if subkey.lower() in ("entipoddrm", "ipdsvc1"):
                for field in ("Dll", "Prefix", "Index"):
                    value = h.value(key, field)
                    if value and value[0] in (1, 4):
                        print(" ", subkey, field, hive.show(*value))

    modules = {k.lower(): v for region in regions for k, v in region["modules"].items()}
    for name in ("ipdapi.dll", "ihdapi.dll", "ipdacpapi.dll", "ipdhid.dll"):
        exports = list(modules[name]["exports"].values())
        if name == "ipdapi.dll":
            exports = [x for x in exports if "Passthrough" in x or "A2A" in x]
        print(name, *exports)
    # Identify the owning module rather than inferring capabilities from the full FRG.
    with p01.ZIP.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != p01.SHA:
            raise ValueError("Unexpected VP2 package")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            path, = (n for n in archive.namelist() if n.endswith("/4010107.FRG"))
            frg = p01.load_parser()(zipfile.Path(archive, path))
            for name in ("ipdsvc.dll", "entipoddrm.dll"):
                r, = (r for r in frg.records if (r.name or "").lower() == name)
                payload = frg.data[r.body_offset:r.body_offset+r.size]
                meta = p01.pe(payload)
                print(name, meta["machine"], meta["target"], *meta["exports"].values())
                for dep, imports in meta["imports"].items():
                    if dep.lower() in ("ipdacpapi.dll", "ihdapi.dll"):
                        print(" ", dep, *imports)
                for marker in ("v2 chip", "AUTHENTICATEV2", "Auth chip", "ICI1:", "I2CTransfer",
                               "2.0B", "iAP2", "usbmux", "lockdown", "CarPlay", "CDC-NCM"):
                    offsets = [payload.lower().find(marker.lower().encode(enc))
                               for enc in ("ascii", "utf-16le")]
                    print(" ", marker, *(hex(r.body_offset+x) if x >= 0 else "-" for x in offsets))


if __name__ == "__main__":
    main()
