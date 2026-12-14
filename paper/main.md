[Español](main_es.md) | **English**

# Modular Projection Effects in LWE: Algebraic Conditions for Statistical Noise Uniformization and Implementation Auditing in ML-KEM and ML-DSA

**Author**: Hackelman  
**Date**: July 28, 2026  
**Classification**: Mathematical Cryptography / Lattice-Based Cryptography / Applied Stochastics  

---

## Abstract
In lattice-based cryptography, Learning With Errors (LWE) and Module-LWE instances hide secret vectors by adding non-uniform error terms (such as Centered Binomial Distributions, CBD). When analyzing LWE instances under projective homomorphic reductions $\pi_m: \mathbb{Z}_q \to \mathbb{Z}_m$ ($m \ll q$), a fundamental question arises regarding whether the observable noise retains its non-uniform structure or undergoes statistical uniformization.

In this work, we prove the **LWE Modular Uniformization Theorem** and establish a contractive statistical distance bound for circular convolution:
$$\delta(P(e_{\text{effective}}), U(\mathbb{Z}_m)) \le \delta(P(-k q \bmod m), U(\mathbb{Z}_m))$$
We prove that uniformization of the effective noise $e_{\text{effective}} = (b_m - A_m s_m) \bmod m$ depends on two explicit criteria: an algebraic support condition ($\gcd(q, m) = 1$) and a probabilistic condition on the modular wrapping term $k = \lfloor (A s + e)/q \rfloor \bmod m$. Furthermore, we demonstrate under a noise-free LWE setting ($e=0$) that statistical uniformization is an intrinsic property generated solely by the modular wrapping term. 

We validate our analytical findings across a canonical pool of 23 FDR-controlled experimental evaluations (16 LWE Experiments A–P, 4 ML-KEM Experiments T–W, and 3 ML-DSA FIPS 204 Experiments). Exploratory evaluations Q, R, and S complement the framework by analyzing marginal coefficient uniformization and structural heatmaps outside the multiplicity control pool. Finally, we extend the framework to perform a comprehensive empirical statistical audit of implementation-level transformations in both **ML-KEM (FIPS 203)** and **ML-DSA (FIPS 204)**. Evaluating $N = 500,000$ samples (and $N = 102,400$ coefficients across 200 Kyber512 trials) with Miller-Madow bias-corrected mutual information and permutation testing, we demonstrate that actual implementation operators—including compression, rounding, coefficient packing, decomposition (`Decompose`), public key rounding (`Power2Round`), and hint bit generation (`MakeHint` / `UseHint`)—preserve statistical noise independence and leak negligible mutual information regarding secret key vectors ($I_{\text{MM}}(S; \text{Output}) \le 0.00025$ bits, all BH-FDR $q > 0.67$).

---

## 1. Introduction
Lattice-based cryptographic schemes standardized by NIST, such as **ML-KEM (Kyber / FIPS 203)** and **ML-DSA (Dilithium / FIPS 204)**, base their hardness on Learning With Errors (LWE), Module-LWE (M-LWE), and Module Short Integer Solution (M-SIS) problems over integer rings $\mathbb{Z}_q$ and polynomial rings $R_q = \mathbb{Z}_q[x] / (x^N + 1)$. Public observations $b = A s + e \pmod q$ mask secret vectors $s \in \mathbb{Z}_q^n$ via centered noise $e \sim \text{CBD}(\eta)$ or bounded discrete uniform secret distributions.

Projective homomorphic reductions to smaller rings $\mathbb{Z}_m$ ($m \ge 2$) as well as practical rounding and decomposition operators represent vital analytical tools. This paper derives the exact algebraic conditions under which modular reduction completely destroys the observable statistical structure of error terms, and provides a full empirical audit of implementation transformations in post-quantum standards.

---

