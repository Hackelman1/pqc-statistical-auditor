[Español](../es/kyber_integration.md) | **English**

# Official ML-KEM / Kyber Integration (v2.1.0)

**Project:** `pqc-statistical-auditor`  
**Author:** Hackelman  
**Version:** 2.1.0  

---

| Variant | Modulus $q$ | Degree $N$ | Module Rank $k$ | Noise $\eta_1$ | Noise $\eta_2$ | Security Level (bits) |
|:-------:|:-----------:|:----------:|:---------------:|:--------------:|:--------------:|:---------------------:|
| **Kyber512** (ML-KEM-512) | 3329 | 256 | 2 | 3 | 2 | 512 |
| **Kyber768** (ML-KEM-768) | 3329 | 256 | 3 | 2 | 2 | 768 |
| **Kyber1024** (ML-KEM-1024) | 3329 | 256 | 4 | 2 | 2 | 1024 |

## Audit Results on Projected Coefficients mod 6

Given $q = 3329$ and $m = 6$, since $\gcd(3329, 6) = 1$:
- Empirical entropy across the $256 \cdot k$ coefficients of $e_{\text{effective}}$: $2.5849$ bits (Theoretical Maximum Entropy: $2.5850$ bits).
- KL divergence vs. Uniform $U(\mathbb{Z}_6)$: `0.000035` bits.
- Mutual Information $I(S_m; B_m \mid A_m)$: `0.000001` bits.

This numerically confirms that Kyber instances preserve statistical resistance under modular projections $R_q \to R_6$.
