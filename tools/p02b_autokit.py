"""Offline PE comparison for a locally authorized archive. No installation or loading."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p01

out = Path("local/p02b")
rar = out / "AutoKit.rar"
unrar = Path(os.environ["ProgramFiles"]) / "WinRAR/UnRAR.exe"
if hashlib.sha256(rar.read_bytes()).hexdigest() != "fa5127ad2e1b6b195f6b203c4be2bac49836aeffe9aa6f2563f9acdd9c0a3a81":
    raise ValueError("Expected reviewed 2019 archive")
inv = json.loads(Path("local/p01/inventory.json").read_text("utf8"))
if inv["sha256"] != p01.SHA:
    raise ValueError("Wrong VP2 image")
rom = {k.lower(): v for x in inv["xip"] for k, v in x["modules"].items()}
rom.update({Path(r["name"]).name.lower(): r for r in inv["records"]
            if "machine" in r and r["name"].lower().startswith("nand flash/windows/")})
kit = {}
members = subprocess.check_output([unrar, "lb", "-p-", rar]).decode("utf8", "replace").splitlines()
reg = subprocess.check_output([unrar, "p", "-inul", "-p-", rar, Path("AutoKit-WINCE/BIN/BOX.REG")])
for vendor, product in re.findall(rb"LoadClients\\(\d+)_(\d+)", reg):
    print("BOX.REG match %04x:%04x" % (int(vendor), int(product)))
for path in members:
    path = path.replace("\\", "/")
    if not re.fullmatch(r"AutoKit-WINCE/BIN/[\w.-]+\.(exe|dll)", path, re.I):
        continue
    # Pipe a single member into memory. Never put a foreign DLL on the loader path.
    data = subprocess.check_output([unrar, "p", "-inul", "-p-", rar, Path(path)])
    name = Path(path).name.lower()
    try:
        info = p01.pe(data)
    except (ValueError, struct.error) as error:
        print("unparsed", name, len(data), data[:4].hex(), error)
        continue
    h = p01.uint(data, 60)
    info["image"] = p01.uint(data, h+80)
    info["stack"], _, info["heap"] = struct.unpack_from("<III", data, h+96)
    info["sha256"] = hashlib.sha256(data).hexdigest()
    text = data.replace(b"\0", b"").lower()
    info["markers"] = [s for s in ("neon", "armv7", "armv6", "armv5", "armv4", "cbx", "1314",
                                   "1520", "1521", "box.reg", "ceusbbox", "ddraw", "gstreamer",
                                   "h264", "rgb565", "libboxusb", "avcodec", "vdec_dch60")
                       if s.encode() in text]
    info["dates"] = sorted(set(x.decode() for x in re.findall(rb"20[12]\d[.-]\d\d[.-]\d\d(?:-\d{4})?", text)))[:8]
    info["armv4i"] = b"armv4i" in text
    kit[name] = info

for name, info in kit.items():
    missing, matched = [], {}
    for dll, symbols in info["imports"].items():
        key = dll.lower()
        if key == "coredll":
            key += ".dll"  # hypothetical extension fallback, not a loader test
        mod = kit.get(key, rom.get(key))
        if not mod or "exports" not in mod:
            missing.append(dll)
            continue
        exports = {int(k): v for k, v in mod["exports"].items()}
        resolved = matched[dll] = []
        for sym in symbols:
            if isinstance(sym, int) and sym in exports:
                resolved.append(exports[sym] or str(sym))
            elif sym in exports.values():
                resolved.append(sym)
            else:
                missing.append(f"{dll}!{sym}")
    info.update(missing=missing, matched=matched)

if len(kit) != 88:
    raise ValueError("Incomplete PE scan")
print(len(kit), collections.Counter((m["machine"], m["subsystem"], m["target"]) for m in kit.values()))
print("unresolved by module", collections.Counter(s.split("!")[0] for m in kit.values() for s in m["missing"]))
for root in ("autokit.exe", "autokit-2.exe", "ceusbbox.dll", "ceusbkwrapper.dll", "libboxusb.dll"):
    todo, visited = [root], set()
    while todo:
        name = todo.pop()
        if name not in visited:
            visited.add(name)
            todo.extend(d.lower() for d in kit[name]["imports"] if d.lower() in kit)
    item = kit[root]
    print(root, item["machine"], item["target"], item["image"], item["stack"], item["heap"],
          item["version_candidate"] if "version_candidate" in item else "-", item["dates"], item["markers"])
    print("direct", list(item["imports"]), "closure", len(visited), sum(kit[n]["image"] for n in visited))
    print("unresolved", sorted(set(x for n in visited for x in kit[n]["missing"]))[:35])
    print("selected APIs", [s for ss in item["matched"].values() for s in ss
                            if re.search("usb|Blt|DIB|Wave|RegSet|RegCreate|Driver|Device|Pipe|LibraryW", s, re.I)])
(out / "kit.json").write_text(json.dumps(kit, indent=1), encoding="utf8")
