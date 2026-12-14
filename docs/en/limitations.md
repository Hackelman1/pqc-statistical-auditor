[Español](../es/limitations.md) | **English**

# Explicit Limitations and Cryptographic Scope of the Framework (v2.1.0)

**Project:** `pqc-statistical-auditor`  
**Author:** Hackelman  
**Version:** 2.1.0  

---

## 1. Cryptographic Scope and Security of Practical Schemes

> [!CAUTION]
> **Not a Security Break**:
> The results of this study **do not constitute or imply a security break, key-recovery attack, or cryptographic vulnerability** in NIST-standardized post-quantum schemes such as **ML-KEM (FIPS 203)**, **ML-DSA (FIPS 204)**, or **Falcon**.

- **Internal Statistical Property**: The analyzed phenomenon describes how the probability distribution of observable noise transforms under explicit algebraic projections and implementation-level operators, confirming the absence of secret mutual information leakage.
- **Security Preservation**: The fact that observable effective noise $e_{\text{effective}} = (b_m - A_m s_m) \bmod m$ is **perfectly uniform** whenever $\gcd(q, m) = 1$ confirms that modular projection leaks no usable information about the reduced secret $s \bmod m$, preserving the hardness of the problem.

---

## 2. Limitations of Computational Evaluations

1. **Small Dimensions ($n \le 5$)**:
   - Ideal Bayesian attacker tests (MLE) and exact posterior Mutual Information estimates $I(S_m; B_m \mid A_m)$ rely on exhaustive enumeration over the $m^n$ key space.
   - For practical dimensions (e.g., Kyber-512/768/1024 with $n = 256$), exhaustive enumeration is computationally intractable ($6^{256} \approx 10^{199}$ candidates).

2. **Conditional Independence Criterion**:
   - The Conditional Contraction Theorem for circular convolution $P(e_{\text{effective}}) = P_e \circledast P_{-kq}$ requires $e \bmod m \perp\!\!\!\perp -k q \bmod m$, which for prime $q$ and $s \ne 0$ holds outside boundary probability $2\eta/q$ via exact uniformity of $A s \bmod q$.

3. **Internal Bonferroni Aggregation and Global BH-FDR Control ($M = 23$)**:
   - For parameter sweeps ($K$ subconfigurations), $p$-values are consolidated via internal Bonferroni ($\tilde{p}_m = \min(K_m \cdot p_{\min}, 1.0)$), ensuring $P(\tilde{p} \le t) \le t$ under $\mathbb{H}_0$.
   - Global BH-FDR control is applied over the $M = 23$ leakage hypothesis pool, collapsing to FWER under $\mathbb{H}_0^{\text{global}}$. The marginal uniformity family ($\chi^2$) is evaluated independently.

4. **Miller-Madow Bias Correction in BITS**:
   - Mutual information estimation $I(S; \text{Output})$ over $B = 256$ bins enforces sample density $N / K_{XY} \ge 217.0$ ($N = 500,000$) and applies exact bit-scale correction:
     $$\text{Bias}_{\text{MM}} = \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$

5. **Statistical Model, External Traces, TVLA Timing Channel, and Physical Scope**:
   - The framework supports **external trace ingestion** (`.json`, `.csv`, `.npz`, and FIPS 203 hex payloads via `src/trace_auditor.py`), **deterministic NIST FIPS 203 / FIPS 204 conformance validation** (`src/kat_validator.py`), **positive-control power calibration** (`src/positive_controls.py`), and **TVLA/*dudect* timing side-channel auditing** (`src/timing_auditor.py` + `c_harness/` comparing constant-time vs. vulnerable C99 code via `rdtscp`).
   - Nevertheless, timing analysis targets isolated arithmetic primitives (`Compress_d`, `Decompose`) in CPU cycles and does not cover physical power/EM side channels (SPA/DPA), physical fault injection, or full end-to-end auditing of complete KeyGen/Encaps/Decaps/Sign loops in third-party libraries.

---

## 3. Statement of Methodological Integrity

The exclusive purpose of this framework is to provide a **rigorous, reproducible characterization of the probabilistic physics of modular wrapping** in LWE projections alongside reproducible statistical audits (synthetic data, external traces, and TVLA execution timing) and arithmetic conformance for ML-KEM (FIPS 203) and ML-DSA (FIPS 204), stating with scientific honesty what its tests do and do not cover.