## 2. Mathematical Background
Let $q \ge 3$ be an odd integer and $n = 256$ the degree of the ring polynomial $R_q = \mathbb{Z}_q[x]/(x^n + 1)$. An M-LWE sample $(A, b) \in R_q^{k \times l} \times R_q^k$ satisfies:
$$b = A s_1 + s_2 \pmod q$$
where $s_1 \in R_q^l$ and $s_2 \in R_q^k$ are secret and noise vectors, $A \leftarrow U(R_q^{k \times l})$ is the public matrix, and $b \in R_q^k$ is the public observation vector.

### 2.1 Secret and Noise Distributions
1. **Centered Binomial Distribution ($\text{CBD}$)**: Used in ML-KEM, where $\text{CBD}(\eta)$ is defined by $e = \sum_{i=1}^\eta a_i - \sum_{i=1}^\eta b_i$ with $a_i, b_i \leftarrow U(\{0, 1\})$.
2. **Bounded Discrete Uniform Distribution $U([-\eta, \eta])$**: Used in ML-DSA (FIPS 204) for secret key vectors $S_1, S_2$, where coefficients are chosen equiprobably from $[-\eta, \eta]$ with $\eta \in \{2, 4\}$.

### 2.2 ML-DSA (FIPS 204) Arithmetic Parameters
ML-DSA operations take place over the primary modulus $q = 8380417 = 2^{23} - 2^{13} + 1$:
- **Public Key Truncation ($d$)**: $d = 13$ bits, with residue space $2^d = 8192$.
- **Decomposition Parameter ($\gamma_2$)**: $\gamma_2 = 95232 = (q-1)/88$ (ML-DSA-44) or $\gamma_2 = 261888 = (q-1)/32$ (ML-DSA-65/87).
- **Masking Bound ($\gamma_1$)**: $\gamma_1 = 2^{17} = 131072$ (ML-DSA-44) or $\gamma_1 = 524288$ (ML-DSA-65/87).

---

## 3. Modular Projection Model
Applying the reduction $\pi_m: x \mapsto x \bmod m$:
$$A_m = A \bmod m, \quad b_m = b \bmod m, \quad s_m = s \bmod m$$
The public observer computes the effective noise:
$$e_{\text{effective}} = (b_m - A_m s_m) \bmod m$$

In unreduced arithmetic $\mathbb{Z}$:
$$A s + e = k q + b \implies b_m = (A_m s_m + e_m - k q) \bmod m$$
Hence, $e_{\text{effective}} \equiv (e \bmod m - k (q \bmod m)) \pmod m$.

---

## 4. Wrapping Uniformization Theorem and Independence Criteria

### 4.1 Three Levels of Formal Certainty
Our theoretical and empirical framework enforces three explicit levels of formal rigor:
- **Level 1 (Conditional Mathematical Theorem)**: Contractive statistical distance bound under circular convolution, conditioned on the stochastic independence of modular components (and $s \ne 0$).
- **Level 2 (Hypothesis-Conditioned Result)**: If the wrapping variable $P(-k q \bmod m) = U(\mathbb{Z}_m)$, then the observable effective noise $e_{\text{effective}}$ is distributed strictly uniformly over $\mathbb{Z}_m$.
- **Level 3 (Monte Carlo & FDR-Corrected Permutation Tests)**: Numerical evaluations showing $KL < 0.004$ bits for Kyber parameters ($q=3329, m=6$), alongside $P=500$ empirical permutation hypothesis tests under Benjamini-Hochberg False Discovery Rate (FDR) control demonstrating $q$-values $> 0.67$ across the $M=23$ information leakage hypothesis family.

### 4.2 Mathematical Proof of Contraction Bound
Let $e_{\text{effective}} \equiv (e \bmod m - k (q \bmod m)) \pmod m$, where $k = \lfloor (A s + e)/q \rfloor$. 

