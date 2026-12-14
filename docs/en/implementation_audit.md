[Español](../es/implementation_audit.md) | **English**

# Implementation-Level Transformation Audit (v2.1.0)

**Project:** `pqc-statistical-auditor`  
**Author:** Hackelman  
**Version:** 2.1.0  

---

## 1. Audit Purpose

The implementation-level transformation auditor (in `schemes/module_lwe/kyber_transform_audit.py` and `transformations/dsa/audit_dsa.py`) empirically evaluates whether implementation operators used in **ML-KEM (FIPS 203)** and **ML-DSA (FIPS 204)** introduce:
1. **Loss of uniformity** in encrypted, compressed, or decomposed coefficients.
2. **Statistical bias** measurable via $\chi^2$ goodness-of-fit tests and KL divergence.
3. **Structural artifacts in byte packing** (`coefficient_pack`).
4. **Mutual information leakage** $I(S; \text{Output})$ toward a statistical adversary.
5. **Observed Bayesian advantage** over random guessing.

---

## 2. Audit Methods

### 2.1 `audit_compression_bias(d, trials)`
Evaluates the distribution of compressed coefficients in $\mathbb{Z}_{2^d}$, measuring whether resolution reduction deviates from the theoretical maximum entropy of $d$ bits.

### 2.2 `audit_rounding_bias(d, trials)`
Measures the distribution of rounding noise $\Delta = x' - x$, verifying whether the error is zero-centered and independent of the secret vector $S$.

### 2.3 `audit_modular_reduction(trials, reduction_type)`
Compares exact modular reduction against simulated biased reductions, detecting histogram asymmetries via $\chi^2$ goodness-of-fit tests.

### 2.4 `audit_pack_unpack_leakage(d, trials)`
Analyzes the packed byte stream produced when encoding $d$-bit coefficients into 8-bit arrays, evaluating byte entropy $H_{\text{byte}} \le 8.0$ bits.

### 2.5 `audit_dsa_decompose(...)`, `audit_dsa_power2round(...)`, `audit_dsa_make_hint(...)`
Verifies the absence of mutual information leakage in ML-DSA (FIPS 204) signature and public-key residues using $B = 256$ fixed bins, permutation testing ($P = 500$, `seed=42`), and Add-One smoothing.

---

## 3. Risk Criteria and Interpretation

- **No Leakage (PASS)**: BH-FDR adjusted $q$-value $q > 0.05$.
- **Bias / Leakage Alert (WARNING)**: BH-FDR adjusted $q$-value $q \le 0.05$.

---

## 4. Technical Caveats and Audit Considerations

1. **Unbiased Estimation of Mutual Information $I(S; \text{Output})$**:
   - Because discrete plug-in estimators exhibit a positive finite-sample bias $\mathcal{O}(1/N)$, the auditor applies the **Miller-Madow correction in bits**:
     $$\text{Bias}_{\text{MM}} = \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$
   - This prevents mistaking finite-sample statistical noise for genuine secret leakage.

2. **High-Performance Implementations (AVX2 / Non-Constant-Time C)**:
   - In real-world implementations (e.g., optimized C/AVX2 libraries), inaccurate modular reductions (truncated Barrett/Montgomery) or bit-manipulation bugs in `coefficient_pack` can reintroduce frequency asymmetries. The `reduction_type="biased"` mode explicitly audits these scenarios.

3. **Full-Entropy Input Assumption**:
   - Uniformity guarantees and zero mutual information assume that the public matrix $A$ and secrets are sampled from a cryptographically secure pseudorandom number generator (CSPRNG). RNG entropy degradation invalidates uniformization assumptions.
