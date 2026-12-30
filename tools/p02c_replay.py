"""Build a USB-free direct screen replay and run it only in ARM926 emulation."""
import hashlib
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02c_nbt as nbt
import p02b_emulate as emulator

arm = nbt.arm
lab = arm.lab
out = nbt.OUT
src = lab.ROOT/"src/Direct"


def fixture():
    opts = "bframes=0:cabac=1:8x8dct=1:slices=1:threads=1:repeat-headers=1:weightp=0:aud=1:ref=1"
    nbt.run(lab.FF, "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=800x480:r=30",
            "-frames:v", "6", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-profile:v", "high",
            "-crf", "24", "-x264-params", opts, "direct.h264")
    frames = []
    for unit in re.split(b"\x00\x00+\x01", (out/"direct.h264").read_bytes()):
        if unit:
            if unit[0] & 31 == 9:
                frames.append(bytearray())
            frames[-1].extend(struct.pack(">I", len(unit)) + unit)
    if len(frames) != 6:
        raise ValueError("Expected six access units")
    (out/"screen.dat").write_bytes(b"".join(struct.pack(">I", len(f))+f for f in frames))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    nbt.verify(nbt.NBT)
    out.mkdir(parents=True, exist_ok=True)
    fixture()
    includes = ["-DBATCH=4", "-DVP2_DIRECT"] + ["-I"+str(p) for p in (
        src, nbt.CP, lab.SANTA/"include", lab.SANTA/"decoder")]
    sources = [src/"direct.c", lab.SANTA/"decoder/h264sw.c", lab.SANTA/"decoder/yuv565.c"]
    image, symbols = arm.build(output=out, fixture="screen.dat", includes=includes,
                               sources=sources, target="VP2DirectReplay.exe")
    print("SHA256", hashlib.sha256(image).hexdigest(), flush=True)
    for stop, w, h in (("tap",400,240), ("focus",800,480), ("esc",480,272), ("timeout",400,300)):
        checksum = emulator.emulate(image, symbols, w, h, stop, direct=True)
        if stop != "timeout":
            assert checksum == 0x43d31801, "P02B six-frame RGB565 reference changed"


if __name__ == "__main__":
    main()
