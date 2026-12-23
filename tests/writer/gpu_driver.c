/* Drives include/frameledger_gpu.h through a script on the command line,
 * for tests/test_gpu_helper.py. Built with FLED_GPU_PROC and FLED_GPU_SYS
 * naming a fake tree. Each argument is one step:
 *   start:NS:ROOT    fled_gpu_start, prints "start R"
 *   tick:NS          fled_gpu_tick, then fled_gpu_close when it is due
 *   due:NS           fled_gpu_tick alone, prints "due D"
 *   set:PATH=TEXT    writes TEXT to PATH (a busy file, an fdinfo, a stat)
 *   mkdir:PATH       makes the folder PATH
 *   link:PATH=TARGET makes PATH a symbolic link to TARGET
 *   files:N          allows N open files, 0 for none more
 *   finish:NS        fled_gpu_finish, prints "finish BITS PEAK NAME MS"
 * FAIL_FROM and FAIL_COUNT, when defined, make that many opendir calls,
 * from that one counted from 0, fail as if no file could be opened.
 */
#define _POSIX_C_SOURCE 200809L /* symlink and mkdir under -std=c99 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <unistd.h>

#ifdef FAIL_FROM
#include <dirent.h>
#include <errno.h>
static DIR *failing_opendir(const char *path)
{
    static int calls;
    int call = calls++;
    if (call >= FAIL_FROM && call < FAIL_FROM + FAIL_COUNT) {
        errno = EMFILE;
        return NULL;
    }
    return opendir(path);
}
#define opendir failing_opendir
#endif

#include "frameledger_gpu.h"

int main(int argc, char **argv)
{
    static fled_gpu g;
    int i;
    for (i = 1; i < argc; i++) {
        char *step = argv[i];
        if (strncmp(step, "start:", 6) == 0) {
            char *root = strchr(step + 6, ':');
            if (root == NULL)
                return 2;
            printf("start %d\n", fled_gpu_start(&g, strtoll(step + 6, NULL, 10), strtol(root + 1, NULL, 10)));
        } else if (strncmp(step, "tick:", 5) == 0) {
            long long now = strtoll(step + 5, NULL, 10);
            if (fled_gpu_tick(&g, now))
                fled_gpu_close(&g, now);
        } else if (strncmp(step, "due:", 4) == 0) {
            printf("due %d\n", fled_gpu_tick(&g, strtoll(step + 4, NULL, 10)));
        } else if (strncmp(step, "set:", 4) == 0) {
            char *text = strchr(step + 4, '=');
            FILE *f;
            if (text == NULL)
                return 2;
            *text++ = '\0';
            f = fopen(step + 4, "w");
            if (f == NULL || fputs(text, f) < 0 || fclose(f) != 0)
                return 2;
        } else if (strncmp(step, "mkdir:", 6) == 0) {
            if (mkdir(step + 6, 0777) != 0)
                return 2;
        } else if (strncmp(step, "link:", 5) == 0) {
            char *target = strchr(step + 5, '=');
            if (target == NULL)
                return 2;
            *target++ = '\0';
            if (symlink(target, step + 5) != 0)
                return 2;
        } else if (strncmp(step, "files:", 6) == 0) {
            struct rlimit limit;
            if (getrlimit(RLIMIT_NOFILE, &limit) != 0)
                return 2;
            limit.rlim_cur = (rlim_t)strtol(step + 6, NULL, 10);
            if (setrlimit(RLIMIT_NOFILE, &limit) != 0)
                return 2;
        } else if (strncmp(step, "finish:", 7) == 0) {
            double peak = -1, ms = -1;
            char name[32] = "-";
            int bits = fled_gpu_finish(&g, strtoll(step + 7, NULL, 10), &peak, name, sizeof name, &ms);
            printf("finish %d %.3f %s %.3f\n", bits, peak, name[0] != '\0' ? name : "-", ms);
        } else {
            return 2;
        }
    }
    return 0;
}
