/* SPDX-License-Identifier: GPL-3.0-only
 * Two local Mbed TLS endpoints on NBT mux. No sockets, pairing files or hardware.
 * NBT source sections and attribution are staged by p03b_session.py. */
#include <assert.h>
#ifdef NDEBUG
#error Assertions required
#endif
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "mbedtls/entropy.h"
#include "mbedtls/ctr_drbg.h"
#include "mbedtls/net_sockets.h"
#include "mbedtls/ssl.h"
#include "cp_lockdown.h"

struct usb_pipe { unsigned packet; };
struct usb { struct usb_pipe mux_in, mux_out; };
struct lab_io { void *ctx; int (*write)(void *, const unsigned char *, unsigned); };
enum { IAP2_BLUETOOTH = 1, QUEUE = 1 };
struct link {
    struct lab_io *io;
    unsigned char frame[128], *queue[QUEUE];
    unsigned last_rx, mode, queued, queue_n[QUEUE], wire_seq, acked, peer_window, sent_seq, syn_sent;
    long long syn_at;
    const char *name;
};
static void say(const char *fmt, ...) { (void)fmt; }
static int last_error;
static void tls_error(const char *where, int r) { (void)where; last_error = r; }
static long long ms_now(void) { static long long tick; return tick++; }
static int removed;
static int usb_gone(void) { return removed; }
static int usb_xfer(struct usb_pipe *, void *, unsigned, unsigned, unsigned *);
#include "p03b_tls.inc"

static struct usb bus;
static struct stream ends[2];
static unsigned char fifo[65536];
static unsigned used, reads, writes, pending;
static const char service[] = "com.apple.carkit.service";
static int deny;

/* Respond only once the server has decrypted the client's StartService. */
static void reply(void) {
    unsigned char request[1025], response[128];
    const char *xml = deny ? "<dict><key>Error</key><string>UserDeniedPairing</string></dict>" :
                             "<dict><key>Port</key><integer>4321</integer></dict>";
    pending = 0;
    int n = mbedtls_ssl_read(&ends[1].ssl, request, sizeof request-1);
    assert(n > 4 && get32(request) == (unsigned)n-4);
    request[n] = 0;
    assert(strstr((char *)request+4, "StartService") && strstr((char *)request+4, service));
    put32(response, strlen(xml));
    memcpy(response+4, xml, strlen(xml));
    assert(!stream_write(&ends[1], response, strlen(xml)+4));
}

static int usb_xfer(struct usb_pipe *p, void *data, unsigned n, unsigned ms, unsigned *actual) {
    (void)ms;
    *actual = 0;
    if (removed) return EIO;
    if (p == &bus.mux_out) {
        const unsigned char *b = data;
        assert(n >= 36 && get32(b) == 6 && get32(b+4) == n && get32(b+8) == 0xfeedface);
        assert(n % p->packet && n <= sizeof fifo-used);
        memcpy(fifo+used, b, n);
        used += n;
        ++writes;
    } else {
        assert(p == &bus.mux_in);
        if (!used && pending && g_tc[1].datan) reply();
        if (!used) return ETIMEDOUT;
        if (n > 13) n = 13;
        if (n > used) n = used;
        memcpy(data, fifo, n);
        used -= n;
        memmove(fifo, fifo+n, used);
        ++reads;
    }
    *actual = n;
    return 0;
}

static void drain(void) {
    for (unsigned i = 0; used || g_mux.rxn; ++i)
        assert(i < 128 && tcp_poll(2000) == 1);
}

