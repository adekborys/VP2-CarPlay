/* SPDX-License-Identifier: GPL-3.0-only
 * Trusted, same-address-space lab API. One serialized worker. Never an IOCTL.
 * Keep zero-initialized state at a stable address through successful END.
 * Pump supplies monotonic milliseconds and may wait briefly on pending work.
 * It returns 0, CANCEL or REMOVED. It must never reenter this API. */
#ifndef VP2_USB_TRANSPORT_H
#define VP2_USB_TRANSPORT_H
#include "UsbCe.h"
enum { BEGIN=1, OPEN_MUX, OPEN_NCM, MUX_OUT, MUX_IN, NCM_OUT, NCM_IN, END };
enum { OK, INVALID, BUSY, IO_ERROR, TIMEOUT, CANCEL, REMOVED, DRAINING, QUARANTINE };
enum { MUX=1, ETHERNET=2, NCM=4, MAX_CONFIGS=16, CAPACITY=18432 };
typedef struct { Byte ep[2][7]; } Pair;  /* OUT, IN */
typedef struct {
    Byte value, flags, mux, control, data, alt, ethernet, reserved;
    Pair pair[2], apple[2];  /* mux and NCM, observation only for Apple alt 1/2 */
} Profile;
typedef struct {
    Handle device;
    const Functions *usb;
    Word (*pump)(Word *now, Word pending);
    Word owned;  /* synthetic grant bitmap, one bit per individual interface */
} Lab;
typedef struct {
    Word generation, active, count, best, ep0, ntbIn, ntbOut;
    Profile profiles[MAX_CONFIGS];
    Lab lab;
    Handle pipes[4], transfer;
    Word stopped, poisoned, error;
    Setup setup;
    Word aligned[CAPACITY/4];
} Transport;
typedef struct {
    Word op, generation, timeout;
    const Lab *lab;   /* BEGIN only */
    void *bytes;      /* bulk only, never retained */
    Word length, actual, usbError;
} Command;
typedef Word (*Dispatch)(Transport *, Command *);
Word VP2Transport(Transport *, Command *);
#endif
