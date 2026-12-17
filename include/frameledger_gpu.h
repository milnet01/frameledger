/* frameledger_gpu.h — optional: measures other programs' GPU use during a
 * run, for the header's gpu_busy_pct.peak and gpu_busiest_other
 * (docs/specs/FLED-0001-run-file-format.md § 4.6.1).
 *
 *     fled_gpu g;
 *     fled_gpu_start(&g, now_ns(), own_root);     before the first timed frame
 *     if (fled_gpu_tick(&g, now_ns()))            about every 100 ms
 *         fled_gpu_close(&g, now_ns());            costly: see § 4.6.1
 *     bits = fled_gpu_finish(&g, now_ns(), &peak, name, sizeof name, &ms);
 *
 * Linux with a DRM driver giving drm-engine-gfx in /proc/PID/fdinfo and
 * the device's gpu_busy_percent (amdgpu). Elsewhere, or with FLED_GPU_STUB
 * defined, every call gives no reading. It needs nothing from
 * frameledger.h, which keeps its promise of no file I/O.
 */
#ifndef FRAMELEDGER_GPU_H
#define FRAMELEDGER_GPU_H

#include <stddef.h> /* size_t */

#ifndef FLED_GPU_PROC
#define FLED_GPU_PROC "/proc"
#endif
#ifndef FLED_GPU_SYS
#define FLED_GPU_SYS "/sys"
#endif

#if defined(__linux__) && !defined(FLED_GPU_STUB)
#define FLED_GPU_LIVE 1
#include <dirent.h>    /* opendir, readdir, closedir */
#include <fcntl.h>     /* open */
#include <unistd.h>    /* read, close, readlink, getpid */
#include <sys/types.h> /* ssize_t */
#ifndef __cplusplus
/* Strict C99 (-std=c99) hides readlink in unistd.h. This repeats its POSIX
   declaration, which C allows beside the system's own. C++ compilers on
   Linux define _GNU_SOURCE, so they always see it. */
ssize_t readlink(const char *path, char *buf, size_t len);
#endif
#else
#define FLED_GPU_LIVE 0
#endif

