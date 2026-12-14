[Español](../es/api_reference.md) | **English**

# API Reference and Data Schema (v2.1.0)

**Project:** `pqc-statistical-auditor`  
**Author:** Hackelman  
**Version:** 2.1.0  

---

## 1. Statistical Utilities Module (`transformations/dsa/audit_utils.py`)

### `compute_mutual_information_robust(s_vec, out_vec, num_bins=256, n_permutations=500, seed=42) -> dict`
Computes robust Mutual Information applying:
- Fixed-bin discretization ($B = 256$) ensuring $N \gg K_{XY}$.
- Analytical Miller-Madow bias correction in **bits** using the natural logarithm:
  $$\text{Bias}_{\text{MM}} = \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$
- Permutation testing ($P = 500$, `seed=42`) preserving the signed null distribution.
- Empirical $p$-value with Phipson & Smyth (2010) Add-One smoothing:
  $$p = \frac{1 + \sum_{i=1}^P \mathbb{I}\left(I_{\text{null\_raw}}^{(i)} \ge I_{\text{MM\_raw}}\right)}{P + 1}$$

### `aggregate_sweep_p_value(p_values: list[float] | np.ndarray) -> float`
Consolidates a parameter sweep of $K$ subconfigurations into a single valid representative $p$-value using conservative internal Bonferroni correction:
$$\tilde{p}_m = \min(K_m \cdot p_{\min}, 1.0)$$

### `apply_fdr_control(audit_results: list[dict], alpha=0.05, family_scope="leakage_global", p_value_key="empirical_p_value") -> list[dict]`
Applies Benjamini-Hochberg (FDR) correction via `scipy.stats.false_discovery_control` over the global leakage hypothesis family ($M = 23$).

---

## 2. Unified Result Dictionary Schema

All experiments (`lwe`, `kem`, `dsa` suites) return standardized dictionaries containing:

| Key | Type | Description |
| :--- | :--- | :--- |
| `experiment_id` | `str` | Unique experiment identifier (e.g., `Exp_A`, `DSA_Decompose_g2_95232`). |
| `suite` | `str` | Belongs to `"lwe"`, `"kem"`, or `"dsa"`. |
| `empirical_p_value` | `float` | Empirical $p$-value obtained from the information-leakage permutation test. |
| `chi2_p_value` | `float` | Marginal uniformity $\chi^2$ test $p$-value (excluded from FDR adjustment). |
| `fdr_q_value` | `float` | Benjamini-Hochberg adjusted $q$-value over the global $M = 23$ pool. |
| `family_scope` | `str` | Hypothesis family scope (`"leakage_global"`). |
| `status` | `str` | Audit outcome: `"PASS"` if $q > 0.05$, or `"WARNING"` otherwise. |
| `is_safe` | `bool` | Boolean indicating compliance with the security criterion ($q > 0.05$). |

---

## 3. Positive-Control Benchmark (`src/positive_controls.py`)

### `run_positive_controls_suite(mode="fast_demo", num_samples=None, n_permutations=None, seed=42, alpha=0.05) -> dict`
Evaluates 6 injected-fault controls (`PC_LWE_SubgroupCollapse`, `PC_KEM_CompressBitLeak`, `PC_DSA_MissingRejection`, `PC_DSA_DecomposeSignLeak`, `PC_DSA_Power2RoundLeak`, `PC_DSA_MakeHintLeak`) paired with 2 clean negative controls (`NC_LWE_CoprimeClean`, `NC_DSA_ValidRejection`) under BH-FDR (`family_scope="positive_controls_validation"`). Uses $P \ge 250$ in `fast_demo` ($N = 10{,}000$) and $P = 500$ in `full_paper` ($N = 50{,}000$). Returns `results` and `summary` (`tpr`, `fpr`, `all_passed`).

### `evaluate_detection_power(leakage_rates=(0.0, 0.02, 0.04, 0.08, 0.12), num_samples=10000, n_trials=5, n_permutations=100, alpha=0.05, seed=42) -> list[dict]`
Empirical detection power sweep on `PC_DSA_DecomposeSignLeak` varying the fault rate $\epsilon$.

### `check_kem_floor_rounding_marginal_bias(q=3329, d=10, num_samples=10000, seed=42) -> dict`
Compares exact half-up rounding in `compress_q`/`decompress_q` against defective `floor` truncation, measuring mean rounding error and $\chi^2$ goodness-of-fit.

