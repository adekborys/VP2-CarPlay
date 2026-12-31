"""Compile passive diagnostics into ignored storage. No execution or deployment."""
import hashlib
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02 as cf
import p02b_arm as arm

OUT = cf.ROOT / "local/p05c/HOLD"
CORE = """GetSystemMetrics GetModuleHandleW RegisterClassW CreateWindowExW DestroyWindow
GetTickCount PeekMessageW DispatchMessageW Sleep DefWindowProcW BeginPaint EndPaint
InvalidateRect CreateSolidBrush FillRect DeleteObject SetTextColor SetBkMode DrawTextW
GlobalMemoryStatus GetSystemInfo GetFileAttributesW FindFirstDevice FindClose
CreateFileW GetFileSize ReadFile WriteFile FlushFileBuffers CloseHandle""".split()


def build_services(managed):
    cf.OUT.mkdir(parents=True, exist_ok=True)
    cf.compile_cs(managed, "winexe", [cf.UI / name for name in ("Program.cs", "Display.cs", "Probes.cs")],
                  ["/define:P05C", "/nostdlib+", *cf.references()])


def build_native(out, source, imports, target):
    return arm.build(output=out, fixture=False, sources=[],
                     includes=["-I"+str(arm.lab.SANTA/"include"), "-Wall", "-Wextra", "-Werror"],
                     entry_source=source/"AppleWindow.c", thumb_source=source/"AppleSnapshot.c",
                     thumb_symbol="snapshot", imports=imports, target=target)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # The working tree now builds P05D-A. Preserve P05C reproducibility and filenames.
    revision = "5a46ab78a5b2282727eec12a4cc4a23fe2513bce"
    for name in ("AppleWindow.c", "AppleSnapshot.c"):
        (OUT.parent/name).write_bytes(subprocess.check_output(
            ["git", "show", revision+":src/Diagnostic/"+name], cwd=cf.ROOT))
    managed = OUT / "VP2ServicesP05C.exe"
    build_services(managed)
    image, _ = build_native(OUT.parent, OUT.parent, CORE, "HOLD/VP2Apple.exe")
    print("VP2Apple.exe SHA256", hashlib.sha256(image).hexdigest())
    print("VP2ServicesP05C.exe SHA256", hashlib.sha256(managed.read_bytes()).hexdigest())
    print("HOLD: no vehicle launch, no AutoLaunch medium.")


if __name__ == "__main__":
    main()
