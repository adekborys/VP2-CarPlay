/* SPDX-License-Identifier: GPL-3.0-only
 * P05B, 2026-12-30. Lab only. Adapted from RealVNC UsbDevice.cpp
 * (C) 2012-2013 RealVNC Ltd. and libusb v1.0.23 os/wince_usb.c
 * (C) 2011-2013 RealVNC Ltd., 2009-2010 Pete Batard et al., LGPL-2.1-or-later.
 * Adaptations distributed under GPLv3 per LGPL 2.1 section 3. No warranty.
 * See research/P05B-results.md. No registry, claims, user pointers or mode switch. */
#include "UsbTransport.h"
#include "UsbProfile.h"

enum { IN=0x80, ASYNC=0x100, SHORT_OK=0x200 };
static Byte *buffer(Transport *s) { return (Byte *)s->aligned; }

/* Single outstanding transfer. With NULL notify and NO_WAIT no callback
 * can outlive our state. Keep storage until both completion and close. */
static Word reap(Transport *s, Word *actual) {
    const Functions *u=s->lab.usb;
    if (!u->complete(s->transfer)) return DRAINING;
    Word count=0, error=~0u;
    int ok=u->status(s->transfer,&count,&error);
    s->error=error;
    if (!u->close(s->transfer)) return s->poisoned=QUARANTINE;
    s->transfer=NULL;
    if (!ok || error) return IO_ERROR;
    *actual=count;
    return OK;
}

static Word finish(Transport *s) {
    if (s->poisoned) return QUARANTINE;
    s->stopped=1;
    if (s->transfer) {
        Word discard;
        Word rc=reap(s,&discard);
        if (rc==DRAINING || rc==QUARANTINE) return rc;
    }
    for (Word i=4; i; --i) {
        Handle *pipe=&s->pipes[i-1];
        if (*pipe && !s->lab.usb->closePipe(*pipe)) return s->poisoned=QUARANTINE;
        *pipe=NULL;
    }
    clear(&s->active,sizeof *s - offsetof(Transport,active)); /* retain generation fence */
    return OK;
}

static Word waitFor(Transport *s, Handle transfer, Word start, Word ms, Word size, Word *actual) {
    if (!transfer) return IO_ERROR;
    s->transfer=transfer;
    for (;;) {
        Word now, event=s->lab.pump(&now,0);
        if (!event) {
            Word rc=reap(s,actual);
            if (rc!=DRAINING) return rc ? rc : (*actual<=size ? OK : IO_ERROR);
            event=s->lab.pump(&now,1);
        }
        if (event || now-start>=ms) {
            /* Cancellation may fail or finish later. END can poll without resubmission. */
            s->stopped=1;
            s->lab.usb->abort(transfer,ASYNC);
            return event ? event : TIMEOUT;
        }
    }
}

static Word activeValue(Transport *s, Word *count, Word *ep0) {
    const Device *d=s->lab.usb->info(s->lab.device);
    if (!d || d->size!=sizeof *d || !d->active || d->active->size!=sizeof(Config)) return 0;
    const Byte *b=d->descriptor, *c=d->active->descriptor;
    if (b[0]!=18 || b[1]!=1 || le16(b+8)!=0x05ac || !b[17] || b[17]>MAX_CONFIGS ||
        b[7]!=64 || c[0]!=9 || c[1]!=2) return 0;
    *count=b[17];
    *ep0=b[7];
    return c[5];
}

static Word descriptor(Transport *s, Byte type, Byte index, Half length, Word ms) {
    Word start, actual, event=s->lab.pump(&start,0);
    if (event) return event;
    Handle h=s->lab.usb->descriptor(s->lab.device,NULL,NULL,ASYNC|IN,type,index,0,length,buffer(s));
    Word rc=waitFor(s,h,start,ms,length,&actual);
    return rc ? rc : (actual==length ? OK : IO_ERROR);
}

