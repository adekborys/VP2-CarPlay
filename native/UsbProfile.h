/* SPDX-License-Identifier: GPL-3.0-only
 * Parse the raw EP0 response, including class-specific descriptors and alts.
 * Reuse the NBT selector for the stricter combined profile. */
#include "../src/Direct/usb_profile.h"

static Word le16(const Byte *p) { return p[0] | (Word)p[1]<<8; }
static Word le32(const Byte *p) { return le16(p) | le16(p+2)<<16; }
static void copy(Byte *dst, const Byte *src, Word n) { while (n--) *dst++=*src++; }
static void clear(void *dst, Word n) { Byte *p=dst; while (n--) *p++=0; }

static int parse(Profile *p, const Byte *b, Word n) {
    struct Vp2Interface base[32];
    Byte owner[32], alts[32];
    Word bases=0, iface=32, remaining=0, mask=0, unionData=256, controls=0;
    Pair *pair=NULL;
    int ctrl=0, data=0;
    if (n<9 || b[0]!=9 || b[1]!=2 || le16(b+2)!=n || !b[5] || !b[4] || b[4]>32) return 0;
    clear(owner,sizeof owner);
    clear(alts,sizeof alts);
    p->value=b[5];
    for (Word pos=9; pos<n; pos+=b[pos]) {
        const Byte *d=b+pos;
        if (n-pos<2 || d[0]<2 || d[0]>n-pos || d[1]==2 || d[1]==1) return 0;
        if (d[1]==4) {
            if (d[0]!=9 || remaining || d[2]>=32 || d[3]>=8) return 0;
            iface=d[2];
            Word alt=d[3], cls=d[5], sub=d[6], protocol=d[7];
            if (alts[iface] & (1u<<alt)) return 0;
            if (!alt) {
                base[bases++]=(struct Vp2Interface){iface,cls,sub,protocol};
            } else {
                if (!bases || base[bases-1].number!=iface || base[bases-1].cls!=cls ||
                    base[bases-1].sub!=sub || (cls==255 && base[bases-1].protocol!=protocol)) return 0;
            }
            alts[iface]|=1u<<alt;
            remaining=d[4];
            mask=0;
            pair=NULL;
            ctrl=cls==2 && sub==13;
            if (cls==255 && sub==254 && protocol==2) {
                if (alt || remaining!=2 || (p->flags&MUX)) return 0;
                p->flags|=MUX;
                p->mux=iface;
                pair=&p->pair[0];
            } else if (cls==255 && sub==253 && protocol==1) {
                if (!alt) {
                    if (p->flags&ETHERNET) return 0;
                    p->flags|=ETHERNET;
                    p->ethernet=iface;
                } else if (alt<=2 && remaining==2) pair=&p->apple[alt-1];
            } else if (ctrl) {
                if (alt || ++controls>1) return 0;
                p->control=iface;
            } else if (cls==10 && !alt && remaining) return 0;
            else if (cls==10 && alt && remaining==2) {
                if (++data>1) return 0;
                p->data=iface;
                p->alt=alt;
                pair=&p->pair[1];
            }
        } else if (d[1]==0x24 && ctrl) {
            if (d[0]<3) return 0;
            if (d[2]==6) {
                if (d[0]!=5 || d[3]!=iface || unionData!=256) return 0;
                unionData=d[4];
            }
        } else if (d[1]==5) {
            if (d[0]<7 || !remaining || !(d[2]&15) || (d[2]&0x70)) return 0;
            --remaining;
            Word in=d[2]>>7, ep=(d[2]&15)+16*in;
            if ((mask&(1u<<ep)) || (owner[ep] && owner[ep]!=iface+1)) return 0;
            owner[ep]=iface+1;
            mask|=1u<<ep;
            if (pair) {
                Word size=le16(d+4);
                if (d[0]!=7 || d[3]!=2 || (size!=64 && size!=512) || pair->ep[in][0] ||
                    (pair->ep[!in][0] && le16(pair->ep[!in]+4)!=size)) return 0;
                copy(pair->ep[in],d,7);
            }
        }
    }
    if (remaining || bases!=b[4]) return 0;
    if ((p->flags&MUX) && controls && data && unionData==p->data &&
        p->data==p->control+1 && vp2_candidate(0x05ac,base,bases,p->mux)) p->flags|=NCM;
    return 1;
}
