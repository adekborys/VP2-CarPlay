#include "pipeline.h"

Replay session;
/* Keep the decoder's documented 4 KiB readable tail past every payload. */
_Alignas(32) static u8 packet[16 + MAX_PAYLOAD + 4096];
static void request_key_frame(void) {
    cp_command((u8 *)session.tx, CMD_FRAME);
    session.outgoing++;
}
#include "video.h"

static u32 le(const u8 *p) {
    return p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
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
