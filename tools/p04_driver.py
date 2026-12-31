"""Freestanding, non-claiming USB callback. Only execute in Unicorn with synthetic CE memory."""
from pathlib import Path
import struct
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from p02_arm import BIN, OUT, ROOT
from p02b_arm import tool
from p03_factory import audit, check, p01

out = ROOT/"local/p04"
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(OUT/"emulator"))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_CPU_ARM_926, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
    UC_ARM_REG_R4, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_CPSR)


def build(out=out, transport_test=None):
    def run(*cmd):
        subprocess.run(cmd, cwd=out, check=True)
    run(tool("gcc"), "-mthumb", "-march=armv4t", "-mthumb-interwork", "-Os", "-ffreestanding",
        "-fshort-wchar", "-mfloat-abi=soft", "-mno-unaligned-access", "-Wall", "-Werror",
        "-c", ROOT/"native/UsbInspect.c", "-o", "inspect.o")
    def readelf(flag):
        return subprocess.check_output([tool("readelf"), flag, "inspect.o"], cwd=out, text=True)
    check("R_ARM_" not in readelf("-r") and any(line.split()[1]=="00000001"
          for line in readelf("-Ws").splitlines() if line.endswith(" inspect")), "Thumb leaf at zero")
    run(tool("objcopy"), "-O", "binary", "-j", ".text", "inspect.o", "inspect.bin")
    extra = ["--defsym", "P05B=1"] if transport_test else []
    names = ["USBDeviceAttach", "VP2LastObservation"]
    if transport_test:
        names.append("VP2Transport")
    run(BIN/"arm-wince-as.exe", "-mthumb-interwork", *extra, "-o", "attach.o", ROOT/"native/UsbAttach.s")
    (out/"attach.def").write_text("EXPORTS\n"+"\n".join(names)+"\n", "ascii")
    run(BIN/"arm-wince-ld.exe", "--dll", "--subsystem", "9:6.0", "-e", "DllMain",
        "-o", "UsbInspect.dll", "attach.o", "attach.def")
    dll = out/"UsbInspect.dll"
    b = bytearray(dll.read_bytes())
    h = p01.uint(b,60)
    check(p01.word(b,h+4)==0x1c0 and p01.word(b,h+22)&0x2001==0x2000, "GNU ARM DLL")
    # GNU WinCE ld emits ARM even for this mixed object. Select the ARM/Thumb COFF target.
    struct.pack_into("<H", b, h+4, 0x1c2)
    struct.pack_into("<I", b, h+88, 0)  # clear stale optional checksum
    if transport_test:
        struct.pack_into("<I", b, h+8, 0)  # deterministic COFF and export timestamps
    audit(bytes(b), {}, set(names))
    image = bytearray(p01.uint(b,h+80))
    exp = p01.uint(b,h+120)
    for i in range(p01.word(b,h+6)):
        offset = h+24+p01.word(b,h+20)+40*i
        pos, size, start = struct.unpack_from("<III", b, offset+12)
        if transport_test and pos<=exp<pos+size:
            struct.pack_into("<I", b, start+exp-pos+4, 0)
        image[pos:pos+size] = b[start:start+size]
    exports = p01.pe(bytes(b))["exports"]
    functions = {name:p01.uint(image,p01.uint(image,exp+28)+4*(i-p01.uint(image,exp+16)))
                 for i,name in exports.items()}
    functions["entry"] = p01.uint(b,h+40)
    reloc, size = struct.unpack_from("<II", b, h+160)
    page, block = struct.unpack_from("<II", image, reloc)
    fixes = [x for x, in struct.iter_unpack("<H", image[reloc+8:reloc+size]) if x]
    check(block==size and len(fixes)==len(set(fixes))==len(names) and
          all(x>>12==3 for x in fixes), "HIGHLOW fixups")
    base = p01.uint(b,h+52)
    for address in (base, 0x31000000):
        loaded = image.copy()
        for fix in fixes:
            pos = page+(fix&4095)
            struct.pack_into("<I", loaded, pos, p01.uint(image,pos)+address-base)
        emulate(address, bytes(loaded), functions)
        if transport_test:
            transport_test(address, bytes(loaded), functions["VP2Transport"])
    dll.write_bytes(b)
    print("PASS UsbInspect.dll", len(b), "bytes, mapped",len(image),len(fixes),"HIGHLOW, zero imports")


def emulate(base, image, functions):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_926)
    cpu.mem_map(base,len(image))
    cpu.mem_write(base,image)
    cpu.mem_map(0x10000,0x10000)
    device, table, iface, accepted, sp = 0x11000,0x12000,0x13000,0x14000,0x1ff00
    def put(addr,*values):
        cpu.mem_write(addr, struct.pack("<"+"I"*len(values),*values))
    def call(name,thumb):
        for reg,x in ((UC_ARM_REG_R0,device),(UC_ARM_REG_R1,table),(UC_ARM_REG_R2,iface),
                      (UC_ARM_REG_R4,1234),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,0x10000|thumb)):
            cpu.reg_write(reg,x)
        cpu.emu_start(base+functions[name],0x10000,count=256)
        check(cpu.reg_read(UC_ARM_REG_PC)==0x10000 and cpu.reg_read(UC_ARM_REG_SP)==sp and
              cpu.reg_read(UC_ARM_REG_R4)==1234 and (cpu.reg_read(UC_ARM_REG_CPSR)>>5)&1==thumb,
              "interworking or stack")
        return cpu.reg_read(UC_ARM_REG_R0)
    put(sp,accepted,0,0)
    put(device,32,0x112)
    put(device+12,0x05ac)
    put(device+20,6<<8,0,0x15000)
    put(iface,28)
    cpu.mem_write(iface+4, bytes([9,4,1,0,2,255,254,2,0]))
    for thumb in (0,1):
        check(call("entry",thumb)==1,"entry")
        # Fake GetDeviceInfo returns the handle itself in ARM or Thumb state.
        put(0x10100,0x4770 if thumb else 0xe12fff1e)
        for count,sub,ptr,expected in ((172,254,0x10100|thumb,0x601),(168,254,1,0),
                                       (172,253,1,0),(172,254,0,0)):
            put(table,count)
            put(table+52,ptr)
            cpu.mem_write(iface+10,bytes([sub]))
            put(accepted,1)
            check(call("USBDeviceAttach",thumb)==0 and cpu.mem_read(accepted,4)==bytes(4),
                  "must always decline")
            check(call("VP2LastObservation",thumb)==expected,"observation")
    print("PASS ARM926",hex(base),"entry, synthetic mux, wrong table, Ethernet, missing slot, ARM/Thumb")


if __name__ == "__main__":
    build()
