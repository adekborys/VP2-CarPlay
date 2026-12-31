"""Build P05B locally and run only the synthetic USB lab on ARM926."""
import hashlib
import subprocess
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p04_driver as pe
import p02c_nbt as nbt
from p03b_session import part

out = pe.ROOT/"local/p05b"
native = pe.ROOT/"native"
flags = ["-march=armv4t", "-mthumb-interwork", "-mfloat-abi=soft", "-mno-unaligned-access",
         "-Os", "-Wall", "-Werror", "-ffreestanding", "-fno-jump-tables", "-fshort-wchar",
         "-I"+str(native), "-I."]


def run(tool, *args):
    return subprocess.check_output([pe.tool(tool), *args], cwd=out, text=True)


def build():
    out.mkdir(parents=True, exist_ok=True)
    run("gcc", *flags, "-mthumb", "-c", native/"UsbTransport.c", "-o", "transport.o")
    # Resolve local Thumb branches before embedding. No absolute ELF addresses may survive.
    rel = run("readelf", "-Wr", "transport.o")
    pe.check(all("R_ARM_THM_CALL" in line or "R_ARM_THM_JUMP" in line
                 for line in rel.splitlines() if "R_ARM_" in line), rel)
    (out/"transport.ld").write_text(
        "SECTIONS { .text 0 : { *(.entry) *(.text*) } "
        ".other : { *(.rodata*) *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0, \"static storage\") }", "ascii")
    run("ld", "-T", "transport.ld", "transport.o", "-o", "transport.elf")
    pe.check(any(line.split()[1]=="00000001" for line in run("readelf", "-Ws", "transport.elf").splitlines()
                 if line.endswith(" transport")), "Thumb dispatch at zero")
    run("objcopy", "-O", "binary", "-j", ".text", "transport.elf", "transport.bin")


def fixture():
    nbt.verify(nbt.NBT)
    sections = [part("util", "void put16(", "void tohex("),
                part("lockdown", "enum { MUX_TCP", "struct tcpc {"),
                part("lockdown", "static int mux_send_raw", "static int tcp_send"),
                part("ncm", "#define NTH16", "static struct netif"),
                part("ncm", "static unsigned g_seq", "static pthread_mutex_t g_tx"),
                part("ncm", "static unsigned char g_rx", "static unsigned long long g_frames"),
                part("ncm", "static err_t link_output", "static void* sender"),
                part("ncm", "/* the frames of one block")]
    (out/"p05b.inc").write_text("/* P05B lab selection 2026-12-30 */\n"+"\n".join(sections),"utf8")
    run("gcc", *flags, "-marm", "-I"+str(nbt.CP), "-nostdlib", "-Wl,-Ttext=0x800000,-e,exercise",
        pe.ROOT/"tools/p05b_nbt.c", "-lgcc", "-o", "nbt.elf")
    run("objcopy", "-O", "binary", "nbt.elf", "nbt.bin")
    symbols = {name:int(addr,16) for addr, kind, name in
               (line.split() for line in run("nm", "nbt.elf").splitlines() if len(line.split())==3)}
    pe.check(symbols["_end"]<0x900000, "fixture memory")
    return symbols["exercise"], (out/"nbt.bin").read_bytes()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions for ARM926 checks")
    build()
    from p05b_emulate import emulate
    app = fixture()
    pe.build(out, lambda *args: emulate(*args, app))
    print("SHA256", hashlib.sha256((out/"UsbInspect.dll").read_bytes()).hexdigest())
