/* P05D-A native profile of Probes.cs. Only the output slot may be opened.
 * CE declarations from the pinned Santa Fe header, see NOTICE-P02B.md. */
#include "wince.h"

HMODULE GetModuleHandleW(LPCWSTR);
HANDLE FindFirstDevice(int, LPCWSTR, void *);

typedef struct {
    DWORD size;
    HANDLE device, parent;
    WCHAR legacy[6], key[MAX_PATH], name[MAX_PATH], bus[MAX_PATH];
} DeviceInfo;
_Static_assert(sizeof(DeviceInfo) == 1584 && sizeof(MEMORYSTATUS) == 32, "CE32 required");

#define CAPACITY 2048
static char report[CAPACITY];
static u32 used;
static int close_error;
static const char marker[] = "VP2 P05D-A SLOT 13.00.80.01\r\n";
_Static_assert(sizeof(OSVERSIONINFOW) == 276 && sizeof(SYSTEM_INFO) == 36, "CE32 system ABI");

static void append(const char *s) {
    while (*s && used < CAPACITY - 1) report[used++] = *s++;
    report[used] = 0;
}

static void number(u32 n) {
    char text[11];
    char *p = text + sizeof(text);
    *--p = 0;
    do {
        *--p = '0' + n % 10;
        n /= 10;
    } while (n);
    append(p);
}

static void memory(const char *label, DWORD available, DWORD total) {
    append(label);
    if (!total || available > total) append("UNKNOWN");
    else {
        number(available >> 10);
        append(" / ");
        number(total >> 10);
    }
    append("\r\n");
}

static void library(const char *label, LPCWSTR module, LPCWSTR path) {
    append(label);
    if (GetModuleHandleW(module)) append(" mapped\r\n");
    else {
        DWORD attr = GetFileAttributesW(path);
        append(attr == 0xffffffffu || (attr & FILE_ATTRIBUTE_DIRECTORY) ?
               " UNKNOWN\r\n" : " file\r\n");
    }
}

static int lookup(LPCWSTR pattern, DeviceInfo *info) {
    if (close_error) return 0;
    memset(info, 0, sizeof(*info));
    info->size = sizeof(*info);
    HANDLE h = FindFirstDevice(0, pattern, info);
    if (!h || h == INVALID_HANDLE_VALUE) return 0;
    if (!FindClose(h)) close_error = 1;
    return !close_error;
}

static void service(const char *label, LPCWSTR pattern) {
    DeviceInfo info;
    append(label);
    append(lookup(pattern, &info) ? " listed\r\n" : " UNKNOWN\r\n");
}

#define LIB(name) library(name, L##name, L"\\Windows\\" L##name)
#define SERVICE(pattern) service(pattern, L##pattern)

