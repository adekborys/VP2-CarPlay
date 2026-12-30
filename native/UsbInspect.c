/* P04 lab only. Borrow USBD memory during USBDeviceAttach, copy no identifiers.
 * Minimal CE32 views of the independently checked fields. No SDK headers. */
#include <stddef.h>
typedef unsigned char Byte;
typedef unsigned Word;
typedef struct { Word size; Byte descriptor[18], pad[2]; const void *configs, *active; } Device;
typedef struct { Word size; Byte descriptor[9], pad[3]; Word extra; const void *eps, *tail; } Interface;
typedef struct {
    Word size, unused[12];
    const Device *(*info)(void *);
    Word rest[29];
} Functions;
_Static_assert(sizeof(Word)==4 && sizeof(void *)==4 && _Alignof(Device)==4, "CE32");
_Static_assert(sizeof(Functions)==172 && offsetof(Functions,info)==52, "USB_FUNCS");
_Static_assert(sizeof(Device)==32 && offsetof(Device,active)==28, "USB_DEVICE");
_Static_assert(sizeof(Interface)==28 && offsetof(Interface,descriptor)==4, "USB_INTERFACE");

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
