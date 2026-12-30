/* SPDX-License-Identifier: GPL-3.0-only
 * Descriptor lab only. An alternate is not another base interface.
 * No claims or alternate selection. See usb_profile.h for NBT attribution. */
#ifndef VP2_USB_MUX_H
#define VP2_USB_MUX_H
#include "usb_profile.h"

struct Vp2Row {
    struct Vp2Interface descriptor;
    unsigned char alt;
};

static int vp2_mux_callback(unsigned vendor, const struct Vp2Row *rows,
                            unsigned count, unsigned bases, unsigned selected) {
    struct Vp2Interface base[32];
    unsigned used = 0, i, j;
    int mux = 0;
    if (!rows || count > 128 || !bases || bases > 32) return 0;
    for (i = 0; i < count; ++i) {
        const struct Vp2Interface *d = &rows[i].descriptor;
        for (j = 0; j < i; ++j)
            if (rows[j].descriptor.number == d->number && rows[j].alt == rows[i].alt)
                return 0;
        if (rows[i].alt) {
            for (j = 0; j < used && base[j].number != d->number; ++j) {}
            if (j == used || base[j].cls != d->cls || d->number == selected) return 0;
            continue;
        }
        if (used == bases) return 0;
        base[used++] = *d;
        if (d->number == selected && d->cls == 255 && d->sub == 254 && d->protocol == 2)
            mux = 1;
    }
    return used == bases && mux && vp2_candidate(vendor, base, used, selected);
}
#endif
