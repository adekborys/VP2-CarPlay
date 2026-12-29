"""Build locally on Windows. No deployment, package installation or system changes."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "local/p02"
CSC = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework/v2.0.50727/csc.exe"
UI = ROOT / "src/Diagnostic"
TARGET = OUT / "VP2Diagnostic.exe"
ZIP = ROOT / "firmware/VP2_CO_13.00.80.01.zip"
SHA = "d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8"
# P01 inventory, uncompressed offsets in 4010107.FRG. No third-party parser needed.
CF = {
    "mscorlib": (0xf2f26c, 938160, "f7a34c456e6f44fd429e50d25773744ba3ec7d4b388dc342764441ae61e6340d"),
    "System": (0x1347f9c, 526504, "08d899562f4bb3b038b250457619f911e0a1e9f194d298613fa4addf64b95c33"),
    "System.Drawing": (0x10e5b8c, 60960, "530273fbb9d40aa8b1616dfbd28ff68920af02e4e387613ca7e802e153a82d4a"),
    "System.Windows.Forms": (0x11ef09c, 280112, "c8cb3baf348e911819403fdbc29028d28ae34a3179aaf40e86ab016bb1b54ae2"),
}


def references():
    folder = OUT / "refs"
    folder.mkdir(exist_ok=True)
    with ZIP.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA:
            raise ValueError("Expected the exact P01 archive for 13.00.80.01")
        with zipfile.ZipFile(stream) as archive:
            data = archive.read("SWL_Medium_Full_with_Apps/AUTO/4010107/MMP_MID/VP2/PROG/4010107.FRG")
    for name, (start, length, digest) in CF.items():
        dll = data[start:start+length]
        if hashlib.sha256(dll).hexdigest() != digest:
            raise ValueError("Wrong CF input " + name)
        path = folder / (name + ".dll")
        path.write_bytes(dll)
        yield "/reference:" + str(path)


def compile_cs(output, mode, sources, options):
    if not CSC.is_file():
        raise FileNotFoundError("Windows .NET Framework 3.5 feature with v2.0 csc.exe required")
    subprocess.run([CSC, "/noconfig", "/optimize+", "/warnaserror+", "/target:" + mode,
                    "/out:" + str(output), *options, *sources], cwd=OUT, check=True)
    print(output.name, output.stat().st_size, "bytes", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", action="store_true", help="run desktop UI checks only, no firmware")
    parser.add_argument("--test", action="store_true", help="also run host checks on build and UI")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    shared = [UI / "Display.cs", UI / "Probes.cs"]
    if not args.host:
        options = ["/nostdlib+", *references()]
        compile_cs(TARGET, "winexe", [*shared, UI / "Program.cs"], options)
        compile_cs(OUT / "Projection.dll", "library", [ROOT / "src/Projection/Contracts.cs"], options)
    if args.host or args.test:
        host = OUT / "Host.exe"
        compile_cs(host, "exe", [*shared, ROOT / "tools/P02Host.cs"],
                   ["/r:System.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll"])
        subprocess.run([host] if args.host else [host, TARGET], cwd=OUT, check=True)


if __name__ == "__main__":
    main()
