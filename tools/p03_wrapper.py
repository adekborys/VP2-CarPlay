"""Prepare a CE6 PB lab project with the IPDHID layout constraints. No deployment."""
from pathlib import Path
import os
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02c_wrapper as base

# Only fields actually constrained by the reviewed USBCheckConfiguration routine.
LAYOUT = """
#include <stddef.h>
#define VP2_FIELD(name, cond) typedef char Vp2Check##name[(cond) ? 1 : -1]
VP2_FIELD(DeviceCount, offsetof(USB_DEVICE, Descriptor) +
    offsetof(USB_DEVICE_DESCRIPTOR, bNumConfigurations) == 21);
VP2_FIELD(ConfigList, offsetof(USB_DEVICE, lpConfigs) == 24);
VP2_FIELD(ConfigSize, sizeof(USB_CONFIGURATION) == 32);
VP2_FIELD(InterfaceCount, offsetof(USB_CONFIGURATION, Descriptor) +
    offsetof(USB_CONFIGURATION_DESCRIPTOR, bNumInterfaces) == 8);
VP2_FIELD(InterfaceList, offsetof(USB_CONFIGURATION, lpInterfaces) == 24);
VP2_FIELD(InterfaceSize, sizeof(USB_INTERFACE) == 28);
VP2_FIELD(Alt, offsetof(USB_INTERFACE, Descriptor) +
    offsetof(USB_INTERFACE_DESCRIPTOR, bAlternateSetting) == 7);
VP2_FIELD(Class, offsetof(USB_INTERFACE, Descriptor) +
    offsetof(USB_INTERFACE_DESCRIPTOR, bInterfaceClass) == 9);
#undef VP2_FIELD
"""
TRANSFER = """
        const DWORD requested = mConfigDescriptors[i].wTotalLength;
        USB_TRANSFER transfer = mUsbFuncs->lpGetDescriptor(mDevice, NULL, NULL, 0,
            USB_CONFIGURATION_DESCRIPTOR_TYPE, i, 0, requested, mConfigDescriptors[i].pDescriptor);
        DWORD actual = 0, error = 0;
        BOOL complete = transfer && mUsbFuncs->lpGetTransferStatus(transfer, &actual, &error);
        BOOL closed = transfer && mUsbFuncs->lpCloseTransfer(transfer);
        if (!complete || !closed || error != USB_NO_ERROR || actual != requested) {
            DestroyAllConfigDescriptors();
            return FALSE;
        }
"""


def stage():
    dest = base.stage()
    driver = dest/"drv/ceusbkwrapperdrv.cpp"
    base.edit(driver, "DBGPARAM dpCurSettings", None, LAYOUT)
    # The upstream list may allocate one record per accepted callback.
    # One mux callback suffices to read the whole configuration set.
    base.edit(driver, "LPCUSB_DEVICE dev = lpUsbFuncs->lpGetDeviceInfo", None, """
    if (lpInterface->Descriptor.bInterfaceClass != 0xff ||
        lpInterface->Descriptor.bInterfaceSubClass != 0xfe ||
        lpInterface->Descriptor.bInterfaceProtocol != 2 ||
        lpInterface->Descriptor.bAlternateSetting != 0) return FALSE;
    """)
    dev = dest/"drv/UsbDevice.cpp"
    base.edit(dev, "mConfigDescriptors = new (std::nothrow)", None, """
    if (!devInfo || !devInfo->lpConfigs || !devInfo->Descriptor.bNumConfigurations ||
        devInfo->Descriptor.bNumConfigurations > 16) return FALSE;
    for (unsigned k = 0; k < devInfo->Descriptor.bNumConfigurations; ++k) {
        DWORD len = devInfo->lpConfigs[k].Descriptor.wTotalLength;
        if (len < 9 || len > 8192) return FALSE;
    }
    """)
    base.edit(dev, "// Synchronously fetch the raw descriptor bytes", "\n\t}\n\treturn TRUE;", TRANSFER)
    base.edit(dev, "(*pConfigurationValue) = devInfo", None,
              "if (!devInfo || !devInfo->lpActiveConfig) return FALSE;\n\t")
    lib = dest/"lib/ceusbkwrapper.cpp"
    base.edit(lib, "ceusbkwrapper_API HANDLE UkwOpenDriver()", None,
              "typedef char Vp2DescriptorSize[sizeof(UKW_DEVICE_DESCRIPTOR) == 18 ? 1 : -1];\n")
    print("P03 lab, mux callback only, bounded configuration reads and DDK layout guards")
    return dest


def prerequisites():
    root = Path(os.environ.get("_WINCEROOT", "C:/WINCE600"))
    project = os.environ.get("_PROJECTROOT")
    common = root/"PUBLIC/COMMON"
    info = {"ARMV4I": os.environ.get("_TGTCPU", "").upper() == "ARMV4I",
            "OS design": bool(project and (Path(project)/"cesysgen").is_dir()),
            "SDK": (common/"SDK/INC/windows.h").is_file()}
    for header in ("usbdi.h", "devload.h"):
        info[header] = any((common/s/"INC"/header).is_file() for s in ("OAK", "DDK", "SDK"))
    for tool in ("build.exe", "cl.exe", "link.exe"):
        path = shutil.which(tool)
        info[tool] = bool(path and "msys" not in path.lower())
    missing = [k for k, present in info.items() if not present]
    if missing:
        raise SystemExit("Missing CE6 prerequisites: "+", ".join(missing))


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--build"]):
        raise SystemExit("Use --build only in an isolated CE 6.0 ARMV4I PB shell")
    project = stage()
    if sys.argv[1:]:
        prerequisites()
        base.builder(project)
