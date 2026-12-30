/* SPDX-License-Identifier: GPL-3.0-only
 * Single boot, generated data only. No device, network output or pairing.
 * nbt_parts.inc contains the attributed upstream sections selected by p03_arm.py.
 */
#include <stdlib.h>
#include <string.h>
#include "lwip/init.h"
#include "lwip/udp.h"
#include "netif/ethernet.h"
#include "mbedtls/sha256.h"
#include "cp_bplist.h"
#include "payload.h"

extern const unsigned char fixture[], fixture_end[];
static struct netif g_netif;
static int accepted;
static unsigned char boot_heap[16384] __attribute__((aligned(8)));
static unsigned used;

/* The generated setup plist has one lifetime, ending before the first paint. */
void *malloc(size_t n) {
    if (n > sizeof boot_heap - 8 || used > sizeof boot_heap - 8 - n) return NULL;
    unsigned char *p = boot_heap + used + 8;
    memcpy(p-8, &n, sizeof n);
    used += 8 + ((n+7) & ~7u);
    return p;
}
void free(void *p) { (void)p; }
void *calloc(size_t n, size_t len) {
    if (len && n > sizeof boot_heap / len) return NULL;
    void *p = malloc(n*len);
    return p ? memset(p, 0, n*len) : NULL;
}
void *realloc(void *old, size_t n) {
    void *p = malloc(n);
    if (p && old) {
        size_t was;
        memcpy(&was, (unsigned char *)old-8, sizeof was);
        memcpy(p, old, was < n ? was : n);
    }
    return p;
}
int memcmp(const void *a, const void *b, size_t n) {
    const unsigned char *x = a, *y = b;
    for (size_t i = 0; i < n; i++) if (x[i] != y[i]) return x[i] - y[i];
    return 0;
}
void *memmove(void *a, const void *b, size_t n) {
    unsigned char *x = a;
    const unsigned char *y = b;
    if ((uintptr_t)x <= (uintptr_t)y) return memcpy(a, b, n);
    while (n) { --n; x[n] = y[n]; }
    return a;
}
int strcmp(const char *a, const char *b) {
    while (*a && *a == *b) { a++; b++; }
    return (unsigned char)*a - (unsigned char)*b;
}
size_t strlen(const char *s) { size_t i = 0; while (s[i]) i++; return i; }
char *strcpy(char *d, const char *s) { return memcpy(d, s, strlen(s)+1); }
static void say(const char *fmt, ...) { (void)fmt; }
static void pcap_frame(const unsigned char *p, unsigned n) { (void)p; (void)n; }
static struct { unsigned seq, ack; } g_mux;
static int mux_send_raw(const unsigned char *p, unsigned n) {
    static const unsigned char expected[] = {
        0,0,0,2, 0,0,0,17, 0xfe,0xed,0xfa,0xce, 0,0,0,0, 7
    };
    return n == sizeof expected && !memcmp(p, expected, n) ? 0 : -1;
}
#include "nbt_parts.inc"

/* Independent framing checks. Never send identification or pairing messages. */
static int framing(void) {
    unsigned char data[300] = {7}, b[320], out[300];
    unsigned n = 0, len = 0;
    if (mux_send(2, data, 1) || g_mux.seq != 1) return -1;
    n = prm(b, 0, 42, data, sizeof data);
    b[n] = csum(b, n);
    const unsigned char *p = prm_find(b, n, 42, &len);
    if (csum(b, n+1) || !p || len != sizeof data || memcmp(p, data, len)) return -1;
    n = 0;
    tlv_put(b, &n, 42, data, sizeof data);
    return tlv_get(b, n, 42, out, sizeof out) == sizeof out && !memcmp(data, out, sizeof out) ? 0 : -1;
}

static void setup(void *arg, struct udp_pcb *pcb, struct pbuf *p, const ip_addr_t *addr, u16_t port) {
    unsigned char buf[1400];
    unsigned n = p->tot_len;
    (void)arg; (void)pcb; (void)addr;
    if (port == 49152 && n <= sizeof buf && pbuf_copy_partial(p, buf, n, 0) == n) {
        struct bp *dict = bp_decode(buf, n);
        const struct bp *avc = dict ? bp_get(dict, "avcC") : NULL;
        if (avc && avc->type == BP_DATA && bp_num_or(dict, "width", 0) == 800 &&
            bp_num_or(dict, "height", 0) == 480) {
            config(avc->d, avc->n);
            if (g_params_n == EXPECTED_PARAMS && g_nal_len == 4) ++accepted;
        }
        bp_free(dict);
    }
    pbuf_free(p);
}
static err_t init_link(struct netif *net) {
    net->name[0] = 'v'; net->name[1] = 'p';
    net->mtu = 1500;
    net->flags = NETIF_FLAG_ETHERNET | NETIF_FLAG_LINK_UP;
    return ERR_OK;
}
int offline_start(void) {
    unsigned char digest[32];
    if (framing() || mbedtls_sha256(fixture, fixture_end-fixture, digest, 0) ||
        memcmp(digest, expected_sha, sizeof digest)) return -1;
    lwip_init();
    if (!netif_add_noaddr(&g_netif, NULL, init_link, ethernet_input)) return -1;
    ip6_addr_t local;
    IP6_ADDR(&local, PP_HTONL(0xfe800000), 0, 0, PP_HTONL(1));
    netif_ip6_addr_set(&g_netif, 0, &local);
    netif_ip6_addr_set_state(&g_netif, 0, IP6_ADDR_PREFERRED);
    netif_set_up(&g_netif);
    struct udp_pcb *pcb = udp_new_ip_type(IPADDR_TYPE_V6);
    if (!pcb || udp_bind(pcb, IP6_ADDR_ANY, 49153) != ERR_OK) return -1;
    udp_recv(pcb, setup, NULL);
    ncm_input(ntb, 11);
    ncm_input(ntb+11, sizeof ntb-11);
    udp_remove(pcb);
    netif_remove(&g_netif);
    return accepted == 1 ? 0 : -1;
}
unsigned offline_headers(unsigned char *dst, unsigned space) {
    if (!accepted || g_params_n > space) return 0;
    memcpy(dst, g_params, g_params_n);
    return g_params_n;
}
