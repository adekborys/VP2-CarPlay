/* Desktop measurements. No CE performance inference. */
#include <windows.h>
#include <psapi.h>
#include <stdio.h>
#include <assert.h>

double now_ms(void) {
    LARGE_INTEGER t,f;
    assert(QueryPerformanceCounter(&t) && QueryPerformanceFrequency(&f));
    return 1000.0*t.QuadPart/f.QuadPart;
}
static double ms(FILETIME t) {
    return ((double)t.dwHighDateTime*4294967296.0+t.dwLowDateTime)/10000.0;
}
void resources(void) {
    FILETIME start,end,kernel,user;
    PROCESS_MEMORY_COUNTERS mem;
    HANDLE self=GetCurrentProcess();
    assert(GetProcessTimes(self,&start,&end,&kernel,&user));
    assert(GetProcessMemoryInfo(self,&mem,sizeof mem));
    printf("Host process CPU %.2f ms, peak working set %llu B\n",ms(kernel)+ms(user),
           (unsigned long long)mem.PeakWorkingSetSize);
}
