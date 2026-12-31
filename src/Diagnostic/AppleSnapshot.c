/* P05C native profile of Probes.cs. Only the output slot may be opened.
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
static const char marker[] = "VP2 P05C SLOT 13.00.80.01\r\n";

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
    if (!total || available > total) append("?");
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
               " unseen/?\r\n" : " file\r\n");
    }
}

static void service(const char *label, LPCWSTR pattern) {
    append(label);
    if (close_error) { append(" skipped\r\n"); return; }
    DeviceInfo info;
    info.size = sizeof(info);
    HANDLE h = FindFirstDevice(0, pattern, &info);
    if (!h || h == INVALID_HANDLE_VALUE) append(" unseen/?\r\n");
    else if (!FindClose(h)) {
        close_error = 1;
        append(" close error\r\n");
    } else append(" listed\r\n");
    /* Do not retain or serialize the returned path, bus name or handles. */
}

#define LIB(name) library(name, L##name, L"\\Windows\\" L##name)
#define SERVICE(pattern) service(pattern, L##pattern)

const char *snapshot(void) {
    MEMORYSTATUS m;
    SYSTEM_INFO si;
    used = 0;
    memset(&m, 0, sizeof(m));
    m.dwLength = sizeof(m);
    GlobalMemoryStatus(&m);
    GetSystemInfo(&si);
    memory("RAM KiB free/total ", m.dwAvailPhys, m.dwTotalPhys);
    memory("VA KiB free/total ", m.dwAvailVirtual, m.dwTotalVirtual);
    append("CPU arch "); number(si.wProcessorArchitecture);
    append(" page B "); number(si.dwPageSize); append("\r\n");
    SERVICE("IPD1:");
    SERVICE("ICI1:");
    SERVICE("IHD*");
    SERVICE("HID*");
    SERVICE("HCD*");
    SERVICE("MHU*");
    SERVICE("UKW0:");
    LIB("IPDSvc.dll");
    LIB("IPDApi.dll");
    LIB("IPDACPAPI.dll");
    LIB("entIPodDRM.dll");
    LIB("IPDHID.dll");
    LIB("IHDAPI.dll");
    LIB("USBHID.dll");
    LIB("usbd.dll");
    LIB("usbh_jacinto.dll");
    LIB("MediaCore.dll");
    LIB("entAudioSDK_API.dll");
    LIB("entAudioCore.dll");
    LIB("entAudioRouter.dll");
    LIB("waveapi.dll");
    LIB("HFPSvc.dll");
    append("iPhone link unknown\r\nUSB config/alt unknown\r\nUSB transport unknown\r\n");
    append("ACP version/status unknown\r\nTarget 13.00.80.01 unverified\r\n");
    return report;
}

/* One operator-prepared slot. No creation, seek, overwrite, fallback or retry.
 * The bench operator must independently verify the mount before selecting SAVE. */
int save_snapshot(void) {
    static const WCHAR path[] = L"\\Hard Disk\\VP2-P05C\\REPORT.TXT";
    char header[sizeof(marker)-1];
    DWORD got = 0, high = 0, written = 0;
    if (!used || used >= CAPACITY-1 || close_error) return 0;
    HANDLE h = CreateFileW(path, GENERIC_READ | GENERIC_WRITE, 0, NULL,
                           OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (!h || h == INVALID_HANDLE_VALUE) return 0;
    int ok = GetFileSize(h, &high) == sizeof(header) && !high &&
             ReadFile(h, header, sizeof(header), &got, NULL) && got == sizeof(header);
    for (u32 i = 0; ok && i < sizeof(header); i++) ok = header[i] == marker[i];
    if (ok) ok = WriteFile(h, report, used, &written, NULL) && written == used &&
                 FlushFileBuffers(h);
    return CloseHandle(h) && ok;
}
