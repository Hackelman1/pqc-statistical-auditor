**Español** | [English](../en/api_reference.md)

# Referencia de API y Esquema de Datos (v2.1.0)

**Proyecto:** `pqc-statistical-auditor`  
**Autor:** Hackelman  
**Versión:** 2.1.0  

---

## 1. Módulo de Utilidades Estadísticas (`transformations/dsa/audit_utils.py`)

### `compute_mutual_information_robust(s_vec, out_vec, num_bins=256, n_permutations=500, seed=42) -> dict`
Calcula la Información Mutua robusta aplicando:
- Discretización por binios fijos ($B = 256$) para garantizar $N \gg K_{XY}$.
- Corrección analítica de sesgo de Miller-Madow en **bits** con logaritmo natural:
  $$\text{Bias}_{\text{MM}} = \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$
- Test de permutaciones ($P = 500$, `seed=42`) manteniendo la distribución nula con signo.
- $p$-valor empírico con suavizado Add-One de Phipson & Smyth (2010):
  $$p = \frac{1 + \sum_{i=1}^P \mathbb{I}\left(I_{\text{null\_raw}}^{(i)} \ge I_{\text{MM\_raw}}\right)}{P + 1}$$

### `aggregate_sweep_p_value(p_values: list[float] | np.ndarray) -> float`
Consolida un barrido paramétrico de $K$ subconfiguraciones en un único $p$-valor representante válido mediante la corrección conservadora interna de Bonferroni:
$$\tilde{p}_m = \min(K_m \cdot p_{\min}, 1.0)$$

### `apply_fdr_control(audit_results: list[dict], alpha=0.05, family_scope="leakage_global", p_value_key="empirical_p_value") -> list[dict]`
Aplica la corrección de Benjamini-Hochberg (FDR) mediante `scipy.stats.false_discovery_control` sobre la familia global de hipótesis de fuga ($M = 23$).

---

## 2. Esquema Unificado de Diccionarios de Resultados

Todos los experimentos (suites `lwe`, `kem`, `dsa`) retornan diccionarios estandarizados que contienen:

| Clave | Tipo | Descripción |
| :--- | :--- | :--- |
| `experiment_id` | `str` | Identificador único del experimento (ej. `Exp_A`, `DSA_Decompose_g2_95232`). |
| `suite` | `str` | Pertenece a `"lwe"`, `"kem"` o `"dsa"`. |
| `empirical_p_value` | `float` | $p$-valor empírico obtenido por el test de permutaciones de fuga de información. |
| `chi2_p_value` | `float` | $p$-valor de la prueba $\chi^2$ de uniformidad marginal (no entra al ajuste FDR). |
| `fdr_q_value` | `float` | $q$-valor ajustado mediante Benjamini-Hochberg sobre el pool global $M = 23$. |
| `family_scope` | `str` | Ámbito de familia de hipótesis (`"leakage_global"`). |
| `status` | `str` | Resultado de la auditoría: `"PASS"` si $q > 0.05$ o `"WARNING"` en caso contrario. |
| `is_safe` | `bool` | Booleano indicando cumplimiento del criterio de seguridad ($q > 0.05$). |

---

## 3. Benchmark de Controles Positivos (`src/positive_controls.py`)

### `run_positive_controls_suite(mode="fast_demo", num_samples=None, n_permutations=None, seed=42, alpha=0.05) -> dict`
Evalúa 6 controles con fallos inyectados (`PC_LWE_SubgroupCollapse`, `PC_KEM_CompressBitLeak`, `PC_DSA_MissingRejection`, `PC_DSA_DecomposeSignLeak`, `PC_DSA_Power2RoundLeak`, `PC_DSA_MakeHintLeak`) frente a 2 controles negativos emparejados (`NC_LWE_CoprimeClean`, `NC_DSA_ValidRejection`) aplicando BH-FDR (`family_scope="positive_controls_validation"`). Utiliza $P \ge 250$ en `fast_demo` ($N = 10{,}000$) y $P = 500$ en `full_paper` ($N = 50{,}000$). Retorna `results` y `summary` (`tpr`, `fpr`, `all_passed`).

### `evaluate_detection_power(leakage_rates=(0.0, 0.02, 0.04, 0.08, 0.12), num_samples=10000, n_trials=5, n_permutations=100, alpha=0.05, seed=42) -> list[dict]`
Barrido de potencia empírica sobre `PC_DSA_DecomposeSignLeak` variando la tasa de falla $\epsilon$.

