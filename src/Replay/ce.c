/* Synthetic, offline VP2 replay. No file, registry, driver, USB or audio access.
 * Uses the MIT Santa Fe window declarations and sample lifecycle, see NOTICE-P02B.md.
 */
#ifdef VP2_DIRECT
#include "direct.h"
#else
#include "pipeline.h"
#endif

extern const u8 fixture[], fixture_end[];
HMODULE GetModuleHandleW(LPCWSTR);
int StretchDIBits(HANDLE, int, int, int, int, int, int, int, int,
                  const void *, const void *, u32, u32);
static HWND window;
static int width, height, done, dragging, failed;
static RECT view, exit_box;
static const WCHAR title[] = {'V','P','2','R','e','p','l','a','y',0};

void *memcpy(void *to, const void *from, u32 n) {
    u8 *d = to;
    const u8 *s = from;
    while (n--) *d++ = *s++;
    return to;
}

void *memset(void *to, int value, u32 n) {
    u8 *d = to;
    while (n--) *d++ = value;
    return to;
}

void present(const H264Pic *pic) {
    (void)pic;
    InvalidateRect(window, NULL, FALSE);
    UpdateWindow(window);
}

static void paint(HANDLE dc) {
    RECT all = {0, 0, width, height};
    HANDLE bg = CreateSolidBrush(RGB(8, 22, 36));
    FillRect(dc, &all, bg);
    DeleteObject(bg);
    if (session.frames) {
        BITMAPINFO565 info = {40, session.width, -(int)session.height, 1, 16,
                              BI_BITFIELDS, 0, 0, 0, 0, 0, {0xf800,0x07e0,0x001f}};
        int lines = StretchDIBits(dc, view.left, view.top, view.right-view.left,
                                 view.bottom-view.top, 0, 0, session.width, session.height,
                                 pixels, &info, 0, SRCCOPY);
        if (!lines || lines == -1) failed = 1;
    }
    HANDLE red = CreateSolidBrush(RGB(180, 30, 35));
    FillRect(dc, &exit_box, red);
    DeleteObject(red);
    SetTextColor(dc, RGB(255,255,255));
    SetBkMode(dc, TRANSPARENT);
    u32 style = DT_CENTER | DT_VCENTER | DT_SINGLELINE;
    RECT label = {0, 0, exit_box.left, exit_box.bottom};
    DrawTextW(dc, failed ? L"Replay error" : dragging ? L"Offline / touch" : L"VP2 / offline replay",
              -1, &label, style);
    DrawTextW(dc, L"EXIT", -1, &exit_box, style);
}

static int limit(int v, int size) { return v < 0 ? 0 : v >= size ? size-1 : v; }

static i32 procedure(HWND h, u32 m, u32 key, i32 value) {
    int x = (i16)value, y = (i16)((u32)value >> 16);
    if (m == WM_PAINT) {
        PAINTSTRUCT ps;
        HANDLE dc = BeginPaint(h, &ps);
        if (dc) paint(dc);
        EndPaint(h, &ps);
        return 0;
    }
    if (m == WM_ERASEBKGND) return 1;
    if (m == WM_CLOSE || (m == 6 && !(key & 0xffff)) ||
        (m == 0x100 && (key == 27 || key == 8)) ||
        (m == WM_LBUTTONDOWN && x >= exit_box.left && y >= 0 && y < exit_box.bottom)) {
        done = 1;
        return 0;
    }
    if (m == WM_LBUTTONDOWN || m == WM_LBUTTONUP || m == 0x200) {
        int w = view.right - view.left, ht = view.bottom - view.top;
        x -= view.left;
        y -= view.top;
        if (m == WM_LBUTTONDOWN)
            dragging = (x >= 0 && y >= 0 && x < w && y < ht && session.attached);
        if (dragging) {
            touch(m == WM_LBUTTONDOWN ? TOUCH_DOWN : m == WM_LBUTTONUP ? TOUCH_UP : TOUCH_MOVE,
                  limit(x, w), limit(y, ht), w, ht);
            if (m == WM_LBUTTONUP) dragging = 0;
            InvalidateRect(h, NULL, FALSE);
        }
        return 0;
    }
    return DefWindowProcW(h, m, key, value);
}

int entry(void) {
    width = GetSystemMetrics(SM_CXSCREEN);
    height = GetSystemMetrics(SM_CYSCREEN);
    if (width < 240 || height < 160 || width > 8192 || height > 8192 || reset_session()) return 1;
    int w = width, ht = width*3/5;
    if (ht > height) { ht = height; w = ht*5/3; }
    view.left = (width-w)/2; view.top = (height-ht)/2;
    view.right = view.left+w; view.bottom = view.top+ht;
    exit_box = (RECT){width-width/4, 0, width, height/5};
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = procedure;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = title;
    if (!RegisterClassW(&wc)) return 2;
    window = CreateWindowExW(0, title, title, WS_POPUP | WS_VISIBLE, 0, 0,
                             width, height, NULL, NULL, wc.hInstance, NULL);
    if (!window) return 3;
    u32 began = GetTickCount(), last = began-34;
    const u8 *next = fixture;
    while (!done && GetTickCount()-began < 30000) {
        MSG m;
        while (!done && PeekMessageW(&m, NULL, 0, 0, PM_REMOVE)) {
            if (m.message == 0x12) { done = 1; break; }
            DispatchMessageW(&m);
        }
        if (done) break;
        if (!failed && GetTickCount()-last >= 34) {
            last = GetTickCount();
            u32 before = session.frames;
            while (next < fixture_end && session.frames == before) {
                u32 n = fixture_end-next;
                if (n > 512) n = 512;
                if (receive_bytes(next, n)) { failed = 1; InvalidateRect(window,NULL,FALSE); break; }
                next += n;
            }
            if (next == fixture_end) {
                if (session.used) failed = 1;
                next = fixture;
            }
        }
        Sleep(2);
    }
#ifdef VP2_DIRECT
    if (dragging) release_contact();
#else
    if (dragging) cp_touch((u8 *)session.tx, TOUCH_UP, session.tx[5], session.tx[6]);
#endif
    DestroyWindow(window);
    return failed ? 4 : 0;
}