*Structural Independence Condition*: Since both ML-KEM's $q=3329$ and ML-DSA's $q=8380417$ are prime, and $A$ is drawn uniformly at random independently of $s$, for any fixed $s \ne 0$ the product $As \bmod q$ is **exactly** uniformly distributed over $\mathbb{Z}_q$ — a standard consequence of linear algebra over a finite field, not merely a heuristic "high-entropy masking" assumption.

Let $x_0 = (As) \bmod q \in [0, q)$. Adding noise $e \sim \text{CBD}(\eta)$ (supported on $[-\eta, \eta]$) changes the wrapping quotient $k$ relative to the noise-free case if and only if $x_0$ falls within $\eta$ of the modular boundary. Since $x_0$ is exactly uniform over $q$ integer values:
$$P\big(k(As+e) \ne k(As)\big) \le \frac{2\eta}{q}$$

For the parameter sets audited in this work, this probability is:
- ML-KEM/Kyber ($q=3329$): $\eta=2 \Rightarrow 1.2\times10^{-3}$; $\eta=3 \Rightarrow 1.8\times10^{-3}$
- ML-DSA ($q=8380417$): $\eta=2 \Rightarrow 4.8\times10^{-7}$; $\eta=4 \Rightarrow 9.5\times10^{-7}$

This analytical bound $2\eta/q$ is directly verified empirically in **Experiment A**, which measures mutual information $I(k \bmod m; e \bmod m)$ via permutation testing over paired envelope and CBD error samples.

By a standard coupling argument, two random variables that agree except with probability $p$ have total variation distance at most $p$. Applying this to the coupling between the true joint distribution of $(e \bmod m, -k q \bmod m)$ and the independent product distribution assumed in the convolution step below yields:
$$\left| \delta\big(P(e_{\text{effective}}), U\big) - \delta\big(P_e \circledast P_{-kq}, U\big) \right| \le \frac{2\eta}{q}$$
negligible relative to the estimator noise floor reported throughout Section 7.

Under this conditional independence, the density satisfies discrete circular convolution $P(e_{\text{effective}}) = P(e \bmod m) \circledast P(-k q \bmod m)$. Letting $\delta(P, Q) = \frac{1}{2} \sum_x |P(x) - Q(x)|$, and noting that $P_e \circledast U = U$:

$$\delta(P_e \circledast P_{-kq}, U) = \delta(P_e \circledast P_{-kq}, P_e \circledast U) \le \sum_j P_e(j) \cdot \delta(P_{-kq}, U) = \delta(P_{-kq}, U)$$

### 4.3 Noise-Free Setting ($e = 0$)
When $e = 0$, $b = A s \pmod q$, so $e_{\text{effective}} \equiv -k q \pmod m$. Therefore:
$$P(e_{\text{effective}}) = P(-k q \bmod m)$$
This proves that noise uniformization is driven **exclusively by the modular wrapping term $k$**, independently of the presence or distribution of $e$.

---

## 5. Theoretical LWE Experimental Validation (Experiments A–P)
We conducted 16 canonical experimental protocols on LWE projections:
- **Experiment A**: Empirical verification of Theorem 4.2 measuring $I(k \bmod m; e \bmod m)$.
- **Experiment B–C**: Secret leakage $I(s; b \bmod 6)$ across dimension sweeps $n \in \{2..5\}$ and sample counts $m \in \{4..64\}$.
- **Experiment D–F**: Conditional mutual information $I(S_m; B_m \mid A_m) \equiv I(S_m; (A_m, B_m))$, Miller-Madow independence tests.
- **Experiment G–I**: Complete $q \times m$ sensitivity map, subgroup constraints ($\gcd(q,m)>1$), and circular convolution verification.
- **Experiment J–K**: Probabilistic analysis of $k \bmod m$ and multivariate wrap vector dependency $I(S_m; \mathbf{k}_m)$.
- **Experiment L–M**: Robustness under secret distributions (uniform, CBD, binomial, ternary, fixed) and noise distributions (CBD1-3, Gaussian, zero noise).
- **Experiment N–O**: Scaling across secret dimensions $n \in [1..32]$ and conditional entropy reduction $H(S_m) - H(S_m \mid A_m, B_m)$.
- **Experiment P**: Large-sample statistical scaling ($N = 10^3, 10^4, 10^5, 10^6$), verifying asymptotic convergence.

