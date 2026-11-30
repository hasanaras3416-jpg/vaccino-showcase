/* Minimal test harness (no external dependencies). */
#ifndef TEST_UTIL_H
#define TEST_UTIL_H
#include <stdio.h>
#include <stdlib.h>
#include <math.h>

static int t_fail __attribute__((unused)) = 0, t_pass __attribute__((unused)) = 0;
#define CHECK(cond, ...) do { if (cond) { t_pass++; } else { t_fail++; \
    printf("  FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)
#define SECTION(name) printf("== %s\n", name)
#define TEST_SUMMARY(name) (printf("%s: %d passed, %d failed\n", name, t_pass, t_fail), t_fail ? 1 : 0)

/* deterministic PRNG (xorshift32) so tests are reproducible */
static unsigned int t_rng = 0x12345678u;
static inline unsigned int trand(void) { t_rng ^= t_rng << 13; t_rng ^= t_rng >> 17; t_rng ^= t_rng << 5; return t_rng; }
static inline double tnoise(void) { return ((double)(trand() & 0xFFFF) / 65535.0) * 2.0 - 1.0; }
#endif
