/* Only for NBT's offline Windows tests. Deadlines in test_usb_host are realtime. */
#pragma once
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <errno.h>
#include <time.h>
#include <stdio.h>
#include <direct.h>
#undef far
#define mkdir(path, mode) _mkdir(path)

/* Both the test and its wait use the same process-local tick epoch. */
#define CLOCK_MONOTONIC 1
#define CLOCK_REALTIME 0
static inline int clock_gettime(int clock_id, struct timespec *t) {
    ULONGLONG ms = GetTickCount64();
    (void)clock_id;
    t->tv_sec = (time_t)(ms / 1000);
    t->tv_nsec = (long)(ms % 1000) * 1000000;
    return 0;
}

typedef SRWLOCK pthread_mutex_t;
typedef CONDITION_VARIABLE pthread_cond_t;
#define PTHREAD_MUTEX_INITIALIZER SRWLOCK_INIT
#define pthread_mutex_init(m,a) InitializeSRWLock(m)
#define pthread_mutex_lock(m) AcquireSRWLockExclusive(m)
#define pthread_mutex_unlock(m) ReleaseSRWLockExclusive(m)
#define pthread_cond_init(c,a) InitializeConditionVariable(c)
#define pthread_cond_broadcast(c) WakeAllConditionVariable(c)

static inline int pthread_cond_timedwait(pthread_cond_t *c, pthread_mutex_t *m,
                                         const struct timespec *until) {
    struct timespec now;
    clock_gettime(CLOCK_REALTIME, &now);
    long long ms = (until->tv_sec - now.tv_sec) * 1000LL +
                   (until->tv_nsec - now.tv_nsec + 999999LL) / 1000000;
    if (ms <= 0) return ETIMEDOUT;
    if (SleepConditionVariableSRW(c, m, (DWORD)ms, 0)) return 0;
    return GetLastError() == ERROR_TIMEOUT ? ETIMEDOUT : EINVAL;
}

/* POSIX replacement semantics for the navigation test's private state file. */
static inline int replace_state(const char *src, const char *dst) {
    return MoveFileExA(src, dst, MOVEFILE_REPLACE_EXISTING) ? 0 : -1;
}
#define rename replace_state
