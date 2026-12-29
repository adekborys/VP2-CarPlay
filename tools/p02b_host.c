#include <stdio.h>
#include <stdlib.h>
#undef NULL
#include "pipeline.h"

static FILE *out;
static unsigned checksum;
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed on line %d\n", __LINE__); exit(2); } } while (0)

void present(const H264Pic *p) {
    for (int plane = 0; plane < 3; ++plane) {
        const u8 *base = plane == 0 ? p->y : plane == 1 ? p->u : p->v;
        int pitch = plane ? p->cstride : p->stride;
        int width = plane ? p->w/2 : p->w;
        for (int y = 0; y < (plane ? p->h/2 : p->h); ++y)
            CHECK(fwrite(base + y*pitch, 1, width, out) == (size_t)width);
    }
    /* Byte order independent, cheap checksum for comparison against the ARM build. */
    for (int i = 0; i < p->w*p->h; ++i)
        checksum = checksum * 33u + pixels[i / MAX_W][i % MAX_W];
}

int main(int argc, char **argv) {
    if (argc == 2 && argv[1][0] == 'p' && argv[1][1] == 'c' && !argv[1][2]) {
        /* No SEND_FILE, configuration, Wi-Fi or pairing commands on this PC probe. */
        u32 greeting[64];
        FILE *wire = fopen("probe.dat", "wb");
        CHECK(wire);
        unsigned n = cp_startup(1, (u8 *)greeting, 0);
        CHECK(greeting[2] == CP_OPEN && n == 44 && fwrite(greeting, 1, n, wire) == n);
        n = cp_heartbeat((u8 *)greeting);
        CHECK(n == 16 && fwrite(greeting, 1, n, wire) == n && !fclose(wire));
        return 0;
    }
    CHECK(argc == 3 && !reset_session());
    u32 tx[64];
    for (int i = 0; i < CP_STARTUP; ++i) {
        u32 len = cp_startup(i, (u8 *)tx, 0);
        CHECK(len <= sizeof tx && tx[0] == CP_MAGIC && tx[1] == len-16 && tx[2] == ~tx[3]);
        if (i == 1) CHECK(tx[2] == CP_OPEN && tx[4] == 800 && tx[5] == 480);
    }
    CHECK(cp_heartbeat((u8 *)tx) == 16 && tx[2] == CP_HEARTBEAT);
    CHECK(cp_mic((u8 *)tx, 320) == 348 && tx[1] == 332 && tx[4] == 5);
    u32 bad[9] = {0, 0, CP_VIDEO, ~CP_VIDEO};
    CHECK(receive_bytes((u8 *)bad,16) == -1);
    bad[0] = CP_MAGIC; bad[1] = MAX_PAYLOAD+1;
    CHECK(receive_bytes((u8 *)bad,16) == -1);
    bad[1] = 0; bad[3] = 0;
    CHECK(receive_bytes((u8 *)bad,16) == -1);
    bad[3] = ~CP_VIDEO; bad[1] = 20;
    CHECK(receive_bytes((u8 *)bad,36) == -2);
    CHECK(!touch(TOUCH_DOWN, 0, 0, 400, 240));
    FILE *in = fopen(argv[1], "rb");
    out = fopen(argv[2], "wb");
    CHECK(in && out);
    u8 block[8192];
    u32 sizes[] = {1,2,13,31,512,4093,8192};
    for (u32 i = 0; ; i++) {
        size_t n = fread(block, 1, sizes[i%7], in);
        if (!n) break;
        CHECK(!receive_bytes(block, n));
    }
    CHECK(!ferror(in) && !session.used && session.frames && session.attached);
    CHECK(session.audio_bytes == 320 && session.events == 1);
    CHECK(touch(TOUCH_DOWN, 0, 0, 400, 240) == 32 && !session.tx[5] && !session.tx[6]);
    CHECK(touch(TOUCH_MOVE, 399, 239, 400, 240) == 32 && session.tx[5]==10000 && session.tx[6]==10000);
    CHECK(!touch(TOUCH_MOVE, 400, 239, 400, 240));
    CHECK(touch(TOUCH_UP, 200, 100, 400, 240) == 32 && session.tx[4]==16);
    u32 end[] = {CP_MAGIC, 0, CP_UNPLUGGED, ~CP_UNPLUGGED};
    CHECK(!receive_bytes((u8 *)end,16) && !session.attached);
    CHECK(!fclose(in) && !fclose(out));
    printf("%u %u %08x\n", session.frames, h264_need(MAX_W,MAX_H), checksum);
    return 0;
}
