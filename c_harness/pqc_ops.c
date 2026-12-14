#include "pqc_ops.h"

static inline uint32_t reduce_mod_kyber_ct(uint16_t x) {
    uint64_t q_est = ((uint64_t)x * 20159ULL) >> 26;
    int32_t rem = (int32_t)x - (int32_t)(q_est * (uint64_t)KYBER_Q);
    uint32_t ge_q = (uint32_t)(3328 - rem) >> 31;
    return (uint32_t)(rem - (int32_t)(ge_q * (uint32_t)KYBER_Q));
}

static inline int32_t reduce_mod_mldsa_ct(int32_t r) {
    /* Desplazamiento positivo exacto: 257 * 8380417 = 2153767169 > |INT32_MIN| */
    uint64_t u = (uint64_t)((int64_t)r + 2153767169LL);
    uint64_t q_est = (u * 2149582593ULL) >> 54;
    int64_t rem = (int64_t)(u - q_est * (uint64_t)MLDSA_Q);
    uint64_t ge_q = (uint64_t)((int64_t)(MLDSA_Q - 1) - rem) >> 63;
    return (int32_t)(rem - (int64_t)(ge_q * (uint64_t)MLDSA_Q));
}

uint16_t kyber_compress_ct(uint16_t x, int d) {
    uint32_t x_mod = reduce_mod_kyber_ct(x);
    uint64_t num = ((uint64_t)x_mod << (unsigned int)(d + 1)) + (uint64_t)KYBER_Q;
    /* M_kem = floor(2^38 / (2 * 3329)) + 1 = 41285358 */
    uint64_t q_comp = (num * 41285358ULL) >> 38;
    uint64_t mask = (1ULL << (unsigned int)d) - 1ULL;
    return (uint16_t)(q_comp & mask);
}

uint16_t kyber_compress_vuln(uint16_t x, int d) {
    uint32_t x_mod = (uint32_t)x;
    while (x_mod >= (uint32_t)KYBER_Q) {
        x_mod -= (uint32_t)KYBER_Q;
    }
    uint32_t num = (x_mod << (unsigned int)(d + 1)) + (uint32_t)KYBER_Q;
    uint32_t denom = 2U * (uint32_t)KYBER_Q;
    if (num < denom) {
        return 0;
    }

    int max_bit = 0;
    while (((uint64_t)denom << (unsigned int)(max_bit + 1)) <= (uint64_t)num) {
        max_bit++;
    }

    uint32_t quot = 0;
    uint32_t rem = num;
    for (int b = max_bit; b >= 0; --b) {
        uint32_t sub = denom << (unsigned int)b;
        if (rem >= sub) {
            rem -= sub;
            quot |= (1U << (unsigned int)b);
        }
    }
    uint32_t mask = (1U << (unsigned int)d) - 1U;
    return (uint16_t)(quot & mask);
}

void mldsa_decompose_ct(int32_t r, int32_t gamma2, int32_t *r1_out, int32_t *r0_out) {
    int32_t r_plus = reduce_mod_mldsa_ct(r);

    /* Selección sin ramas del multiplicador Barrett para gamma2 in {95232, 261888} */
    int32_t diff_g = gamma2 - MLDSA_GAMMA2_44;
    uint32_t is_44 = 1U - (((uint32_t)diff_g | (0U - (uint32_t)diff_g)) >> 31);
    uint64_t mask_44 = 0ULL - (uint64_t)is_44;
    uint64_t mult = (1477838210ULL & mask_44) | (537395713ULL & ~mask_44);

    int32_t two_g = gamma2 * 2;
    int32_t quot = (int32_t)(((uint64_t)r_plus * mult) >> 48);
    int32_t r0 = r_plus - quot * two_g;

    uint32_t gt = (uint32_t)(gamma2 - r0) >> 31;
    int32_t r0_c = r0 - (int32_t)(gt * (uint32_t)two_g);
    int32_t r1_raw = quot + (int32_t)gt;

    int32_t wrap_diff = (r_plus - r0_c) - (MLDSA_Q - 1);
    uint32_t is_wrap = 1U - (((uint32_t)wrap_diff | (0U - (uint32_t)wrap_diff)) >> 31);
    uint32_t keep_mask = ~(0U - is_wrap);

    *r1_out = (int32_t)((uint32_t)r1_raw & keep_mask);
    *r0_out = r0_c - (int32_t)is_wrap;
}

void mldsa_decompose_vuln(int32_t r, int32_t gamma2, int32_t *r1_out, int32_t *r0_out) {
    int64_t r_mod = (int64_t)r;
    while (r_mod < 0) {
        r_mod += (int64_t)MLDSA_Q;
    }
    while (r_mod >= (int64_t)MLDSA_Q) {
        r_mod -= (int64_t)MLDSA_Q;
    }

    int32_t r_plus = (int32_t)r_mod;
    int32_t two_g = 2 * gamma2;
    int32_t r1 = 0;
    int32_t rem = r_plus;

    while (rem >= two_g) {
        rem -= two_g;
        r1++;
    }

    int32_t r0 = rem;
    if (r0 > gamma2) {
        r0 -= two_g;
        r1++;
    }

    if ((r_plus - r0) == (MLDSA_Q - 1)) {
        *r1_out = 0;
        *r0_out = r0 - 1;
    } else {
        *r1_out = r1;
        *r0_out = r0;
    }
}
