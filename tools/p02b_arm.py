"""Adapted from Suoliman's MIT tools/mkpe.py. See NOTICE-P02B.md.
Two page-aligned sections, named CoreDLL imports, fixed base, explicit zero fill.
"""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02b as lab
import p01

OUT = lab.OUT
ARM = Path(os.environ.get("VP2_ARM", "C:/devkitPro/devkitARM")) / "bin"
BASE = 0x10000
IMPORTS = """GetSystemMetrics GetModuleHandleW RegisterClassW CreateWindowExW DestroyWindow
GetTickCount PeekMessageW DispatchMessageW Sleep DefWindowProcW BeginPaint EndPaint
InvalidateRect UpdateWindow CreateSolidBrush FillRect DeleteObject SetTextColor SetBkMode
DrawTextW StretchDIBits""".split()


def tool(name):
    return ARM / ("arm-none-eabi-" + name + ".exe")


def align(n, size):
    return (n + size - 1) & -size


def pe(code, data, symbols, machine=0x1c0, imports=IMPORTS):
    # IAT and lookup table precede the descriptors, as in Grandeur's tools/mkpe.py.
    rw = symbols["IAT"] - BASE
    n = len(imports)
    ilt = rw + (n + 1)*4
    desc = ilt + (n + 1)*4
    hint = bytearray()
    offsets = []
    for name in imports:
        offsets.append(desc + 40 + len(hint))
        hint += b"\0\0" + name.encode() + b"\0"
        if len(hint) & 1:
            hint += b"\0"
    dll = desc + 40 + len(hint)
    thunks = b"".join(struct.pack("<I", i) for i in offsets+[0])
    idata = thunks*2 + struct.pack("<5I", ilt, 0, 0, dll, rw) + bytes(20) + hint + b"COREDLL.dll\0"
    if len(idata) > 4096 or rw < 4096 + len(code):
        raise ValueError("Section overlap")
    raw = idata.ljust(4096, b"\0") + data
    cx, dx = align(len(code), 512), align(len(raw), 512)
    end = symbols["end_bss"] - BASE
    header = bytearray(512)
    header[:2] = b"MZ"
    struct.pack_into("<I", header, 60, 128)
    coff = struct.pack("<4sHHIIIHH", b"PE\0\0", machine, 2, 0, 0, 0, 224, 0x10f)
    opt = struct.pack("<HBBIIIIIIIIIHHHHHHIIIIHHIIIIII", 0x10b, 2, 0, cx, dx,
                      end-rw-len(raw), symbols["entry"]-BASE, 4096, rw, BASE, 4096, 512,
                      6, 0, 0, 0, 6, 0, 0, align(end, 4096), 512, 0, 9, 0,
                      262144, 4096, 1048576, 4096, 0, 16)
    dirs = [(0, 0)]*16
    dirs[1], dirs[12] = (desc, 40), (rw, len(thunks))
    opt += b"".join(struct.pack("<II", *pair) for pair in dirs)
    def section(name, size, rva, length, pos, flags):
        return struct.pack("<8sIIIIIIHHI", name, size, rva, length, pos, 0, 0, 0, 0, flags)
    hdr = coff + opt + section(b".text", len(code), 4096, cx, 512, 0x60000020)
    hdr += section(b".data", end-rw, rw, dx, 512+cx, 0xc00000c0)
    header[128:128+len(hdr)] = hdr
    return bytes(header) + code.ljust(cx, b"\0") + raw.ljust(dx, b"\0")


