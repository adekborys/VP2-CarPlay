"""Produce a private, inert P05D-B review archive. No execution or deployment."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p05c

ROOT = p05c.cf.ROOT
BASE = ROOT/"local/p05da/VP2-P05D-A-HOLD.zip"
BASE_SHA = "87818b170f63a920d585359381c38a2790e44119f683b535cf75e62bf58e4839"
OUT = ROOT/"local/p05db"
IMPORTS = """GetSystemMetrics GetModuleHandleW RegisterClassW CreateWindowExW DestroyWindow
GetTickCount PeekMessageW DispatchMessageW Sleep DefWindowProcW BeginPaint EndPaint
CreateSolidBrush FillRect DeleteObject SetTextColor SetBkMode DrawTextW""".split()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    with BASE.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != BASE_SHA:
            raise ValueError("Expected original P05D-A HOLD archive")
        with zipfile.ZipFile(stream) as source:
            parent = json.loads(source.read("manifest.json"))
            original, = (f for f in parent["files"] if f["name"] == "VP2Diag.exe")
            notice = source.read("NOTICE-P02B.md")
    ui = p05c.cf.UI
    arm = p05c.arm
    image, _ = arm.build(output=OUT, fixture=False, sources=[], target="VP2Diag.exe",
                         includes=["-I"+str(arm.lab.SANTA/"include"), "-DVP2_FIRST_RUN",
                                   "-Wall", "-Wextra", "-Werror"],
                         entry_source=ui/"AppleWindow.c", thumb_source=ui/"FirstRun.c",
                         thumb_symbol="first_run_prompt", imports=IMPORTS)
    files = {"VP2Diag.exe": image, "HOLD-PL.md": (ROOT/"docs/VP2-recovery.md").read_bytes(),
             "NOTICE-P02B.md": notice}
    manifest = {
        "stage": "P05D-B", "status": "HOLD", "scope": "PC review only",
        "firmware_target": parent["firmware_target"], "device": "Continental VP2 5 inch TomTom",
        "bench_launch_approved": False, "vehicle_launch_approved": False,
        "installer": False, "autolaunch": False, "profile": "VP2_FIRST_RUN",
        "steps": ["one authorized launch", "window", "EXIT", "verify process exit and OEM HMI"],
        "ui_timeout_ms": 60000, "independent_watchdog_verified": False,
        "phone": False, "usb": False, "snapshot": False, "report": False,
        "runtime_tests": "not run", "imports": {"COREDLL.dll": IMPORTS},
        "parent": {"archive": BASE.name, "sha256": BASE_SHA, "excluded_exe_sha256": original["sha256"]},
        "files": [{"name": k, "bytes": len(v), "sha256": sha(v)} for k, v in files.items()],
    }
    files["manifest.json"] = (json.dumps(manifest, indent=2)+"\n").encode("ascii")
    files["SHA256SUMS"] = "".join(f"{sha(v)}  {k}\n" for k, v in files.items()).encode("ascii")
    package = OUT/"VP2-P05D-B-HOLD.zip"
    tmp = package.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w") as archive:
        for name, data in files.items():
            archive.writestr(zipfile.ZipInfo(name), data)
    tmp.replace(package)
    print("VP2Diag.exe", sha(image))
    print(package.name, package.stat().st_size, sha(package.read_bytes()))


if __name__ == "__main__":
    main()
