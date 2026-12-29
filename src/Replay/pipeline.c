#include "pipeline.h"
#include "yuv565.h"

Replay session;
_Alignas(32) u16 pixels[MAX_H][MAX_W];
_Alignas(32) static u8 arena[7 * 1024 * 1024];
/* Keep the decoder's documented 4 KiB readable tail past every payload. */
_Alignas(32) static u8 packet[16 + MAX_PAYLOAD + 4096];
static H264 *decoder;

static u32 le(const u8 *p) {
    return p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
}

static void restart_video(void) {
    decoder = h264_open(arena, MAX_W, MAX_H);
    h264_single(decoder);
    session.waiting = 1;
}

int reset_session(void) {
    if (h264_need(MAX_W, MAX_H) > sizeof arena) return -1;
    session = (Replay){0};
    session.need = 16;
    restart_video();
    y2r_init();
    return 0;
}

int touch(u32 action, int x, int y, int w, int h) {
    if (!session.attached || action < TOUCH_DOWN || action > TOUCH_UP ||
        w < 2 || h < 2 || w > 8192 || h > 8192 || x < 0 || y < 0 || x >= w || y >= h)
        return 0;
    /* Preserve the endpoints of the active viewport as in the Enhance widget. */
    session.outgoing++;
    return cp_touch((u8 *)session.tx, action, x * 10000u / (w-1), y * 10000u / (h-1));
}

static u32 start(const u8 *p, u32 n, u32 i) {
    while (i + 3 <= n) {
        if (!p[i] && !p[i+1] && p[i+2] == 1) return i;
        ++i;
    }
    return n;
}

/* The fixture producer packages one complete Annex B access unit per VIDEO. */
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
            cp_command((u8 *)session.tx, CMD_FRAME);
            session.outgoing++;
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

static int message(u32 type, u8 *p, u32 n) {
    switch (type) {
    case CP_PLUGGED:
        restart_video();
        session.attached = 1;
        return 0;
    case CP_UNPLUGGED:
        session.attached = 0;
        session.waiting = 1;
        return 0;
    case CP_VIDEO:
        if (!session.attached || n <= 20) return -2;
        for (int i = 0; i < 4096; i++) p[n+i] = 0;
        return video(p+20, n-20);
    case CP_AUDIO:
        if (!session.attached || n < 13) return -3;
        if (n == 13) session.events++;
        else if ((n & 1) || le(p) < 1 || le(p) > 7) return -3;
        else session.audio_bytes += n - 12;
        return 0;
    default:
        return 0;
    }
}

int receive_bytes(const u8 *src, u32 length) {
    while (length) {
        u32 take = session.need - session.used;
        if (take > length) take = length;
        for (u32 i = 0; i < take; i++) packet[session.used+i] = src[i];
        session.used += take;
        src += take;
        length -= take;
        if (session.used != session.need) continue;
        CPHEAD head = {le(packet), le(packet+4), le(packet+8), le(packet+12)};
        if (!cp_good(&head)) {
            session.used = 0;
            session.need = 16;
            session.attached = 0;
            return -1;
        }
        session.need = 16 + head.len;
        if (session.used < session.need) continue;
        session.used = 0;
        session.need = 16;
        int result = message(head.type, packet+16, head.len);
        if (result) return result;
    }
    return 0;
}
