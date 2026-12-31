"""Build, exercise, and archive one HOLD diagnostic locally. No device access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p05c
import p05da_emulate

cf = p05c.cf
OUT = cf.ROOT/"local/p05da"
PACKAGE = OUT/"VP2-P05D-A-HOLD.zip"
IMPORTS = p05c.CORE + ["GetVersionExW", "CeGetVolumeInfoW"]
MARKER = b"VP2 P05D-A SLOT 13.00.80.01\r\n"


def check_cf():
    # Inspect IL metadata, then run only the desktop harness with mock input.
    managed = OUT/"VP2ServicesP05C.exe"
    p05c.build_services(managed)
    host = OUT/"CheckCF.exe"
    cf.compile_cs(host, "exe", [cf.UI/"Display.cs", cf.UI/"Probes.cs", cf.ROOT/"tools/P02Host.cs"],
                  ["/define:P05C", "/r:System.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll"])
    subprocess.run([host, managed], cwd=OUT, check=True)
    original = p05c.OUT/managed.name
    if original.exists():
        if hashlib.sha256(original.read_bytes()).hexdigest() != (
                "14f6072b560a1b604f7d62454d3790c422feeec5e0db31e4c29785cfdd0386d7"):
            # Rebuilding CF changes its metadata. Inspect only the known historical file.
            print("SKIP historical CF image (hash differs). Fresh build checked above.")
            return
        subprocess.run([host, original], cwd=OUT, check=True)


def package(image):
    files = {"VP2Diag.exe": image, "VP2-P05DA/REPORT.TXT": MARKER,
             "HOLD-PL.md": (cf.ROOT/"docs/P05D-A-owner.md").read_bytes(),
             "NOTICE-P02B.md": (cf.ROOT/"NOTICE-P02B.md").read_bytes()}
    manifest = {"status": "HOLD", "firmware_target": "13.00.80.01", "stage": "P05D-A",
                "vehicle_launch_approved": False, "installer": False,
                "files": [{"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                          for name, data in files.items()]}
    files["manifest.json"] = (json.dumps(manifest, indent=2)+"\n").encode("ascii")
    files["SHA256SUMS"] = "".join(hashlib.sha256(data).hexdigest()+"  "+name+"\n"
                                  for name, data in files.items()).encode("ascii")
    tmp = PACKAGE.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w") as z:
        for name, data in files.items():
            z.writestr(zipfile.ZipInfo(name), data)
    with zipfile.ZipFile(tmp) as z:
        if z.namelist() != list(files) or any(z.read(n) != data for n, data in files.items()):
            raise ValueError("ZIP round trip")
    tmp.replace(PACKAGE)
    print("HOLD", PACKAGE, PACKAGE.stat().st_size, hashlib.sha256(PACKAGE.read_bytes()).hexdigest())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    check_cf()
    image, symbols = p05c.build_native(OUT, cf.UI, IMPORTS, "VP2Diag.exe")
    print("SHA256", hashlib.sha256(image).hexdigest())
    p05da_emulate.test(image, symbols, IMPORTS, MARKER)
    package(image)


if __name__ == "__main__":
    main()