### `check_kem_floor_rounding_marginal_bias(q=3329, d=10, num_samples=10000, seed=42) -> dict`
Compara el redondeo exacto half-up de `compress_q`/`decompress_q` frente al truncado `floor` defectuoso midiendo el sesgo medio y la prueba $\chi^2$.

---

## 4. Auditoría de Trazas Externas (`src/trace_auditor.py`)

### `load_external_trace(path, fmt="auto", secret_col="secret", observation_col="observation", unpack_d=None, unpack_length=None) -> dict`
Carga trazas 1D finitas en formato `.json` (arreglos numéricos o cadenas hexadecimales FIPS 203 `observation_hex`/`ciphertext_hex`/`public_key_hex`), `.csv` y `.npz`.

### `audit_trace_arrays(...)`, `audit_trace_file(...)`, `audit_trace_directory(...)`
- Exige secretos no constantes (`K_X >= 2`) salvo `allow_degenerate_secret=True`.
- Aplica agrupamiento adaptativo `choose_num_bins` ($N/K_{XY} \ge 50$), test de permutación add-one de MI y prueba marginal $\chi^2$ (con homogeneidad espacial en 100 bloques `ddof=1` para salidas binarias dispersas).
- En modo directorio (`audit_trace_directory`), aplica BH-FDR (`family_scope="external_traces_global"`) sobre el lote completo.

---

## 5. Validador de Conformidad NIST FIPS 203 / FIPS 204 (`src/kat_validator.py`) y `auditor.py`

- `run_kat_validation(acvp_json_path=None) -> dict`: valida exhaustivamente `Compress_d`/`Decompress_d` mediante `fractions.Fraction`, `ByteEncode_d`/`ByteDecode_d`, `SamplePolyCBD_eta` + `PolynomialRing.poly_mul`, `Power2Round`, `Decompose` (incluyendo $r - r_0 = q - 1$) y `MakeHint`/`UseHint`, además de vectores externos opcionales mediante `validate_external_acvp_json(path)`.
- En [`auditor.py`](../../auditor.py): `SchemeAuditor.audit_trace`, `SchemeAuditor.run_positive_controls`, `SchemeAuditor.validate_kat` y sus equivalentes de nivel superior (`audit_trace`, `run_positive_controls`, `validate_kat`).

---

## 6. Auditoría Temporal TVLA/*dudect* (`src/timing_auditor.py`) y Harness C (`c_harness/`)

- **`welch_t_test(t0, t1) -> dict`**: calcula el estadístico $t$ de dos muestras de Welch, grados de libertad de Welch-Satterthwaite y $p$-valor bilateral, con protección explícita ante varianza cero o muestras insuficientes (`n < 2`).
- **`audit_timing_arrays(classes, timings, percentiles=(100, 99, 95, 90, 75, 50), t_threshold=4.5, ...) -> dict`**: aplica recorte multi-percentil estilo *dudect* con agregación Bonferroni (`welch_p_value`), test de Kolmogorov-Smirnov (`ks_2samp`) e Información Mutua por permutación Add-One (`num_bins <= 64`) sobre el recorte 95%. Combina `tvla_leak_detected` ($|t| > 4.5$), `mi_leak_detected` ($p_{\text{MI}} \le \alpha$) y `ks_leak_detected` ($p_{\text{KS}} \le 10^{-5}$).
- **`export_timing_trace`, `load_timing_trace`, `audit_timing_trace_file`, `audit_timing_directory`**: ingesta `.csv`/`.json`/`.npz` y control BH-FDR por lotes (`family_scope="timing_tvla_global"`).
- **`run_timing_synthetic_controls(...) -> dict`**: valida 4 escenarios deterministas con picos pesados de SO (+4000 ciclos): limpio, desplazamiento de media tipo *KyberSlash*, rama bimodal y fuga pura de varianza (`TPR = 1.0`, `FPR = 0.0`).
- **`validate_c_harness_kat()` y `run_c_harness_timing_audit(...)`**: compila [`c_harness/`](../../c_harness/), verifica paridad bit a bit mediante `ctypes` frente a FIPS 203/204 de las variantes sin ramas (`kyber_compress_ct`, `mldsa_decompose_ct`) y vulnerables (`kyber_compress_vuln`, `mldsa_decompose_vuln`), y ejecuta benchmarks reales con `rdtscp` (`x86_64`).
- En [`auditor.py`](../../auditor.py): `SchemeAuditor.audit_timing`, `SchemeAuditor.run_timing_controls`, `SchemeAuditor.validate_c_harness_kat` y sus equivalentes globales (`audit_timing`, `run_timing_controls`, `validate_c_harness_kat`).
