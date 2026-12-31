"""Compare the three launcher-related records in the approved ZIP. No OEM execution."""
import hashlib
import io
from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p03_factory import check, direct_calls, p01, rom
from p04_factory import span


def main():
    # rom.image verifies the full archive, then reads 4010102 in memory.
    data = rom.image()
    regions = list(p01.xip(data, 0))
    core = next(m["exports"] for r in regions for k, m in r["modules"].items()
                if k.lower() == "coredll.dll")
    lzx = rom.load_tool("upstream/wince-decompr/wincedecompr.py",
                        "42693ba5e756f664d2405bdaa2f6f9bc5671b5956439aeed581c8e7e89f2e72d")
    hive = rom.load_tool("upstream/window-ce-mips-carplay-starter/tools/hive.py",
                         "3a4e209aff9bb2bd0f8ee59911851c4e4ced9f382c7f54c83a8e0ff040b3379e")
    item, = (r["files"]["default.hv"] for r in regions if "default.hv" in r["files"])
    raw = rom.decode(data, item, lzx)
    hive.open = lambda path, mode: io.BytesIO(raw)
    h = hive.Hive("default.hv")
    for path in (r"System\StorageManager\Profiles\USBHDProfile",
                 r"Drivers\USB\ClientDrivers\Mass_Storage_Class\6", r"Drivers\BuiltIn\NandFlashDisk"):
        key = h.find_key(path)
        check(key is not None, path)
        print(path, {k: hive.show(*v) for k in ("DLL", "Folder", "Name", "Prefix") if (v := h.value(key, k))})

    reference = (p01.ENHANCE/"firmware/analysis/autorun_analysis.md").read_text("utf8")
    with zipfile.ZipFile(p01.ZIP) as z:
        path, = (p for p in z.namelist() if p.endswith("/4010107.FRG"))
        f = p01.load_parser()(zipfile.Path(z, path))
        for name in ("SSW_AUTOLAUNCHER.DLL", "SSW_AUTOLAUNCHER.EXE", "SSW_SWLMEDIADETECTOR.DLL"):
            item, = (r for r in f.records if (r.name or "").upper() == name)
            image = f.data[item.body_offset:item.body_offset+item.size]
            digest = hashlib.sha256(image).hexdigest()
            expected, = re.findall(re.escape(name)+r"` \| `([a-f0-9]{64})", reference)
            print(name, digest, "same" if digest == expected else "different")
            if name == "SSW_SWLMEDIADETECTOR.DLL":
                continue
            entries = p01.pe(image)["imports"]["COREDLL.dll"]
            selected = {"LoadDriver", "LoadLibraryW", "RequestDeviceNotifications", "ReadMsgQueue",
                        "CreateProcessW", "ReadFile", "WriteFile", "SetFilePointer", "CloseHandle",
                        "WaitForSingleObject", "GetExitCodeProcess", "wcsstr", "_wfopen", "fclose"}
            uses = {i: core.get(n, n) for i, n in enumerate(entries) if core.get(n, n) in selected}
            calls = direct_calls(image, "coredll.dll", uses)
            print({k: list(map(hex, v)) for k, v in calls.items()})
            if name.endswith(".DLL"):
                for a, b in ((0x810, 0x934), (0x94c, 0x9cc), (0xbb0, 0xc40),
                             (0xd18, 0xea0), (0xf14, 0xfe4), (0x1004, 0x115c)):
                    span(image, a, b)


if __name__ == "__main__":
    main()
