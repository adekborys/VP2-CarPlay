/* SPDX-License-Identifier: GPL-3.0-only
 * Freestanding ARM application fixture. Loopback is provided only by synthetic USBD. */
#include "cp.h"
#include "../src/Direct/usb_ce_nbt.h"
_Static_assert(sizeof(Transport)==19540 && sizeof(Profile)==64, "emulator layout");
static struct usb phone;
static Byte frame[484], received[CAPACITY];
static Word frames;
void say(const char *fmt, ...) { (void)fmt; }
long long ms_now(void) { static Word tick; return tick++; }
void *memcpy(void *dst, const void *src, size_t n) {
    for (size_t i=0; i<n; ++i) ((Byte *)dst)[i]=((const Byte *)src)[i];
    return dst;
}
void *memmove(void *dst, const void *src, size_t n) {
    if ((Byte *)dst<(const Byte *)src) return memcpy(dst,src,n);
    while (n) { --n; ((Byte *)dst)[n]=((const Byte *)src)[n]; }
    return dst;
}
static int same(const Byte *b) {
    for (Word i=0; i<sizeof frame; ++i) if (b[i]!=frame[i]) return 0;
    return 1;
}
static void frame_in(const Byte *b, unsigned n) { if (n==sizeof frame && same(b)) ++frames; }

/* P02C contiguous pbuf fixture, no OS, threads, capture or network. */
struct netif;
struct pbuf { unsigned tot_len; const unsigned char *data; };
typedef unsigned short u16_t;
typedef int err_t;
enum { ERR_OK, ERR_BUF, ERR_MEM };
#define pthread_mutex_lock(m) ((void)0)
#define pthread_mutex_unlock(m) ((void)0)
#define pthread_cond_signal(c) ((void)0)
#define pcap_frame(f,n) ((void)0)
#define pbuf_copy_partial(p,dst,n,off) memcpy(dst,(p)->data+(off),n)
#include "p05b.inc"

Word exercise(Transport *s, Dispatch dispatch) {
    if (ce_bind(dispatch,s,&phone)) return 1;
    for (Word i=0; i<sizeof frame; ++i) frame[i]=i*31+3;
    g_mux.u=&phone;
    unsigned n=0;
    if (mux_send(MUX_TCP,frame,sizeof frame) || mux_frame(received,&n,1000)!=1 ||
        n!=16+sizeof frame || get32(received)!=MUX_TCP || !same(received+16)) return 2;
    g_packet=phone.ncm_out.packet;
    struct pbuf p={sizeof frame,frame};
    if (!g_packet || link_output(NULL,&p)!=ERR_OK || g_tx_count!=1) return 3;
    ncm_send_fn send=ce_send;
    if (send(&phone,g_txq[0].b,g_txq[0].n)) return 4;
    for (Word i=0; !frames && i<8; ++i)
        if (ce_receive(received,phone.ncm_in.size,500)) return 5;
    return frames==1 ? 0 : 6;
}
