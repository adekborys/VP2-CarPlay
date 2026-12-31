/* CE32 field views for the 13.00.80.01 lab. See research/P05B-results.md.
 * Only the slots used here have callable types. No direct HCD calls. */
#ifndef VP2_USB_CE_H
#define VP2_USB_CE_H
#include <stddef.h>
typedef unsigned char Byte;
typedef unsigned short Half;
typedef unsigned Word;
typedef void *Handle;
typedef Word (*Notify)(void *);
typedef struct { Word size; Byte descriptor[9], pad[3]; const void *extra, *eps; Word tail; } Interface;
typedef struct {
    Word size;
    Byte descriptor[9], pad[3];
    const void *extra;
    Word rows;
    const Interface *interfaces;
    Word tail;
} Config;
typedef struct { Word size; Byte descriptor[18], pad[2]; const Config *configs, *active; } Device;
typedef struct { Byte type, request; Half value, index, length; } Setup;
typedef struct {
    Word size, unused[12];
    const Device *(*info)(Handle);
    Handle (*request)(Handle, Notify, void *, Word, const Setup *, void *, Word);
    Handle (*getAlt)(Handle, Notify, void *, Word, Byte, Byte *);
    Handle (*setAlt)(Handle, Notify, void *, Word, Byte, Byte);
    Handle (*descriptor)(Handle, Notify, void *, Word, Byte, Byte, Half, Half, void *);
    Word skip[5];
    Handle (*open)(Handle, const Byte *);
    Word skip2[2];
    int (*closePipe)(Handle);
    Word skip3[2];
    Handle (*bulk)(Handle, Notify, void *, Word, Word, void *, Word);
    Word skip4[2];
    int (*complete)(Handle);
    int (*status)(Handle, Word *, Word *);
    Word isoch;
    int (*abort)(Handle, Word);
    int (*close)(Handle);
    Word rest[6];
} Functions;
_Static_assert(sizeof(Word)==4 && sizeof(void *)==4 && _Alignof(Device)==4, "CE32");
_Static_assert(sizeof(Functions)==172 && sizeof(Setup)==8 && offsetof(Setup,length)==6, "USB_FUNCS/SETUP");
_Static_assert(sizeof(Device)==32 && offsetof(Device,active)==28, "USB_DEVICE");
_Static_assert(sizeof(Config)==32 && offsetof(Config,descriptor)==4, "USB_CONFIGURATION");
_Static_assert(sizeof(Interface)==28 && offsetof(Interface,descriptor)==4, "USB_INTERFACE");
#define SLOT(name,n) _Static_assert(offsetof(Functions,name)==n, #name)
SLOT(info,52); SLOT(request,56); SLOT(getAlt,60); SLOT(setAlt,64); SLOT(descriptor,68);
SLOT(open,92); SLOT(closePipe,104); SLOT(bulk,116); SLOT(complete,128); SLOT(status,132);
SLOT(abort,140); SLOT(close,144);
#undef SLOT
#endif