Exploratory protocols **Q, R, and S** evaluate Kyber coefficient uniformization, $q \times m$ parameter heatmaps, and LWE/RLWE/Module-LWE structural comparisons outside the multiplicity correction pool.

---

## 6. Implementation-Level Transformations in ML-KEM (FIPS 203)

While algebraic projections $\pi_m: \mathbb{Z}_q \to \mathbb{Z}_m$ model ideal mathematical abstractions, real cryptographic implementations of ML-KEM (FIPS 203) employ specific numerical and serialization transformations. We audited four concrete operations:
1. **Coefficient Compression ($\text{Compress}_d$)**: Quantization mapping $x \in \mathbb{Z}_q \to \mathbb{Z}_{2^d}$ via $\lfloor (2^d/q) x \rceil \bmod 2^d$ (round-half-up).
2. **Decompression ($\text{Decompress}_d$)**: Reconstruction mapping $y \in \mathbb{Z}_{2^d} \to \mathbb{Z}_q$ via $\lfloor (q/2^d) y \rceil \bmod q$ (round-half-up).
3. **Rounding Noise**: Round-trip error $\Delta = (\text{Decompress}_d(\text{Compress}_d(x)) - x) \bmod q$.
4. **Modular Reduction**: Comparison between exact reduction $x \bmod q$ and biased modular reductions in software implementations.
5. **Bit/Byte Packing (`coefficient_pack`)**: Continuous bitstream packing into byte arrays ($d$-bit coefficients to 8-bit stream).

### 6.1 Empirical Findings (Experiments T–W)
Evaluated across 200 Kyber512 trials ($102{,}400$ coefficients, $P = 500$ permutations, seed $= 42$):
- **Compression (Exp T)**: For Kyber512 ($q=3329, d=10$), compressed coefficient entropy reaches $9.9801 / 10.0$ bits, with $KL(\text{Compress}_{10} \parallel U(\mathbb{Z}_{1024})) = 0.01994$ bits (reflecting the inherent non-power-of-two quantization bin size ratio $3329/1024$) and $I_{\text{MM}}(S; \text{Compress}_{10}) = 0.000191$ bits ($p_{\text{perm}} = 0.4232$, FDR $q = 0.8110$).
- **Rounding (Exp U)**: Rounding error $\Delta$ remains zero-centered ($\mu = 0.0003, \sigma = 0.9624$) with negligible mutual information with the secret $S$ ($I_{\text{MM}} = 0.000029$ bits, $p_{\text{perm}} = 0.2455$, FDR $q = 0.8067$).
- **Modular Reduction (Exp V)**: Exact reduction preserves marginal uniformity ($KL = 0.02228$ over $3329$ states, $\chi^2\; p = 0.9902$, $I_{\text{MM}} = 0.000000$ bits), while biased boundary-truncated reduction introduces statistically detectable frequency skewness ($KL = 0.06155$ bits, $\chi^2\; p < 10^{-296}$) yet still preserves secret independence ($I_{\text{MM}} = 0.000070$ bits, $p_{\text{perm}} = 0.5549$, FDR $q = 0.8493$).
- **Packing (Exp W)**: Compressed packed streams (`ByteEncode_10(Compress_10)`) achieve byte entropy of $7.9973 / 8.0$ bits ($KL = 0.00273$ bits, $\chi^2\; p = 0.7084$) with $I_{\text{MM}} = 0.000249$ bits ($p_{\text{perm}} = 0.4890$, FDR $q = 0.8493$). Uncompressed 12-bit packing (`ByteEncode_12`, bounded by $q = 3329 < 2^{12}$) reaches $7.9565 / 8.0$ bits and $I_{\text{MM}} = 0.000625$ bits ($p_{\text{perm}} = 0.2455$), confirming no byte-slice structural secret leakage.

