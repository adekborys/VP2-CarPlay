/* Shared offline Santa Fe decode path. The transport supplies request_key_frame(). */
#include "yuv565.h"

_Alignas(32) u16 pixels[MAX_H][MAX_W];
_Alignas(32) static u8 arena[7 * 1024 * 1024];
static H264 *decoder;

static void restart_video(void) {
    decoder = h264_open(arena, MAX_W, MAX_H);
    h264_single(decoder);
    session.waiting = 1;
}

static u32 start(const u8 *p, u32 n, u32 i) {
    while (i + 3 <= n) {
        if (!p[i] && !p[i+1] && p[i+2] == 1) return i;
        ++i;
    }
    return n;
}

/* One complete Annex B access unit with a 4 KiB readable tail. */
static int video(const u8 *p, u32 n) {
    u32 pos = start(p, n, 0);
    if (pos > 1 || (pos && p[0])) return -4;
    while (pos < n) {
        u32 a = pos + 3;
        pos = start(p, n, a);
        u32 end = pos;
        while (end > a && !p[end-1]) --end;
        if (end <= a) return -4;
        int type = p[a] & 31;
        if (session.waiting && type == 1) continue;
        int result = h264_nal(decoder, p + a, end - a);
        if (result < 0 || h264_mended(decoder)) {
            restart_video();
            request_key_frame();
            return -5;
        }
        if (result != 1) continue;
        const H264Pic *pic = h264_pic(decoder);
        if (!pic || pic->w <= 0 || pic->h <= 0 || pic->w > MAX_W || pic->h > MAX_H ||
            (pic->w & 15) || (pic->h & 15)) return -6;
        session.waiting = 0;
        session.width = pic->w;
        session.height = pic->h;
        for (int y = 0; y < pic->h / 16; ++y)
            for (int x = 0; x < pic->w / 16; ++x)
                y2r_block(pic, x, y, pixels, pic->w * 2);
        session.frames++;
        present(pic);
    }
    return 0;
}
