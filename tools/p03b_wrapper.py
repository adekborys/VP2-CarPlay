"""RealVNC CE6 lab profile. Stage only unless explicitly built in an authorized PB shell."""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p03_wrapper as previous

base = previous.base
CHECKS = """
#define VP2_ABI(type, member, offset) typedef char Vp2_##type##_##member[offsetof(type, member)==offset ? 1 : -1]
typedef char Vp2Table[sizeof(USB_FUNCS)==172 ? 1 : -1];
typedef char Vp2Device[sizeof(USB_DEVICE)==32 ? 1 : -1];
VP2_ABI(USB_DEVICE, lpActiveConfig, 28);
VP2_ABI(USB_CONFIGURATION, dwNumInterfaces, 20);
VP2_ABI(USB_INTERFACE, lpEndpoints, 20);
VP2_ABI(USB_FUNCS, lpGetDeviceInfo, 52);
VP2_ABI(USB_FUNCS, lpGetDescriptor, 68);
VP2_ABI(USB_FUNCS, lpIssueBulkTransfer, 116);
VP2_ABI(USB_FUNCS, lpGetTransferStatus, 132);
VP2_ABI(USB_FUNCS, lpCloseTransfer, 144);
#undef VP2_ABI
#include "usb_mux.h"
"""
FILTER = """
    if (!hDevice || !lpInterface || !lpUsbFuncs || lpUsbFuncs->dwCount != sizeof(USB_FUNCS) ||
        !lpUsbFuncs->lpGetDeviceInfo || !lpUsbFuncs->lpGetDescriptor ||
        !lpUsbFuncs->lpGetTransferStatus || !lpUsbFuncs->lpCloseTransfer ||
        !lpUsbFuncs->lpOpenClientRegistyKey || !lpUsbFuncs->lpRegisterNotificationRoutine ||
        !lpUsbFuncs->lpUnRegisterNotificationRoutine) return FALSE;
    const USB_INTERFACE_DESCRIPTOR& asked = lpInterface->Descriptor;
    if (asked.bAlternateSetting || asked.bInterfaceClass != 255 ||
        asked.bInterfaceSubClass != 254 || asked.bInterfaceProtocol != 2) return FALSE;
    LPCUSB_DEVICE dev = lpUsbFuncs->lpGetDeviceInfo(hDevice);
    if (!dev || !dev->lpActiveConfig) return FALSE;
    LPCUSB_CONFIGURATION cfg = dev->lpActiveConfig;
    if (!cfg->lpInterfaces || cfg->dwNumInterfaces > 128) return FALSE;
    Vp2Row rows[128];
    for (DWORD i = 0; i < cfg->dwNumInterfaces; ++i) {
        const USB_INTERFACE_DESCRIPTOR& d = cfg->lpInterfaces[i].Descriptor;
        rows[i].descriptor.number = d.bInterfaceNumber;
        rows[i].descriptor.cls = d.bInterfaceClass;
        rows[i].descriptor.sub = d.bInterfaceSubClass;
        rows[i].descriptor.protocol = d.bInterfaceProtocol;
        rows[i].alt = d.bAlternateSetting;
    }
    if (!vp2_mux_callback(dev->Descriptor.idVendor, rows, cfg->dwNumInterfaces,
                          cfg->Descriptor.bNumInterfaces, asked.bInterfaceNumber)) return FALSE;
    """


def stage():
    dest = previous.stage()
    drv = dest/"drv/ceusbkwrapperdrv.cpp"
    shutil.copyfile(base.PROFILE.with_name("usb_mux.h"), dest/"drv/usb_mux.h")
    base.edit(drv, "DBGPARAM dpCurSettings", None, CHECKS)
    base.edit(drv, "if (!lpInterface || !lpUsbFuncs", "return UsbDeviceList::Get()->AttachDevice(", FILTER)
    # No transfer IOCTL can reach a pipe. Leave the constructor's empty claim list in place.
    dev = dest/"drv/UsbDevice.cpp"
    base.edit(dev, "// Allocate any structures needed", "// Fetch and cache raw configuration",
              "// VP2 P03B descriptor-only profile skips pipe and claimer allocation.\n\t")
    print("P03B mux only, USBD table guards, no interface claimers")
    return dest


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--build"]):
        raise SystemExit("Use --build only in an authorized isolated PB shell")
    project = stage()
    if sys.argv[1:]:
        previous.prerequisites()
        base.builder(project)
