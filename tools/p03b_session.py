"""Build memory-only transport checks from the pinned NBT, lwIP and TLS sources."""
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02c_nbt as nbt

out = nbt.ROOT/"local/p03b"
tls, lw = nbt.TLS, nbt.LWIP/"src"


def part(unit, start, end=None):
    s = (nbt.CP/("cp_"+unit+".c")).read_text("utf8")
    a = s.index(start)
    return s[:s.index("#include")] + s[a:s.index(end, a) if end else None]


def build(name, parts, flags, sources):
    (out/(name+".inc")).write_text(
        "/* VP2 P03B, selected for offline use 2026-12-30. */\n"+"\n".join(parts), "utf8")
    exe = out/(name+".exe")
    common = ["-std=gnu99", "-O2", "-UNDEBUG", "-I.", "-I"+str(nbt.CP)]
    main = nbt.ROOT/("tools/"+name+".c")
    subprocess.run([nbt.arm.lab.ZIG, "cc", *common, *flags, main, *sources, "-o", exe], cwd=out, check=True)
    subprocess.run([exe], cwd=out, check=True, timeout=15)
    # Partial link only. Keep the CE entropy provider unresolved, never substitute a test RNG.
    if "--arm" in sys.argv:
        obj = out/(name+".o")
        subprocess.run([nbt.arm.tool("gcc"), *common, "-march=armv4t", "-marm",
                        "-mfloat-abi=soft", "-mthumb-interwork", "-mno-unaligned-access",
                        "-fshort-wchar", "-nostdlib", "-r", *(f for f in flags if f != "-lbcrypt"),
                        main, *(p for p in sources if p.name != "entropy_poll.c"), "-o", obj],
                       cwd=out, check=True)
        undefined = subprocess.check_output([nbt.arm.tool("nm"), "-u", obj], text=True)
        pending = {line.split()[-1] for line in undefined.splitlines()}
        platform = {"mbedtls_platform_entropy_poll"} if name == "p03b_tls" else set()
        if {s for s in pending if s.startswith(("mbedtls_", "tcp_", "netif_", "bp_"))} != platform:
            raise ValueError(undefined)
        print(obj.name, obj.stat().st_size, "bytes, unresolved", *sorted(pending), flush=True)


def main(emit=build):
    for tree in nbt.PINS:
        nbt.verify(tree)
    os.environ["ZIG_GLOBAL_CACHE_DIR"] = str(nbt.ROOT/"local/zig-cache")
    out.mkdir(parents=True, exist_ok=True)
    util = part("util", "void put16(", "void tohex(")
    # Exclude the original certificate policy and every persistent pairing operation.
    parts = [util, part("lockdown", "enum { MUX_TCP", "static struct tcpc* tcp_open"),
             part("lockdown", "static int tcp_take", "static void tls_error"),
             part("lockdown", "static void stream_free", "static int stream_tls_setup"),
             part("lockdown", "int stream_write(", "/* ---- the pair record"),
             part("iap2", "static unsigned char csum(", "static int csm_send"),
             part("iap2", "static int send_syn(", "static void link_in(")]
    units = """aes block_cipher ccm cipher cipher_wrap constant_time ctr_drbg entropy entropy_poll
               md platform platform_util sha256 ssl_ciphersuites ssl_client ssl_msg ssl_tls
               ssl_tls12_client ssl_tls12_server""".split()
    emit("p03b_tls", parts, ["-I"+str(tls/"include"), "-I"+str(tls/"configs"),
          '-DMBEDTLS_CONFIG_FILE="config-ccm-psk-tls1_2.h"', "-DMBEDTLS_PLATFORM_C", "-lbcrypt"],
          [tls/"library"/(u+".c") for u in units])
    parts = [util, part("ncm", "#define NTH16", "static unsigned char g_mac"),
             part("ncm", "static unsigned g_seq", "static pthread_mutex_t g_tx"),
             part("ncm", "static unsigned char g_rx", "static FILE* g_pcap"),
             part("ncm", "static err_t link_output", "static void* sender"),
             part("ncm", "static void frame_in("),
             part("airplay", "struct request {", "static void plist_answer")]
    units = """init def inet_chksum ip mem memp netif pbuf stats tcp tcp_in tcp_out timeouts
               ipv6/ip6 ipv6/ip6_addr ipv6/nd6 ipv6/ethip6 ipv6/icmp6""".split()
    emit("p03b_tcp", parts, ["-I"+str(nbt.ROOT/"src/Direct"), "-I"+str(lw/"include"),
          "-DVP2_TCP_LAB"], [nbt.CP/"cp_bplist.c", lw/"netif/ethernet.c"] +
          [lw/"core"/(u+".c") for u in units])


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--arm"]):
        raise SystemExit("Use --arm for additional relocatable ARMv4T objects")
    main()
