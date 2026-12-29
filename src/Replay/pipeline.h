/* Single-session replay boundary. Only use trusted, generated input with this decoder. */
#ifndef VP2_PIPELINE_H
#define VP2_PIPELINE_H
#include "cpproto.h"
#include "h264sw.h"
#define MAX_PAYLOAD (1u << 20)
#define MAX_W 800
#define MAX_H 480

typedef struct {
    u32 frames, audio_bytes, events, outgoing, attached, waiting, used, need;
    u32 width, height;
    u32 tx[64];
} Replay;
extern Replay session;
extern u16 pixels[MAX_H][MAX_W];
int reset_session(void);
int receive_bytes(const u8 *src, u32 length);
int touch(u32 action, int x, int y, int w, int h);
void present(const H264Pic *picture);
#endif
