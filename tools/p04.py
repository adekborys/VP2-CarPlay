"""Build the separate PC reader and execute only offline simulations."""
import argparse
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02 as cf
import p03_arm as video
import p03b_session as transport

root = cf.ROOT
out = root/"local/p04"
out.mkdir(parents=True,exist_ok=True)
nbt, arm, lab = video.nbt, video.arm, video.lab


def pc():
    cf.OUT.mkdir(parents=True,exist_ok=True)
    parser = cf.UI/"UsbSnapshot.cs"
    hub = root/"tools/P03Hub.cs"
    cf.compile_cs(out/"AppleHubPC.exe","exe",[parser,hub],["/r:System.dll"])
    mode = out/"ModeCheck.exe"
    cf.compile_cs(mode,"exe",[parser,cf.UI/"UsbModePlan.cs",root/"tools/P04Mode.cs",hub],
                  ["/main:ModeCheck","/r:System.dll"])
    result = subprocess.check_output([mode],cwd=out,text=True,timeout=10)
    print(result,flush=True)
    profiles = re.findall(r"^READY (\d+) (\d+)$",result,re.M)
    if profiles != [("64","64"),("512","512")]:
        raise ValueError("missing offline endpoints")
    return profiles


def build(profiles, cross):
    flags, sources = [], []
    def collect(name, parts, options, units):
        if name == "p03b_tcp":
            # Link cp_util only once across the TLS and network objects.
            parts[0] = re.sub(r"(?m)^(void|unsigned) ",r"static \1 ",parts[0])
        (out/(name+".inc")).write_text(nbt.NOTE+"\n".join(parts),"utf8")
        flags.extend(options)
        sources.extend(units)
    transport.main(collect)
    lab.verify(lab.SANTA)
    video.out.mkdir(parents=True,exist_ok=True)
    avcc, clip = video.inputs()
    def array(name,b):
        return "static const unsigned char "+name+"[]={"+",".join(map(str,b))+"};\n"
    (out/"clip.h").write_text(array("avcc",avcc)+array("clip",clip),"ascii")
    part = transport.part
    screen = part("screen","static unsigned char g_params","static unsigned long long g_frames")
    screen += part("screen","static void config(","static int read_all")
    screen = screen.replace('hexdump("configuration", b, n < 64 ? n : 64);','').replace(
        "fifo_write(g_params, g_params_n);","")
    (out/"screen.inc").write_text(nbt.NOTE+screen,"utf8")
    audio = part("audio","struct queue {","static pthread_mutex_t g_m")
    audio += part("audio","static int g_media_cut;","/* ---- streams")
    audio += part("audio","static void clamp(","/* \"Audio gain\"")
    audio += part("audio","static volatile int g_gain_q12","void audio_gain_poll")
    audio += part("audio","static int q_idle(","static void mix_prompt(")
    # Keep the LPCM branch up to the encryption boundary, with a memory-only sink.
    mic = part("mic","struct mic {","/* The web page's microphone")
    mic = mic[:mic.index("if (m->enc)")] + mic[mic.index("for (i = 0; i + 1 < bytes;"):]
    mic = mic[:mic.index("nonce_counter(")] + "observe_mic(m, body, bytes);\n" + mic[mic.index("++m->counter;"):]
    mic = mic.replace("unsigned char nonce[12];","")
    (out/"audio.inc").write_text(nbt.NOTE+audio+mic,"utf8")
    (out/"hid.inc").write_text(nbt.NOTE+part("airplay","void airplay_hid(","static void send_simple"),"utf8")
    decoder = lab.SANTA/"decoder"
    flags += ["-std=gnu11","-O2","-UNDEBUG","-fwrapv","-fno-strict-aliasing","-DVP2_SESSION",
              "-DVP2_NTB","-DBATCH=4","-I.","-I"+str(nbt.CP),"-I"+str(decoder),"-I"+str(lab.SANTA/"include")]
    sources += [root/"tools/p03b_tls.c",root/"tools/p04_session.c",video.src/"direct.c",
                decoder/"h264sw.c",decoder/"yuv565.c"]
    exe = out/"Session.exe"
    subprocess.run([lab.ZIG,"cc",*flags,*sources,root/"tools/p04_metrics.c","-lpsapi","-o",exe],
                   cwd=out,check=True)
    for profile in profiles:
        subprocess.run([exe,*profile],cwd=out,check=True,timeout=60)
    if cross:
        obj=out/"session.o"
        subprocess.run([arm.tool("gcc"),"-march=armv4t","-mthumb-interwork","-marm","-mfloat-abi=soft",
                        "-mno-unaligned-access","-fshort-wchar","-nostdlib","-r",
                        *(f for f in flags if f!="-lbcrypt"),
                        *(s for s in sources if s.name!="entropy_poll.c"),"-o",obj],cwd=out,check=True)
        missing = subprocess.check_output([arm.tool("nm"),"-u",obj],text=True)
        print("ARM partial",obj.stat().st_size,"bytes",*missing.split())
        if re.search(r" U (?:tcp_|netif_|bp_|h264_|mbedtls_(?!platform_entropy_poll))",missing):
            raise ValueError("incomplete stack")


if __name__ == "__main__":
    options=argparse.ArgumentParser()
    options.add_argument("--pc-only",action="store_true")
    options.add_argument("--arm",action="store_true")
    args=options.parse_args()
    profiles=pc()
    if not args.pc_only:
        build(profiles,args.arm)
