#ifndef PQC_OPS_H
#define PQC_OPS_H

#include <stdint.h>

#define KYBER_Q 3329
#define MLDSA_Q 8380417
#define MLDSA_GAMMA2_44 95232
#define MLDSA_GAMMA2_65 261888

uint16_t kyber_compress_ct(uint16_t x, int d);
uint16_t kyber_compress_vuln(uint16_t x, int d);

void mldsa_decompose_ct(int32_t r, int32_t gamma2, int32_t *r1_out, int32_t *r0_out);
void mldsa_decompose_vuln(int32_t r, int32_t gamma2, int32_t *r1_out, int32_t *r0_out);

#endif /* PQC_OPS_H */