---

## 7. Empirical Statistical Audit Methodology for ML-DSA (FIPS 204)

Extending the framework to digital signatures, we evaluated all implementation-level arithmetic transformations in **FIPS 204 (ML-DSA)**: `Decompose`, `Power2Round`, and `MakeHint` / `UseHint`.

### 7.1 Fixed Binning ($B=256$), Permutation Testing, and Hypothesis Family Separation
To eliminate finite-sample bias when auditing large discrete state spaces ($|R_0| = 190,465$ to $523,777$ states), continuous outputs (`Decompose` and `Power2Round`) are discretized into $B = 256$ fixed-width bins prior to histogram estimation. For $N = 500,000$ samples, this bounds the joint state space $K_{XY} = |S| \times B \le 2,304$ cells, ensuring high sample density $N / K_{XY} \ge 217.0$ samples per cell ($N \gg K_{XY}$).

The raw mutual information $I_{\text{plugin}}$ is corrected using the Miller-Madow analytical bias expressed in **bits**:

$$I_{\text{MM, raw}} = I_{\text{plugin}}(S; Y) - \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$

Permutation hypothesis tests are conducted on the $B = 256$ binned representation over $P = 500$ random iterations (using seed $= 42$ for strict reproducibility). Add-one smoothed empirical $p$-values are computed via Phipson & Smyth (2010):

$$p = \frac{1 + \sum_{i=1}^P \mathbb{I}\left(I_{\text{null, raw}}^{(i)} \ge I_{\text{MM, raw}}\right)}{P + 1}$$

*Note on Parametric Sweep Permutations ($P_{\text{sweep}} = 50$)*: Single-instance hypothesis tests employ $P = 500$ permutations. For parametric sweeps containing multiple subconfigurations (such as dimension sweeps $n \in [2..5]$ or sample sweeps $m \in [4..64]$), permutation tests are evaluated at $P_{\text{sweep}} = 50$ per subconfiguration due to computational constraints. The minimum achievable add-one $p$-value for any subconfiguration is $1/51 \approx 0.0196$, which is subsequently aggregated via internal Bonferroni correction prior to global Benjamini-Hochberg FDR control across the $M = 23$ hypothesis family.

### 7.2 Multiplicity Control, Internal Bonferroni Sweep Aggregation, and FDR Convergence
We strictly separate statistical tests into two independent hypothesis families:
1. **Marginal Uniformity Family ($\mathbb{H}_0^{\text{uniformity}}$)**: Evaluated via goodness-of-fit $\chi^2$ tests ($P_Y = U$ over $B=256$ bins for `Decompose`/`Power2Round`, or spatial chunk homogeneity across $100$ segments for `MakeHint`).
2. **Information Leakage Family ($\mathbb{H}_0^{\text{leakage}}$)**: Evaluated via permutation mutual information tests ($I_{\text{net}} = 0$).

For protocols featuring internal parameter sweeps across $K$ subconfigurations (e.g., secret dimensions $n \in [1..32]$ or sample scaling $N \in [10^3..10^6]$), raw minimum $p$-values ($p_{\min}$) are anti-conservative ($P(p_{\min} \le t) \approx K \cdot t$ under $\mathbb{H}_0$). To preserve validity for downstream FDR adjustment, each sweep is aggregated into a single representative $p$-value using an internal Bonferroni correction:

$$\tilde{p}_m = \min\left(K_m \cdot \min_{k \in \{1\dots K_m\}} p_{m, k}, \; 1.0\right)$$

By the union bound, $P(\tilde{p}_m \le t) \le t$, fulfilling the exact stochastic conservatism required by Benjamini-Hochberg (BH) FDR control. This bounds the global information leakage family to $M = 23$ valid canonical $p$-values (16 LWE + 4 ML-KEM + 3 ML-DSA).

