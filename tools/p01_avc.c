/* Host only. Compare one locally generated IDR with FFmpeg's NV12 output. */
#include <stdio.h>
#include <string.h>
#include "c64avc.h"

_Alignas(128) static unsigned char state[C64AVC_L2STATE_MIN];
_Alignas(128) static unsigned char scratch[C64AVC_L2SCR_MIN];
_Alignas(128) static unsigned char memory[C64AVC_SDRAM_MIN];
static unsigned char packet[1024 * 1024];

int main(void)
{
    c64avc_cfg_t cfg = {state, sizeof state, scratch, sizeof scratch, memory, sizeof memory, 0};
    c64avc_dec_t *dec = c64avc_init(&cfg);
    c64avc_frame_t frame = {0};
    FILE *stream = fopen("local/pattern.h264", "rb");
    if (!dec || !stream) return 1;
    size_t n = fread(packet, 1, sizeof packet, stream);
    if (!n || !feof(stream) || ferror(stream)) return 2;
    fclose(stream);
    int result = c64avc_decode_annexb(dec, packet, (uint32_t)n, 0, &frame);
    printf("decode=%d valid=%d %ux%u\n", result, frame.valid, frame.width, frame.height);
    if (result || !frame.valid || frame.width != 800 || frame.height != 480) return 3;
    FILE *ref = fopen("local/pattern.nv12", "rb");
    if (!ref) return 4;
    unsigned char row[800];
    for (unsigned i = 0; i < 720; ++i) {
        const unsigned char *pixels = i < 480 ? frame.y + i * frame.y_stride
                                             : frame.uv + (i - 480) * frame.uv_stride;
        if (fread(row, 1, sizeof row, ref) != sizeof row || memcmp(row, pixels, sizeof row)) {
            printf("mismatch on row %u\n", i);
            return 5;
        }
    }
    if (fgetc(ref) != EOF || ferror(ref)) return 6;
    fclose(ref);
    puts("576000 NV12 bytes match");
    return 0;
}
