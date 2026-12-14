#define _POSIX_C_SOURCE 199309L

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "pqc_ops.h"

static inline uint64_t xorshift64(uint64_t *state) {
    uint64_t x = *state;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    *state = x;
    return x * 0x2545F4914F6CDD1DULL;
}

static inline uint64_t read_timer_start(void) {
#if defined(__x86_64__) || defined(_M_X64)
    uint32_t lo, hi, aux;
    __asm__ __volatile__("lfence\n\trdtscp" : "=a"(lo), "=d"(hi), "=c"(aux) :: "memory");
    (void)aux;
    return ((uint64_t)hi << 32) | (uint64_t)lo;
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
#endif
}

static inline uint64_t read_timer_end(void) {
#if defined(__x86_64__) || defined(_M_X64)
    uint32_t lo, hi, aux;
    __asm__ __volatile__("rdtscp\n\tlfence" : "=a"(lo), "=d"(hi), "=c"(aux) :: "memory");
    (void)aux;
    return ((uint64_t)hi << 32) | (uint64_t)lo;
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
#endif
}

int main(int argc, char **argv) {
    if (argc < 6) {
        fprintf(
            stderr,
            "Uso: %s <kyber_compress|mldsa_decompose> <ct|vuln> <num_samples> <reps> <seed> [output_csv]\n",
            argv[0]
        );
        return 1;
    }

    const char *op = argv[1];
    const char *variant = argv[2];
    int num_samples = atoi(argv[3]);
    int reps = atoi(argv[4]);
    uint64_t seed = (uint64_t)strtoull(argv[5], NULL, 10);
    if (seed == 0) {
        seed = 42ULL;
    }
    if (num_samples <= 0 || reps <= 0) {
        fprintf(stderr, "num_samples y reps deben ser positivos.\n");
        return 1;
    }

    int is_kyber = (strcmp(op, "kyber_compress") == 0);
    int is_mldsa = (strcmp(op, "mldsa_decompose") == 0);
    if (!is_kyber && !is_mldsa) {
        fprintf(stderr, "Operación desconocida: %s\n", op);
        return 1;
    }

    int is_ct = (strcmp(variant, "ct") == 0);
    int is_vuln = (strcmp(variant, "vuln") == 0);
    if (!is_ct && !is_vuln) {
        fprintf(stderr, "Variante desconocida: %s\n", variant);
        return 1;
    }

    FILE *out = stdout;
    if (argc >= 7 && strcmp(argv[6], "-") != 0) {
        out = fopen(argv[6], "w");
        if (!out) {
            perror("fopen");
            return 1;
        }
    }

    uint16_t *buf_u16 = (uint16_t *)malloc((size_t)reps * sizeof(uint16_t));
    int32_t *buf_i32 = (int32_t *)malloc((size_t)reps * sizeof(int32_t));
    if (!buf_u16 || !buf_i32) {
        fprintf(stderr, "Error reservando memoria.\n");
        free(buf_u16);
        free(buf_i32);
        if (out != stdout) {
            fclose(out);
        }
        return 1;
    }

    volatile uint64_t sink = 0;

    /* Calentamiento de caché y predictores */
    for (int w = 0; w < 256; ++w) {
        if (is_kyber) {
            uint16_t val = (uint16_t)(w % KYBER_Q);
            sink += is_ct ? kyber_compress_ct(val, 10) : kyber_compress_vuln(val, 10);
        } else {
            int32_t r1 = 0, r0 = 0;
            int32_t val = (w * 7919) % MLDSA_Q;
            if (is_ct) {
                mldsa_decompose_ct(val, MLDSA_GAMMA2_44, &r1, &r0);
            } else {
                mldsa_decompose_vuln(val, MLDSA_GAMMA2_44, &r1, &r0);
            }
            sink += (uint64_t)(r1 ^ r0);
        }
    }

    fprintf(out, "class,timing_cycles\n");
    uint64_t rng_state = seed;

    for (int s = 0; s < num_samples; ++s) {
        int cls = (int)(xorshift64(&rng_state) & 1ULL);

        uint32_t mask1 = 0U - (uint32_t)cls;

        if (is_kyber) {
            uint16_t m16 = (uint16_t)mask1;
            for (int j = 0; j < reps; ++j) {
                uint16_t rnd_v = (uint16_t)(xorshift64(&rng_state) % (uint64_t)KYBER_Q);
                buf_u16[j] = (uint16_t)((rnd_v & m16) | (12U & (uint16_t)(~m16)));
            }
            uint64_t acc = 0;
            uint64_t t0 = read_timer_start();
            if (is_ct) {
                for (int j = 0; j < reps; ++j) {
                    acc += kyber_compress_ct(buf_u16[j], 10);
                }
            } else {
                for (int j = 0; j < reps; ++j) {
                    acc += kyber_compress_vuln(buf_u16[j], 10);
                }
            }
            uint64_t t1 = read_timer_end();
            sink ^= acc;
            fprintf(out, "%d,%llu\n", cls, (unsigned long long)(t1 - t0));
        } else {
            uint32_t m32 = mask1;
            for (int j = 0; j < reps; ++j) {
                uint32_t rnd_v = (uint32_t)(xorshift64(&rng_state) % (uint64_t)MLDSA_Q);
                buf_i32[j] = (int32_t)((rnd_v & m32) | (1234U & ~m32));
            }
            uint64_t acc = 0;
            uint64_t t0 = read_timer_start();
            if (is_ct) {
                for (int j = 0; j < reps; ++j) {
                    int32_t r1 = 0, r0 = 0;
                    mldsa_decompose_ct(buf_i32[j], MLDSA_GAMMA2_44, &r1, &r0);
                    acc += (uint64_t)(r1 ^ r0);
                }
            } else {
                for (int j = 0; j < reps; ++j) {
                    int32_t r1 = 0, r0 = 0;
                    mldsa_decompose_vuln(buf_i32[j], MLDSA_GAMMA2_44, &r1, &r0);
                    acc += (uint64_t)(r1 ^ r0);
                }
            }
            uint64_t t1 = read_timer_end();
            sink ^= acc;
            fprintf(out, "%d,%llu\n", cls, (unsigned long long)(t1 - t0));
        }
    }

    if (sink == 0xdeadbeefcafebabeULL) {
        fprintf(stderr, "sink=%llu\n", (unsigned long long)sink);
    }

    free(buf_u16);
    free(buf_i32);
    if (out != stdout) {
        fclose(out);
    }
    return 0;
}