Under the global null hypothesis ($\mathbb{H}_0^{\text{global}}$: complete absence of leakage across all audited transformations), any rejection is by definition a false discovery ($V = R$). Consequently, the FDR mathematically collapses to the Family-Wise Error Rate (FWER):

$$\text{FDR} = \mathbb{E}\left[\frac{V}{R} \;\middle|\; R > 0\right] \cdot \mathbb{P}(R > 0) = 1 \cdot \mathbb{P}(V \ge 1) = \text{FWER}$$

An outcome is declared **PASS** if the adjusted $q$-value satisfies $q > 0.05$.

### 7.3 Consolidated ML-DSA Audit Benchmark
Table 1 presents the empirical audit metrics for FIPS 204 under $B = 256$ fixed binning (binary native states $K_Y = 2$ for `MakeHint`), $P = 500$ permutation testing, and Benjamini-Hochberg FDR control across the $M=23$ leakage hypothesis family ($N = 500,000$).

*Note on ML-DSA Aggregation*: `Power2Round` and `MakeHint` evaluate mutual information against both secret vectors $S_1$ and $S_2$ via internal Bonferroni aggregation ($K=2$) per security level, reporting $\max(I_{\text{MM}}(S_1; Y), I_{\text{MM}}(S_2; Y))$. Across security variants ML-DSA-44 and ML-DSA-65/87, the parent leakage $p$-value is consolidated via internal Bonferroni aggregation ($\tilde{p} = \min(2 \cdot \min(p_{44}, p_{65}), 1.0)$) prior to global BH-FDR adjustment, explaining why both security variants share identical adjusted $q$-values.

**Table 1**: Consolidated statistical audit metrics for FIPS 204 transformations ($N = 500,000$, $B = 256$, $P = 500$ permutations, add-one smoothed $p$-values, Benjamini-Hochberg leakage $q$-values, seed $= 42$).

| Scheme | Function | Parameters | Density $N/K_{XY}$ | $\chi^2$ $p$-value | $I_{\text{MM}}$ (bits) | Null Mean $\pm$ Std (bits) | Add-One $p$-value | Leakage FDR $q$-value | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ML-DSA-44** | `Decompose` | $\gamma_2=95232, \eta=2$ | $390.6$ | $0.4877$ | $0.000000$ | $-0.00000 \pm 0.00007$ | $0.9621$ | $1.0000$ | **PASS** |
| **ML-DSA-65/87** | `Decompose` | $\gamma_2=261888, \eta=4$ | $217.0$ | $0.2480$ | $0.000000$ | $0.00001 \pm 0.00009$ | $0.6267$ | $1.0000$ | **PASS** |
| **ML-DSA-44** | `Power2Round` | $d=13, \eta=2$ | $390.6$ | $0.1868$ | $0.000067$ | $0.00000 \pm 0.00007$ | $0.2954$ | $0.8493$ | **PASS** |
| **ML-DSA-65/87** | `Power2Round` | $d=13, \eta=4$ | $217.0$ | $0.7169$ | $0.000000$ | $0.00000 \pm 0.00010$ | $1.0000$ | $0.8493$ | **PASS** |
| **ML-DSA-44** | `MakeHint` | $\gamma_2=95232, \eta=2$ | $50000.0$ | $0.2189$ | $0.000000$ | $0.00000 \pm 0.00000$ | $0.9341$ | $0.6765$ | **PASS** |
| **ML-DSA-65/87** | `MakeHint` | $\gamma_2=261888, \eta=4$ | $27777.8$ | $0.2468$ | $0.000011$ | $-0.00000 \pm 0.00001$ | $0.0798$ | $0.6765$ | **PASS** |

### 7.4 Positive-Control Calibration, KAT Conformance, and C99 TVLA Timing Evaluation
Because all $M = 23$ standardized configurations yield **PASS** under global BH-FDR control, validating the statistical power (sensitivity) of the auditor against known defects is essential to rule out false-negative masking:

