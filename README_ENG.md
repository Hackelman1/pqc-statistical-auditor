[Español](README.md) | **English**

# Statistical Evaluation and Audit Framework for LWE / ML-KEM / ML-DSA (Release v2.1.0)
[![DOI](https://zenodo.org/badge/1313642539.svg)](https://doi.org/10.5281/zenodo.21622274)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Release v2.1.0](https://img.shields.io/badge/release-v2.1.0-green.svg)](https://github.com/Hackelman1/pqc-statistical-auditor)


Official v2.1.0 release of the theoretical and experimental framework for analyzing statistical noise uniformization in Learning With Errors (LWE), Ring-LWE, Module-LWE, and comprehensive statistical and timing auditing of real implementation transformations in **ML-KEM (FIPS 203)** and **ML-DSA (FIPS 204)**.

---

## 1. Scope & Key Discoveries

1. **LWE Modular Uniformization Theorem (Conditional Mathematical Theorem)**: Contractive statistical distance bound under circular convolution, subject to the structural independence condition ($e \bmod m \perp\!\!\!\perp -k q \bmod m$) verified with probability $\ge 1 - 2\eta/q$ (negligible, $10^{-3}$ to $10^{-7}$ depending on the scheme, for $s \ne 0$) via modular boundary decoupling (see Section 4.2 of the paper):
   $$\delta(P(e_{\text{effective}}), U(\mathbb{Z}_m)) \le \delta(P(-k q \bmod m), U(\mathbb{Z}_m))$$
2. **Algebraic Criteria**: Complete effective noise uniformization requires $\gcd(q, m) = 1$ and sufficient dispersion of the modular wrapping term $k = \lfloor (A s + e)/q \rfloor \bmod m$.
3. **Noise-Free Proof ($e=0$)**: Conditional mathematical and empirical proof that uniformization is driven intrinsically by the wrapping term $k$, independently of the noise magnitude $e$, under the structural independence condition ($e \bmod m \perp\!\!\!\perp -k q \bmod m$).
4. **Audit of Real Implementation Transformations in ML-KEM / Kyber (FIPS 203)**:
   - Compression ($\text{Compress}_d$) and Decompression ($\text{Decompress}_d$).
   - Round-trip rounding error noise.
   - Exact vs. biased modular reduction (`exact` vs. `biased`).
   - Bit and byte packing (`coefficient_pack/unpack`).
   - **Audit Conclusion**: Implementation-level transformations preserve statistical noise independence and do not leak mutual information about the secret key ($I_{\text{MM}}(S; \text{Output}) \le 0.00025$ bits).
   - *Methodological Note*: while Kyber transformations operate over natively bounded state spaces ($\le 2^{10}$ states) satisfying $N \gg K_{XY}$ (with adaptive binning to $B=256$ when needed), Experiments T–W run permutation tests ($P = 500$ in `full_paper`) with Miller-Madow bias correction and participate in the global $M = 23$ BH-FDR control pool.
5. **Audit of Rounding, Decomposition, and Hint Functions in ML-DSA / Dilithium (FIPS 204)**:
   - **`Decompose`**: Empirical verification that the low-part residue $r_0 \in [-\gamma_2, \gamma_2]$ generated during signing leaks no information about the secret key $S_1$ ($I_{\text{MM}}(S_1; r_0) = 0.000000$ bits) across all security levels.
   - **`Power2Round`**: Demonstration that the truncated public key residue $t_0 \in [-4095, 4096]$ ($d=13$) acts as 13-bit discrete uniform noise, revealing no appreciable mutual information regarding $S_1$ or $S_2$ ($I_{\text{MM}}(S; t_0) \le 0.000067$ bits) and passing the Chi-Square goodness-of-fit test ($\chi^2\; p\text{-value} > 0.18$).
   - **`MakeHint` / `UseHint`**: Verification that binary hint vectors $h \in \{0, 1\}^K$ transmitted publicly in digital signatures leak no mutual information about secret keys ($I_{\text{MM}}(S_1; h) \le 0.000011$, $I_{\text{MM}}(S_2; h) = 0.000000$ bits) and exhibit a spatial homogeneous distribution ($\chi^2\; p\text{-value} > 0.21$).
6. **Stochastic Statistical Audit Methodology**: Stochastic evaluation via fixed binning ($B = 256$), permutation tests ($P = 500$, seed = 42) with add-one smoothing (Phipson & Smyth, 2010), internal Bonferroni aggregation for parameter sweeps, and global Benjamini-Hochberg multiplicity control (BH-FDR) over the $M = 23$ leakage hypotheses.

---

## 2. Repository Structure

```
pqc-statistical-auditor/
├── src/                         # Core generation, projection, and attack modules
├── schemes/                     # Parameter and instance definitions (Module-LWE / Kyber)
│   └── module_lwe/              # Kyber512, Kyber768, Kyber1024, and KyberTransformAuditor
├── transformations/             # Real Kyber and ML-DSA operations (compression, rounding, hints)
│   └── dsa/                     # FIPS 204 audit modules (decompose, power2round, hint)
├── tests/                       # Automated unit, regression, control, and timing tests (62 tests)
├── docs/                        # Bilingual theoretical and methodological documentation
│   ├── es/                      # 18 documents in Spanish
│   └── en/                      # 18 documents in English
├── paper/                       # Bilingual main manuscript (main.md / main_es.md)
├── results/                     # Generated CSV datasets and consolidated summary report
├── config/                      # Centralized YAML configuration (default.yaml)
├── c_harness/                   # Real C99 implementation (Barrett CT vs vulnerable) & rdtscp bench
│   ├── pqc_ops.h
│   ├── pqc_ops.c
│   ├── pqc_timing_bench.c
│   └── Makefile
├── scripts/                     # Utility scripts for rebuild, controls, traces, KATs, and timing
│   ├── clean_results.py
│   ├── rebuild_all.py
│   ├── run_positive_controls.py
│   ├── audit_trace.py
│   ├── audit_timing.py
│   └── validate_kat.py
├── .github/workflows/ci.yml     # Multi-version CI (Python 3.10-3.12), KAT, controls, timing & E2E
├── run_all_experiments.py       # Single entry point for experiments (M=23)
├── auditor.py                   # Main audit, external trace, KAT, and TVLA timing interface
├── README.md                    # Spanish README
├── README_ENG.md                # English README
├── CHANGELOG.md                 # Spanish Changelog
├── CHANGELOG_ENG.md             # English Changelog
├── requirements.txt
├── LICENSE
└── CITATION.cff
```

---

## 3. Installation

```bash
git clone https://github.com/Hackelman1/pqc-statistical-auditor.git
cd pqc-statistical-auditor
pip install -r requirements.txt
```

---

## 4. Execution & Reproducibility

### Full Automated Rebuild From Scratch (5 steps)
To clean previous results, run all 62 tests, verify FIPS 203/204 KAT conformance, validate positive controls and TVLA synthetic timing controls, execute the full $M=23$ pipeline, and verify all 5 artifacts:

```bash
python scripts/rebuild_all.py --mode fast_demo   # or --mode full_paper
```

### Positive-Control Benchmark & Detection Power Curve
Validates auditor sensitivity against 6 injected cryptographic bugs (subgroup collapse, LSB leakage in `Compress_4`, omitted ML-DSA rejection sampling, sign/hint leaks in `Decompose`/`Power2Round`/`MakeHint`) paired with 2 clean negative controls:

```bash
python scripts/run_positive_controls.py --mode fast_demo --power-curve
```

### Timing Side-Channel Audit (TVLA / *dudect*) & Real C Implementation Harness
Measures real CPU cycles in C99 (`rdtscp` on `x86_64`, `CLOCK_MONOTONIC` fallback) comparing branchless constant-time Barrett implementations against vulnerable variants (KyberSlash-style restoring division and data-dependent branch loops) via multi-percentile Welch $t$-tests, Kolmogorov-Smirnov, and permutation Mutual Information:

```bash
# Deterministic synthetic timing controls with OS interrupt spikes (+4000 cycles)
python scripts/audit_timing.py --synthetic-controls

# Compile, cross-check KAT parity, and run live TVLA benchmark on C harness
python scripts/audit_timing.py --c-harness --operation all --samples 10000 --reps 64

# Audit an external latency file or directory (.csv / .json / .npz)
python scripts/audit_timing.py --input path/to/timing_trace.csv --fail-on-leakage
```
> *Note*: On dedicated bare-metal hardware, pass `--strict-ct` to also enforce strict `PASS` on `ct` variants; on shared CI runners with hypervisor jitter, CI hard-gates enforce exact C-vs-FIPS KAT parity, deterministic synthetic controls, and clear detection of `vuln` implementations.

### External Trace Audit (`.json`, `.csv`, `.npz`, hex FIPS 203)
Audits secret-observation traces exported by external implementations (`pq-crystals`, `liboqs`, or custom harnesses):

```bash
python scripts/audit_trace.py --input path/to/trace_or_dir.json --unpack-d 10 --fail-on-leakage
```

### Deterministic NIST FIPS 203 / FIPS 204 & ACVP Validation
Verifies exact rational arithmetic (`Compress_d`/`Decompress_d`, `ByteEncode_d`/`ByteDecode_d`, `SamplePolyCBD`, negacyclic ring multiplication, and `Power2Round`/`Decompose`/`MakeHint`/`UseHint`):

```bash
python scripts/validate_kat.py [--acvp-json acvp_vectors.json]
```

### Direct Statistical Audit Invocation
```python
from auditor import (
    analyze_scheme,
    audit_trace,
    run_positive_controls,
    validate_kat,
    audit_timing,
    run_timing_controls,
    validate_c_harness_kat,
)

# Compression audit (d=10) on Kyber512
analyze_scheme(scheme="Kyber512", transformation="compression", parameters={"d": 10})

# KAT validation, positive controls, external traces, and TVLA timing/C harness checks
validate_kat()
run_positive_controls(mode="fast_demo")
audit_trace("my_trace.json", unpack_d=10)
validate_c_harness_kat()
run_timing_controls()
audit_timing("my_timing_trace.csv")
```

---

## 5. Exported Artifacts (`results/`)

- `final_table.csv`: Unified dataset for LWE $Z_q \to Z_m$ projection experiments.
- `kyber_transform_table.csv`: Audit dataset for real implementation transformations in Kyber512 (Exp T–W).
- `dsa_transform_table.csv`: Unified audit dataset for transformations in ML-DSA (FIPS 204).
- `positive_controls_table.csv`: Benchmark output for 6 injected-bug positive controls and 2 matched negative controls (`TPR`, `FPR`, BH-FDR).
- `summary_report.md`: Consolidated executive report (BH-FDR across $M = 23$ hypotheses).

### ML-DSA (FIPS 204) Statistical Audit Results — Sample $N = 500,000$ ($B = 256$, $P = 500$)

| Scheme | Function | Parameters | Density $N/K_{XY}$ | $\chi^2$ $p$-value | $I_{\text{MM}}$ (bits) | Null Mean $\pm$ Std (bits) | Add-One $p$-value | Leakage FDR $q$-value | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ML-DSA-44** | `Decompose` | $\gamma_2=95232, \eta=2$ | $390.6$ | $0.4877$ | $0.000000$ | $-0.00000 \pm 0.00007$ | $0.9621$ | $1.0000$ | **PASS** |
| **ML-DSA-65/87** | `Decompose` | $\gamma_2=261888, \eta=4$ | $217.0$ | $0.2480$ | $0.000000$ | $0.00001 \pm 0.00009$ | $0.6267$ | $1.0000$ | **PASS** |
| **ML-DSA-44** | `Power2Round` | $d=13, \eta=2$ | $390.6$ | $0.1868$ | $0.000067$ | $0.00000 \pm 0.00007$ | $0.2954$ | $0.8493$ | **PASS** |
| **ML-DSA-65/87** | `Power2Round` | $d=13, \eta=4$ | $217.0$ | $0.7169$ | $0.000000$ | $0.00000 \pm 0.00010$ | $1.0000$ | $0.8493$ | **PASS** |
| **ML-DSA-44** | `MakeHint` | $\gamma_2=95232, \eta=2$ | $50000.0$ | $0.2189$ | $0.000000$ | $0.00000 \pm 0.00000$ | $0.9341$ | $0.6765$ | **PASS** |
| **ML-DSA-65/87** | `MakeHint` | $\gamma_2=261888, \eta=4$ | $27777.8$ | $0.2468$ | $0.000011$ | $-0.00000 \pm 0.00001$ | $0.0798$ | $0.6765$ | **PASS** |

---

## 6. What This Framework DOES and DOES NOT Prove

- **DOES Prove**:
  - Modular projections with $\gcd(q, m) = 1$ destroy the observable statistical structure of the noise under the structural independence condition ($e \bmod m \perp\!\!\!\perp -k q \bmod m$) verified with probability $\ge 1 - 2\eta/q$ (negligible, $10^{-3}$ to $10^{-7}$ depending on the scheme, for $s \ne 0$) via modular boundary decoupling (see Section 4.2 of the paper).
  - Real implementation transformations of compression, rounding, decomposition, and hint generation in Kyber (FIPS 203) and ML-DSA (FIPS 204) preserve high uniformity and afford no statistical advantage to an adversary, while the TVLA/*dudect* timing engine separates constant-time C implementations from vulnerable timing variants in real CPU cycles.
- **DOES NOT Prove**:
  - Any cryptographic security break or key recovery vulnerability in standardized ML-KEM / Kyber (FIPS 203) or ML-DSA / Dilithium (FIPS 204).
  - Physical power/EM side-channel vulnerabilities (SPA/DPA) or full end-to-end protocol auditing across complete NTT/KeyGen/Encaps/Decaps/Sign loops.

---

## 7. Citation

```bibtex
@software{Hackelman_PQC_Statistical_Auditor_2026,
  author = {Hackelman},
  title = {Modular Projection Effects and Implementation Audit in LWE, ML-KEM, and ML-DSA},
  year = {2026},
  version = {2.1.0},
  url = {https://github.com/Hackelman1/pqc-statistical-auditor}
}
```

---

## 8. License

Distributed under the [MIT License](LICENSE).
