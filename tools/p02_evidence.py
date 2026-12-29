"""Reproduce P02's bounded, read-only metadata checks using P01's local inventory."""
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SHA = "d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8"


def inspect(report, archive):
    modules = {k.lower(): v for region in report["xip"] for k, v in region["modules"].items()}
    files = [r for r in report["records"] if r["fragment"].endswith("/4010107.FRG") and "pe" in r]
    modules.update({Path(r["name"]).name.lower(): r for r in files})
    core = modules["coredll.dll"]["exports"]
    source = (ROOT / "src/Diagnostic/Probes.cs").read_text("utf8")
    api = re.findall(r"extern \w+ (\w+)\(", source)
    rows = re.findall(r"new string\[\] \{ ([^}]+) \}", source)
    api += re.findall(r'"(\w+)"', rows[2])
    if len(api) != 15:
        raise ValueError("Review CoreDLL probe coverage")
    missing = set(api) - set(core.values())
    if missing:
        raise ValueError(missing)
    print("CoreDLL named exports", len(api), "matched")
    for name in ("ipdacpapi", "entipoddrm", "ipdsvc", "quartz", "mp4parser",
                 "entvideosink", "entvideoappce", "dspload_jacinto", "adesbcdmo"):
        item = modules[name + ".dll"]
        print(name, "exports", *item["exports"].values())
        print(" imports", *item["imports"])
        for lib, symbols in item["imports"].items():
            dep = lib.lower()
            if dep in ("ipdacpapi.dll", "dsplinkapi.dll", "coredll.dll"):
                exports = modules[dep]["exports"]
                names = [exports.get(str(i), i) for i in symbols]
                if dep == "coredll.dll":
                    names = [n for n in names if n in ("CreateFileW", "DeviceIoControl", "RegSetValueExW")]
                print(" ", dep, *names)

    for tag, markers in {
        "4010102": [(0xae032c, "ICI1:"), (0x119907c, "rvcPresentCheck"),
                    (0x119bd94, "VPFE_VIDEO_MODE_NTSC"), (0x119cdc8, "RGB565"),
                    (0x11b2668, "WrongCameraPosition")],
        "4010107": [(0xa68cec, "I2CSend"), (0xa68d9c, "I2CTransfer"),
                    (0x2768836, "Auth Mutex"), (0x2768a3a, "v2 chip"),
                    (0x2769302, "Auth chip"), (0x276a016, "ICI1:"), (0x276d176, "AUTHENTICATEV2")]
    }.items():
        data = archive.read(next(s for s in archive.namelist() if s.endswith("/" + tag + ".FRG")))
        for offset, marker in markers:
            encoding = "utf-16le" if tag == "4010107" or marker == "ICI1:" else "ascii"
            index = data.index(marker.encode(encoding), offset, offset + 160)
            print(tag, hex(index), marker)
        suffix = bytes.fromhex("00001000800000aa00389b71")
        for code in (b"H264", b"AVC1", b"NV12"):
            matches = list(re.finditer(code, data, re.I))
            hits = [m.start() for m in matches if data[m.end():m.end()+12] == suffix]
            print(tag, code.decode(), "GUIDs", len(hits), "of", len(matches), "ASCII occurrences")
            if tag == "4010107" and code != b"NV12":
                for m in matches:
                    owner = next(r for r in files if 0 <= m.start()-int(r["offset"], 16) < r["size"])
                    print(" ", Path(owner["name"]).name, hex(m.start()),
                          "GUID" if m.start() in hits else "other")


if __name__ == "__main__":
    report = json.loads((ROOT / "local/p01/inventory.json").read_text("utf8"))
    with (ROOT / "firmware/VP2_CO_13.00.80.01.zip").open("rb") as stream:
        if report["sha256"] != SHA or hashlib.file_digest(stream, "sha256").hexdigest() != SHA:
            raise ValueError("P01 source mismatch")
        with zipfile.ZipFile(stream) as archive:
            inspect(report, archive)
