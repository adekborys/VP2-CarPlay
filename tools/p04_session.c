/* SPDX-License-Identifier: GPL-3.0-only
 * Synthetic peers only. Keep the mux connection alive until the media pipe closes. */
#include "p03b_tcp.c"
#include "direct.h"
#include "screen.inc"
#include "clip.h"
#include "p04_audio.h"

void lab_tls(unsigned packet, int refused, void (*after_syn)(void));
double now_ms(void);
void resources(void);
static unsigned data_packet, grants, starts, syns, checksum, pictures, full;
static double started, latency[606];
static struct tcp_pcb *screen;
static unsigned char head[128], params[4096];
static unsigned header, body, left, configured;
static unsigned events;

static void event_send(struct bp *command) {
    unsigned n;
    unsigned char *data=bp_encode(command,&n);
    bp_free(command);
    assert(data && n<256);
    char h[128];
    int k=snprintf(h,sizeof h,"POST /command RTSP/1.0\r\nCSeq: %u\r\nContent-Length: %u\r\n\r\n",++events,n);
    assert(k>0 && k<(int)sizeof h);
    /* Reuse the return direction of the lab control TCP connection. */
    answered=0;
    tcp_nagle_disable(server);
    assert(tcp_write(server,h,k,TCP_WRITE_FLAG_COPY)==ERR_OK);
    assert(tcp_write(server,data,n,TCP_WRITE_FLAG_COPY)==ERR_OK);
    free(data);
    assert(tcp_output(server)==ERR_OK);
    pump();
    struct request req;
    assert(parse_request(answer,answered,&req)==(int)answered && req.cseq==events);
    struct bp *event=bp_decode(req.body,req.body_n);
    const struct bp *r=bp_get(event,"hidReport");
    assert(event && !strcmp(bp_text(event,"type"),"hidSendReport") && r && r->type==BP_DATA &&
           r->n==12 && !memcmp(r->d,session.report,12));
    bp_free(event);
}
#include "hid.inc"

int offline_start(void) { return 0; }
unsigned offline_headers(unsigned char *dst, unsigned cap) {
    if (!configured || g_params_n > cap) return 0;
    memcpy(dst,g_params,g_params_n);
    return g_params_n;
}

void present(const H264Pic *pic) {
    assert(pic->w==800 && pic->h==480 && pictures<606);
    latency[pictures++] = now_ms()-started;
    for (int y=0; y<480; ++y)
        for (int x=0; x<800; ++x) {
            full = full*33u + pixels[y][x];
            if (!((x|y)&1)) checksum = checksum*33u + pixels[y][x];
        }
}

