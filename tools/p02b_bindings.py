"""Offline VP2 USB client check. No hive dump, registry API or device access."""
import hashlib
import io
from pathlib import Path
import sys
import types
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p01


def load_tool(path, digest):
    # Execute reviewed local Python sources only. Ignore cached bytecode.
    source = Path(path).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(source).hexdigest() != digest:
        raise ValueError(f"Unexpected tool source: {path}")
    module = types.ModuleType(Path(path).stem)
    exec(compile(source, path, "exec"), module.__dict__)
    return module


def image():
    with p01.ZIP.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != p01.SHA:
            raise ValueError("Expected VP2 13.00.80.01")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            path, = (name for name in archive.namelist() if name.endswith("/4010102.FRG"))
            frg = p01.load_parser()(zipfile.Path(archive, path))
            record, = (r for r in frg.records if r.image_id == 0x19 and not r.name)
            return frg.data[record.body_offset:record.body_offset + record.size]


def decode(data, item, lzx):
    start = int(item["offset"], 16)
    packed = data[start:start + item["stored"]]
    size = item["size"]
    if len(packed) != item["stored"] or int.from_bytes(packed[:3], "little") != size:
        raise ValueError("Invalid hive size")
    dest = bytearray(size)
    if lzx.CEDecompressROM(packed, len(packed), dest, size, 0, 1, 4096) != size:
        raise ValueError("Incomplete ROM decompression")
    return dest


def bindings(h):
    # HID has its own LoadClients branch. Traverse only Drivers\USB.
    root = h.find_key(r"Drivers\USB")
    if root is None:
        raise ValueError("Missing USB tree")
    clients = h.find_key("LoadClients", root)
    if clients is None:
        return []
    found = []
    def visit(key, path):
        dll = h.value(key, "DLL")
        if dll:
            if len(path) != 4 or dll[0] != 1:
                raise ValueError("Unexpected client layout")
            found.append((*path[:3], dll[1].decode("utf-16le").rstrip("\0").lower()))
        if len(path) >= 4 and h.children(key):
            raise ValueError("Unexpected client depth")
        for child in h.children(key):
            visit(child, path + [h.keys[child][0].lower()])
    visit(clients, [])
    return found


def main():
    lzx = load_tool("upstream/wince-decompr/wincedecompr.py",
                    "42693ba5e756f664d2405bdaa2f6f9bc5671b5956439aeed581c8e7e89f2e72d")
    hive = load_tool("upstream/window-ce-mips-carplay-starter/tools/hive.py",
                     "3a4e209aff9bb2bd0f8ee59911851c4e4ced9f382c7f54c83a8e0ff040b3379e")
    data = image()
    regions = list(p01.xip(data, 0))
    for name, expected in (("boot.hv", (0, 0, [])), ("default.hv", (33, 7, ["mtphostusbcdd.dll"]))):
        item, = (x["files"][name] for x in regions if name in x["files"])
        raw = decode(data, item, lzx)
        # Scope open to the reviewed parser module and keep all records in memory.
        hive.open = lambda path, mode: io.BytesIO(raw)
        rows = bindings(hive.Hive(name))
        generic = [r for r in rows if r[0] == "default"]
        fallback = [dll for _, dev, intf, dll in generic if dev == intf == "default"]
        if (len(rows), len(generic), fallback) != expected:
            raise ValueError("Unexpected USB client inventory")
        vendor = sum(v.split("_")[0] == str(0x1314) for v, _, _, _ in rows)
        cls = sum(any(t.split("_")[0] == "255" for t in (dev, intf))
                  for _, dev, intf, _ in rows)
        markers = ("ceusbbox", "ceusbkwrapper", "libboxusb", "usb_box", "libusb")
        hits = sum(m.encode("utf-16le") in raw.lower() for m in markers)
        print(name, "bytes", len(raw), "DLL bindings", len(rows), "generic", len(generic),
              "MTP fallback", len(fallback), "VID 1314h", vendor, "class 255", cls,
              "USB library/name markers", hits)
        if vendor or cls or hits:
            raise ValueError("Review possible USB provider before interpreting results")


if __name__ == "__main__":
    main()