static void connect_pair(mbedtls_ctr_drbg_context *rng, unsigned port) {
    unsigned char secret[16];
    const unsigned char id[] = "local";
    assert(!mbedtls_ctr_drbg_random(rng, secret, sizeof secret));
    memset(g_tc, 0, sizeof g_tc);
    for (int i=0; i<2; ++i) {
        struct stream *s = &ends[i];
        s->c = &g_tc[i];
        s->c->sport = i ? port : 50001;
        s->c->dport = i ? 50001 : port;
        s->c->connected = 1;
        mbedtls_ssl_init(&s->ssl);
        mbedtls_ssl_config_init(&s->conf);
        s->tls_made = 1;
        assert(!mbedtls_ssl_config_defaults(&s->conf, i ? MBEDTLS_SSL_IS_SERVER : MBEDTLS_SSL_IS_CLIENT,
                                            MBEDTLS_SSL_TRANSPORT_STREAM, MBEDTLS_SSL_PRESET_DEFAULT));
        mbedtls_ssl_conf_rng(&s->conf, mbedtls_ctr_drbg_random, rng);
        assert(!mbedtls_ssl_conf_psk(&s->conf, secret, sizeof secret, id, sizeof id-1));
        assert(!mbedtls_ssl_setup(&s->ssl, &s->conf));
        mbedtls_ssl_set_bio(&s->ssl, s->c, bio_send, bio_recv, NULL);
    }
    g_recv_ms = 0; /* return WANT_READ when only the other endpoint can make progress */
    for (int round=0; !ends[0].tls || !ends[1].tls; ++round) {
        assert(round < 40);
        struct stream *s = &ends[round%2];
        if (!s->tls) {
            int r = mbedtls_ssl_handshake(&s->ssl);
            assert(!r || r == MBEDTLS_ERR_SSL_WANT_READ || r == MBEDTLS_ERR_SSL_WANT_WRITE);
            s->tls = !r;
        }
        drain();
    }
    g_recv_ms = 8000;
    assert(!strcmp(mbedtls_ssl_get_version(&ends[0].ssl), "TLSv1.2"));
}
static int send_link(void *ctx, const unsigned char *p, unsigned n) {
    return stream_write(ctx, p, n);
}
void lab_tls(unsigned packet, int refused, void (*after_syn)(void)) {
    mbedtls_entropy_context entropy;
    mbedtls_ctr_drbg_context rng;
    mbedtls_entropy_init(&entropy);
    mbedtls_ctr_drbg_init(&rng);
    assert(!mbedtls_ctr_drbg_seed(&rng, mbedtls_entropy_func, &entropy, NULL, 0));
    deny = refused;
    assert(!used && !pending);
    do {
        removed = reads = writes = 0;
        bus.mux_in.packet = bus.mux_out.packet = packet;
        memset(&g_mux, 0, sizeof g_mux);
        g_mux.u = &bus;
        connect_pair(&rng, LOCKDOWN_PORT);
        pending = 1;
        assert(!lockdown_request(ends, "<key>Request</key><string>StartService</string>"
                                      "<key>Service</key><string>com.apple.carkit.service</string>"));
        char port[32];
        if (deny) {
            assert(!pending && lockdown_error(port,sizeof port) && !strcmp(port,"UserDeniedPairing"));
            drain();
            stream_free(ends);
            stream_free(ends+1);
            break;
        }
        assert(!pending && !lockdown_error(port, sizeof port) &&
               plist_value(g_answer, "Port", port, sizeof port) && !strcmp(port,"4321"));
        drain();
        stream_free(ends);
        stream_free(ends+1);
        connect_pair(&rng, (unsigned)atoi(port));
        struct lab_io io = { ends, send_link };
        struct link l = { .io = &io };
        unsigned char syn[29];
        assert(!send_syn(&l) && !stream_read(ends+1, syn, sizeof syn, 1000));
        assert(get16(syn)==0xff5a && get16(syn+2)==29 && syn[4]==0x80 &&
               !csum(syn,9) && !csum(syn+9,20) && !get16(syn+13));
        drain();
        if (after_syn) after_syn();
        last_error = 0;
        removed = 1;
        assert(stream_read_some(ends, syn, sizeof syn, 100) < 0);
        assert(last_error == MBEDTLS_ERR_NET_RECV_FAILED);
        stream_free(ends);
        stream_free(ends+1);
        printf("PASS USB %u: TLS 1.2 x2, lockdown, wired iAP2 SYN, unplug (%u writes, %u reads)\n",
               packet, writes, reads);
    } while (0);
    mbedtls_ctr_drbg_free(&rng);
    mbedtls_entropy_free(&entropy);
}
#ifndef VP2_SESSION
int main(void) {
    lab_tls(64,0,NULL);
    lab_tls(512,0,NULL);
    return 0;
}
#endif