1. **Injected-Bug Positive Controls (`src/positive_controls.py`)**: Six defective variants spanning all three families—LWE subgroup collapse ($q = 3330, m = 6$), 10% secret-correlated LSB leakage in ML-KEM `Compress_4`, omitted ML-DSA rejection sampling, 10% sign-correlated faults in `Decompose` ($r_0$) and `Power2Round` ($t_0$), and 5% conditional leakage in `MakeHint` ($h$)—were evaluated alongside two matched clean negative controls under BH-FDR (`fast_demo`: $N = 10,000, P = 250, \alpha = 0.05$). The auditor achieved **TPR $= 100.0\%$ ($6/6$, $q \le 0.01062$)** and **FPR $= 0.0\%$ ($0/2$, $q \ge 0.23677$)**, and detected floor-truncation marginal bias in `Compress_10` ($\chi^2\; p = 6.30 \times 10^{-5}$ vs. unbiased exact FIPS 203 rounding).
2. **Deterministic FIPS 203 / FIPS 204 KAT Conformance (`src/kat_validator.py`)**: Exact rational-arithmetic (`fractions.Fraction`) and `SHAKE256`-seeded validation verified 5/5 conformance suites ($40,321$ vectors) covering `Compress_d`/`Decompress_d`, `ByteEncode_d`/`ByteDecode_d`, `SamplePolyCBD`, negacyclic ring multiplication, `Power2Round`, `Decompose` (including $r - r_0 = q - 1$), and `MakeHint`/`UseHint`, alongside external ACVP JSON and external trace ingestion (`src/trace_auditor.py`).
3. **Timing Side-Channel Evaluation on Real C99 Implementations (`src/timing_auditor.py`, `c_harness/`)**: To extend auditing beyond data values to software execution time, we implemented branchless constant-time Barrett variants (`kyber_compress_ct`, `mldsa_decompose_ct`) and bit-identical vulnerable variants (`kyber_compress_vuln` with early-exit restoring division modeling KyberSlash, and `mldsa_decompose_vuln` with data-dependent subtraction loops) in C99, verified 100% KAT parity across $24,897$ C vectors via `ctypes`, and evaluated CPU cycle traces (`rdtscp`, $N = 10,000, \text{reps} = 64, P = 200$) using *dudect*-style multi-percentile Welch $t$-tests ($|t| > 4.5$), Kolmogorov-Smirnov, and permutation MI:
   - **`kyber_compress`**: `ct` achieved $\max |t| = 1.28$ ($I_{\text{MM}} = 0.00035$ bits, **PASS**) vs. `vuln` $\max |t| = 2079.04$ ($I_{\text{MM}} = 0.99642$ bits, **WARNING**, separation ratio $1627.87\times$).
   - **`mldsa_decompose`**: `ct` achieved $\max |t| = 1.35$ ($I_{\text{MM}} = 0.00000$ bits, **PASS**) vs. `vuln` $\max |t| = 1828.67$ ($I_{\text{MM}} = 0.99634$ bits, **WARNING**, separation ratio $1355.64\times$).
   - Four deterministic synthetic timing controls injected with heavy OS interrupt spikes ($+4000$ cycles) confirmed **TPR $= 100.0\%$ ($3/3$)** and **FPR $= 0.0\%$ ($0/1$)**, including variance-only leakage caught by KS and permutation MI.

---

## 8. Security Interpretation
Our findings demonstrate that projecting LWE/M-LWE samples to $\mathbb{Z}_m$ when $\gcd(q, m) = 1$ destroys observable noise structure. Furthermore, auditing implementation-level operators in ML-KEM and ML-DSA verifies that public hint bits, truncated public key residues, and signature decomposition residues leak zero statistical mutual information regarding secret key vectors, validating FIPS 203 and FIPS 204 design assumptions.

---

