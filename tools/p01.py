"""Read only the pinned VP2 ZIP. Output metadata, never executable payloads by default."""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import struct
import sys
import zipfile
from collections import Counter

ZIP = Path("firmware/VP2_CO_13.00.80.01.zip")
SHA = "d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8"
ENHANCE = Path("upstream/enhance-uconnect-5")
PARSER = ENHANCE / "firmware/tools/frg_extract.py"
PARSER_SHA = "d84c7d9cff6fc998b051eeeba4e70b815b3ab82cb693802693cc68454c886898"
OUT = Path("local/p01")
TOKENS = ("h264", "h.264", "avc1", "carplay", "iap2", "arm926ejs", "jacinto evm",
          "windows ce kernel for arm", "autolaunch.txt", "hard disk", "storage card",
          "armv4i", "ipod authentication failed")


def markers(data):
    lower = data.lower()
    for term in TOKENS:
        for encoding in ("ascii", "utf-16le"):
            token = term.encode(encoding)
            start = lower.find(token)
            if start >= 0:
                yield dict(term=term, encoding=encoding, first=hex(start), count=lower.count(token))


def load_parser():
    source = PARSER.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(source).hexdigest() != PARSER_SHA:
        raise ValueError("Use Enhance revision 71313886697011e7e798bfbb3edc43f553097cda")
    spec = importlib.util.spec_from_file_location("frg_extract", PARSER)
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    exec(compile(source, str(PARSER), "exec"), module.__dict__)
    return module.Frg


def word(b, i):
    return struct.unpack_from("<H", b, i)[0]


def uint(b, i):
    return struct.unpack_from("<I", b, i)[0]


def string(b, i):
    return b[i:b.index(0, i)].decode("ascii")


def symbols(b, sections, directory):
    """Read PE32 and uncompressed XIP symbol tables using their respective RVA maps."""
    def offset(rva):
        for address, size, raw in sections:
            if address <= rva < address + size:
                return raw + rva - address
        raise ValueError(f"unmapped RVA {rva:#x}")

    exports, imports = {}, {}
    exp, _, imp, length = struct.unpack_from("<4I", b, directory)
    if exp:
        e = offset(exp)
        base, count, names, funcs, table, ords = struct.unpack_from("<6I", b, e+16)
        for i in range(count):
            if uint(b, offset(funcs + i*4)):
                exports[base+i] = None
        for i in range(names):
            ordinal = base + word(b, offset(ords + i*2))
            exports[ordinal] = string(b, offset(uint(b, offset(table + i*4))))
    if imp:
        for i in range(0, length, 20):
            lookup, _, _, dll, iat = struct.unpack_from("<5I", b, offset(imp+i))
            if not dll:
                break
            values = imports.setdefault(string(b, offset(dll)), [])
            thunk = lookup or iat
            while entry := uint(b, offset(thunk)):
                values.append(entry & 65535 if entry >> 31 else string(b, offset(entry)+2))
                thunk += 4
    return dict(imports=imports, exports=exports)


def pe(b):
    h = uint(b, 60)
    if b[h:h+4] != b"PE\0\0" or word(b, h+24) != 0x10b:
        raise ValueError("expected PE32")
    sections = []
    for i in range(word(b, h+6)):
        pos = h + 24 + word(b, h+20) + 40*i
        sections.append(struct.unpack_from("<III", b, pos+12))
    result = dict(pe=hex(h), machine=hex(word(b, h+4)), subsystem=word(b, h+92),
                  target="%d.%d" % struct.unpack_from("<HH", b, h+72),
                  cli=bool(uint(b, h+120+14*8)))
    fixed = b.find(bytes.fromhex("bd04effe00000100"))
    if fixed >= 0:
        minor, major, rev, build = struct.unpack_from("<4H", b, fixed+8)
        result["version_candidate"] = f"{major}.{minor}.{build}.{rev}"
    return result | symbols(b, sections, h+120)


