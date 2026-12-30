"""Build NBT components and offline tests from pinned sources. No radio or USB I/O."""
from pathlib import Path
import os
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02b_arm as arm

ROOT = arm.lab.ROOT
OUT = ROOT / "local/p02c"
NBT = ROOT / "upstream/nbt-p02c"
CP = NBT / "src/carplay"
LWIP = ROOT / "upstream/lwip"
TLS = ROOT / "upstream/mbedtls"
PINS = {NBT: "6a31987b6458e061ff2603c204d737553919c083",
        LWIP: "77dcd25a72509eb83f72b033d219b1d40cd8eb95",
        TLS: "068ff080b369adfac81509f9b57b2afabaf82dc5"}
NOTE = "/* VP2-CarPlay P02C, modified for offline portability on 2026-12-30. GPL-3.0-only. */\n"


def verify(tree):
    arm.lab.PINS[tree] = PINS[tree]
    arm.lab.verify(tree)


def run(*args):
    subprocess.run(args, cwd=OUT, check=True)


def prepare():
    for tree in PINS:
        verify(tree)
    OUT.mkdir(parents=True, exist_ok=True)
    # Remove BMW's process management entirely. An occupied interface stays busy.
    usb = (CP/"cp_usb.c").read_text("utf8")
    usb = usb[:usb.index("static int number_after")] + usb[usb.index("static int carplay_request"):]
    busy = usb.index("    if (!dev && g_busy)")
    usb = usb[:busy] + usb[usb.index("    if (!dev) {", busy):]
    usb = usb.replace('#include "../remote/nv_read.h"', "").replace("nv_copy(", "memcpy(")
    if "kill(" in usb or "popen(" in usb or "nv_copy(" in usb:
        raise ValueError("Review upstream USB changes")
    (OUT/"cp_usb.c").write_text(NOTE+usb, "utf8")


def objects():
    includes = [CP, CP/"test_usb_stub", CP/"lwip_port", LWIP/"src/include", TLS/"include"]
    units = ["usb", "lockdown", "iap2", "ncm", "net_lwip", "airplay", "bplist", "screen"]
    for name in units:
        src = (OUT if name == "usb" else CP) / ("cp_"+name+".c")
        run(arm.tool("gcc"), "-std=gnu99", "-march=armv4t", "-marm", "-mthumb-interwork",
            "-mfloat-abi=soft", "-mno-unaligned-access", "-O2", "-ffunction-sections",
            *["-I"+str(d) for d in includes], "-c", src, "-o", src.stem+".o")
        print("ARMv4T object", src.stem, flush=True)


def host():
    os.environ["ZIG_GLOBAL_CACHE_DIR"] = str(ROOT/"local/zig-cache")
    # The mux test exercises the transmitter only. Isolate it from TLS and key storage.
    lockdown = (CP/"cp_lockdown.c").read_text("utf8")
    util = (CP/"cp_util.c").read_text("utf8")
    mux = (lockdown[:lockdown.index('#include "mbedtls/')] +
           lockdown[lockdown.index('#include "cp.h"'):lockdown.index("static int mux_frame")] +
           lockdown[lockdown.index("static int tcp_send"):lockdown.index("static int tcp_poll")] +
           util[:util.index("#include")] + util[util.index("void put16("):util.index("void put16le(")] +
           "void say(const char *fmt, ...) { (void)fmt; }\n")
    # Compile staged sources in the test translation unit, avoiding include-path
    # collisions with the complete QNX originals.
    ncm = (CP/"cp_ncm.c").read_text("utf8")
    boundaries = (util[:util.index("#include")] + util[util.index("void put16("):util.index("void tohex(")]
                  + lockdown[:lockdown.index("#include")]
                  + lockdown[lockdown.index("static char g_answer"):lockdown.index("/* ---- the pair record")]
                  + ncm[:ncm.index("#include")] + ncm[ncm.index("#define NTH16"):ncm.index("static struct netif")]
                  + ncm[ncm.index("static unsigned g_seq"):ncm.index("static pthread_mutex_t g_tx")]
                  + ncm[ncm.index("static unsigned char g_rx"):ncm.index("static unsigned long long g_frames")]
                  + ncm[ncm.index("static err_t link_output"):ncm.index("static void* sender")]
                  + ncm[ncm.index("/* the frames of one block"):])
    (OUT/"nbt_boundaries.inc").write_text(NOTE+boundaries, "utf8")
    direct = ROOT/"src/Direct"
    run(arm.lab.ZIG, "cc", "-std=c99", "-O2", "-UNDEBUG", "-I.", "-I"+str(direct),
        ROOT/"tools/p02c_boundaries.c", "-o", "boundaries.exe")
    run(OUT/"boundaries.exe")
    run(arm.tool("g++"), "-std=c++98", "-march=armv4t", "-marm", "-O2", "-fkeep-static-functions",
        "-x", "c++", "-c", direct/"usb_mux.h", "-o", "profile.o")
    # Windows denies rename on this open file. Close it before replacing the state.
    nav = (CP/"cp_iap2.c").read_text("utf8")
    nav = nav.replace('open(NAV_STATE ".tmp", O_WRONLY', 'open(NAV_STATE ".tmp", O_BINARY | O_WRONLY')
    old = '        rename(NAV_STATE ".tmp", NAV_STATE);\n    close(fd);'
    if nav.count(old) != 1:
        raise ValueError("Review navigation state writer")
    nav = nav.replace(old, '    {\n        close(fd);\n        rename(NAV_STATE ".tmp", NAV_STATE);\n'
                           '    } else close(fd);')
    for name in ("usb", "mux", "tcpseq", "iap2_nav", "annexb", "bplist"):
        src = CP/("test_"+name+"_host.c")
        test = src.read_text("utf8").replace("/tmp/nbt-tests/", "./")
        if name == "iap2_nav":
            test = test.replace('#include "cp_iap2.c"', nav)
        if name == "usb":
            test = test.replace('#include "cp_usb.c"', (OUT/"cp_usb.c").read_text("utf8"))
        if name == "mux":
            test = test.replace('#include "cp_lockdown.c"', mux)
        (OUT/src.name).write_text(NOTE+test, "utf8")
        extra = [CP/"cp_bplist.c"] if name == "bplist" else []
        exe = OUT/(name+".exe")
        run(arm.lab.ZIG, "cc", "-O2", "-UNDEBUG", "-std=gnu99", "-I"+str(ROOT/"tools/nbt_host"),
            "-I"+str(CP), "-I"+str(CP/"test_usb_stub"), src.name, *extra, "-o", exe)
        run(exe)


if __name__ == "__main__":
    prepare()
    objects()
    host()
