"""Offline P05D-B evidence from the private P01 inventory and matching firmware."""
import hashlib
import json
from pathlib import Path
import sys
import uuid
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p03_factory import direct_calls, p01
from p04_factory import span

MODULES = ("SSW_AUTOLAUNCHER.EXE", "SSW_AUTOLAUNCHER.DLL", "SSW_SWLMEDIADETECTOR.DLL")
FUNCTIONS = set("""
LoadLibraryW LoadDriver FreeLibrary GetProcAddressW RegisterAPISet RegisterAFSEx
CreateMsgQueue RequestDeviceNotifications StopDeviceNotifications ReadMsgQueue
WaitForSingleObject WaitForMultipleObjects CreateProcessW GetExitCodeProcess
CreateThread ResumeThread TerminateThread TerminateProcess CloseHandle CloseMsgQueue
FindFirstFileW ActivateDevice DeactivateDevice GetFileAttributesW
""".split())


def literal(image, pos):
    """Resolve a reviewed absolute pointer in an ARM literal pool to a PE file offset."""
    h = p01.uint(image, 60)
    addr = p01.uint(image, pos) - p01.uint(image, h+52)
    start = h + 24 + p01.word(image, h+20)
    for section in range(start, start + 40*p01.word(image, h+6), 40):
        delta = addr - p01.uint(image, section+12)
        if 0 <= delta < p01.uint(image, section+16):
            return p01.uint(image, section+20) + delta
    raise ValueError("Pointer outside raw sections")


def main():
    inv = json.loads((p01.OUT/"inventory.json").read_bytes())
    with p01.ZIP.open("rb") as stream:
        if inv["sha256"] != p01.SHA or hashlib.file_digest(stream, "sha256").hexdigest() != p01.SHA:
            raise ValueError("Expected P01 and VP2 13.00.80.01")
    core, = (m["exports"] for r in inv["xip"] for k, m in r["modules"].items()
             if k.lower() == "coredll.dll")
    for record in inv["records"]:
        imports = [core.get(str(n), n) for dll, entries in record.get("imports", {}).items()
                   if dll.lower() == "coredll.dll" for n in entries]
        timers = [s for s in imports if "watchdog" in str(s).lower()]
        exports = [s for s in record.get("exports", {}).values() if "watchdog" in str(s).lower()]
        if timers or exports:
            print(Path(record["name"]).name, "imports", timers, "exports", exports)
    with zipfile.ZipFile(p01.ZIP) as archive:
        order, = (p for p in archive.namelist() if p.lower().endswith("/auto/ecuorder.txt"))
        print("SWL RESTART_SYSTEM occurrences", archive.read(order).upper().count(b"RESTART_SYSTEM"))
        path, = (p for p in archive.namelist() if p.endswith("/4010107.FRG"))
        frg = p01.load_parser()(zipfile.Path(archive, path))
        for name in MODULES:
            item, = (r for r in frg.records if (r.name or "").upper() == name)
            image = frg.data[item.body_offset:item.body_offset+item.size]
            meta = p01.pe(image)
            print(name, len(image), hashlib.sha256(image).hexdigest())
            print({dll: len(entries) for dll, entries in meta["imports"].items()}, meta["exports"])
            symbols = [core.get(str(n), n) for n in meta["imports"]["COREDLL.dll"]]
            selected = {i: s for i, s in enumerate(symbols) if s in FUNCTIONS}
            calls = direct_calls(image, "coredll.dll", selected)
            print({s: list(map(hex, sites)) for s, sites in calls.items()})
            if name == MODULES[0]:
                span(image, 0x2910, 0x2980)
            if name == MODULES[1]:
                offset = literal(image, 0x138c)
                print("Notification", hex(offset), uuid.UUID(bytes_le=image[offset:offset+16]))
                span(image, 0x1170, 0x11cc)
                span(image, 0x1330, 0x1384)
                span(image, 0x44a0, 0x44d0)
            if name == MODULES[2]:
                offset = literal(image, 0x34fc)
                for pos in (offset, offset+16):
                    print("Notification", hex(pos), uuid.UUID(bytes_le=image[pos:pos+16]))
                key = literal(image, 0x419c)
                print("ActivateDevice", hex(key), image[key:key+80].decode("utf-16le").split(chr(0))[0])
                print("SWL marker", hex(image.lower().find("ecuorder.txt".encode("utf-16le"))))
                span(image, 0x3430, 0x34e0)
                span(image, 0x4008, 0x4050)
                span(image, 0x43c8, 0x4440)


if __name__ == "__main__":
    main()
