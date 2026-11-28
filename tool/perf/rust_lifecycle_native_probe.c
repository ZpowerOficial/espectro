/* EP6c1: Linux/glibc native diagnostic for the existing Rust FFI ABI v2.
 * No Dart, no changes to the Rust library, no ranking in this experiment.
 * Build: cc -std=c11 -O2 -Wall -Wextra -Werror rust_lifecycle_native_probe.c -ldl -o rust_lifecycle_native_probe
 * Usage: rust_lifecycle_native_probe LIB EPACK DATA open-free|open-free-trim [cycles]
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <gnu/libc-version.h>
#include <inttypes.h>
#include <malloc.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

struct EngineHandle;
struct Api {
    uint32_t (*abi_version)(void);
    uint64_t (*live_handles)(void);
    uint64_t (*total_opened)(void);
    uint64_t (*total_freed)(void);
    const char *(*last_error)(void);
    struct EngineHandle *(*open_engine)(const char *, const char *);
    size_t (*subject_count)(const struct EngineHandle *);
    void (*free_engine)(struct EngineHandle *);
};

struct Sample {
    uint64_t vmrss;
    uint64_t rss_anon;
    uint64_t smaps_rss;
    uint64_t smaps_anon;
    uint64_t private_dirty;
    struct mallinfo2 heap;
};

static void fail(const char *message) {
    fprintf(stderr, "EP6C1 NATIVE FAIL: %s\n", message);
    exit(EXIT_FAILURE);
}

/* POSIX dlsym supports function pointers. Copy their representation to avoid
 * direct object-to-function pointer casts and keep the declared ABI types. */
#define LOAD(member, name) do {                                         \
    dlerror();                                                          \
    void *address = dlsym(library, name);                                \
    const char *error = dlerror();                                      \
    if (error || !address) fail(error ? error : name);                  \
    _Static_assert(sizeof(api.member) == sizeof(address),               \
                   "unsupported function pointer representation");      \
    memcpy(&api.member, &address, sizeof(api.member));                   \
} while (0)

/* Read procfs using a fixed stack buffer, without getline or heap storage. */
static void read_proc(const char *path, char *buffer, size_t capacity) {
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) { perror(path); fail("cannot open procfs memory data"); }
    size_t used = 0;
    for (;;) {
        if (used == capacity - 1) {
            close(fd);
            fail("procfs memory data exceeded fixed buffer");
        }
        ssize_t n = read(fd, buffer + used, capacity - used - 1);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) { perror(path); close(fd); fail("procfs read failed"); }
        if (n == 0) break;
        used += (size_t)n;
    }
    close(fd);
    buffer[used] = '\0';
}

static uint64_t field_bytes(const char *buffer, const char *key) {
    const size_t len = strlen(key);
    for (const char *p = buffer; *p;) {
        if (strncmp(p, key, len) == 0) {
            char *end = NULL;
            errno = 0;
            unsigned long long value = strtoull(p + len, &end, 10);
            if (errno || end == p + len || value > UINT64_MAX / 1024)
                fail("invalid procfs memory number");
            while (*end == ' ' || *end == '\t') ++end;
            if (strncmp(end, "kB", 2) != 0)
                fail("unexpected procfs memory unit");
            return (uint64_t)value * 1024;
        }
        const char *next = strchr(p, '\n');
        if (!next) break;
        p = next + 1;
    }
    fprintf(stderr, "missing procfs field: %s\n", key);
    fail("required memory field is unavailable");
    return 0;
}

static struct Sample sample_memory(void) {
    char buffer[16384];
    struct Sample s = {0};
    s.heap = mallinfo2();
    read_proc("/proc/self/status", buffer, sizeof(buffer));
    s.vmrss = field_bytes(buffer, "VmRSS:");
    s.rss_anon = field_bytes(buffer, "RssAnon:");
    read_proc("/proc/self/smaps_rollup", buffer, sizeof(buffer));
    s.smaps_rss = field_bytes(buffer, "Rss:");
    s.smaps_anon = field_bytes(buffer, "Anonymous:");
    s.private_dirty = field_bytes(buffer, "Private_Dirty:");
    return s;
}

static void print_sample(const char *mode, const char *phase, unsigned cycle,
                         const struct Sample *s, uint64_t live,
                         unsigned trim_returns) {
    printf("EP6C1 NATIVE SAMPLE {\"mode\":\"%s\",\"phase\":\"%s\","
           "\"cycle\":%u,\"live_handles\":%" PRIu64 ","
           "\"vmrss_bytes\":%" PRIu64 ",\"rss_anon_bytes\":%" PRIu64 ","
           "\"smaps_rss_bytes\":%" PRIu64 ",\"smaps_anon_bytes\":%" PRIu64 ","
           "\"private_dirty_bytes\":%" PRIu64 ","
           "\"glibc_uordblks_bytes\":%zu,\"glibc_hblkhd_bytes\":%zu,"
           "\"glibc_arena_bytes\":%zu,\"glibc_fordblks_bytes\":%zu,"
           "\"malloc_trim_nonzero_returns\":%u}\n",
           mode, phase, cycle, live, s->vmrss, s->rss_anon, s->smaps_rss,
           s->smaps_anon, s->private_dirty, s->heap.uordblks, s->heap.hblkhd,
           s->heap.arena, s->heap.fordblks, trim_returns);
}

static double monotonic_ms(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) != 0) fail("clock_gettime failed");
    return (double)t.tv_sec * 1000.0 + (double)t.tv_nsec / 1000000.0;
}