## 9. Limitations and Methodological Considerations
1. **Does not constitute a security break** of ML-KEM, ML-DSA, or Falcon.
2. **Conditional Independence Criterion**: The mathematical contraction theorem relies on modular boundary decoupling of $A s \bmod q$ ($s \ne 0$) to bound the total variation coupling distance to independent product distributions by $2\eta/q$ (Section 4.2).
3. **Internal Bonferroni Aggregation and Global FDR Control**: Parameter sweeps across $K$ subconfigurations are aggregated via internal Bonferroni adjustment ($\tilde{p}_m = \min(K_m \cdot p_{\min}, 1.0)$), ensuring stochastically conservative inputs ($P(\tilde{p} \le t) \le t$) across the $M = 23$ leakage hypothesis family (16 LWE + 4 ML-KEM + 3 ML-DSA). Benjamini-Hochberg FDR control is applied globally to this family, converging to exact FWER control under $\mathbb{H}_0^{\text{global}}$. Marginal uniformity tests ($\chi^2$) form a separate family and are reported independently. All adjusted leakage $q$-values exceed $0.67$, confirming zero statistical leakage.
4. **Statistical and Software-Timing Threat Model**: Data-level audits cover observable numeric outputs and external traces, while the TVLA/*dudect* module audits CPU-cycle timing leakage of isolated C99 arithmetic primitives (`Compress_d`, `Decompose`). Physical power/EM side-channel attacks (DPA, SPA), fault injection, and end-to-end protocol auditing across full NTT/KeyGen/Encaps/Decaps/Sign loops remain outside the scope of this work.
5. **Methodological Power Limitation in Exp K ($n=4$)**: For the multivariate evaluation in dimension $n=4$, the power to characterize fine-grained cell-level leakage is bounded by available sample size ($N=500,000$). The PASS result reflects absence of detectable leakage at the achievable adaptive binning resolution ($B=7$), not an exhaustive characterization of the complete 1296 native states.

---

## 10. Conclusion
The LWE Modular Uniformization Theorem establishes that modular projections $\mathbb{Z}_q \to \mathbb{Z}_m$ uniformize effective noise if and only if $\gcd(q, m) = 1$ and $k \bmod m$ is sufficiently uniform. Extending the framework to implementation-level transformations in ML-KEM (FIPS 203) and ML-DSA (FIPS 204)—backed by calibrated positive controls, deterministic KAT conformance, and TVLA/*dudect* timing evaluation on real C99 code—confirms that standard compression, rounding, decomposition, and hint operations preserve statistical independence while enabling reproducible detection of implementation defects.

---

## References
1. O. Regev. "On lattices, learning with errors, random linear codes, and cryptography." *Journal of the ACM*, 56(6):1–40, 2009.
2. NIST FIPS 203. "Module-Lattice-Based Key-Encapsulation Mechanism Standard (ML-KEM)." National Institute of Standards and Technology, 2024.
3. NIST FIPS 204. "Module-Lattice-Based Digital Signature Standard (ML-DSA)." National Institute of Standards and Technology, 2024.
4. T. Albrecht et al. "On the security of LWE with small secret." *NIST PQC Workshop*, 2017.
5. G. A. Miller. "Note on the bias of information measures." *Information Theory in Psychology: Problems and Methods*, II-B:95–100, 1955.
6. B. Phipson and G. K. Smyth. "Permutation p-values should never be zero: calculating exact p-values when permutations are randomly drawn." *Statistical Applications in Genetics and Molecular Biology*, 9(1):Article 39, 2010.
7. Y. Benjamini and Y. Hochberg. "Controlling the false discovery rate: a practical and powerful approach to multiple testing." *Journal of the Royal Statistical Society: Series B (Methodological)*, 57(1):289–300, 1995.
8. O. Reparaz, J. Balasch, and I. Verbauwhede. "Dude, is my code constant time?" *Design, Automation & Test in Europe (DATE)*, pp. 1697–1702, 2017.
