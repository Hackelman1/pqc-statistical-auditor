[Español](../es/methodology.md) | **English**

# PQC Statistical Audit Methodology (v2.1.0)

**Project:** `pqc-statistical-auditor`  
**Author:** Hackelman  
**Version:** 2.1.0  
**Scope:** ML-KEM (FIPS 203), ML-DSA (FIPS 204), LWE / Ring-LWE / Module-LWE  

---

## 1. Scope and Methodological Philosophy

The `pqc-statistical-auditor` framework implements a unified suite for the empirical and theoretical evaluation of noise uniformization and absence of secret mutual information leakage in lattice-based schemes (LWE, M-LWE) and real implementation-level transformations in **ML-KEM (FIPS 203)** and **ML-DSA (FIPS 204)**.

---

## 2. Core Statistical Guarantees

### 2.1 Fixed-Bin Discretization ($B = 256$)
To audit large discrete state spaces (e.g., $|R_0| \in [190465, 523777]$ in ML-DSA decomposition), wide-range outputs (`Decompose` and `Power2Round`) are discretized into $B = 256$ fixed-width bins.
- For $N = 500,000$ samples, the joint contingency space satisfies $K_{XY} = |S| \times B \le 2,304$ cells.
- Guaranteed sample density: $N / K_{XY} \ge 217.0$ samples per cell ($N \gg K_{XY}$).

### 2.2 Analytical Miller-Madow Bias Correction in BITS
Raw plug-in mutual information $I_{\text{plugin}}$ is bias-corrected using the exact formula expressed in **bits** with an explicit natural logarithm:

$$\text{Bias}_{\text{MM}} = \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$

$$I_{\text{MM\_raw}} = I_{\text{plugin}}(S; Y) - \text{Bias}_{\text{MM}}$$

### 2.3 Permutation Testing with Add-One Smoothing
- **Permutations:** $P = 500$ stochastic iterations with deterministic `seed = 42`.
- **Signed Null Distribution:** Null values $I_{\text{null\_raw}} = I_{\text{null\_plugin}} - \text{Bias}_{\text{MM}}$ retain their real sign without premature Jensen-bias truncation (`max(0, ...)`).
- **Add-One Empirical $p$-value (Phipson & Smyth, 2010):**

$$p = \frac{1 + \sum_{i=1}^P \mathbb{I}\left(I_{\text{null\_raw}}^{(i)} \ge I_{\text{MM\_raw}}\right)}{P + 1}$$

### 2.4 Sweep Aggregation via Internal Bonferroni
For experiments involving parameter sweeps ($K_m$ subconfigurations, e.g., dimensions $n \in [1..32]$ or sample scaling $N \in [10^3..10^6]$), the sweep $p$-value is consolidated via conservative internal Bonferroni correction:

$$\tilde{p}_m = \min\left(K_m \cdot \min_{k \in \{1 \dots K_m\}} p_{m, k}, \; 1.0\right)$$

This guarantees $P(\tilde{p}_m \le t) \le t$ under $\mathbb{H}_0$, preserving the stochastic validity required for downstream FDR adjustment.

### 2.5 Hypothesis Family Separation
Statistical tests are strictly partitioned into two independent families:
1. **Information Leakage Family ($\mathbb{H}_0^{\text{leakage}}$):** Evaluated via permutation tests of mutual information ($I_{\text{net}} = 0$).
2. **Marginal Uniformity Family ($\mathbb{H}_0^{\text{uniformity}}$):** Evaluated via Chi-Square ($\chi^2$) goodness-of-fit tests.

### 2.6 Global FDR Control via Benjamini-Hochberg ($M = 23$)
- `scipy.stats.false_discovery_control` is applied exclusively over the $M = 23$ tests in the information-leakage family.
- **Convergence to FWER:** Under the global null hypothesis ($\mathbb{H}_0^{\text{global}}$: complete absence of leakage across all transformations), the False Discovery Rate collapses exactly to the Family-Wise Error Rate ($\text{FDR} = \text{FWER} = \mathbb{P}(V \ge 1)$).
- Acceptance criterion: an experiment is declared **PASS** if its adjusted $q$-value satisfies $q > 0.05$.