static bool should_sample(unsigned cycle, unsigned cycles) {
    return cycle == 1 || cycle == cycles ||
           (cycle <= 100 && cycle % 10 == 0) || cycle % 100 == 0;
}

int main(int argc, char **argv) {
    if (argc != 5 && argc != 6) {
        fprintf(stderr, "usage: %s LIB EPACK DATA open-free|open-free-trim [cycles]\n", argv[0]);
        return EXIT_FAILURE;
    }
    const char *mode = argv[4];
    const bool trim = strcmp(mode, "open-free-trim") == 0;
    if (!trim && strcmp(mode, "open-free") != 0) fail("invalid mode");
    unsigned cycles = 100;
    if (argc == 6) {
        char *end = NULL;
        errno = 0;
        unsigned long n = strtoul(argv[5], &end, 10);
        if (errno || end == argv[5] || *end || n < 1 || n > 10000)
            fail("cycles must be between 1 and 10000");
        cycles = (unsigned)n;
    }
    /* Avoid buffering sample output or allocating a growing sample array. */
    if (setvbuf(stdout, NULL, _IONBF, 0) != 0) fail("setvbuf failed");
    void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!library) fail(dlerror());
    struct Api api = {0};
    LOAD(abi_version, "espectro_engine_abi_version");
    LOAD(live_handles, "espectro_engine_live_handles");
    LOAD(total_opened, "espectro_engine_total_handles_opened");
    LOAD(total_freed, "espectro_engine_total_handles_freed");
    LOAD(last_error, "espectro_engine_last_error");
    LOAD(open_engine, "espectro_engine_open");
    LOAD(subject_count, "espectro_engine_subject_count");
    LOAD(free_engine, "espectro_engine_free");
    const uint32_t abi = api.abi_version();
    if (abi != 2) fail("expected ABI v2");
    const uint64_t live_before = api.live_handles();
    const uint64_t opened_before = api.total_opened();
    const uint64_t freed_before = api.total_freed();
    if (live_before != 0) fail("fresh process has nonzero handles");
    printf("EP6C1 NATIVE START {\"mode\":\"%s\",\"cycles\":%u,"
           "\"abi_version\":%" PRIu32 ",\"glibc_version\":\"%s\"}\n",
           mode, cycles, abi, gnu_get_libc_version());

    const struct Sample before = sample_memory();
    print_sample(mode, "baseline", 0, &before, live_before, 0);
    unsigned trim_returns = 0;
    struct Sample after = before;
    const double started = monotonic_ms();
    for (unsigned cycle = 1; cycle <= cycles; ++cycle) {
        /* argv strings are NUL-terminated, immutable, and alive throughout. */
        struct EngineHandle *handle = api.open_engine(argv[2], argv[3]);
        if (!handle) {
            const char *error = api.last_error();
            fprintf(stderr, "open failed at cycle %u: %s\n", cycle,
                    error ? error : "no error string");
            fail("engine open failed");
        }
        const uint64_t live_during = api.live_handles();
        const size_t subjects = api.subject_count(handle);
        api.free_engine(handle);
        if (live_during != live_before + 1) fail("live counter did not increment");
        if (subjects != 2906) fail("unexpected subject count");
        if (trim && malloc_trim(0) != 0) ++trim_returns;
        const uint64_t live = api.live_handles();
        if (live != live_before) fail("handle leak after free");
        if (should_sample(cycle, cycles)) {
            after = sample_memory();
            print_sample(mode, "after_free", cycle, &after, live, trim_returns);
        }
    }
    const double elapsed = monotonic_ms() - started;
    const uint64_t opened_delta = api.total_opened() - opened_before;
    const uint64_t freed_delta = api.total_freed() - freed_before;
    const uint64_t live_after = api.live_handles();
    if (opened_delta != cycles || freed_delta != cycles || live_after != live_before)
        fail("final handle counter mismatch");

    /* Separate diagnostic after the last sample, not part of the timed loop.
     * In open-free mode, there was no explicit trim during the loop. */
    const int postrun_trim = malloc_trim(0);
    const struct Sample post = sample_memory();
    print_sample(mode, "postrun_trim", cycles, &post, live_after, trim_returns);
    printf("EP6C1 NATIVE RESULT {\"mode\":\"%s\",\"abi_version\":%" PRIu32 ","
           "\"cycles\":%u,\"subjects\":2906,\"rank_calls\":0,"
           "\"live_handles_before\":%" PRIu64 ",\"live_handles_after\":%" PRIu64 ","
           "\"handles_opened_delta\":%" PRIu64 ",\"handles_freed_delta\":%" PRIu64 ","
           "\"malloc_trim_nonzero_returns\":%u,\"postrun_trim_return\":%d,"
           "\"rss_before_bytes\":%" PRIu64 ",\"rss_after_cycles_bytes\":%" PRIu64 ","
           "\"rss_after_postrun_trim_bytes\":%" PRIu64 ","
           "\"glibc_uordblks_before_bytes\":%zu,\"glibc_uordblks_after_bytes\":%zu,"
           "\"glibc_uordblks_after_postrun_trim_bytes\":%zu,\"elapsed_ms\":%.3f}\n",
           mode, abi, cycles, live_before, live_after, opened_delta, freed_delta,
           trim_returns, postrun_trim, before.smaps_rss, after.smaps_rss,
           post.smaps_rss, before.heap.uordblks, after.heap.uordblks,
           post.heap.uordblks, elapsed);
    /* Keep the DSO loaded through all measurements. Process teardown follows. */
    return EXIT_SUCCESS;
}
