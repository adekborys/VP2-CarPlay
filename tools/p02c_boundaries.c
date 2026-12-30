/* SPDX-License-Identifier: GPL-3.0-only
 * Run NBT's NTB16 and lockdown functions on synthetic memory streams. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "usb_mux.h"
#ifdef NDEBUG
#error Assertions required
#endif

static void say(const char *fmt, ...) { (void)fmt; }
static unsigned frames;
static unsigned char payload[512];
struct stream { const char *answer; int prefix; };
static int stream_read(struct stream *, unsigned char *, unsigned, unsigned);
static int stream_write(struct stream *, const unsigned char *, unsigned);
static void frame_in(const unsigned char *f, unsigned n) {
    assert(n == sizeof payload - 28 && !memcmp(f, payload, n));
    ++frames;
}

/* Single-threaded queue and contiguous input in place of lwIP and capture. */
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
#include "nbt_boundaries.inc"

static int stream_write(struct stream *s, const unsigned char *data, unsigned n) {
    assert(get32(data) == n-4 && strstr((const char*)data+4, "com.apple.carkit.service"));
    s->prefix = 1;
    return 0;
}
static int stream_read(struct stream *s, unsigned char *out, unsigned n, unsigned ms) {
    (void)ms;
    if (s->prefix) {
        assert(n == 4);
        put32(out, s->answer ? (unsigned)strlen(s->answer) : sizeof g_answer);
        s->prefix = 0;
    } else {
        assert(s->answer && n == strlen(s->answer));
        memcpy(out, s->answer, n);
    }
    return 0;
}

int main(void) {
    struct Vp2Row rows[] = {
        {{0,1,0,0},0}, {{1,3,0,0},0}, {{2,255,254,2},0},
        {{3,2,13,0},0}, {{4,10,0,0},0}, {{4,10,0,1},1}
    };
    for (unsigned id=0; id<5; ++id)
        assert(vp2_mux_callback(1452,rows,6,5,id) == (id == 2));
    assert(!vp2_mux_callback(1452,rows,6,4,2));
    rows[5].alt = 0;
    assert(!vp2_mux_callback(1452,rows,6,5,2));
    rows[5].alt = 1;
    rows[5].descriptor.number = 1;
    assert(!vp2_mux_callback(1452,rows,6,5,2));
    struct Vp2Interface set[] = {{4,10,0,1},{1,3,0,0},{2,255,254,2},{3,2,13,0},{5,2,13,0}};
    assert(vp2_candidate(1452,set,4,2) && vp2_candidate(1452,set,4,3) && vp2_candidate(1452,set,4,4));
    assert(!vp2_candidate(1452,set,4,1) && !vp2_candidate(1452,set,4,256));
    assert(!vp2_candidate(1452,set,5,2) && !vp2_candidate(1453,set,4,3));
    set[0].number = 6;
    assert(!vp2_candidate(1452,set,4,2));
    set[0].number = 3;
    assert(!vp2_candidate(1452,set,4,2));

    struct stream s = {"<dict><key>Port</key><integer>4321</integer></dict>",0};
    const char body[] = "<key>Request</key><string>StartService</string>"
                        "<key>Service</key><string>com.apple.carkit.service</string>";
    char value[32];
    assert(!lockdown_request(&s,body) && plist_value(g_answer,"Port",value,sizeof value));
    assert(!strcmp(value,"4321") && !lockdown_error(value,sizeof value));
    s.answer = "<dict><key>Error</key><string>InvalidService</string></dict>";
    assert(!lockdown_request(&s,body) && lockdown_error(value,sizeof value));
    assert(!strcmp(value,"InvalidService"));
    s.answer = NULL;
    assert(lockdown_request(&s,body) == -1);

    struct pbuf p = {sizeof payload-28,payload};
    for (unsigned i=0; i<p.tot_len; ++i) payload[i] = (unsigned char)i;
    for (g_packet=64; g_packet<=512; g_packet*=8) {
        g_tx_count = 0;
        assert(link_output(NULL,&p) == ERR_OK && g_txq[0].n == 513 && !g_txq[0].b[512]);
        for (unsigned i=0; i<=513; ++i) {
            frames = g_rxn = 0;
            ncm_input(g_txq[0].b,i);
            ncm_input(g_txq[0].b+i,513-i);
            ncm_input(g_txq[0].b,513);
            assert(frames == 2);
        }
        frames = g_rxn = 0;
        put16le(g_txq[0].b+20, 510);
        ncm_input(g_txq[0].b,513);
        assert(!frames);
    }
    puts("USB profile, lockdown XML and NCM (1028 splits): passed");
    return 0;
}