/* NBT screen envelope at the plaintext boundary. No decryption or external input. */
static int consume(const unsigned char *src, unsigned n) {
    while (n) {
        if (header<128) {
            unsigned take = n<128-header ? n : 128-header;
            memcpy(head+header,src,take);
            src+=take; n-=take; header+=take;
            if (header<128) continue;
            left=get32le(head);
            body=0;
            if (!left || head[4]>1) return -1;
            if (head[4]) {
                configured=g_params_n=0;
                if (left>sizeof params) return -1;
            } else {
                unsigned char size[4];
                if (!configured || left>1u<<20) return -1;
                put32(size,left);
                if (receive_bytes(size,4)) return -1;
            }
        }
        unsigned take=n<left?n:left;
        if (head[4]) memcpy(params+body,src,take);
        else if (receive_bytes(src,take)) return -1;
        src+=take; n-=take; body+=take; left-=take;
        if (!left) {
            if (head[4]) {
                config(params,body);
                if (!g_params_n || g_nal_len!=4) return -1;
                configured=1;
            }
            header=0;
        }
    }
    return 0;
}
static err_t read_screen(void *ctx, struct tcp_pcb *pcb, struct pbuf *p, err_t err) {
    (void)ctx;
    assert(p && err==ERR_OK && pcb==screen);
    for (struct pbuf *q=p; q; q=q->next) assert(!consume(q->payload,q->len));
    tcp_recved(pcb,p->tot_len);
    pbuf_free(p);
    return ERR_OK;
}
static err_t accept_screen(void *ctx, struct tcp_pcb *pcb, err_t err) {
    (void)ctx;
    assert(err==ERR_OK && !screen);
    screen=pcb;
    tcp_recv(pcb,read_screen);
    return ERR_OK;
}
static void send_bytes(struct tcp_pcb *pcb, const unsigned char *p, unsigned n) {
    while (n) {
        unsigned size=n<512?n:512;
        assert(tcp_write(pcb,p,size,TCP_WRITE_FLAG_COPY)==ERR_OK);
        assert(tcp_output(pcb)==ERR_OK);
        pump();
        p+=size; n-=size;
    }
}
static void message(struct tcp_pcb *pcb, unsigned op, const unsigned char *p, unsigned n) {
    unsigned char h[128]={0};
    put32le(h,n);
    h[4]=op;
    send_bytes(pcb,h,13);
    send_bytes(pcb,h+13,115);
    send_bytes(pcb,p,n);
    assert(!header && !left);
}
static void media(const ip_addr_t *ip) {
    struct tcp_pcb *listener=tcp_new_ip_type(IPADDR_TYPE_V6), *client=tcp_new_ip_type(IPADDR_TYPE_V6);
    assert(client && listener && tcp_bind(listener,ip,7100)==ERR_OK);
    listener=tcp_listen(listener);
    assert(listener);
    tcp_accept(listener,accept_screen);
    assert(tcp_bind(client,ip+1,49153)==ERR_OK);
    tcp_nagle_disable(client);
    assert(tcp_connect(client,ip,7100,NULL)==ERR_OK);
    pump();
    assert(screen && client->state==ESTABLISHED && !reset_session());
    header=left=configured=g_params_n=0;
    message(client,1,avcc,sizeof avcc);
    assert(configured);
    open_audio();
    for (unsigned loop=0;loop<(starts==1 ? 100u : 1u);++loop) {
        checksum=full=0;
        for (unsigned i=0;i<sizeof clip;) {
            assert(sizeof clip-i>=4);
            unsigned n=get32(clip+i);
            i+=4;
            assert(n && n<=sizeof clip-i);
            started=now_ms();
            message(client,0,clip+i,n);
            audio_tick(session.frames-1);
            i+=n;
        }
        assert(session.frames==(loop+1)*6 && checksum==0x034e56de && full==0x43d31801);
    }
    close_audio(session.frames);
    events=0;
    touch(TOUCH_DOWN,399,239,400,240);
    airplay_hid(1,session.report,12);
    assert(session.x==799 && session.y==479 && session.report[1]==1);
    touch(TOUCH_MOVE,100,100,400,240);
    airplay_hid(1,session.report,12);
    release_contact();
    airplay_hid(1,session.report,12);
    assert(!session.report[1] && session.outgoing==3 && events==3);
    printf("PASS screen %u frames, simulated viewport 400x240 checksum %08x, HID down/move/up\n",
           session.frames,checksum);
    /* Begin another header, then lose the cable. The next session must start clean. */
    send_bytes(client,clip,7);
    assert(header==7);
    tcp_abort(client);
    tcp_abort(screen);
    screen=NULL;
    pump();
    assert(tcp_close(listener)==ERR_OK);
    session.attached=header=left=configured=g_params_n=0;
    touch(TOUCH_DOWN,10,10,400,240);
    assert(session.outgoing==3);
}
static void after_syn(void) {
    syns++;
    if (!grants) return; /* No OEM provider. Only the explicit lab scenario continues. */
    ++starts;
    network(data_packet,media);
}
static int compare(const void *a,const void *b) {
    double x=*(const double *)a, y=*(const double *)b;
    return (x>y)-(x<y);
}
int main(int argc,char **argv) {
    assert(argc==3);
    unsigned packet=atoi(argv[1]);
    data_packet=atoi(argv[2]);
    assert((packet==64 || packet==512) && (data_packet==64 || data_packet==512));
    unsigned char invalid[128]={0};
    put32le(invalid,5);
    assert(consume(invalid,128)<0); /* no avcC */
    header=0;
    invalid[4]=1;
    put32le(invalid,4097);
    assert(consume(invalid,128)<0);
    header=0;
    lwip_init();
    double begin=now_ms();
    lab_tls(packet,1,after_syn);
    assert(!syns && !starts && !pictures);
    lab_tls(packet,0,after_syn);
    assert(syns==1 && !starts && !pictures);
    grants=1;
    lab_tls(packet,0,after_syn);
    lab_tls(packet,0,after_syn);
    assert(starts==2 && pictures==606);
    qsort(latency,pictures,sizeof(double),compare);
    printf("PASS deny, no provider, two lab sessions. NTB queue %u, RX %u, decoder %u bytes\n",
           (unsigned)sizeof g_txq,(unsigned)sizeof g_rx,h264_need(800,480));
    printf("Host elapsed %.2f ms, send to RGB p50 %.3f p95 %.3f ms\n",
           now_ms()-begin,latency[302],latency[575]);
    resources();
    return 0;
}