---

## 4. External Trace Auditing (`src/trace_auditor.py`)

### `load_external_trace(path, fmt="auto", secret_col="secret", observation_col="observation", unpack_d=None, unpack_length=None) -> dict`
Loads finite 1D traces in `.json` (numeric arrays or FIPS 203 hex payloads `observation_hex`/`ciphertext_hex`/`public_key_hex`), `.csv`, and `.npz` formats.

### `audit_trace_arrays(...)`, `audit_trace_file(...)`, `audit_trace_directory(...)`
- Enforces non-constant secrets (`K_X >= 2`) unless `allow_degenerate_secret=True`.
- Applies adaptive binning `choose_num_bins` ($N/K_{XY} \ge 50$), Add-One permutation MI testing, and marginal $\chi^2$ testing (with 100-segment spatial homogeneity `ddof=1` for sparse binary outputs).
- In directory mode (`audit_trace_directory`), applies BH-FDR (`family_scope="external_traces_global"`) across the full batch.

---

## 5. NIST FIPS 203 / FIPS 204 Conformance Validator (`src/kat_validator.py`) and `auditor.py`

- `run_kat_validation(acvp_json_path=None) -> dict`: exhaustively validates `Compress_d`/`Decompress_d` via `fractions.Fraction`, `ByteEncode_d`/`ByteDecode_d`, `SamplePolyCBD_eta` + `PolynomialRing.poly_mul`, `Power2Round`, `Decompose` (including $r - r_0 = q - 1$), and `MakeHint`/`UseHint`, plus optional external vectors via `validate_external_acvp_json(path)`.
- In [`auditor.py`](../../auditor.py): `SchemeAuditor.audit_trace`, `SchemeAuditor.run_positive_controls`, `SchemeAuditor.validate_kat` and their top-level helpers (`audit_trace`, `run_positive_controls`, `validate_kat`).

---

## 6. TVLA/*dudect* Timing Auditing (`src/timing_auditor.py`) and C Harness (`c_harness/`)

- **`welch_t_test(t0, t1) -> dict`**: computes Welch's two-sample $t$-statistic, Welch-Satterthwaite degrees of freedom, and two-sided $p$-value, with explicit guards for zero variance and insufficient samples (`n < 2`).
- **`audit_timing_arrays(classes, timings, percentiles=(100, 99, 95, 90, 75, 50), t_threshold=4.5, ...) -> dict`**: applies *dudect*-style multi-percentile cropping with internal Bonferroni aggregation (`welch_p_value`), Kolmogorov-Smirnov (`ks_2samp`), and Add-One permutation Mutual Information (`num_bins <= 64`) on the 95% crop. Combines `tvla_leak_detected` ($|t| > 4.5$), `mi_leak_detected` ($p_{\text{MI}} \le \alpha$), and `ks_leak_detected` ($p_{\text{KS}} \le 10^{-5}$).
- **`export_timing_trace`, `load_timing_trace`, `audit_timing_trace_file`, `audit_timing_directory`**: `.csv`/`.json`/`.npz` ingestion and batch BH-FDR control (`family_scope="timing_tvla_global"`).
- **`run_timing_synthetic_controls(...) -> dict`**: validates 4 deterministic scenarios under heavy OS interrupt spikes (+4000 cycles): constant-time clean, KyberSlash-style mean shift, bimodal branch, and variance-only leakage (`TPR = 1.0`, `FPR = 0.0`).
- **`validate_c_harness_kat()` and `run_c_harness_timing_audit(...)`**: compiles [`c_harness/`](../../c_harness/), verifies bit-exact parity via `ctypes` against FIPS 203/204 for branchless (`kyber_compress_ct`, `mldsa_decompose_ct`) and vulnerable (`kyber_compress_vuln`, `mldsa_decompose_vuln`) variants, and runs live `rdtscp` (`x86_64`) benchmarks.
- In [`auditor.py`](../../auditor.py): `SchemeAuditor.audit_timing`, `SchemeAuditor.run_timing_controls`, `SchemeAuditor.validate_c_harness_kat` and their top-level helpers (`audit_timing`, `run_timing_controls`, `validate_c_harness_kat`).
