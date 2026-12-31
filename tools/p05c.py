"""Compile passive diagnostics into ignored storage. No execution or deployment."""
import hashlib
from pathlib import Path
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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cf.OUT.mkdir(parents=True, exist_ok=True)
    # Keep the lab USB wrapper, protocol fixtures and replay code out of both builds.
    managed = OUT / "VP2ServicesP05C.exe"
    cf.compile_cs(managed, "winexe", [cf.UI / name for name in ("Program.cs", "Display.cs", "Probes.cs")],
                  ["/define:P05C", "/nostdlib+", *cf.references()])
    image, _ = arm.build(output=OUT.parent, fixture=False, sources=[],
                         includes=["-I"+str(arm.lab.SANTA/"include"), "-Wall", "-Wextra", "-Werror"],
                         entry_source=cf.UI/"AppleWindow.c", thumb_source=cf.UI/"AppleSnapshot.c",
                         thumb_symbol="snapshot", imports=CORE, target="HOLD/VP2Apple.exe")
    print("VP2Apple.exe SHA256", hashlib.sha256(image).hexdigest())
    print("VP2ServicesP05C.exe SHA256", hashlib.sha256(managed.read_bytes()).hexdigest())
    print("HOLD: no vehicle launch, no AutoLaunch medium.")


if __name__ == "__main__":
    main()
