/* Narrow Windows adapter for the single joinable worker in the LAN2100 host example.
 * Not a general pthread implementation. Only include on that test's include path. */
#ifndef VP2_LAN_WIN32_TEST_H
#define VP2_LAN_WIN32_TEST_H
#include <windows.h>
#include <stdlib.h>
typedef CRITICAL_SECTION pthread_mutex_t;
typedef CONDITION_VARIABLE pthread_cond_t;
typedef HANDLE pthread_t;
#define pthread_mutex_init(m,attr) InitializeCriticalSection(m)
#define pthread_mutex_destroy(m) DeleteCriticalSection(m)
#define pthread_mutex_lock(m) EnterCriticalSection(m)
#define pthread_mutex_unlock(m) LeaveCriticalSection(m)
#define pthread_cond_init(c,attr) InitializeConditionVariable(c)
#define pthread_cond_destroy(c) ((void)0)
#define pthread_cond_wait(c,m) SleepConditionVariableCS(c,m,INFINITE)
#define pthread_cond_broadcast(c) WakeAllConditionVariable(c)
struct StartArgs { void *(*fn)(void *); void *arg; };
static DWORD WINAPI run_worker(void *p) {
    StartArgs a = *static_cast<StartArgs *>(p);
    free(p);
    a.fn(a.arg);
    return 0;
}
static int pthread_create(pthread_t *t, void *, void *(*fn)(void *), void *arg) {
    StartArgs *a = static_cast<StartArgs *>(malloc(sizeof(StartArgs)));
    if (!a) return 1;
    a->fn = fn;
    a->arg = arg;
    *t = CreateThread(NULL,0,run_worker,a,0,NULL);
    if (!*t) free(a);
    return !*t;
}
static int pthread_join(pthread_t t, void *) {
    if (WaitForSingleObject(t,10000) != WAIT_OBJECT_0) abort();
    return !CloseHandle(t);
}
#endif
