/* Combined P05D-A diagnostic. Uses the P02B CE window lifecycle
 * and Santa Fe declarations (NOTICE-P02B.md). No player or USB client linked. */
#include "wince.h"

HMODULE GetModuleHandleW(LPCWSTR);
static int width, height, done, destroyed, error;
static u32 start;
static RECT exit_box;

#ifdef VP2_FIRST_RUN
static const WCHAR title[] = L"VP2Diag P05D-B HOLD";
int first_run_prompt(HANDLE dc, RECT *area);
#else
const char *snapshot(int, int);
int save_snapshot(void);

static const WCHAR title[] = L"VP2 P05D-A HOLD";
static const LPCWSTR titles[] = {
    L"1/7 System", L"2/7 Services", L"3/7 Apple", L"4/7 USB",
    L"5/7 Audio", L"6/7 Video / CF", L"7/7 Status"
};
static int attempted, confirm, saved, painted;
static unsigned page;
static const char *lines;
static RECT next_box, prev_box, save_box;
#endif

int diagnostic_active(void) {
    return !done && GetTickCount()-start < 60000u;
}

void *memset(void *to, int value, u32 n) {
    u8 *d = to;
    while (n--) *d++ = value;
    return to;
}

static void box(HANDLE dc, RECT area, u32 color, LPCWSTR label) {
    if (done) return;
    HANDLE brush = CreateSolidBrush(color);
    if (!brush) { error = done = 1; return; }
    if (!FillRect(dc, &area, brush)) error = done = 1;
    if (!DeleteObject(brush)) error = done = 1;
    if (label && !DrawTextW(dc, label, -1, &area, DT_CENTER | DT_VCENTER | DT_SINGLELINE))
        error = done = 1;
}

#ifndef VP2_FIRST_RUN
static const char *line(const char *p, WCHAR *text) {
    unsigned n = 0;
    while (*p && *p != '\n') {
        if (*p != '\r' && n < 63) text[n++] = (u8)*p;
        p++;
    }
    text[n] = 0;
    return *p ? p+1 : p;
}
#endif

static void paint(HANDLE dc) {
    RECT all = {0, 0, width, height};
    RECT heading = {0, 0, exit_box.left, exit_box.bottom};
    SetTextColor(dc, RGB(255,255,255));
    SetBkMode(dc, TRANSPARENT);
    box(dc, all, RGB(12,24,38), NULL);
#ifdef VP2_FIRST_RUN
    box(dc, heading, RGB(12,24,38), title);
    box(dc, exit_box, RGB(184,42,48), L"EXIT");
    all.top = exit_box.bottom;
    if (!done && !first_run_prompt(dc, &all)) error = done = 1;
#else
    WCHAR text[64];
    const char *p = lines;
    box(dc, heading, RGB(12,24,38), confirm ? L"Zapisac na USB?" : titles[page]);
    box(dc, exit_box, RGB(184,42,48), L"EXIT");
    box(dc, next_box, RGB(26,46,64), confirm ? L"TAK" : L"Dalej");
    box(dc, prev_box, RGB(26,69,80), confirm ? L"Anuluj" : L"Wstecz");
    box(dc, save_box, RGB(29,91,83), attempted ? (saved ? L"Zapisano" : L"Blad") :
        (confirm ? L"Anuluj" : L"Zapisz"));
    for (unsigned i = 0; i < page * 5; i++) p = line(p, text);
    for (int i = 0; i < 5 && !done; i++) {
        int top = exit_box.bottom, body = next_box.top - top;
        RECT row = {0, top + i*body/5, width, top + (i+1)*body/5};
        p = line(p, text);
        box(dc, row, i%2 ? RGB(12,24,38) : RGB(26,46,64), text);
    }
    painted = !done;
#endif
}

static i32 procedure(HWND h, u32 msg, u32 key, i32 value) {
    if (msg == WM_PAINT) {
        PAINTSTRUCT ps;
        HANDLE dc = BeginPaint(h, &ps);
        if (!dc) error = done = 1;
        else {
            paint(dc);
            EndPaint(h, &ps);
        }
        return 0;
    }
    if (msg == WM_ERASEBKGND) return 1;
    if (msg == WM_DESTROY) destroyed = 1;
    if (msg == WM_CLOSE || msg == WM_DESTROY || msg == 8 || (msg == 6 && !(key & 0xffff)) ||
        (msg == 0x100 && (key == 27 || key == 8))) {
        done = 1;
        return 0;
    }
    if (msg == WM_LBUTTONDOWN && !done) {
        int x = (i16)value, y = (i16)((u32)value >> 16);
        if (x < 0 || x >= width || y < 0 || y >= height) return 0;
        if (x >= exit_box.left && y < exit_box.bottom) { done = 1; return 0; }
#ifndef VP2_FIRST_RUN
        if (!painted || !diagnostic_active()) return 0;
        painted = 0;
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
                unsigned pages = sizeof(titles)/sizeof(titles[0]);
                if (x < next_box.right) page = (page+1) % pages;
                else if (x < prev_box.right) page = (page+pages-1) % pages;
            }
        }
        if (!InvalidateRect(h, NULL, FALSE)) error = done = 1;
#endif
        return 0;
    }
    return DefWindowProcW(h, msg, key, value);
}

int entry(void) {
    start = GetTickCount();
    width = GetSystemMetrics(SM_CXSCREEN);
    height = GetSystemMetrics(SM_CYSCREEN);
    if (width < 320 || height < 200 || width > 8192 || height > 8192) return 1;
    exit_box = (RECT){width*3/4, 0, width, height/5};
#ifndef VP2_FIRST_RUN
    next_box = (RECT){0, height*4/5, width/3, height};
    prev_box = (RECT){width/3, next_box.top, width*2/3, height};
    save_box = (RECT){prev_box.right, next_box.top, width, height};
#endif
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = procedure;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = title;
    if (!wc.hInstance || !RegisterClassW(&wc)) return 2;
#ifdef VP2_FIRST_RUN
    if (!diagnostic_active()) return 5;
#else
    lines = snapshot(width, height);
    if (!lines || !diagnostic_active()) return 5;
#endif
    HWND window = CreateWindowExW(0, title, title, WS_POPUP | WS_VISIBLE,
                                  0, 0, width, height, NULL, NULL, wc.hInstance, NULL);
    if (!window) return 3;
    while (diagnostic_active()) {
        MSG m;
        if (!PeekMessageW(&m, NULL, 0, 0, PM_REMOVE)) Sleep(20);
        else if (m.message == 0x12) done = 1;
        else DispatchMessageW(&m);
    }
    if (!destroyed && !DestroyWindow(window)) return 6;
    if (error) return 7;
#ifdef VP2_FIRST_RUN
    return 0;
#else
    return attempted && !saved ? 4 : 0;
#endif
}
