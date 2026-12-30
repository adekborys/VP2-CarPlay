/* SPDX-License-Identifier: GPL-3.0-only
 * Offline boundary after AirPlay decryption. Trusted generated data only.
 * See research/P02C-results.md for the fixture format and upstream credits.
 */
#include "direct.h"
#include "cp_annexb.h"

Direct session;
static void request_key_frame(void) { session.attached = 0; }
#include "../Replay/video.h"

#define CAPACITY (1u << 20)
_Alignas(32) static u8 frame[CAPACITY + 4096];

int reset_session(void) {
    if (h264_need(MAX_W, MAX_H) > sizeof arena) return -1;
    session = (Direct){0};
    restart_video();
    y2r_init();
    return 0;
}

/* Local fixture only: BE32 byte count followed by complete 4-byte-length NALs.
 * Include SPS and PPS with the IDR. No RTSP, pairing, USB or key storage. */
static u32 be32(const u8 *p) {
    return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3];
}

int receive_bytes(const u8 *src, u32 length) {
    while (length) {
        u32 take = (session.need ? session.need : 4) - session.used;
        if (take > length) take = length;
        memcpy(frame + session.used, src, take);
        session.used += take;
        src += take;
        length -= take;
        if (!session.need) {
            if (session.used < 4) continue;
            session.need = be32(frame);
            session.used = 0;
            if (session.need < 5 || session.need > CAPACITY) {
                session.need = 0;
                return -1;
            }
            continue;
        }
        if (session.used < session.need) continue;
        u32 n = session.need;
        session.used = session.need = 0;
        int key;
        /* NBT keeps valid prefixes. A complete fixture must convert in full. */
        if (annexb_convert(frame, n, 4, frame, n, &key) != n || (session.waiting && !key))
            return -2;
        memset(frame + n, 0, 4096);
        u32 before = session.frames;
        int result = video(frame, n);
        if (result || session.frames != before + 1 ||
            session.width != MAX_W || session.height != MAX_H) return -3;
        session.attached = 1;
    }
    return 0;
}

/* Adapted 2026-12-30 from shilapi/xcertplay AirPlayHid.touchReport.
 * VP2 has one simulated contact. The second slot is always released. */
static void report_contact(u32 action) {
    u8 *r = session.report;
    session.action = action;
    r[0] = 0;
    r[1] = action != TOUCH_UP;
    r[2] = (u8)session.x;
    r[3] = (u8)(session.x >> 8);
    r[4] = (u8)session.y;
    r[5] = (u8)(session.y >> 8);
    r[6] = 1;
    session.outgoing++;
}

void touch(u32 action, int x, int y, int w, int h) {
    if (!session.attached || w < 2 || h < 2 || x < 0 || x >= w || y < 0 || y >= h) return;
    session.x = x * (session.width - 1) / (w - 1);
    session.y = y * (session.height - 1) / (h - 1);
    report_contact(action);
}

void release_contact(void) {
    report_contact(TOUCH_UP);
}
