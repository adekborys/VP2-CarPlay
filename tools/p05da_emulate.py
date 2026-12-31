"""Exercise the compiled diagnostic, with only in-memory CE/GDI and storage responses."""
import struct

import p02b_emulate as ce


def run(image, symbols, imports, marker, case, width=400, height=240):
    cpu, base, stubs, regs = ce.load_arm926(image, symbols, imports)
    start = 0xffff8000
    elapsed = procedure = destroyed = opened = closed = writes = volumes = 0
    searches = search_closes = 0
    labels = []
    report = b""
    paint = (15, 0, 0)
    leave = (0x201, 0, width-1)
    save = (0x201, 0, (height-1) << 16 | (width-1))
    next_page = (0x201, 0, (height-1) << 16)
    previous = (0x201, 0, (height-1) << 16 | (width//2))
    events = {
        "exit": [leave], "focus": [save, paint, (8, 0, 0)], "inactive": [(6, 0, 0)],
        "escape": [(0x100, 27, 0)], "back": [(0x100, 8, 0)], "close": [(16, 0, 0)],
        "destroy": [(2, 0, 0)], "quit": [(18, 0, 0)], "cancel": [save, paint, save, paint, leave],
        "unpainted": [save, next_page, leave], "timeout": [next_page, paint, save, paint],
        "catalog": [next_page, paint]*7 + [previous, paint, leave],
        "missing": [next_page, paint]*6 + [leave],
        "brush": [], "window": [], "class": [], "ram": [], "slow": [], "destroy_error": [leave],
    }
    export = case not in events
    actions = [paint] + events.get(case, [save, paint, next_page, paint, save, paint, next_page, paint, leave])

    def wide(ptr):
        out = bytearray()
        for i in range(128):
            pair = cpu.mem_read(ptr+i*2, 2)
            if pair == b"\0\0":
                return out.decode("utf-16le")
            out.extend(pair)
        raise ValueError("unterminated string")

    def put(ptr, *values):
        cpu.mem_write(ptr, struct.pack("<"+"I"*len(values), *values))

    def word(ptr):
        return struct.unpack("<I", cpu.mem_read(ptr, 4))[0]

    def hook(uc, pc, size, unused):
        nonlocal elapsed, procedure, destroyed, opened, closed, writes, volumes, report
        nonlocal searches, search_closes
        name = imports[(pc-stubs)//4]
        a, b, c, d = (uc.reg_read(r) for r in regs)
        result = 1
        if name == "GetSystemMetrics":
            result = (width, height)[a]
        elif name == "GetTickCount":
            result = (start+elapsed) & 0xffffffff
        elif name == "Sleep":
            assert case == "timeout" and a == 20
            elapsed += a
        elif name == "RegisterClassW":
            procedure = word(a+4)
            result = int(case != "class")
        elif name == "GlobalMemoryStatus":
            assert word(a) == 32
            put(a+8, 128 << 20, 0 if case == "ram" else 32 << 20)
        elif name == "GetVersionExW":
            assert word(a) == 276
            put(a+4, 6, 0, 1234)
            result = int(case != "missing")
            if case == "slow":
                elapsed += 60000
        elif name == "GetSystemInfo":
            put(a, 5, 4096)
            put(a+24, 2577)
        elif name == "GetModuleHandleW":
            result = int(not a or (case != "missing" and wide(a) == "IPDSvc.dll"))
        elif name == "GetFileAttributesW":
            assert wide(a).startswith("\\Windows\\")
            result = 0xffffffff if case == "missing" else 0x80
        elif name == "FindFirstDevice":
            assert a == 0 and word(c) == 1584
            if wide(b) == "DSK1:":
                key = (r"Drivers\BuiltIn\NandFlashDisk" if case == "flash"
                       else r"Drivers\USB\ClientDrivers\Mass_Storage_Class\6")
                put(c+4, 17 if volumes == 1 or case != "swap" else 18)
                uc.mem_write(c+12, ("DSK1:\0"+key+"\0").encode("utf-16le"))
            result = 0xffffffff if case == "missing" else 9
            searches += result == 9
        elif name == "FindClose":
            assert a == 9
            search_closes += 1
            result = int(case != "search_error")
        elif name == "CreateWindowExW":
            assert not a and d == 0x90000000
            result = int(case != "window")
        elif name == "PeekMessageW":
            result = int(bool(actions))
            if actions:
                event = actions.pop(0)
                if case == "timeout" and event == save:
                    elapsed = 59000
                put(a, 1, *event)
        elif name == "DispatchMessageW":
            for i, reg in enumerate(regs):
                uc.reg_write(reg, word(a+4*i))
            uc.reg_write(ce.UC_ARM_REG_PC, procedure)
            return
        elif name == "DrawTextW":
            labels.append(wide(b))
            if labels[-1] == "EXIT":
                assert struct.unpack("<4I", uc.mem_read(d, 16)) == (width*3//4, 0, width, height//5)
        elif name == "CreateSolidBrush":
            result = int(case != "brush")
        elif name == "DestroyWindow":
            destroyed += 1
            result = int(case != "destroy_error")
        elif name == "CeGetVolumeInfoW":
            assert export and wide(a) == r"\Hard Disk" and b == 0 and word(c) == 144
            assert "TAK" in labels
            volumes += 1
            uc.mem_write(c+16, "DSK1:\0".encode("utf-16le"))
            result = int(case != "no_media" and not (case == "detach" and volumes == 2))
            if case == "late" and volumes == 2:
                elapsed = 60000
        elif name == "CreateFileW":
            assert volumes == 1 and wide(a) == r"\Hard Disk\VP2-P05DA\REPORT.TXT"
            assert (b, c, d, word(uc.reg_read(ce.UC_ARM_REG_SP))) == (0xc0000000, 0, 0, 3)
            opened += 1
            result = 0xffffffff if case == "open_error" else 42
        elif name == "GetFileSize":
            assert a == 42
            put(b, 0)
            result = len(marker) + int(case == "used")
        elif name == "ReadFile":
            assert a == 42 and c == len(marker)
            uc.mem_write(b, marker if case != "bad_marker" else b"X"*c)
            put(d, c)
        elif name == "WriteFile":
            assert a == 42 and volumes == 2 and 0 < c < 2048
            writes += 1
            report = bytes(uc.mem_read(b, c))
            put(d, c - int(case == "short"))
            result = int(case != "write_error")
        elif name == "FlushFileBuffers":
            assert a == 42 and writes == 1
            result = int(case != "flush_error")
        elif name == "CloseHandle":
            assert a == 42
            closed += 1
            result = int(case != "close_error")
        elif name not in ("BeginPaint", "EndPaint", "SetTextColor", "SetBkMode", "FillRect",
                          "DeleteObject", "InvalidateRect"):
            raise AssertionError(name)
        uc.reg_write(regs[0], result)
        uc.reg_write(ce.UC_ARM_REG_PC, uc.reg_read(ce.UC_ARM_REG_LR))

    cpu.hook_add(ce.UC_HOOK_CODE, hook, begin=stubs, end=stubs+4*len(imports)-1)
    cpu.emu_start(base+word(base+128+40), stubs+4092, timeout=5000000)
    expected = {"class": 2, "window": 3, "ram": 5, "slow": 5, "destroy_error": 6, "brush": 7}
    code = expected.get(case, 4 if export and case != "save" else 0)
    assert cpu.reg_read(ce.UC_ARM_REG_PC) == stubs+4092
    assert cpu.reg_read(regs[0]) == code, (case, cpu.reg_read(regs[0]), code)
    assert destroyed == int(case not in ("ram", "slow", "class", "window", "destroy"))
    assert searches == search_closes
    assert opened == int(export and case not in ("no_media", "flash", "search_error"))
    assert closed == opened - int(case == "open_error")
    assert writes == int(case in ("save", "short", "write_error", "flush_error", "close_error"))
    if case == "timeout":
        assert elapsed == 60000 and "TAK" in labels
    if case == "catalog":
        assert labels.count("EXIT") == 9 and labels.count("7/7 Status") == 2
        assert "Windows CE 6.0 build 1234" in labels and "CPU ARM type 2577" in labels
        assert "RAM KiB free/total 32768 / 131072" in labels and "IPD1: listed" in labels
        assert "IPDSvc.dll mapped" in labels and "quartz.dll file" in labels
    if case == "missing":
        assert labels.count("Windows CE UNKNOWN") == 1
        assert sum(s.endswith(".dll UNKNOWN") for s in labels) == 20 and "IPD1: UNKNOWN" in labels
    if case == "save":
        assert "Zapisano" in labels and report.count(b"\r\n") == 35
        assert b"ACP version/status UNKNOWN" in report and b"Drivers" not in report
    if export and code == 4 and case not in ("late",):
        assert "Blad" in labels
    print("PASS ARM926", case, width, height, "return", code, "writes", writes)


def test(image, symbols, imports, marker):
    if not __debug__:
        raise RuntimeError("Assertions required")
    for case in ("exit focus inactive escape back close destroy quit cancel unpainted timeout "
                 "catalog missing brush window class ram slow destroy_error save no_media flash "
                 "search_error swap open_error used bad_marker detach late short write_error "
                 "flush_error close_error").split():
        run(image, symbols, imports, marker, case)
    for width, height in ((320, 240), (800, 480), (479, 271)):
        run(image, symbols, imports, marker, "catalog", width, height)