static Word readProfile(Transport *s, Byte i, Profile *p, Word ms) {
    /* RealVNC raw descriptor strategy. Bound wTotalLength before requesting it. */
    Byte *b=buffer(s);
    Word rc=descriptor(s,2,i,9,ms);
    if (rc) return rc;
    Word length=le16(b+2);
    if (b[0]!=9 || b[1]!=2 || length<9 || length>CAPACITY) return INVALID;
    Byte value=b[5];
    rc=descriptor(s,2,i,length,ms);
    if (rc) return rc;
    return value==b[5] && parse(p,b,length) ? OK : INVALID;
}

static Word scan(Transport *s, Word ms) {
    Word value=activeValue(s,&s->count,&s->ep0);
    if (!value) return INVALID;
    Word rc=descriptor(s,1,0,18,ms);
    if (rc) return rc;
    Byte *b=buffer(s);
    if (b[0]!=18 || b[1]!=1 || b[7]!=s->ep0 || le16(b+8)!=0x05ac || b[17]!=s->count)
        return INVALID;
    for (Word i=0; i<s->count; ++i) {
        Profile *p=&s->profiles[i];
        rc=readProfile(s,i,p,ms);
        if (rc) return rc;
        for (Word j=0; j<i; ++j) if (s->profiles[j].value==p->value) return INVALID;
        if (value==p->value) s->active=i+1;
        if ((p->flags&NCM) && p->value>s->best) s->best=p->value;
    }
    return s->active ? OK : INVALID;
}

static int current(Transport *s, const Profile *p) {
    Word count, ep0;
    return activeValue(s,&count,&ep0)==p->value && count==s->count && ep0==s->ep0;
}

static Word alt(Transport *s, Byte iface, Byte expected, int set, Word ms) {
    Word start, actual, event=s->lab.pump(&start,0);
    if (event) return event;
    const Lab *l=&s->lab;
    Handle h=set ? l->usb->setAlt(l->device,NULL,NULL,ASYNC,iface,expected)
                 : l->usb->getAlt(l->device,NULL,NULL,ASYNC|IN,iface,buffer(s));
    Word rc=waitFor(s,h,start,ms,!set,&actual);
    if (rc) return rc;
    return set || (actual==1 && *buffer(s)==expected) ? OK : BUSY;
}

/* Only CDC class requests needed by the NBT NTB16 profile. No generic SETUP from callers. */
static Word ntb(Transport *s, Byte iface, Byte request, Half length, Word ms) {
    Word start, actual, event=s->lab.pump(&start,0);
    if (event) return event;
    Word in=request==0x80 ? IN : 0;
    s->setup=(Setup){0x21|in,request,0,iface,length};
    Handle h=s->lab.usb->request(s->lab.device,NULL,NULL,ASYNC|in,&s->setup,
                                 length ? buffer(s) : NULL,0);
    Word rc=waitFor(s,h,start,ms,length,&actual);
    return rc ? rc : (actual==length ? OK : IO_ERROR);
}

static int layout(const Byte *b) { return le16(b)==4 && !le16(b+2) && le16(b+4)==4; }

static Word prepare(Transport *s, Profile *p, Word ms) {
    const Functions *u=s->lab.usb;
    if (!u->request || !u->setAlt) return INVALID;
    Word rc=alt(s,p->data,0,0,ms);
    if (rc) return rc;
    rc=ntb(s,p->control,0x80,28,ms);
    if (rc) return rc;
    Byte *b=buffer(s);
    Word input=le32(b+4), output=le32(b+16);
    if (le16(b)!=28 || !(b[2]&1) || input<2048 || output<2048 ||
        !layout(b+8) || !layout(b+20)) return INVALID;
    if (b[2]&2) {
        rc=ntb(s,p->control,0x84,0,ms);
        if (rc) return rc;
    }
    s->ntbIn=input>16384 ? 16384 : input;
    s->ntbOut=output;
    b[0]=s->ntbIn; b[1]=s->ntbIn>>8; b[2]=b[3]=0;
    rc=ntb(s,p->control,0x86,4,ms);
    if (rc) return rc;
    rc=alt(s,p->data,p->alt,1,ms);
    if (rc) return rc;
    rc=alt(s,p->data,p->alt,0,ms);
    if (rc) return rc==BUSY ? IO_ERROR : rc;
    Profile fresh;
    clear(&fresh,sizeof fresh);
    rc=readProfile(s,s->active-1,&fresh,ms);
    if (rc) return rc==INVALID ? IO_ERROR : rc;
    for (Word i=0; i<sizeof fresh; ++i)
        if (((Byte *)&fresh)[i]!=((Byte *)p)[i]) return REMOVED;
    return OK;
}

