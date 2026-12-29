/* Separate host-only CIC comparator. Input is a sequence of length-prefixed NALs. */
#include <stdio.h>
#include "c64avc.h"

_Alignas(128) static unsigned char state[C64AVC_L2STATE_MIN];
_Alignas(128) static unsigned char scratch[C64AVC_L2SCR_MIN];
_Alignas(128) static unsigned char memory[C64AVC_SDRAM_MIN];
static unsigned char nal[1048576+4096];

int main(int argc, char **argv) {
    if (argc != 3) return 1;
    FILE *in = fopen(argv[1], "rb"), *out = fopen(argv[2], "wb");
    c64avc_cfg_t cfg = {state,sizeof state,scratch,sizeof scratch,memory,sizeof memory,0};
    c64avc_dec_t *d = c64avc_init(&cfg);
    if (!in || !out || !d) return 2;
    unsigned frames = 0, n;
    while (fread(&n, sizeof n, 1, in)) {
        if (!n || n > 1048576 || fread(nal,1,n,in)!=n) return 3;
        c64avc_frame_t pic = {0};
        int rc = c64avc_decode_nal(d,nal,n,frames,&pic);
        if (rc) { fprintf(stderr, "frame %u NAL %u rc %d\n", frames, nal[0]&31, rc); return 4; }
        if (!pic.valid) continue;
        if (!pic.width || pic.width > 800 || !pic.height || pic.height > 480) return 5;
        for (unsigned y=0; y<pic.height; ++y)
            if (fwrite(pic.y + y*pic.y_stride,1,pic.width,out)!=pic.width) return 6;
        for (unsigned plane=0; plane<2; ++plane)
            for (unsigned y=0; y<pic.height/2; ++y) {
                unsigned char row[400];
                for (unsigned x=0; x<pic.width/2; ++x) row[x] = pic.uv[y*pic.uv_stride+2*x+plane];
                if (fwrite(row,1,pic.width/2,out)!=pic.width/2) return 7;
            }
        ++frames;
    }
    if (ferror(in) || fclose(in) || fclose(out)) return 8;
    printf("%u %u\n", frames, (unsigned)(sizeof state+sizeof scratch+sizeof memory));
    return frames ? 0 : 9;
}
