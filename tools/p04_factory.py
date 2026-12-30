"""Inspect a bounded set of 13.00.80.01 call sites. No OEM execution or extraction to Git."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p03_factory import p01, rom, check, xip_text, direct_calls
from p02b_arm import tool


def span(code, start, end):
    if "--disassemble" not in sys.argv:
        return
    with tempfile.TemporaryDirectory(dir="local") as tmp:
        path = Path(tmp)/"span.raw"
        path.write_bytes(code[start:end])
        subprocess.run([tool("objdump"), "-b", "binary", "-m", "arm", "-D", "--no-show-raw-insn",
                        "--adjust-vma="+str(start), path],check=True)


def main():
    data = rom.image()
    modules = {n.lower():(r,m) for r in p01.xip(data,0) for n,m in r["modules"].items()}
    core = modules["coredll.dll"][1]["exports"]
    r,m = modules["usbd.dll"]
    t,_ = xip_text(data,r,m)
    delta = int(r["start"],16)-int(r["base"],16)
    o = p01.uint(data,int(m["toc"],16)+24)+delta
    _, rva, _, _, base, _ = struct.unpack_from("<6I", data, o)
    size,_,stored,addr,_,_ = struct.unpack_from("<6I", data, o+24)
    lzx = rom.load_tool("upstream/wince-decompr/wincedecompr.py",
                        "42693ba5e756f664d2405bdaa2f6f9bc5671b5956439aeed581c8e7e89f2e72d")
    table = rom.decode(data,dict(offset=hex(addr+delta),size=size,stored=stored),lzx)
    check(p01.uint(table,240)==172,"table size")
    for slot in (12,16,28,52,56,60,64,68,92,96,104,112,116,128,132,140,144):
        print("USB_FUNCS",slot,hex(p01.uint(table,240+slot)-base))
    imp = p01.uint(data,int(m["e32"],16)+44)-rva
    iat = p01.uint(t,imp+16)-rva+base
    for site in (0x4f68,0x4f78):
        index = (p01.uint(t,site+12)-iat)//4
        print("USBD veneer",hex(site),core[m["imports"]["COREDLL.dll"][index]])
    for a,b in ((0x3088,0x30ac),(0x3700,0x37bc),(0x2650,0x27c8),(0x2e40,0x2e6c),
                (0x2f60,0x2fd8),(0x2cf0,0x2d48),(0x39f4,0x3adc)):
        span(t,a,b)
    for name,a,b in (("ipdhid.dll",0x6004,0x6034),("ipdapi.dll",0x3214,0x3270),
                     ("ihdapi.dll",0x1238,0x12a4),("ipdacpapi.dll",0x4b0,0x54c),
                     ("usbh_jacinto.dll",0xd1a4,0xd200)):
        text,exp = xip_text(data,*modules[name])
        print(name,[k for k,v in exp.items() if v==a],hex(a))
        span(text,a,b)
    with zipfile.ZipFile(p01.ZIP) as z:
        path, = (p for p in z.namelist() if p.endswith("/4010107.FRG"))
        f = p01.load_parser()(zipfile.Path(z,path))
        for name in ("ssw_autolauncher.dll","ssw_autolauncher.exe","usbhid.dll","entipoddrm.dll","ipdsvc.dll"):
            item, = (r for r in f.records if (r.name or "").lower()==name)
            b = f.data[item.body_offset:item.body_offset+item.size]
            meta = p01.pe(b)
            uses = {i:core.get(n,n) for i,n in enumerate(meta["imports"]["COREDLL.dll"])}
            selected = {i:n for i,n in uses.items() if n in ("CreateProcessW","CloseHandle",
                "WaitForSingleObject","GetExitCodeProcess","LoadDriver","LoadLibraryW","WriteFile",
                "GetProcAddressW","ActivateDeviceEx","DeactivateDevice","DeviceIoControl","CopyFileW")}
            print(name, list(selected.values()))
            if name.startswith("ssw_"):
                print({k:list(map(hex,v)) for k,v in direct_calls(b,"coredll.dll",selected).items()})
            if name.endswith("launcher.dll"):
                span(b,0xd88,0xe80)


if __name__=="__main__":
    main()