def build(*, output=OUT, fixture=None, includes=lab.INCLUDES, sources=lab.SHARED,
          target="VP2Replay.exe", thumb_source=None, thumb_symbol="bp_decode",
          imports=IMPORTS, entry_source=lab.SRC/"ce.c"):
    def run(*args):
        subprocess.run(args, cwd=output, check=True)

    lab.verify(lab.SANTA)
    lab.verify(lab.GRANDEUR)
    output.mkdir(parents=True, exist_ok=True)
    inv = json.loads((lab.ROOT/"local/p01/inventory.json").read_text("utf8"))
    core = next(m for r in inv["xip"] for k,m in r["modules"].items() if k.lower()=="coredll.dll")
    missing = set(imports) - set(core["exports"].values())
    if inv["sha256"] != p01.SHA or missing:
        raise ValueError(f"Review VP2 image / CoreDLL mismatch: {missing}")
    # Embed only our own synthetic fixture. No external media path in the application.
    if fixture is None:
        fixture = "arm.wire"
        lab.fixtures("arm", "testsrc2=s=800x480:r=30", 1, "-crf 24", 6)
    asm = []
    if fixture:
        asm += ['.section .rodata', '.global fixture, fixture_end', 'fixture:',
                f'.incbin "{fixture}"', 'fixture_end:']
    asm += ['.text', '.arm']
    for i, name in enumerate(imports):
        # Mark ARM veneers as functions so Thumb callers get interworking stubs.
        asm += [".global "+name, ".type "+name+", %function", name+":",
                f"ldr ip, =IAT+{4*i}", "ldr ip, [ip]", "bx ip"]
    (output/"imports.S").write_text("\n".join(asm)+"\n", "ascii")
    (output/"link.ld").write_text("""
ENTRY(entry)
SECTIONS {
    . = 0x11000;
    .text : { *(.text*) *(.rodata*) *(.glue_7*) }
    . = ALIGN(4096);
    IAT = .;
    . += 4096;
    .data : { *(.data*) BYTE(0) }
    .bss : { *(.bss*) *(COMMON) }
    end_bss = .;
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.note*) }
}
""", "ascii")
    flags = ["-mcpu=arm7tdmi" if thumb_source else "-mcpu=arm926ej-s", "-mfloat-abi=soft",
             "-mno-unaligned-access", "-O2", "-fno-strict-aliasing", "-fwrapv", "-fshort-wchar",
             "-ffreestanding", "-fno-builtin", "-nostdlib", *includes]
    extra = []
    machine = 0x1c0
    if thumb_source:
        flags += ["-mthumb-interwork", "-ffunction-sections", "-fdata-sections"]
        run(tool("gcc"), *flags, "-mthumb", "-c", thumb_source, "-o", "thumb.o")
        extra = ["thumb.o", "-Wl,--gc-sections"]
    run(tool("gcc"), *flags, "-marm", "-Wl,-T,link.ld", *sources, *extra,
            entry_source, "imports.S", "-lgcc", "-o", "replay.elf")
    for section in ("text", "data"):
        run(tool("objcopy"), "-O", "binary", "-j", "."+section, "replay.elf", section+".bin")
    lines = subprocess.check_output([tool("nm"), "replay.elf"], cwd=output, text=True)
    symbols = {name: int(addr,16) for addr,kind,name in (s.split() for s in lines.splitlines() if len(s.split()) == 3)}
    if thumb_source:
        # Mixed CE image. Require an actual Thumb function and an ARM entry.
        table = subprocess.check_output([tool("readelf"), "-Ws", "replay.elf"], cwd=output, text=True)
        states = {f[-1]: int(f[1], 16) & 1 for line in table.splitlines()
                  if len(f := line.split()) == 8 and f[3] == "FUNC"}
        if states.get("entry") != 0 or states.get(thumb_symbol) != 1:
            raise ValueError("No ARM to Thumb interworking payload")
        machine = 0x1c2
    image = pe((output/"text.bin").read_bytes(), (output/"data.bin").read_bytes(), symbols, machine, imports)
    info = p01.pe(image)
    if (info["machine"], info["subsystem"], info["target"], info["imports"]) != (
            hex(machine), 9, "6.0", {"COREDLL.dll": imports}):
        raise ValueError(info)
    (output/target).write_bytes(image)
    print(target, len(image), "mapped", p01.uint(image, 128+80), "imports", len(imports))
    return image, symbols


if __name__ == "__main__":
    build()
