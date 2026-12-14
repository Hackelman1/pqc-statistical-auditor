[Español](CHANGELOG.md) | **English**

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [2.1.0] - 2026-12-14

### Added
- **Positive-Control Benchmark & Detection Power** (`src/positive_controls.py`, `scripts/run_positive_controls.py`): 6 injected cryptographic-fault controls (`PC_LWE_SubgroupCollapse`, `PC_KEM_CompressBitLeak`, `PC_DSA_MissingRejection`, `PC_DSA_DecomposeSignLeak`, `PC_DSA_Power2RoundLeak`, `PC_DSA_MakeHintLeak`) paired with 2 clean negative controls under BH-FDR (`TPR = 100.0%`, `FPR = 0.0%`), empirical power curve, and ML-KEM floor-truncation vs. exact rounding bias check.
- **External Trace Auditing** (`src/trace_auditor.py`, `scripts/audit_trace.py`): ingestion of `.json` (including FIPS 203 hex payloads `observation_hex`/`ciphertext_hex`/`public_key_hex`), `.csv`, and `.npz` files or directories, constant-secret guards, permutation leakage tests, and batch BH-FDR control.
- **Deterministic NIST FIPS 203 & FIPS 204 Conformance Validator** (`src/kat_validator.py`, `scripts/validate_kat.py`): exact rational-arithmetic (`fractions.Fraction`) and `hashlib.shake_256` verification across 5 canonical suites (`40,321` total vectors) plus optional external ACVP JSON support (`--acvp-json`).
- **TVLA/*dudect* Timing Side-Channel Auditing & Real C99 Harness** (`src/timing_auditor.py`, `scripts/audit_timing.py`, `c_harness/`): branchless constant-time C99 Barrett implementations vs. bit-identical vulnerable variants (KyberSlash-style restoring division and data-dependent branch loops) for ML-KEM `Compress_d` and ML-DSA `Decompose`, `rdtscp`/`CLOCK_MONOTONIC` benchmark, *dudect*-style multi-percentile Welch $t$-test, KS, permutation MI, and 4 deterministic synthetic timing controls (`TPR = 100.0%`, `FPR = 0.0%`).
- **Full Bilingual Documentation (ES / EN)**: symmetric `docs/es/` and `docs/en/` layout (18 documents in both languages), `CHANGELOG_ENG.md`, `paper/main_es.md`, and synchronized `v2.1.0` metadata.
- **API Integration, E2E Rebuild & CI**: new entry points in `auditor.py` (`audit_trace`, `run_positive_controls`, `validate_kat`, `audit_timing`, `run_timing_controls`, `validate_c_harness_kat`), 5-step clean rebuild in `scripts/rebuild_all.py`, and multi-version GitHub Actions CI (`Python 3.10–3.12` + `e2e-rebuild` job compiling and auditing `c_harness/`).
- **Expanded Test Suite**: coverage increased from 28 to **62 automated tests** (`tests/test_audit_regressions.py`, `tests/test_positive_controls.py`, `tests/test_trace_and_kat.py`, `tests/test_timing_and_c_harness.py`).

### Changed
- **Author Attribution & Dependencies**: unified author attribution to `Hackelman` across the repository and removed unused `matplotlib>=3.7.0` from `requirements.txt`.
- **Vectorization & Configuration**: vectorized polynomial multiplication and modular projection in `int64`, added `--mode fast_demo|full_paper` reading `config/default.yaml`, and synchronized `paper/`, `README.md`, `README_ENG.md`, and `docs/es/` + `docs/en/`.

### Fixed
- **General Theory–Code Audit Alignment**: fixed stateful RNG in `ModuleLWEGenerator`, circular convolution wrap sign ($-k q \bmod m$), exact FIPS 203 half-up integer rounding (`decompress_q(1, 3329, 1) == 1665`), `audit_pack_unpack_leakage` alignment, statistical classification in `audit_modular_reduction`, `KeyError` in `Exp_H`, non-degenerate secret sampling in LWE, uniform tie-breaking in `MLEAttacker`, and 100-segment spatial homogeneity (`ddof=1`) for `DSA_MakeHint`.

---

## [2.0.0] - 2026-07-28

### Added
- **Comprehensive ML-DSA (FIPS 204) Audit**: Full coverage for digital signature arithmetic transformations `Decompose` ($r_0$), `Power2Round` ($t_0$), and `MakeHint`/`UseHint` ($h$).
- **Fixed-Bin Discretization ($B = 256$)**: Binning into $256$ continuous bins to bound the joint 2D space to $K_{XY} \le 2,304$ cells, guaranteeing a dense sampling regime ($N / K_{XY} \ge 217.0$ samples/cell at $N = 500,000$).
- **Phipson & Smyth (2010) Add-One Smoothing**: Empirical $p$-value estimation via $p = (1 + \text{count}) / (P + 1)$ with $P = 500$ permutations and fixed seed (`seed = 42`), eliminating invalid $p = 0.0$ reports.
- **Internal Bonferroni Sweep Aggregation**: $\tilde{p}_m = \min(K_m \cdot p_{\min}, 1.0)$ consolidating internal sweeps of $K$ subconfigurations while preserving $P(\tilde{p} \le t) \le t$ under $H_0$.
- **Strict Hypothesis Family Separation**: Explicit decoupling between the information-leakage family ($\mathbb{H}_0^{\text{leakage}}$) and the marginal-uniformity family ($\mathbb{H}_0^{\text{uniformity}}$).
- **Global Benjamini-Hochberg (BH-FDR) Control**: Multiplicity control applied strictly over the $M = 23$ leakage hypotheses, demonstrating exact convergence to FWER under the global null ($\mathbb{H}_0^{\text{global}}$).
- **Expanded Unit Test Suite**: Coverage expanded to 28/28 passing tests, including edge-case validations for FDR ($N = 0, 1$) and preservation of signed null distributions.

### Changed
- **Analytical Miller-Madow Correction**: Unified $\ln 2$ denominator factor to express bias strictly in bits: $\text{Bias}_{\text{MM}} = (K_{XY} - K_X - K_Y + 1) / (2 N \ln 2)$.
- **Elimination of Jensen Bias**: Removed premature `max(0, ...)` clamping on the null distribution inside the permutation loop for neutral stochastic comparison.
- **Author & Metadata Homogenization**: Unified author attribution to Hackelman across `paper/main.md`, `CITATION.cff`, `README.md`, and internal documentation in `docs/`.
- **Project Structure**: Repository officially renamed to `pqc-statistical-auditor`.

### Fixed
- **Increased Permutation Power**: Replaced obsolete $P = 5$ with $P = 500$ iterations, providing sufficient statistical resolution ($p_{\min} \approx 0.001996$) for formal hypothesis testing.
- **Theorem Notation Consistency**: Reclassified the Contraction Theorem as "Conditional Level 1", making the independence condition $e \bmod m \perp\!\!\!\perp -k q \bmod m$ guaranteed by $A s \bmod q$ explicit.
- **SciPy Compatibility**: Upgraded `requirements.txt` to `scipy>=1.11.0` for native `scipy.stats.false_discovery_control` support.

---

## [v1.0.0] - 2026-07-27

### Added
- **Phase 11: Real Implementation Transformation Audit in ML-KEM / Kyber (FIPS 203)**:
  - `transformations/kyber_transformations.py` for $\text{Compress}_d$, $\text{Decompress}_d$, modular reduction (`exact`, `centered`, `biased`), bit/byte packing (`coefficient_pack/unpack`), and rounding-error simulation.
  - `schemes/module_lwe/kyber_transform_audit.py` with `KyberTransformAuditor`.
  - Experiments T (compression bias), U (rounding noise), V (exact vs. biased modular reduction), and W (byte-packing leakage).
  - Section *"Implementation-Level Transformations in ML-KEM"* in `paper/main.md`.
  - Integrated audit interface in `auditor.py` via `analyze_scheme(scheme, transformation, parameters)`.
- **Phase 10: Module-LWE and Kyber Integration**:
  - Kyber512, Kyber768, and Kyber1024 parameter sets in `schemes/module_lwe/`.
  - Experiments Q, R, S for coefficient entropy analysis and LWE / RLWE / Module-LWE comparisons.
- **Phases 1 to 9: Core Framework & Modular Uniformization Theorem**:
  - Uniformization Theorem and circular convolution statistical distance bound.
  - Experiments A through P evaluating bias, independence, and MLE attacks.
- **Reproducibility and Automation**:
  - Master rebuild script `scripts/rebuild_all.py` and cleanup script `scripts/clean_results.py`.
  - Dynamic relative paths (`Path(__file__)`) and deterministic seeds (`seed=42`).
  - Unit test suite in `tests/`.

### Changed
- Unified main runner in `run_all_experiments.py` covering the 23 canonical experiments (A through W).
- Full technical documentation update in `docs/` and scientific manuscript in `paper/main.md`.
