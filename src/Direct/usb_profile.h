/* SPDX-License-Identifier: GPL-3.0-only
 * Adapted 2026-12-30 from find_carplay in nbt-aacp src/carplay/cp_usb.c.
 * Copyright (C) 2026 Valentin Radu. See research/P02C-results.md.
 * Check one active configuration, independently of descriptor order.
 * Only an individual interface of an unambiguous wired function may match.
 */
#ifndef VP2_USB_PROFILE_H
#define VP2_USB_PROFILE_H
struct Vp2Interface {
    unsigned char number, cls, sub, protocol;
};

static int vp2_candidate(unsigned vendor, const struct Vp2Interface *list,
                         unsigned count, unsigned selected) {
    unsigned mux = 256, ctrl = 256, i, j;
    if (vendor != 0x05ac || !list || count < 3 || count > 32 || selected > 255) return 0;
    for (i = 0; i < count; ++i) {
        const struct Vp2Interface *p = &list[i];
        for (j = 0; j < i; ++j)
            if (list[j].number == p->number) return 0;
        if (p->cls == 0xff && p->sub == 0xfe && p->protocol == 2) {
            if (mux != 256) return 0;
            mux = p->number;
        }
        if (p->cls == 2 && p->sub == 0x0d) {
            if (ctrl != 256) return 0;
            ctrl = p->number;
        }
    }
    if (mux == 256 || ctrl >= 255) return 0;
    for (i = 0; i < count; ++i)
        if (list[i].number == ctrl + 1 && list[i].cls == 0x0a)
            return selected == mux || selected == ctrl || selected == ctrl + 1;
    return 0;
}
#endif
