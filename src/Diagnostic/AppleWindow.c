/* Native P05C companion to VP2Services. Uses the P02B CE window lifecycle
 * and Santa Fe declarations (NOTICE-P02B.md). No player or USB client linked. */
#include "wince.h"

HMODULE GetModuleHandleW(LPCWSTR);
const char *snapshot(void);
int save_snapshot(void);

static const WCHAR title[] = L"VP2 P05C";
static int width, height, done, attempted, confirm, saved;
static unsigned page;
static const char *lines;
static RECT exit_box, next_box, read_box, save_box;

void *memset(void *to, int value, u32 n) {
    u8 *d = to;
    while (n--) *d++ = value;
    return to;
}

static void box(HANDLE dc, RECT area, u32 color, LPCWSTR label) {
    HANDLE brush = CreateSolidBrush(color);
    if (brush) {
        FillRect(dc, &area, brush);
        DeleteObject(brush);
    }
    if (label) DrawTextW(dc, label, -1, &area, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
}

static const char *line(const char *p, WCHAR *text) {
    unsigned n = 0;
    while (*p && *p != '\n') {
        if (*p != '\r' && n < 63) text[n++] = (u8)*p;
        p++;
    }
    text[n] = 0;
    return *p ? p+1 : p;
}

static void paint(HANDLE dc) {
    WCHAR text[64];
    const char *p = lines;
    RECT all = {0, 0, width, height};
    RECT heading = {0, 0, exit_box.left, exit_box.bottom};
    SetTextColor(dc, RGB(255,255,255));
    SetBkMode(dc, TRANSPARENT);
    box(dc, all, RGB(12,24,38), NULL);
    box(dc, heading, RGB(12,24,38), confirm ? L"USB mount verified?" : L"P05C LAB / snapshot");
    box(dc, exit_box, RGB(184,42,48), L"EXIT");
    box(dc, next_box, RGB(26,46,64), confirm ? L"Confirm" : L"Next");
    box(dc, read_box, RGB(26,69,80), attempted ? L"Locked" : L"Refresh");
    box(dc, save_box, RGB(29,91,83), attempted ? (saved ? L"Saved" : L"Failed") :
        (confirm ? L"Cancel" : L"Save"));
    for (unsigned i = 0; i < page * 5; i++) p = line(p, text);
    for (int i = 0; i < 5; i++) {
        int top = exit_box.bottom, body = next_box.top - top;
        RECT row = {0, top + i*body/5, width, top + (i+1)*body/5};
        p = line(p, text);
        box(dc, row, i%2 ? RGB(12,24,38) : RGB(26,46,64), text);
    }
}

static i32 procedure(HWND h, u32 msg, u32 key, i32 value) {
    if (msg == WM_PAINT) {
        PAINTSTRUCT ps;
        HANDLE dc = BeginPaint(h, &ps);
        if (dc) paint(dc);
        EndPaint(h, &ps);
        return 0;
    }
    if (msg == WM_ERASEBKGND) return 1;
    if (msg == WM_CLOSE || msg == WM_DESTROY || (msg == 6 && !(key & 0xffff)) ||
        (msg == 0x100 && (key == 27 || key == 8))) {
        done = 1;
        return 0;
    }
    if (msg == WM_LBUTTONDOWN && !done) {
        int x = (i16)value, y = (i16)((u32)value >> 16);
        if (x < 0 || x >= width || y < 0 || y >= height) return 0;
        if (x >= exit_box.left && y < exit_box.bottom) { done = 1; return 0; }
        if (confirm) {
            confirm = 0;
            if (y >= next_box.top && x < next_box.right && !attempted) {
                attempted = 1;
                saved = save_snapshot();
            }
        } else if (y >= save_box.top && x >= save_box.left && !attempted) {
            confirm = 1;
        } else {
            confirm = 0;
            if (y >= next_box.top) {
                if (x < next_box.right) page = (page+1) % 6;
                else if (x < read_box.right && !attempted) { lines = snapshot(); page = 0; }
            }
        }
        InvalidateRect(h, NULL, FALSE);
        return 0;
    }
    return DefWindowProcW(h, msg, key, value);
}

int entry(void) {
    width = GetSystemMetrics(SM_CXSCREEN);
    height = GetSystemMetrics(SM_CYSCREEN);
    if (width < 320 || height < 200 || width > 8192 || height > 8192) return 1;
    exit_box = (RECT){width*3/4, 0, width, height/5};
    next_box = (RECT){0, height*4/5, width/3, height};
    read_box = (RECT){width/3, next_box.top, width*2/3, height};
    save_box = (RECT){read_box.right, next_box.top, width, height};
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = procedure;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = title;
    if (!RegisterClassW(&wc)) return 2;
    lines = snapshot();
    HWND window = CreateWindowExW(0, title, title, WS_POPUP | WS_VISIBLE,
                                  0, 0, width, height, NULL, NULL, wc.hInstance, NULL);
    if (!window) return 3;
    u32 start = GetTickCount();
    while (!done && GetTickCount()-start < 90000u) {
        MSG m;
        if (!PeekMessageW(&m, NULL, 0, 0, PM_REMOVE)) Sleep(20);
        else if (m.message == 0x12) done = 1;
        else DispatchMessageW(&m);
    }
    DestroyWindow(window);
    return attempted && !saved ? 4 : 0;
}
