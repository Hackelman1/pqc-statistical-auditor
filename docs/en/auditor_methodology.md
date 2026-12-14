[Español](../es/auditor_methodology.md) | **English**

# Cryptographic Auditor Methodology (`auditor.py`) (v2.1.0)

**Project:** `pqc-statistical-auditor`  
**Author:** Hackelman  
**Version:** 2.1.0  

---

## Audit Workflow

The automated auditor `auditor.py` executes the following evaluation sequence on a lattice-based scheme:

1. **Scheme Instantiation**: Samples full instances $b = A s + e$ for ML-KEM (Kyber512, Kyber768, Kyber1024) and ML-DSA (FIPS 204) parameter sets.
2. **Projective / Arithmetic Transformation**: Reduces coefficients modulo $m$ or applies compression, decomposition, rounding, and hint-generation operators.
3. **Effective Noise or Output Extraction**: Computes $e_{\text{effective}} = (b_m - A_m s_m) \bmod m$ across all coefficients.
4. **Robust Statistical Metrics (v2.1.0)**:
   - Fixed-bin discretization ($B = 256$) guaranteeing $N \gg K_{XY}$.
   - Shannon entropy of the coefficients.
   - KL divergence with respect to the uniform distribution $U(\mathbb{Z}_m)$.
   - Miller-Madow bias-corrected mutual information in bits:
     $$\text{Bias}_{\text{MM}} = \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$
   - Permutation tests ($P = 500$, `seed=42`) with Phipson & Smyth (2010) Add-One smoothing.
   - Global Benjamini-Hochberg FDR control ($M = 23$) over the leakage family.
5. **Diagnostic Verdict**: Emits `PASS` ($q > 0.05$) or `WARNING` otherwise.
