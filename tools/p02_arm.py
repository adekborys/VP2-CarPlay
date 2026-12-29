"""Build an isolated WinCE ARMv4T interworking sample and test only our code in Unicorn."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "local/p02/arm"
FPC = OUT / "fpc/app"
BIN = FPC / "bin/i386-win32"
PACKAGES = {
    "inno.zip": ("https://constexpr.org/innoextract/files/innoextract-1.9-windows.zip",
                 "6989342c9b026a00a72a38f23b62a8e6a22cc5de69805cf47d68ac2fec993065"),
    "cross.exe": ("https://downloads.freepascal.org/fpc/dist/3.2.2/i386-win32/"
                  "fpc-3.2.2.i386-win32.cross.arm-wince.exe",
                  "c33a1c7ab44ff03064313743d61a2b8436f60fefe770eef4c8185870234f4e8b"),
    "unicorn.whl": ("https://files.pythonhosted.org/packages/70/3d/de7be9bd1addabe6d8a1369381f8a080400c349850e978689c5e18287957/"
                    "unicorn-2.1.4-cp37-abi3-win_amd64.whl",
                    "d7107500c64ce5c168fbff6bef9485b5db1350050036f4cea568650cf8bdbdf5")
}


def prepare():
    for name, (url, digest) in PACKAGES.items():
        file = OUT / name
        if not file.exists():
            with urllib.request.urlopen(url, timeout=90) as reply:
                data = reply.read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Unexpected download " + name)
            file.write_bytes(data)
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError("Invalid cached package " + name)
    with zipfile.ZipFile(OUT / "inno.zip") as z:
        z.extractall(OUT / "unpack")
    with zipfile.ZipFile(OUT / "unicorn.whl") as z:
        z.extractall(OUT / "emulator")
    # Extract files, never execute the installer.
    subprocess.run([OUT / "unpack/innoextract.exe", "-s", "-d", "fpc", "cross.exe"],
                   cwd=OUT, check=True)


def build():
    # Use a unit with pure leaf functions, no Pascal DLL startup or implicit CRT imports.
    subprocess.run([BIN / "ppcrossarm.exe", "-n", "-Twince", "-Cparmv4t",
                    "-CTthumbinterworking", "-CfSOFT", "-O2", "-FD" + str(BIN),
                    "-XParm-wince-", "-Fu" + str(FPC / "units/arm-wince/rtl"),
                    "-FU.", ROOT / "native/Pixel.pas"], cwd=OUT, check=True)
    (OUT / "Pixel.def").write_text("EXPORTS\nVP2Rgb565\n", encoding="ascii")
    subprocess.run([BIN / "arm-wince-ld.exe", "--dll", "--subsystem", "9:6.0", "-e",
                    "DllMain", "-o", "Pixel.dll", "Pixel.o", "Pixel.def"], cwd=OUT, check=True)
    data = (OUT / "Pixel.dll").read_bytes()
    pe = struct.unpack_from("<I", data, 60)[0]
    machine, sections = struct.unpack_from("<HH", data, pe + 4)
    if (data[pe:pe+4] != b"PE\0\0" or machine != 0x1c0 or
            struct.unpack_from("<HH", data, pe+72) != (6, 0) or
            struct.unpack_from("<H", data, pe+92)[0] != 9):
        raise ValueError("Expected import-free PE ARM CE 6.0")
    table = pe + 24 + struct.unpack_from("<H", data, pe+20)[0]
    image = bytearray(struct.unpack_from("<I", data, pe+80)[0])
    for i in range(sections):
        rva, length, start = struct.unpack_from("<III", data, table+40*i+12)
        image[rva:rva+length] = data[start:start+length]
    # GNU ld may emit a single null IMAGE_IMPORT_DESCRIPTOR.
    imports, size = struct.unpack_from("<II", data, pe+128)
    if imports and (size != 20 or image[imports:imports+20] != bytes(20)):
        raise ValueError("Unexpected native dependency")
    exp = struct.unpack_from("<I", data, pe+120)[0]
    count, names, funcs, labels, ordinals = struct.unpack_from("<5I", image, exp+20)
    label = struct.unpack_from("<I", image, labels)[0]
    if (count != 1 or names != 1 or image[ordinals:ordinals+2] != b"\0\0" or
            image[label:label+10] != b"VP2Rgb565\0"):
        raise ValueError("Unexpected export table")
    print("PASS Pixel.dll ARM 0x1c0 CE 6.0, no imports, VP2Rgb565")
    return bytes(image), struct.unpack_from("<I", image, funcs)[0], struct.unpack_from("<I", data, pe+40)[0]


def emulate(image, function, entry):
    sys.path.insert(0, str(OUT / "emulator"))
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
    from unicorn.arm_const import (UC_CPU_ARM_926, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                   UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_CPSR)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_926)
    base = 0x10000
    cpu.mem_map(base, len(image))
    cpu.mem_write(base, image)
    for thumb in (0, 1):
        for address, rgb, expected in [(entry, (0, 1, 0), 1), (function, (0, 0, 0), 0),
                                       (function, (255, 255, 255), 65535),
                                       (function, (255, 0, 0), 0xf800),
                                       (function, (0, 255, 0), 0x07e0),
                                       (function, (0, 0, 255), 31),
                                       (function, (15, 7, 15), 0x821)]:
            for reg, value in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), rgb):
                cpu.reg_write(reg, value)
            cpu.reg_write(UC_ARM_REG_LR, base | thumb)
            cpu.emu_start(base + address, base, count=32)
            if (cpu.reg_read(UC_ARM_REG_PC) != base or cpu.reg_read(UC_ARM_REG_R0) != expected
                    or (cpu.reg_read(UC_ARM_REG_CPSR) >> 5) & 1 != thumb):
                raise ValueError((address, rgb, thumb))
    print("PASS 14 emulated ARM926 calls, ARM and Thumb returns")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--prepare", action="store_true", help="fetch and unpack pinned tools locally")
    p.add_argument("--test", action="store_true", help="emulate the two functions on Windows x64")
    args = p.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.prepare:
        prepare()
    sample = build()
    if args.test:
        emulate(*sample)
