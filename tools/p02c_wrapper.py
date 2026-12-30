"""Stage an offline CE 6 ARMV4I descriptor-only RealVNC project. Never deploy or load."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02c_nbt as nbt

ROOT = nbt.ROOT
REAL = ROOT/"upstream/CEUSBKWrapper"
PROFILE = ROOT/"src/Direct/usb_profile.h"
GUARD = """/* VP2-CarPlay, modified 2026-12-30. Lab only, no image integration. */
#if !defined(_WIN32_WCE) || _WIN32_WCE != 0x600 || !defined(_M_ARM)
#error Use the Windows CE 6.0 ARMV4I Platform Builder toolchain
#endif
typedef char Vp2PointerSize[(sizeof(void *) == 4) ? 1 : -1];
"""
FILTER = """
    if (!fAcceptControl) return FALSE;
    *fAcceptControl = FALSE;
    if (!lpInterface || !lpUsbFuncs || !lpUsbFuncs->lpGetDeviceInfo) return FALSE;
    LPCUSB_DEVICE dev = lpUsbFuncs->lpGetDeviceInfo(hDevice);
    if (!dev || !dev->lpActiveConfig) return FALSE;
    LPCUSB_CONFIGURATION cfg = dev->lpActiveConfig;
    Vp2Interface rows[32];
    if (!cfg->lpInterfaces || cfg->dwNumInterfaces > 32) return FALSE;
    bool match = false;
    for (DWORD i = 0; i < cfg->dwNumInterfaces; ++i) {
        const USB_INTERFACE_DESCRIPTOR& d = cfg->lpInterfaces[i].Descriptor;
        rows[i].number = d.bInterfaceNumber;
        rows[i].cls = d.bInterfaceClass;
        rows[i].sub = d.bInterfaceSubClass;
        rows[i].protocol = d.bInterfaceProtocol;
        const USB_INTERFACE_DESCRIPTOR& asked = lpInterface->Descriptor;
        if (d.bInterfaceNumber == asked.bInterfaceNumber &&
            d.bAlternateSetting == asked.bAlternateSetting &&
            d.bInterfaceClass == asked.bInterfaceClass &&
            d.bInterfaceSubClass == asked.bInterfaceSubClass &&
            d.bInterfaceProtocol == asked.bInterfaceProtocol) match = true;
    }
    if (!match || !vp2_candidate(dev->Descriptor.idVendor, rows, cfg->dwNumInterfaces,
                                 lpInterface->Descriptor.bInterfaceNumber)) return FALSE;
"""
LIMIT = """
    switch (dwCode) {
    case IOCTL_UKW_GET_DEVICES:
    case IOCTL_UKW_PUT_DEVICES:
    case IOCTL_UKW_GET_DEVICE_INFO:
    case IOCTL_UKW_GET_CONFIG_DESC:
    case IOCTL_UKW_GET_ACTIVE_CONFIG_VALUE:
        break;
    default:
        SetLastError(ERROR_NOT_SUPPORTED);
        return FALSE;
    }
"""


def edit(path, start, end, replacement):
    text = path.read_text("utf8")
    if text.count(start) != 1:
        raise ValueError(start)
    a = text.index(start)
    b = text.index(end, a) if end else a
    path.write_text(text[:a]+replacement+text[b:], "utf8")


def stage():
    nbt.PINS[REAL] = "36d347bc2ecb702a265231483ff9bdce3ac212ca"
    nbt.verify(REAL)
    nbt.verify(nbt.NBT)
    nbt.OUT.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="CE6-ARMV4I-", dir=nbt.OUT))
    # Read only tracked source, including upstream notices. No installer or tests.
    for item in subprocess.check_output(["git", "-C", REAL, "ls-files"], text=True).splitlines():
        if item.startswith("test/") or item == ".gitignore":
            continue
        path = dest/item
        path.parent.mkdir(exist_ok=True)
        if path.suffix in (".reg", ".bib", ".dat", ".db"):
            path.write_bytes(b"")  # keep PB project references valid
        else:
            shutil.copyfile(REAL/item, path)
    shutil.copyfile(PROFILE, dest/"drv/usb_profile.h")
    shutil.copyfile(nbt.NBT/"LICENSE-GPL-3.0.txt", dest/"LICENSE-GPL-3.0.txt")
    drv = dest/"drv/ceusbkwrapperdrv.cpp"
    lib = dest/"lib/ceusbkwrapper.cpp"
    edit(drv, "DBGPARAM dpCurSettings", None, GUARD+'#include "usb_profile.h"\n')
    edit(drv, "return UsbDeviceList::Get()->AttachDevice(", None, FILTER)
    edit(drv, "switch(dwCode) {", None, LIMIT)
    edit(lib, "ceusbkwrapper_API HANDLE UkwOpenDriver()", None, GUARD)
    edit(lib, "if (ret != INVALID_HANDLE_VALUE)\n\t\treturn ret;", "\n}",
         "return ret; // Existing UKW0: only. Never activate another device.")
    edit(lib, "DEVMGR_DEVICE_INFORMATION di;", "\n}", "CloseHandle(hDriver);")
    if "ActivateDevice(" in lib.read_text() or "DeactivateDevice(" in lib.read_text():
        raise ValueError("Unexpected driver activation")
    print("Source stage", dest.relative_to(ROOT), "no registry or image payload")
    return dest


def builder(dest):
    root = Path(os.environ.get("_WINCEROOT", "C:/WINCE600"))
    common = root/"PUBLIC/COMMON"
    ddk = any((common/part/"INC/usbdi.h").is_file() for part in ("OAK", "DDK", "SDK"))
    if (os.environ.get("_TGTCPU", "").upper() != "ARMV4I" or not shutil.which("build.exe")
            or not os.environ.get("_PROJECTROOT") or not ddk or not (common/"SDK/INC/windows.h").is_file()):
        raise SystemExit("Blocked: need CE 6.0 Platform Builder ARMV4I shell, OS design and USB DDK")
    for sub in ("drv", "lib"):
        subprocess.run(["build.exe", "-c"], cwd=dest/sub, check=True)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--build"]):
        raise SystemExit("Use no arguments to stage, or --build in an isolated PB lab")
    project = stage()
    if sys.argv[1:]:
        builder(project)