def xip(b, origin):
    # CE ROMHDR / e32_rom / o32_rom layout, see Enhance third_party/eimgfs/eimgfs.cpp.
    for start in (0x160, 0x420160, 0xa90160):
        if b[start+64:start+68] != b"ECEC":
            raise ValueError("XIP signature")
        address, relative = struct.unpack_from("<II", b, start+68)
        header = start + relative
        base = address - relative
        if uint(b, header+8) != base:
            raise ValueError("ROMHDR base")
        delta = start - base
        count, files = uint(b, header+16), uint(b, header+48)
        region = dict(start=hex(origin+start), header=hex(origin+header), base=hex(base),
                      cpu=hex(word(b, header+68)), modules={}, files={})
        for i in range(count):
            t = header + 84 + 32*i
            name, e, obj = (v+delta for v in struct.unpack_from("<III", b, t+16))
            sections = []
            for j in range(word(b, e)):
                _, rva, size, data, _, flags = struct.unpack_from("<6I", b, obj+24*j)
                if not flags & 0x2000:
                    sections.append((rva, size, data+delta))
            item = dict(toc=hex(origin+t), e32=hex(origin+e), name=hex(origin+name),
                        target="%d.%d" % struct.unpack_from("<HH", b, e+12),
                        subsystem=word(b, e+108))
            try:
                item.update(symbols(b, sections, e+36))
            except (ValueError, struct.error) as error:
                item["unresolved"] = str(error)
            region["modules"][string(b, name)] = item
        for i in range(files):
            t = header + 84 + 32*count + 28*i
            size, stored, name, data = struct.unpack_from("<4I", b, t+12)
            region["files"][string(b, name+delta)] = dict(
                offset=hex(origin+data+delta), size=size, stored=stored)
        yield region


def analyze(keep):
    parser = load_parser()
    refs = set(re.findall(r"'(GAC_[^']+\.DLL)'", (ENHANCE / "apps/headunit-wince/build.ps1").read_text("utf8")))
    fragments, regions, records = {}, [], []
    with ZIP.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA:
            raise ValueError("wrong firmware")
        with zipfile.ZipFile(stream) as archive:
            if archive.testzip() is not None:
                raise ValueError("ZIP CRC")
            inventory = {f.filename: f.file_size for f in archive.infolist()}
            for path in inventory:
                if not path.endswith(".FRG"):
                    continue
                frg = parser(zipfile.Path(archive, path))
                tag = Path(path).name
                fragments[path] = dict(records=len(frg.records), markers=list(markers(frg.data)))
                for r in frg.records:
                    name = "/".join([frg.directory_names[i] for i in r.path_ids or []] +
                                    [r.name or ("directories" if r.kind == 4 else f"image_{r.image_id:04x}")])
                    b = frg.data[r.body_offset:r.body_offset+r.size]
                    item = dict(fragment=path, name=name, offset=hex(r.body_offset), size=len(b), kind=r.kind)
                    if b.startswith(b"MZ"):
                        item.update(pe(b))
                    if tag == "4010102.FRG" and name == "image_0019":
                        regions.extend(xip(b, r.body_offset))
                    if keep and tag == "4010107.FRG" and name.startswith("NAND Flash/WINDOWS/") and Path(name).name in refs:
                        (OUT / Path(name).name).write_bytes(b)
                    if tag == "40101a1.FRG" and name == "SWL/PreloadedApps.zip":
                        with zipfile.ZipFile(io.BytesIO(b)) as apps:
                            item["nested"] = apps.namelist()
                            if keep:
                                (OUT / "UConnectApp.CAB").write_bytes(apps.read("UConnectApp.CAB"))
                    records.append(item)
    if len(fragments) != 50 or len(regions) != 3:
        raise ValueError("incomplete scan")
    if keep and (len(refs) != 10 or not all((OUT / name).is_file() for name in refs)):
        raise ValueError("incomplete reference set")
    return dict(sha256=SHA, zip=inventory, fragments=fragments, records=records, xip=regions)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--refs", action="store_true", help="also save local GAC build inputs and CAB")
    OUT.mkdir(parents=True, exist_ok=True)
    report = analyze(args.parse_args().refs)
    (OUT / "inventory.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    for key in ("zip", "fragments", "records", "xip"):
        print(key, len(report[key]))
    print(Counter(r["kind"] for r in report["records"]))
    print(Counter((r["machine"], r["cli"], r["subsystem"], r["target"])
                  for r in report["records"] if "pe" in r))
    for region in report["xip"]:
        mods = region["modules"]
        print(region["header"], len(mods), len(region["files"]),
              "unresolved:", sum("unresolved" in m for m in mods.values()))
