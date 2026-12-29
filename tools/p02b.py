"""Synthetic adapter replay and two independent host decoders. Run at the repo root."""
import argparse
import os
from pathlib import Path
import re
import struct
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "local/p02b"
SANTA = ROOT / "upstream/window-ce-mips-carplay-starter"
CIC = ROOT / "upstream/bmw-cic-mmi"
GRANDEUR = ROOT / "upstream/WindowsCE-car-mod"
SRC = ROOT / "src/Replay"
ZIG = ROOT / "local/zig/ziglang/zig.exe"
FF = ROOT / "local/ffmpeg.exe"
INCLUDES = ["-DBATCH=4"] + ["-I"+str(d) for d in (SRC, SANTA/"include", SANTA/"decoder", SANTA/"carplay")]
SHARED = [SRC/"pipeline.c", SANTA/"decoder/h264sw.c", SANTA/"decoder/yuv565.c", SANTA/"carplay/cpproto.c"]
PINS = {SANTA: "6f0e70cb85fe35aa6162fbc992d2629c2f98cfee",
        GRANDEUR: "fd9702c9453d69aafa13ae3b087ea8d6b9f07f53",
        CIC: "0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f"}


def verify(project):
    def git(*args):
        return subprocess.check_output(["git", "-C", project, *args]).strip()
    if git("rev-parse", "HEAD").decode() != PINS[project] or git("status", "--porcelain"):
        raise ValueError(f"Use clean {project.name} at {PINS[project]}")


def run(*args):
    subprocess.run(args, cwd=OUT, check=True)


def build():
    for tree in (SANTA, CIC):
        verify(tree)
    os.environ["ZIG_GLOBAL_CACHE_DIR"] = str(ROOT / "local/zig-cache")
    cc = [ZIG, "cc", "-O2", "-fno-strict-aliasing", "-fwrapv"]
    run(*cc, "-fno-builtin", "-Wno-incompatible-library-redeclaration", "-Wno-macro-redefined",
        *INCLUDES, ROOT/"tools/p02b_host.c", *SHARED, "-o", "santa.exe")
    c = CIC / "com/c64avc/src"
    run(*cc, "-I"+str(c), ROOT/"tools/p02b_cic.c", *sorted(c.glob("*.c")), "-o", "cic.exe")


def packet(kind, payload=b""):
    return struct.pack("<4I", 0x55aa55aa, len(payload), kind, kind ^ 0xffffffff) + payload


def fixtures(name, source, refs, rate, count):
    opts = "bframes=0:cabac=1:8x8dct=1:slices=1:threads=1:repeat-headers=1:weightp=0:aud=1"
    run(FF, "-loglevel", "error", "-y", "-f", "lavfi", "-i", source,
        "-frames:v", str(count), "-pix_fmt", "yuv420p", "-c:v", "libx264",
        "-profile:v", "high", *rate.split(), "-x264-params", opts+f":ref={refs}", name+".h264")
    run(FF, "-loglevel", "error", "-y", "-i", name+".h264", "-fps_mode", "passthrough",
        "-pix_fmt", "yuv420p", "-f", "rawvideo", "ref.yuv")
    raw = (OUT / (name+".h264")).read_bytes()
    units = [v for v in re.split(b"\x00\x00+\x01", raw) if v]
    frames = []
    with (OUT/"nals.dat").open("wb") as dst:
        for unit in units:
            if unit[0] & 31 == 9:
                frames.append(bytearray())
            frames[-1].extend(b"\0\0\0\1"+unit)
            dst.write(struct.pack("<I", len(unit)) + unit)
    if len(frames) != count or not any(v[0] & 31 == 1 for v in units):
        raise ValueError("Expected one AUD per picture and dependent slices")
    width, height = (400, 240) if name == "small" else (800, 480)
    records = [packet(2, struct.pack("<I", 3)), packet(7, struct.pack("<III", 5, 0, 3)+bytes(320)),
               packet(7, bytes(12)+b"\x06")]
    for frame in frames:
        # Only the 20-byte envelope length is consumed. No claims about vendor timestamps.
        records.append(packet(6, struct.pack("<5I", width, height, 0, len(frame), 0)+frame))
    (OUT/(name+".wire")).write_bytes(b"".join(records))
    return width * height * 3 // 2


def compare(name, size, count):
    ok = True
    for tool, stream in (("santa", name+".wire"), ("cic", "nals.dat")):
        start = time.perf_counter()
        (OUT/(tool+".yuv")).write_bytes(b"")
        r = subprocess.run([OUT/(tool+".exe"), stream, tool+".yuv"], cwd=OUT, stdout=subprocess.PIPE)
        elapsed = time.perf_counter()-start
        matching = 0
        with (OUT/"ref.yuv").open("rb") as ref, (OUT/(tool+".yuv")).open("rb") as got:
            for _ in range(count):
                a, b = ref.read(size), got.read(size)
                matching += int(len(a) == size and a == b)
            extra = bool(ref.read(1) or got.read(1))
        passed = r.returncode == 0 and matching == count and not extra
        print(name, tool, f"{matching}/{count}", "PASS" if passed else "FAIL",
              f"{elapsed:.3f}s", r.stdout.decode().strip(), flush=True)
        ok &= passed
    return ok


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    build()
    cases = [
        ("pattern", "testsrc2=s=800x480:r=30", 3, "-crf 24"),
        ("small", "testsrc2=s=400x240:r=30", 1, "-crf 24"),
        ("mandel", "mandelbrot=s=800x480:r=30", 1, "-crf 22"),
        ("noise", "testsrc2=s=800x480:r=30,noise=alls=60:allf=t:all_seed=42", 1, "-qp 10"),
        ("life", "life=s=200x120:r=30:mold=10:ratio=0.3:seed=42:death_color=#C83232:life_color=#00ff00,scale=800:480:flags=neighbor", 4, "-crf 22"),
        ("scroll", "mandelbrot=s=1600x960:r=30,scroll=horizontal=0.03:vertical=0.02,crop=800:480", 2, "-crf 28")
    ]
    passed = True
    for case in cases[:2] if args.quick else cases:
        length = 6 if args.quick else 60
        size = fixtures(*case, length)
        passed &= compare(case[0], size, length)
    raise SystemExit(0 if passed else 1)