#ifdef __cplusplus
extern "C" {
#endif

enum { FLED_GPU_PEAK = 1, FLED_GPU_BUSIEST = 2 };

#define FLED_GPU_PATH_MAX 160 /* a path under FLED_GPU_PROC or FLED_GPU_SYS */
#define FLED_GPU_PDEV_MAX 32  /* a drm-pdev, such as 0000:30:00.0 */
#define FLED_GPU_OWN_MAX 32   /* the run's own DRM files followed */
#define FLED_GPU_CLIENT_MAX 512 /* other programs' clients remembered from the start */
#define FLED_GPU_READ_NS 100000000LL   /* at most one busy read in this */
#define FLED_GPU_WINDOW_NS 1000000000LL /* a window is due after this */

/* One GPU client: a drm-client-id on one device. */
typedef struct fled_gpu_client {
    long long id;
    long long ns; /* its GPU time: drm-engine-gfx plus drm-engine-compute */
} fled_gpu_client;

/* What fled_gpu_finish adds up, one row a process; kept in fled_gpu so no
   call needs a large stack or a static. */
typedef struct fled_gpu_i_tally {
    long pid[FLED_GPU_CLIENT_MAX];
    long long grew[FLED_GPU_CLIENT_MAX];
    long long seen[FLED_GPU_CLIENT_MAX]; /* client ids already added */
    int count, seen_count;
} fled_gpu_i_tally;

typedef struct fled_gpu {
    /* contents private */
    int live;
    long own_root;
    char pdev[FLED_GPU_PDEV_MAX]; /* the device measured */
    char busy_path[FLED_GPU_PATH_MAX];
    /* The run's own files, open at the start, each with its client. */
    char own_files[FLED_GPU_OWN_MAX][FLED_GPU_PATH_MAX];
    char own_file_pdev[FLED_GPU_OWN_MAX][FLED_GPU_PDEV_MAX];
    fled_gpu_client own_file_client[FLED_GPU_OWN_MAX];
    int own_file_count;
    /* The run's own clients on the device, each GPU time as last read. */
    fled_gpu_client own[FLED_GPU_OWN_MAX];
    int own_count;
    /* Other programs' clients on the device at the start. */
    fled_gpu_client others_at_start[FLED_GPU_CLIENT_MAX];
    int others_at_start_count, others_at_start_full;
    long long window_start, last_read;
    double busy_sum;
    int busy_reads;
    double peak;
    int have_peak;
    fled_gpu_i_tally tally;
} fled_gpu;

#if FLED_GPU_LIVE

/* dst = a + b + c, cut to FLED_GPU_PATH_MAX - 1 bytes; 0 when cut. dst
   may be a itself: the copy runs forward over the same bytes. */
static inline int fled_gpu_i_join(char *dst, const char *a, const char *b, const char *c)
{
    const char *parts[3];
    size_t len = 0;
    int i;
    parts[0] = a; parts[1] = b; parts[2] = c;
    for (i = 0; i < 3; i++) {
        const char *p = parts[i];
        while (p != NULL && *p != '\0') {
            if (len + 1 >= FLED_GPU_PATH_MAX) {
                dst[len] = '\0';
                return 0;
            }
            dst[len++] = *p++;
        }
    }
    dst[len] = '\0';
    return 1;
}

/* Copies src into a FLED_GPU_PDEV_MAX buffer, cut to fit. */
static inline void fled_gpu_i_pdev_copy(char *dst, const char *src)
{
    size_t i = 0;
    while (i + 1 < FLED_GPU_PDEV_MAX && src[i] != '\0') {
        dst[i] = src[i];
        i++;
    }
    dst[i] = '\0';
}

/* Reads up to cap - 1 bytes of a small file into buf; -1 on failure. */
static inline long fled_gpu_i_slurp(const char *path, char *buf, size_t cap)
{
    long total = 0;
#ifdef O_CLOEXEC
    int fd = open(path, O_RDONLY | O_CLOEXEC); /* never inherited by a fork */
#else
    int fd = open(path, O_RDONLY);
#endif
    if (fd < 0)
        return -1;
    while ((size_t)total + 1 < cap) {
        long n = (long)read(fd, buf + total, cap - 1 - (size_t)total);
        if (n <= 0)
            break;
        total += n;
    }
    close(fd);
    buf[total] = '\0';
    return total;
}

static inline int fled_gpu_i_digits(const char *s)
{
    if (*s == '\0')
        return 0;
    for (; *s != '\0'; s++)
        if (*s < '0' || *s > '9')
            return 0;
    return 1;
}

/* The whole number after any blanks; at most 18 digits are read, so it
   cannot overflow. */
static inline long long fled_gpu_i_number(const char *s)
{
    long long n = 0;
    int digits = 0;
    while (*s == ' ' || *s == '\t')
        s++;
    while (*s >= '0' && *s <= '9' && digits++ < 18)
        n = n * 10 + (*s++ - '0');
    return n;
}

static inline void fled_gpu_i_decimal(char *dst, long n)
{
    char tmp[24];
    int len = 0, i;
    do {
        tmp[len++] = (char)('0' + n % 10);
        n /= 10;
    } while (n > 0);
    for (i = 0; i < len; i++)
        dst[i] = tmp[len - 1 - i];
    dst[len] = '\0';
}

static inline int fled_gpu_i_strcmp(const char *a, const char *b)
{
    while (*a != '\0' && *a == *b) {
        a++;
        b++;
    }
    return (unsigned char)*a - (unsigned char)*b;
}

/* The value after "key:" at the start of a line of text, or NULL. */
static inline const char *fled_gpu_i_field(const char *text, const char *key)
{
    size_t klen = 0;
    const char *line = text;
    while (key[klen] != '\0')
        klen++;
    while (*line != '\0') {
        size_t i = 0;
        while (i < klen && line[i] == key[i])
            i++;
        if (i == klen && line[klen] == ':')
            return line + klen + 1;
        while (*line != '\0' && *line != '\n')
            line++;
        if (*line == '\n')
            line++;
    }
    return NULL;
}

/* One DRM file's client: 0 when the file names no drm-client-id and
   drm-pdev. amdgpu leaves out an engine line whose time is still 0, so a
   missing one reads as 0. */
static inline int fled_gpu_i_client(const char *fdinfo, char *pdev, fled_gpu_client *client)
{
    char text[4096];
    const char *id, *where, *v;
    size_t i = 0;
    if (fled_gpu_i_slurp(fdinfo, text, sizeof text) <= 0)
        return 0;
    id = fled_gpu_i_field(text, "drm-client-id");
    where = fled_gpu_i_field(text, "drm-pdev");
    if (id == NULL || where == NULL)
        return 0;
    client->id = fled_gpu_i_number(id);
    client->ns = 0;
    v = fled_gpu_i_field(text, "drm-engine-gfx");
    if (v != NULL)
        client->ns += fled_gpu_i_number(v);
    v = fled_gpu_i_field(text, "drm-engine-compute");
    if (v != NULL)
        client->ns += fled_gpu_i_number(v);
    while (*where == ' ' || *where == '\t')
        where++;
    while (i + 1 < FLED_GPU_PDEV_MAX && where[i] != '\0' && where[i] != '\n' && where[i] != ' '
           && where[i] != '\t') {
        pdev[i] = where[i];
        i++;
    }
    pdev[i] = '\0';
    return 1;
}

/* The parent of pid, from /proc/PID/stat; 0 when unknown. The line is
   "PID (NAME) STATE PPID ...", and NAME may hold ")" or spaces, so the
   parent is read after the last ")": a space, one state letter, a space. */
static inline long fled_gpu_i_parent(long pid)
{
    char path[FLED_GPU_PATH_MAX], num[24], text[512];
    const char *p, *name_end = NULL;
    fled_gpu_i_decimal(num, pid);
    if (!fled_gpu_i_join(path, FLED_GPU_PROC "/", num, "/stat") || fled_gpu_i_slurp(path, text, sizeof text) <= 0)
        return 0;
    for (p = text; *p != '\0'; p++)
        if (*p == ')')
            name_end = p;
    if (name_end == NULL || name_end[1] != ' ' || name_end[2] == '\0' || name_end[3] != ' ')
        return 0;
    return (long)fled_gpu_i_number(name_end + 4);
}

/* Is pid own_root, or under it at any depth? */
static inline int fled_gpu_i_under_root(const fled_gpu *g, long pid)
{
    int depth;
    for (depth = 0; depth < 64 && pid > 1; depth++) {
        if (pid == g->own_root)
            return 1;
        pid = fled_gpu_i_parent(pid);
    }
    return pid == g->own_root;
}

typedef void (*fled_gpu_i_visit)(fled_gpu *g, void *ctx, long pid, const char *fdinfo,
                                 const char *pdev, const fled_gpu_client *client);

/* Calls visit for each GPU client file in /proc that can be read: a file
   whose link names /dev/dri/, then its fdinfo. */
static inline void fled_gpu_i_scan(fled_gpu *g, void *ctx, fled_gpu_i_visit visit)
{
    DIR *procs = opendir(FLED_GPU_PROC);
    struct dirent *pe;
    if (procs == NULL)
        return;
    while ((pe = readdir(procs)) != NULL) {
        char dir[FLED_GPU_PATH_MAX];
        DIR *fds;
        struct dirent *fe;
        if (!fled_gpu_i_digits(pe->d_name) || !fled_gpu_i_join(dir, FLED_GPU_PROC "/", pe->d_name, "/fd"))
            continue;
        fds = opendir(dir);
        if (fds == NULL)
            continue;
        while ((fe = readdir(fds)) != NULL) {
            char link[FLED_GPU_PATH_MAX], target[64], fdinfo[FLED_GPU_PATH_MAX], pdev[FLED_GPU_PDEV_MAX];
            const char *dri = "/dev/dri/";
            fled_gpu_client client;
            long n, i;
            if (!fled_gpu_i_digits(fe->d_name) || !fled_gpu_i_join(link, dir, "/", fe->d_name))
                continue;
            n = (long)readlink(link, target, sizeof target - 1);
            if (n < 9)
                continue;
            target[n] = '\0';
            for (i = 0; i < 9 && target[i] == dri[i]; i++)
                ;
            if (i < 9)
                continue;
            if (!fled_gpu_i_join(fdinfo, FLED_GPU_PROC "/", pe->d_name, "/fdinfo/")
                || !fled_gpu_i_join(fdinfo, fdinfo, fe->d_name, NULL))
                continue;
            if (fled_gpu_i_client(fdinfo, pdev, &client))
                visit(g, ctx, (long)fled_gpu_i_number(pe->d_name), fdinfo, pdev, &client);
        }
        closedir(fds);
    }
    closedir(procs);
}

/* Start, first scan: the run's own files and their clients. */
static inline void fled_gpu_i_find_own(fled_gpu *g, void *ctx, long pid, const char *fdinfo,
                                       const char *pdev, const fled_gpu_client *client)
{
    int i = g->own_file_count;
    (void)ctx;
    if (i >= FLED_GPU_OWN_MAX || !fled_gpu_i_under_root(g, pid))
        return;
    fled_gpu_i_join(g->own_files[i], fdinfo, NULL, NULL);
    fled_gpu_i_pdev_copy(g->own_file_pdev[i], pdev);
    g->own_file_client[i] = *client;
    g->own_file_count++;
}

/* The device where the run's own clients have the most GPU time, each
   client once; the lowest drm-pdev on a tie. Then that device's own
   clients, each once. */
static inline void fled_gpu_i_pick_device(fled_gpu *g)
{
    long long best = -1;
    int i, j, k;
    for (i = 0; i < g->own_file_count; i++) {
        long long total = 0;
        for (j = 0; j < g->own_file_count; j++) {
            int dup = 0;
            if (fled_gpu_i_strcmp(g->own_file_pdev[j], g->own_file_pdev[i]) != 0)
                continue;
            for (k = 0; k < j; k++)
                if (g->own_file_client[k].id == g->own_file_client[j].id
                    && fled_gpu_i_strcmp(g->own_file_pdev[k], g->own_file_pdev[j]) == 0)
                    dup = 1;
            if (!dup)
                total += g->own_file_client[j].ns;
        }
        if (total > best || (total == best && fled_gpu_i_strcmp(g->own_file_pdev[i], g->pdev) < 0)) {
            best = total;
            fled_gpu_i_pdev_copy(g->pdev, g->own_file_pdev[i]);
        }
    }
    g->own_count = 0;
    for (i = 0; i < g->own_file_count; i++) {
        int dup = 0;
        if (fled_gpu_i_strcmp(g->own_file_pdev[i], g->pdev) != 0)
            continue;
        for (k = 0; k < g->own_count; k++)
            if (g->own[k].id == g->own_file_client[i].id)
                dup = 1;
        if (!dup)
            g->own[g->own_count++] = g->own_file_client[i];
    }
}

static inline int fled_gpu_i_is_own(const fled_gpu *g, long long id)
{
    int k;
    for (k = 0; k < g->own_count; k++)
        if (g->own[k].id == id)
            return 1;
    return 0;
}

/* Start, second scan: other programs' clients on the device, each once. */
static inline void fled_gpu_i_remember(fled_gpu *g, void *ctx, long pid, const char *fdinfo,
                                       const char *pdev, const fled_gpu_client *client)
{
    int i;
    (void)ctx;
    (void)pid;
    (void)fdinfo;
    if (fled_gpu_i_strcmp(pdev, g->pdev) != 0 || fled_gpu_i_is_own(g, client->id))
        return;
    for (i = 0; i < g->others_at_start_count; i++)
        if (g->others_at_start[i].id == client->id)
            return;
    if (g->others_at_start_count >= FLED_GPU_CLIENT_MAX) {
        g->others_at_start_full = 1;
        return;
    }
    g->others_at_start[g->others_at_start_count++] = *client;
}

/* The run's own GPU time since the last call: each own client's growth,
   read through any of its files still open. A client that has closed
   adds nothing, and a time never counts backwards, so a reused file
   number cannot make the share negative. */
static inline long long fled_gpu_i_own_growth(fled_gpu *g)
{
    long long total = 0;
    int i, k;
    for (k = 0; k < g->own_count; k++) {
        long long now = -1;
        for (i = 0; i < g->own_file_count; i++) {
            char pdev[FLED_GPU_PDEV_MAX];
            fled_gpu_client client;
            if (g->own_file_client[i].id != g->own[k].id
                || !fled_gpu_i_client(g->own_files[i], pdev, &client)
                || client.id != g->own[k].id || fled_gpu_i_strcmp(pdev, g->pdev) != 0)
                continue;
            if (client.ns > now)
                now = client.ns;
        }
        if (now > g->own[k].ns) {
            total += now - g->own[k].ns;
            g->own[k].ns = now;
        }
    }
    return total;
}

static inline int fled_gpu_i_read_busy(const fled_gpu *g, double *busy)
{
    char text[16];
    const char *p = text;
    if (fled_gpu_i_slurp(g->busy_path, text, sizeof text) <= 0)
        return 0;
    while (*p == ' ')
        p++;
    if (*p < '0' || *p > '9')
        return 0;
    *busy = (double)fled_gpu_i_number(p);
    return 1;
}

/* Finish: each other client's growth since the start, summed per process.
   A client is matched by its id alone: a client handed to another
   process keeps its id. */
static inline void fled_gpu_i_grow(fled_gpu *g, void *ctx, long pid, const char *fdinfo,
                                   const char *pdev, const fled_gpu_client *client)
{
    fled_gpu_i_tally *t = (fled_gpu_i_tally *)ctx;
    long long before = 0;
    int i, known = 0;
    (void)fdinfo;
    if (fled_gpu_i_strcmp(pdev, g->pdev) != 0 || fled_gpu_i_is_own(g, client->id)
        || t->seen_count >= FLED_GPU_CLIENT_MAX)
        return;
    for (i = 0; i < t->seen_count; i++)
        if (t->seen[i] == client->id)
            return;
    t->seen[t->seen_count++] = client->id;
    for (i = 0; i < g->others_at_start_count; i++)
        if (g->others_at_start[i].id == client->id) {
            before = g->others_at_start[i].ns;
            known = 1;
        }
    if (!known && g->others_at_start_full)
        return; /* past the capacity at the start: its time then is unknown */
    if (client->ns <= before)
        return;
    for (i = 0; i < t->count; i++)
        if (t->pid[i] == pid) {
            t->grew[i] += client->ns - before;
            return;
        }
    if (t->count < FLED_GPU_CLIENT_MAX) {
        t->pid[t->count] = pid;
        t->grew[t->count] = client->ns - before;
        t->count++;
    }
}

/* pid's name from /proc/PID/comm into name, cut to cap - 1 bytes; its
   length, 0 when there is none. Writes name only when the length is not 0. */
static inline size_t fled_gpu_i_name(long pid, char *name, size_t cap)
{
    char path[FLED_GPU_PATH_MAX], num[24], text[64];
    size_t len = 0;
    long n;
    fled_gpu_i_decimal(num, pid);
    if (!fled_gpu_i_join(path, FLED_GPU_PROC "/", num, "/comm") || (n = fled_gpu_i_slurp(path, text, sizeof text)) <= 0)
        return 0;
    while (len < (size_t)n && text[len] != '\n' && len + 1 < cap)
        len++;
    if (len > 0) {
        size_t i;
        for (i = 0; i < len; i++)
            name[i] = text[i];
        name[len] = '\0';
    }
    return len;
}

#endif /* FLED_GPU_LIVE */

static inline int fled_gpu_start(fled_gpu *g, long long now_ns, long own_root)
{
    if (g == NULL)
        return 0;
    g->live = 0;
    g->pdev[0] = '\0';
    g->own_file_count = 0;
    g->own_count = 0;
    g->others_at_start_count = 0;
    g->others_at_start_full = 0;
    g->busy_sum = 0;
    g->busy_reads = 0;
    g->peak = 0;
    g->have_peak = 0;
    g->window_start = now_ns;
    g->last_read = now_ns - FLED_GPU_READ_NS;
#if FLED_GPU_LIVE
    {
        double busy;
        g->own_root = own_root != 0 ? own_root : (long)getpid();
        fled_gpu_i_scan(g, NULL, fled_gpu_i_find_own);
        fled_gpu_i_pick_device(g);
        if (g->own_count == 0
            || !fled_gpu_i_join(g->busy_path, FLED_GPU_SYS "/bus/pci/devices/", g->pdev, "/gpu_busy_percent")
            || !fled_gpu_i_read_busy(g, &busy))
            return 0;
        fled_gpu_i_scan(g, NULL, fled_gpu_i_remember);
        g->live = 1;
        return 1;
    }
#else
    (void)own_root;
    return 0;
#endif
}

/* The cheap call: at most one busy read in FLED_GPU_READ_NS. Returns 1
   when the window is due to close, which fled_gpu_close does. */
static inline int fled_gpu_tick(fled_gpu *g, long long now_ns)
{
#if FLED_GPU_LIVE
    double busy;
    if (g == NULL || !g->live)
        return 0;
    if (now_ns - g->last_read >= FLED_GPU_READ_NS) {
        g->last_read = now_ns;
        if (fled_gpu_i_read_busy(g, &busy)) {
            g->busy_sum += busy;
            g->busy_reads++;
        }
    }
    return g->busy_reads > 0 && now_ns - g->window_start >= FLED_GPU_WINDOW_NS;
#else
    (void)g;
    (void)now_ns;
    return 0;
#endif
}

/* The costly call: reads the run's own clients and closes a window that
   is due; otherwise does nothing. Up to about 2 ms, so the engine
   chooses where it runs: a thread of its own, or outside timed work. */
static inline void fled_gpu_close(fled_gpu *g, long long now_ns)
{
#if FLED_GPU_LIVE
    double share, other;
    if (g == NULL || !g->live || g->busy_reads == 0 || now_ns - g->window_start < FLED_GPU_WINDOW_NS)
        return;
    share = (double)fled_gpu_i_own_growth(g) * 100.0 / (double)(now_ns - g->window_start);
    other = g->busy_sum / g->busy_reads - share;
    if (other < 0)
        other = 0;
    if (other > 100)
        other = 100;
    if (!g->have_peak || other > g->peak)
        g->peak = other;
    g->have_peak = 1;
    g->window_start = now_ns;
    g->busy_sum = 0;
    g->busy_reads = 0;
#else
    (void)g;
    (void)now_ns;
#endif
}

static inline int fled_gpu_finish(fled_gpu *g, long long now_ns, double *peak_pct,
                                  char *busiest, size_t busiest_cap, double *busiest_ms)
{
    int bits = 0;
#if FLED_GPU_LIVE
    (void)now_ns; /* the window still open is dropped */
    if (g == NULL || !g->live)
        return 0;
    if (g->have_peak && peak_pct != NULL) {
        *peak_pct = g->peak;
        bits |= FLED_GPU_PEAK;
    }
    if (busiest != NULL && busiest_cap > 1 && busiest_ms != NULL) {
        fled_gpu_i_tally *t = &g->tally;
        int i, top = -1;
        t->count = 0;
        t->seen_count = 0;
        fled_gpu_i_scan(g, t, fled_gpu_i_grow);
        for (i = 0; i < t->count; i++)
            if (top < 0 || t->grew[i] > t->grew[top])
                top = i;
        if (top >= 0 && fled_gpu_i_name(t->pid[top], busiest, busiest_cap) > 0) {
            *busiest_ms = (double)t->grew[top] / 1e6;
            bits |= FLED_GPU_BUSIEST;
        }
    }
    g->live = 0;
#else
    (void)g;
    (void)now_ns;
    (void)peak_pct;
    (void)busiest;
    (void)busiest_cap;
    (void)busiest_ms;
#endif
    return bits;
}

#ifdef __cplusplus
}
#endif

#endif /* FRAMELEDGER_GPU_H */
