/* SPDX-License-Identifier: GPL-3.0-only
 * P05B. Compile once in place of QNX cp_usb.c, with the pinned NBT headers.
 * Single worker, one binding per fresh NBT session. Never share across processes. */
#ifndef VP2_USB_CE_NBT_H
#define VP2_USB_CE_NBT_H
#include <errno.h>
#include "cp_usb.h"
#include "UsbTransport.h"

struct CeLink {
    Dispatch dispatch;
    Transport *state;
    Word generation;
    struct usb *usb;
};
static struct CeLink ce;

static int ce_bind(Dispatch dispatch, Transport *s, struct usb *usb) {
    if (!dispatch || !s || !usb || !s->active || s->stopped || !s->pipes[0] || !s->pipes[1])
        return -1;
    const Profile *p=&s->profiles[s->active-1];
    struct usb_pipe *pipes[]={&usb->mux_out,&usb->mux_in,&usb->ncm_out,&usb->ncm_in};
    usb->cfg=p->value;
    usb->mux_ifc=p->mux;
    usb->ncm_data=p->data;
    usb->ncm_ctrl=p->control;
    usb->ncm_alt=p->alt;
    usb->ntb_in=s->ntbIn;
    for (Word i=0; i<4; ++i) {
        const Byte *d=p->pair[i/2].ep[i%2];
        struct usb_pipe *q=pipes[i];
        q->ep=d[2];
        q->in=i%2;
        q->packet=d[4]+256u*d[5];
        q->size=!s->pipes[i] ? 0 : i<2 ? 16384 : s->ntbIn+2048;
        q->max_in=usb_fs_read(q->packet,q->size);
    }
    ce=(struct CeLink){dispatch,s,s->generation,usb};
    return 0;
}

int usb_gone(void) {
    return !ce.state || ce.state->generation!=ce.generation || !ce.state->active || ce.state->stopped;
}

int usb_xfer(struct usb_pipe *p, void *data, unsigned n, unsigned ms, unsigned *actual) {
    *actual=0;
    if (usb_gone()) return EIO;
    struct usb *u=ce.usb;
    Word op=p==&u->mux_out ? MUX_OUT : p==&u->mux_in ? MUX_IN :
            p==&u->ncm_out ? NCM_OUT : p==&u->ncm_in ? NCM_IN : 0;
    if (!op || n>p->size) return EINVAL;
    Command c={op,ce.generation,ms,NULL,data,n,0,0};
    Word rc=ce.dispatch(ce.state,&c);
    *actual=c.actual;
    return rc==OK ? 0 : rc==TIMEOUT ? ETIMEDOUT : EIO;
}

/* ncm_send_fn callback and a single receive iteration, with no second framing layer. */
static int ce_send(void *ctx, const unsigned char *block, unsigned n) {
    struct usb *u=ctx;
    unsigned actual;
    if (!u || u!=ce.usb) return -1;
    return usb_xfer(&u->ncm_out,(void *)block,n,2000,&actual) || actual!=n ? -1 : 0;
}

static int ce_receive(unsigned char *buf, unsigned size, unsigned ms) {
    unsigned actual;
    if (usb_gone()) return EIO;
    int rc=usb_xfer(&ce.usb->ncm_in,buf,size,ms,&actual);
    if (!rc && actual) ncm_input(buf,actual);
    return rc;
}
#endif
