/* SPDX-License-Identifier: GPL-3.0-only
 * Two local addresses, one lwIP netif. Every Ethernet frame crosses the NBT NTB queue. */
#include <assert.h>
#ifdef NDEBUG
#error Assertions required
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include "lwip/init.h"
#include "lwip/tcp.h"
#include "netif/ethernet.h"
#include "cp_bplist.h"

static void say(const char *fmt, ...) { (void)fmt; }
#define pthread_mutex_lock(m) ((void)0)
#define pthread_mutex_unlock(m) ((void)0)
#define pthread_cond_signal(c) ((void)0)
#define pcap_frame(f,n) ((void)0)
#include "p03b_tcp.inc"

static unsigned char input[2048], answer[512];
static unsigned stream_type, fps;
static unsigned received, answered, partial;
static struct tcp_pcb *server;
static err_t output(struct netif *net, struct pbuf *p, const ip6_addr_t *dest) {
    /* Fixed lab Ethernet addresses avoid any dependency on neighbour discovery. */
    struct eth_addr a = {{2,0,0,0,0,1}}, b = {{2,0,0,0,0,2}};
    int first = ip6_addr_cmp(dest, netif_ip6_addr(net,0));
    return ethernet_output(net, p, first ? &b : &a, first ? &a : &b, ETHTYPE_IPV6);
}
static err_t start(struct netif *net) {
    net->name[0]='v'; net->name[1]='p';
    net->mtu=1500;
    net->flags=NETIF_FLAG_ETHERNET | NETIF_FLAG_LINK_UP;
    net->output_ip6=output;
    net->linkoutput=link_output;
    return ERR_OK;
}
static void pump(void) {
    for (int i=0; g_tx_count; ++i) {
        assert(i < 100 && g_txq[g_tx_head].n > 28);
        unsigned char *p = g_txq[g_tx_head].b;
        ncm_input(p, 7);
        ncm_input(p+7, g_txq[g_tx_head].n-7);
        g_tx_head = (g_tx_head+1)%TXQ;
        --g_tx_count;
    }
    assert(!g_rxn && !g_tx_dropped);
}
static err_t receive(void *arg, struct tcp_pcb *pcb, struct pbuf *p, err_t err) {
    (void)arg;
    assert(err == ERR_OK && p);
    unsigned n=p->tot_len;
    if (pcb == server) {
        assert(n <= sizeof input-received && pbuf_copy_partial(p,input+received,n,0)==n);
        received += n;
    } else {
        assert(n < sizeof answer-answered && pbuf_copy_partial(p,answer+answered,n,0)==n);
        answered += n;
    }
    tcp_recved(pcb,n);
    pbuf_free(p);
    if (pcb != server) return ERR_OK;
    struct request q;
    int len=parse_request(input,received,&q);
    if (!len) { ++partial; return ERR_OK; }
    assert(len == (int)received && !strcmp(q.method,"SETUP") && q.cseq==7 && q.has_cseq);
    struct bp *dict=bp_decode(q.body,q.body_n);
    assert(dict && bp_num_or(dict,"width",0)==800 && bp_num_or(dict,"height",0)==480);
    stream_type = bp_num_or(dict,"type",0);
    fps = bp_num_or(dict,"maxFPS",0);
    bp_free(dict);
    struct response a={ .status=200 };
    unsigned size=0;
    unsigned char *response=build_response(&q,&a,&size);
    assert(response && tcp_write(pcb,response,size,TCP_WRITE_FLAG_COPY)==ERR_OK);
    free(response);
    return tcp_output(pcb);
}
static err_t accept_peer(void *arg, struct tcp_pcb *pcb, err_t err) {
    (void)arg;
    assert(err==ERR_OK && !server);
    server=pcb;
    tcp_recv(pcb,receive);
    return ERR_OK;
}
static void network(unsigned packet, void (*media)(const ip_addr_t *)) {
    g_packet=packet;
    g_seq=g_frames_in=g_tx_head=g_tx_count=g_rxn=0;
    received=answered=partial=stream_type=fps=0;
    memset(answer,0,sizeof answer);
    memset(&g_netif,0,sizeof g_netif);
    assert(netif_add_noaddr(&g_netif,NULL,start,ethernet_input));
    netif_set_default(&g_netif);
    ip_addr_t ip[2];
    for (int i=0; i<2; ++i) {
        IP_ADDR6(&ip[i], PP_HTONL(0xfe800000),0,0,lwip_htonl(i+1));
        netif_ip6_addr_set(&g_netif,i,ip_2_ip6(&ip[i]));
        netif_ip6_addr_set_state(&g_netif,i,IP6_ADDR_PREFERRED);
    }
    netif_set_up(&g_netif);
    struct tcp_pcb *listener=tcp_new_ip_type(IPADDR_TYPE_V6), *client=tcp_new_ip_type(IPADDR_TYPE_V6);
    assert(client && listener && tcp_bind(listener,&ip[0],7000)==ERR_OK);
    listener=tcp_listen(listener);
    assert(listener);
    tcp_accept(listener,accept_peer);
    assert(tcp_bind(client,&ip[1],49152)==ERR_OK);
    tcp_recv(client,receive);
    tcp_nagle_disable(client);
    assert(tcp_connect(client,&ip[0],7000,NULL)==ERR_OK);
    pump();
    assert(server && client->state==ESTABLISHED);
    struct bp *dict=bp_dict();
    bp_set(dict,"width",bp_int(800));
    bp_set(dict,"height",bp_int(480));
    bp_set(dict,"type",bp_int(110));
    bp_set(dict,"maxFPS",bp_int(30));
    unsigned size;
    unsigned char *plist=bp_encode(dict,&size);
    bp_free(dict);
    char header[256];
    int n=snprintf(header,sizeof header,"SETUP /lab RTSP/1.0\r\nCSeq: 7\r\nContent-Length: %u\r\n\r\n",size);
    assert(n>0 && n<(int)sizeof header && plist && size<1024);
    assert(tcp_write(client,header,n,TCP_WRITE_FLAG_COPY)==ERR_OK && tcp_output(client)==ERR_OK);
    pump();
    assert(partial==1 && !answered);
    assert(tcp_write(client,plist,size,TCP_WRITE_FLAG_COPY)==ERR_OK && tcp_output(client)==ERR_OK);
    free(plist);
    pump();
    assert(answered && !strcmp((char *)answer,"RTSP/1.0 200 OK\r\nCSeq: 7\r\nContent-Length: 0\r\n\r\n"));
    assert(stream_type==110 && fps==30);
    if (media) media(ip);
    assert(g_frames_in==g_seq && g_seq>=6);
    printf("PASS lwIP IPv6 TCP, %u NTB16 frames, split RTSP SETUP, bplist and CSeq reply\n",g_seq);
    tcp_abort(client);
    tcp_abort(server);
    server=NULL;
    g_tx_count=0; /* Discard RSTs on the removed memory link. */
    assert(tcp_close(listener)==ERR_OK);
    netif_remove(&g_netif);
}
#ifndef VP2_SESSION
int main(void) {
    lwip_init();
    network(512,NULL);
    return 0;
}
#endif
