/* P04 lab only. Borrow USBD memory during USBDeviceAttach, copy no identifiers.
 * Minimal CE32 views of the independently checked fields. No SDK headers. */
#include "UsbCe.h"

/* Result is for a synthetic harness only. The outer ARM callback always declines. */
Word inspect(void *handle, const Functions *usb, const Interface *iface) {
    if (!handle || !usb || !iface || usb->size!=sizeof *usb || !usb->info ||
        iface->size!=sizeof *iface) return 0;
    const Byte *i=iface->descriptor;
    if (i[0]!=9 || i[1]!=4 || i[3] || i[5]!=255 || i[6]!=254 || i[7]!=2) return 0;
    const Device *dev=usb->info(handle);
    if (!dev || dev->size!=sizeof *dev || !dev->active) return 0;
    const Byte *d=dev->descriptor;
    if (d[0]!=18 || d[1]!=1 || d[8]!=0xac || d[9]!=5 || !d[17]) return 0;
    return (Word)d[17]<<8 | i[2];
}
