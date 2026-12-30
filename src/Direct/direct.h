/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef VP2_DIRECT_H
#define VP2_DIRECT_H
#ifdef VP2_SESSION
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#else
#include "wince.h"
#endif
#include "h264sw.h"
#define MAX_W 800
#define MAX_H 480
enum { TOUCH_DOWN = 1, TOUCH_MOVE, TOUCH_UP };
typedef struct {
    u32 frames, outgoing, action, x, y;
    u32 width, height, attached, waiting, used, need;
    u8 report[12];
} Direct;
extern Direct session;
extern u16 pixels[MAX_H][MAX_W];
int reset_session(void);
int receive_bytes(const u8 *src, u32 length);
void touch(u32 action, int x, int y, int w, int h);
void release_contact(void);
void present(const H264Pic *picture);
#endif
