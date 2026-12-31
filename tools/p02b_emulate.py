"""Run only the locally built synthetic replay PE under Unicorn with simulated CE services."""
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02b_arm as arm
sys.path.insert(0, str(arm.OUT.parent/"p02/arm/emulator"))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_CPU_ARM_926, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR,
                                UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)


def load_arm926(image, symbols, imports):
    """Map a locally built two-section PE and route imports to test hooks."""
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_926)
    base, stubs, stack = arm.BASE, 0x2000000, 0x3000000
    reg = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
    cpu.mem_map(base, arm.p01.uint(image, 128+80))
    cpu.mem_write(base, image[:512])
    for s in (376, 416):
        rva, length, raw = struct.unpack_from("<III", image, s+12)
        cpu.mem_write(base+rva, image[raw:raw+length])
    cpu.mem_map(stubs, 4096)
    cpu.mem_map(stack, 262144)
    cpu.reg_write(UC_ARM_REG_SP, stack+262144-16)
    cpu.reg_write(UC_ARM_REG_LR, stubs+4092)
    for i in range(len(imports)):
        cpu.mem_write(symbols["IAT"]+4*i, struct.pack("<I", stubs+i*4))
    return cpu, base, stubs, reg


def emulate(image, symbols, width, height, stop, direct=False):
    cpu, base, stubs, reg = load_arm926(image, symbols, arm.IMPORTS)

    def words(addr, count):
        return struct.unpack("<"+"I"*count, cpu.mem_read(addr, count*4))

    tick = checksum = frames = procedure = destroyed = 0
    w = min(width, height*5//3)
    h = width*3//5 if width*3//5 <= height else height
    x0, y0 = (width-w)//2, (height-h)//2
    actions = [(0x201, x0, y0), (0x200, x0+w//2, y0+h//2), (0x202, width-1, height-1)]
    if direct and (x0 or y0):
        actions.insert(0, (0x201, 0, 0))  # outside the displayed video
    if direct and stop == "focus":
        actions.pop()  # lose focus during a drag
    close = {"tap": (0x201,width-1,0), "focus": (6,0,0), "esc": (0x100,0,0)}
    touches = []

    def check_report(down, x, y):
        expected = struct.pack("<BBHHBBHH", 0, down, x, y, 1, 0, 0, 0)
        assert cpu.mem_read(symbols["session"]+44, 12) == expected

    def hook(uc, pc, size, unused):
        nonlocal tick, checksum, frames, procedure, destroyed
        name = arm.IMPORTS[(pc-stubs)//4]
        a, b, c, d = [uc.reg_read(r) for r in reg]
        ret = 1
        if name == "GetSystemMetrics":
            ret = (width, height)[a]
        elif name == "RegisterClassW":
            procedure = words(a+4,1)[0]
        elif name == "GetTickCount":
            ret = tick
        elif name == "Sleep":
            tick += 30000 if stop == "timeout" else 34
        elif name == "PeekMessageW":
            ret = 0
            if frames and (actions or (frames >= 6 and stop in close)):
                m, x, y = actions.pop(0) if actions else close[stop]
                uc.mem_write(a, struct.pack("<4I",1,m,27 if m == 0x100 else 0,x | (y<<16)))
                ret = 1
        elif name in ("UpdateWindow", "DispatchMessageW"):
            args = (1,15,0,0) if name=="UpdateWindow" else words(a,4)
            if name == "DispatchMessageW" and args[1] in (0x200, 0x202):
                touches.append(words(symbols["session"]+(8 if direct else 56),3))
                if direct:
                    check_report(1, *touches[-1][1:])
            for r,v in zip(reg,args):
                uc.reg_write(r,v)
            uc.reg_write(UC_ARM_REG_PC, procedure)
            return
        elif name == "StretchDIBits":
            args = words(uc.reg_read(UC_ARM_REG_SP),9)
            ht, _, _, sw, sh, src, bmi, _, rop = args
            assert (b,c,d,ht,sw,sh,rop) == (x0,y0,w,h,800,480,0xcc0020)
            assert words(bmi+40,3)==(0xf800,0x7e0,31)
            for value, in struct.iter_unpack("<H",uc.mem_read(src,sw*sh*2)):
                checksum = (checksum*33 + value) & 0xffffffff
            frames += 1
            ret = sh
        elif name == "DestroyWindow":
            destroyed += 1
        uc.reg_write(reg[0],ret)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_CODE, hook, begin=stubs, end=stubs+4*len(arm.IMPORTS)-1)
    cpu.emu_start(base+arm.p01.uint(image,128+40), stubs+4092, timeout=60000000)
    if stop == "reject":
        assert cpu.reg_read(UC_ARM_REG_PC) == stubs+4092 and cpu.reg_read(reg[0]) == 1
        assert procedure == frames == destroyed == 0
        return
    assert cpu.reg_read(UC_ARM_REG_PC)==stubs+4092 and cpu.reg_read(reg[0])==0 and destroyed==1
    if direct and stop == "timeout":
        assert frames == 1 and not touches and words(symbols["session"],2) == (1,0)
    elif direct:
        assert frames == 6
        mid = (w//2*799//(w-1), h//2*479//(h-1))
        assert touches == [(1,0,0)] + ([] if stop == "focus" else [(2,*mid)])
        final = mid if stop == "focus" else (799,479)
        assert words(symbols["session"],5) == (frames,3,3,*final)
        check_report(0, *final)
    elif stop != "timeout":
        assert frames == 6 and words(symbols["session"],4)==(6,320,1,3)
        assert touches[0]==(14,0,0) and touches[1][0]==15
        assert words(symbols["session"]+56,3)==(16,10000,10000)
    print("ARM926", width, height, stop, "frames", frames, "RGB565", hex(checksum), "closed", destroyed)
    return checksum


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Do not disable verification")
    image, symbols = arm.build()
    host = subprocess.check_output([arm.OUT/"santa.exe","arm.wire","arm.yuv"], cwd=arm.OUT)
    expected = int(host.split()[2],16)
    for reason, w, h in [("tap",400,240), ("focus",800,480), ("esc",400,240), ("timeout",400,240)]:
        actual = emulate(image, symbols, w, h, reason)
        if reason != "timeout":
            assert actual == expected, (actual, expected)
