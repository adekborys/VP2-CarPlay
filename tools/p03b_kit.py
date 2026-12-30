"""Build a private preparation archive. No media writing, deployment or launcher."""
import hashlib
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"local/p03b"
KIT = OUT/"P03B-HOLD-13.00.80.01.zip"
FILES = {"KARTA.md": ROOT/"docs/P03B-proba.md",
         "HOLD/VP2Services.exe": ROOT/"local/p03/VP2Services.exe",
         "PC/AppleHubPC.exe": ROOT/"local/p03/AppleHubPC.exe"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(path):
    with zipfile.ZipFile(path) as z:
        if sorted(z.namelist()) != sorted([*FILES, "SHA256SUMS"]) or z.testzip():
            raise ValueError("unexpected archive contents")
        sums = ""
        for name, file in FILES.items():
            data = z.read(name)
            if data != file.read_bytes() or b"ceusbkwrapper" in data.lower():
                raise ValueError("unexpected build or wrapper reference")
            if name.startswith("HOLD/") and (b"FindFirstDevice" not in data or b"DeviceIoControl" in data):
                raise ValueError("unexpected service profile")
            sums += digest(data)+"  "+name+"\n"
        if z.read("SHA256SUMS") != sums.encode("ascii"):
            raise ValueError("manifest mismatch")
    print(sums, "Private archive", path.relative_to(ROOT), digest(path.read_bytes()))


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        verify(KIT)
    elif not sys.argv[1:]:
        OUT.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-B", ROOT/"tools/p03_cf.py"], cwd=ROOT, check=True)
        tmp = KIT.with_suffix(".tmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            sums = ""
            for name, file in FILES.items():
                data = file.read_bytes()
                sums += digest(data)+"  "+name+"\n"
                z.writestr(name, data)
            z.writestr("SHA256SUMS", sums)
        verify(tmp)
        tmp.replace(KIT)
        print("HOLD, keep off vehicle media:", KIT)
    else:
        raise SystemExit("Use no arguments to build or --verify to compare with the current local build")
