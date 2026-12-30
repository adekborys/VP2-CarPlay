/* SPDX-License-Identifier: GPL-3.0-only
 * Single-threaded NBT audio with synthetic PCM. 48 kHz / 30 Hz lab timeline. */
#include <math.h>
struct mic;
static void observe_mic(struct mic *,const unsigned char *,unsigned);
static int g_calls, g_elsewhere, g_rate=16000, g_channels=1, g_payload_type=100;
static double g_duck;
#include "audio.inc"

static struct mic microphone;
static unsigned packets;
static void observe_mic(struct mic *m,const unsigned char *pcm,unsigned n) {
    assert(g_calls && n==320 && m->wire[0]==128 && m->wire[1]==100);
    assert(get16(m->wire+2)==packets && get32(m->wire+4)==160*packets);
    assert(get16(pcm+2)==120);
    packets++;
}
static void open_audio(void) {
    static short samples[160];
    static unsigned char rtp[12];
    microphone=(struct mic){.per_packet=160,.pkt=samples,.wire=rtp,.gain=1};
    g_m_last_l=g_m_last_r=g_m_tail_l=g_m_tail_r=g_m_fade=0;
    g_duck=1;
    packets=g_calls=g_media_cut=0;
    lim_reset(&g_main_lim,1.0);
    for (int i=0;i<Q_N;i++) {
        g_q[i]=(struct queue){0};
        q_init(&g_q[i],"lab",1600,1);
        assert(g_q[i].buf);
    }
}
static void audio_tick(unsigned frame) {
    short out[3200];
    unsigned phase=frame%6;
    g_calls=phase==3;
    for (int i=0;i<1600;i++) {
        q_push(&g_q[Q_MEDIA],1000,1000);
        if (phase==1) q_push(&g_q[Q_PROMPT],2000,2000);
    }
    mix_main(out,1600);
    if (!frame) assert(out[3198]==1000);
    if (phase==1) assert(g_duck<0.5 && out[3198]>2000 && out[3198]<2500);
    if (g_calls) {
        assert(out[3198]==0);
        short mic[480];
        for (int i=0;i<480;i++) mic[i]=120;
        mic_put(&microphone,mic,480,1,16000);
    }
    assert(g_q[Q_MEDIA].out==(frame+1)*1600 && !g_q[Q_MEDIA].dropped);
}
static void close_audio(unsigned frames) {
    assert(packets==frames/6*3 && !microphone.n && g_q[Q_PROMPT].out==frames/6*1600);
    for (int i=0;i<Q_N;i++) {
        free(g_q[i].buf);
        g_q[i]=(struct queue){0};
    }
    printf("PASS NBT PCM prompt duck, call mute, %u synthetic mic RTP headers\n",packets);
}
