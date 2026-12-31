/* Thumb view for VP2Diag in place of AppleSnapshot.c. See NOTICE-P02B.md. */
#include "wince.h"

int first_run_prompt(HANDLE dc, RECT *area) {
    return DrawTextW(dc, L"Dotknij EXIT", -1, area, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
}