static Word openPair(Transport *s, Profile *p, Word ncm, Word ms) {
    Word index=ncm*2;
    if (s->pipes[index] || !(p->flags&(ncm ? NCM : MUX))) return BUSY;
    Word mask=ncm ? (1u<<p->control)|(1u<<p->data) : 1u<<p->mux;
    if ((s->lab.owned&mask)!=mask) return BUSY;
    Word rc=ncm ? prepare(s,p,ms) : alt(s,p->mux,0,0,ms);
    if (rc) return rc;
    if (!current(s,p)) return REMOVED;
    for (Word i=0; i<2; ++i) {
        Handle h=s->lab.usb->open(s->lab.device,p->pair[ncm].ep[i]);
        if (!h) return IO_ERROR;
        s->pipes[index+i]=h;
    }
    return OK;
}

static Word bulk(Transport *s, Command *c, const Profile *p) {
    Word i=c->op-MUX_OUT, n=c->length, start, actual;
    if (!s->pipes[i] || !c->bytes || !n || n>CAPACITY ||
        (i==2 && n>s->ntbOut)) return INVALID;
    const Byte *ep=p->pair[i/2].ep[i%2];
    /* libusb wince_submit_control_or_bulk_transfer, translated to CE flags.
     * Use short reads only. NBT requires an exact write and handles framing. */
    Word flags=ASYNC;
    if (ep[2]&IN) {
        flags|=IN|SHORT_OK;
        if (le16(ep+4)==64 && n>4096) n=4096;
    } else copy(buffer(s),c->bytes,n);
    Word event=s->lab.pump(&start,0);
    if (event) return event;
    Handle h=s->lab.usb->bulk(s->pipes[i],NULL,NULL,flags,n,buffer(s),0);
    Word rc=waitFor(s,h,start,c->timeout,n,&actual);
    if (rc) return rc;
    if (flags&IN) copy(c->bytes,buffer(s),actual);
    else if (actual!=n) return IO_ERROR;
    c->actual=actual;
    return OK;
}

__attribute__((section(".entry")))
Word transport(Transport *s, Command *c) {
    if (!s || !c || !c->generation) return INVALID;
    c->actual=c->usbError=0;
    if (c->op==END) return c->generation==s->generation ? finish(s) : INVALID;
    if (!c->timeout || c->timeout>60000) return INVALID;
    Word rc;
    if (c->op==BEGIN) {
        if (s->lab.device || c->generation<=s->generation) return BUSY;
        const Lab *l=c->lab;
        if (!l || !l->device || !l->pump || !l->usb) return INVALID;
        const Functions *u=l->usb;
        if (u->size!=sizeof *u || !u->info || !u->descriptor || !u->getAlt || !u->open ||
            !u->closePipe || !u->bulk || !u->complete || !u->status || !u->abort || !u->close)
            return INVALID;
        s->generation=c->generation;
        s->lab=*l;
        rc=scan(s,c->timeout);
    } else {
        if (!s->active || s->stopped || c->generation!=s->generation) return INVALID;
        Profile *p=&s->profiles[s->active-1];
        if (!current(s,p)) rc=REMOVED;
        else if (c->op==OPEN_MUX || c->op==OPEN_NCM) rc=openPair(s,p,c->op==OPEN_NCM,c->timeout);
        else if (c->op>=MUX_OUT && c->op<=NCM_IN) rc=bulk(s,c,p);
        else return INVALID;
        if (rc==BUSY || rc==INVALID) return rc;
    }
    c->usbError=s->error;
    if (rc) {
        Word cleanup=finish(s);
        if (cleanup==QUARANTINE) return cleanup;
        /* Timeout/removal still require END, which can return DRAINING. */
    }
    return rc;
}