const char *snapshot(int width, int height) {
    MEMORYSTATUS m;
    SYSTEM_INFO si;
    OSVERSIONINFOW os;
    used = 0;
    memset(&m, 0, sizeof(m));
    m.dwLength = sizeof(m);
    GlobalMemoryStatus(&m);
    if (m.dwTotalPhys && !m.dwAvailPhys) return NULL;
    memset(&os, 0, sizeof(os));
    os.dwOSVersionInfoSize = sizeof(os);
    append("Windows CE ");
    if (GetVersionExW(&os) && os.dwMajorVersion) {
        number(os.dwMajorVersion); append("."); number(os.dwMinorVersion);
        append(" build "); number(os.dwBuildNumber);
    } else append("UNKNOWN");
    memset(&si, 0xff, sizeof(si));
    GetSystemInfo(&si);
    append("\r\nCPU ");
    if (si.wProcessorArchitecture == 5) append("ARM");
    else if (si.wProcessorArchitecture == 0xffff) append("UNKNOWN");
    else { append("arch "); number(si.wProcessorArchitecture); }
    append(" type ");
    if (si.dwProcessorType && si.dwProcessorType != 0xffffffffu) number(si.dwProcessorType);
    else append("UNKNOWN");
    append("\r\nDisplay "); number(width); append(" x "); number(height); append("\r\n");
    memory("RAM KiB free/total ", m.dwAvailPhys, m.dwTotalPhys);
    memory("VA KiB free/total ", m.dwAvailVirtual, m.dwTotalVirtual);

    SERVICE("IPD1:");
    SERVICE("IHD*");
    SERVICE("HID*");
    SERVICE("HCD*");
    SERVICE("MHU*");

    LIB("IPDSvc.dll");
    LIB("IPDApi.dll");
    LIB("IPDACPAPI.dll");
    LIB("entIPodDRM.dll");
    LIB("IPDHID.dll");
    LIB("IHDAPI.dll");
    LIB("USBHID.dll");
    LIB("usbd.dll");
    LIB("usbh_jacinto.dll");
    LIB("autousbmsc.dll");

    LIB("MediaCore.dll");
    LIB("entAudioSDK_API.dll");
    LIB("entAudioCore.dll");
    LIB("entAudioRouter.dll");
    LIB("waveapi.dll");
    LIB("quartz.dll");
    LIB("mp4parser.dll");
    LIB("entVideoAppCE.dll");
    LIB("entVideoSink.dll");
    LIB("mscoree3_5.dll");

    SERVICE("ICI1:");
    append("ACP version/status UNKNOWN\r\niPhone link UNKNOWN\r\n");
    append("USB config/alt UNKNOWN\r\nFirmware UNKNOWN\r\n");
    return report;
}

/* A mount name or DSK prefix alone cannot distinguish USB from flash.
 * CE_VOLUME_INFO and the driver key must agree. Reject other OEM layouts. */
typedef struct {
    DWORD size, attributes, flags, block_size;
    WCHAR store[32], partition[32];
} Volume;
BOOL CeGetVolumeInfoW(LPCWSTR, int, Volume *);
_Static_assert(sizeof(Volume) == 144, "CE volume ABI");

static int equal(LPCWSTR a, LPCWSTR literal) {
    while (*literal && *a == *literal) { a++; literal++; }
    return *a == *literal;
}

static HANDLE usb_disk(void) {
    Volume v;
    DeviceInfo info;
    memset(&v, 0, sizeof(v));
    v.size = sizeof(v);
    if (!CeGetVolumeInfoW(L"\\Hard Disk", 0, &v) || v.size != sizeof(v) ||
        v.store[0] != 'D' || v.store[1] != 'S' || v.store[2] != 'K' ||
        v.store[3] < '0' || v.store[3] > '9' || v.store[4] != ':' || v.store[5] ||
        !lookup(v.store, &info) || !equal(info.legacy, v.store) ||
        !equal(info.key, L"Drivers\\USB\\ClientDrivers\\Mass_Storage_Class\\6") ||
        info.device == INVALID_HANDLE_VALUE) return NULL;
    return info.device;
}

/* The same open file must hold the original marker and receive the report. */
int diagnostic_active(void);
int save_snapshot(void) {
    static const WCHAR path[] = L"\\Hard Disk\\VP2-P05DA\\REPORT.TXT";
    char header[sizeof(marker)-1];
    DWORD got = 0, high = 0, written = 0;
    if (!used || used >= CAPACITY-1 || close_error || !diagnostic_active()) return 0;
    HANDLE disk = usb_disk();
    if (!disk || !diagnostic_active()) return 0;
    HANDLE h = CreateFileW(path, GENERIC_READ | GENERIC_WRITE, 0, NULL,
                           OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (!h || h == INVALID_HANDLE_VALUE) return 0;
    int ok = GetFileSize(h, &high) == sizeof(header) && !high &&
             ReadFile(h, header, sizeof(header), &got, NULL) && got == sizeof(header);
    for (u32 i = 0; ok && i < sizeof(header); i++) ok = header[i] == marker[i];
    if (ok) ok = usb_disk() == disk && diagnostic_active() &&
                 WriteFile(h, report, used, &written, NULL) && written == used &&
                 FlushFileBuffers(h);
    return CloseHandle(h) && ok;
}
