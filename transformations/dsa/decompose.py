import os
import math
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Tuple, Dict, Any, Union
from scipy.stats import chisquare

def decompose_fips204(r: Union[int, np.ndarray], gamma2: int, q: int = 8380417) -> Tuple[Union[int, np.ndarray], Union[int, np.ndarray]]:
    """
    Algoritmo de referencia Decompose según FIPS 204 (ML-DSA / Dilithium).
    Divide r en parte alta r1 y parte baja r0 acotada en [-gamma2, gamma2].
    Cumple: r = r1 * 2 * gamma2 + r0 (mod q)
    """
    is_scalar = isinstance(r, (int, np.integer))
    r_arr = np.atleast_1d(np.array(r, dtype=np.int64)) % q

    r0 = r_arr % (2 * gamma2)
    r0 = np.where(r0 > gamma2, r0 - 2 * gamma2, r0)

    cond = ((q - 1 - (r_arr - r0)) == 0)
    r1 = np.where(cond, 0, (r_arr - r0) // (2 * gamma2))
    r0 = np.where(cond, r0 - 1, r0)

    if is_scalar:
        return int(r1[0]), int(r0[0])
    return r1, r0

def audit_decompose_transformation(q: int = 8380417, gamma2: int = 95232, eta: int = 2,
                                    num_samples: int = 500000, seed: int = 42,
                                    n_permutations: int = None,
                                    export_csv: bool = True) -> Dict[str, Any]:
    """
    Ejecuta el test de auditoría estadística sobre la función Decompose de ML-DSA (FIPS 204).
    Mide la uniformidad y ausencia de filtración de información mutua I(S1; r0).
    """
    from transformations.dsa.audit_utils import compute_mutual_information_robust, choose_num_bins

    rng = np.random.default_rng(seed)
    n_perms = n_permutations if n_permutations is not None else (500 if num_samples >= 10000 else 50)

    # 1. Generación de Dataset Sintético
    # S1 con distribución discreta acotada en [-eta, eta]
    s1 = rng.integers(-eta, eta + 1, size=num_samples, dtype=np.int64)
    # Y vector de enmascaramiento uniforme en Z_q
    y = rng.integers(0, q, size=num_samples, dtype=np.int64)
    # C vector de desafío en {-1, 0, 1}
    c = rng.choice(np.array([-1, 0, 1], dtype=np.int64), size=num_samples)

    # r = (Y + C * S1) mod q
    r = (y + c * s1) % q

    # 2. Aplicación de Decompose
    r1, r0 = decompose_fips204(r, gamma2, q)

    # 3. Métricas Estadísticas sobre r0 en [-gamma2, gamma2]
    K = 2 * gamma2 + 1
    r0_idx = (r0 + gamma2).astype(np.int64)

    # Entropía de Shannon nativa
    counts_native = np.bincount(r0_idx, minlength=K)
    emp_pmf_native = counts_native / float(num_samples)
    nonzero_p = emp_pmf_native[emp_pmf_native > 0]
    h_r0 = float(-np.sum(nonzero_p * np.log2(nonzero_p)))
    max_h = float(np.log2(K))

    # TVD y Chi-Cuadrado en B_chi = min(256, K) bines (E_i >= 5 garantizado y ponderado por capacidad exacta)
    B_chi = min(256, K)
    bin_idx = (r0_idx * B_chi) // K
    bin_counts = np.bincount(bin_idx, minlength=B_chi)
    bin_caps = np.bincount((np.arange(K, dtype=np.int64) * B_chi) // K, minlength=B_chi)
    emp_pmf_binned = bin_counts / float(num_samples)
    exp_pmf_binned = bin_caps / float(K)
    tvd = float(0.5 * np.sum(np.abs(emp_pmf_binned - exp_pmf_binned)))

    exp_counts = np.maximum(exp_pmf_binned * num_samples, 1e-6)
    chi2_stat, p_val = chisquare(bin_counts, f_exp=exp_counts)

    # 4. Información Mutua Robusta con Bines Densos y Permutaciones (sin sobre-sustracción de sesgo)
    K_X = len(np.unique(s1))
    b_cap = min(256, K)
    if num_samples / float(max(1, K_X * b_cap)) >= 50.0:
        num_bins_mi = b_cap
    else:
        num_bins_mi = choose_num_bins(K_X, K, num_samples, target_density=50.0)
        if num_bins_mi is not None:
            num_bins_mi = min(256, num_bins_mi)

    mi_stats = compute_mutual_information_robust(
        s_vec=s1,
        out_vec=r0_idx,
        num_bins=num_bins_mi,
        n_permutations=n_perms,
        seed=seed
    )

    mi_val = float(mi_stats['mi_mm_display'])
    p_val_ok = (p_val > 0.01) or (num_samples < 50000)
    is_safe = bool((mi_stats['empirical_p_value'] > 0.01) and p_val_ok)

    scheme_name = "ML-DSA-44" if gamma2 == 95232 else "ML-DSA-65/87"
    if is_safe:
        interpretation = (
            f"Low-part r0 reveals no secret leakage (MI={mi_val:.6f} bits, "
            f"p_perm={mi_stats['empirical_p_value']:.4f}) and retains uniform distribution "
            f"(p_chi2={float(p_val):.4f}) [PASS]"
        )
    else:
        interpretation = (
            f"WARNING: Observable leakage or non-uniformity detected in low-part r0 "
            f"(MI={mi_val:.6f} bits, p_perm={mi_stats['empirical_p_value']:.4f}, "
            f"p_chi2={float(p_val):.4f}) [FAIL]"
        )

    status_str = "PASS" if is_safe else "FAIL"
    param_str = f"gamma2={gamma2}, eta={eta}"

    result_dict = {
        'scheme': scheme_name,
        'function': 'Decompose',
        'transformation': 'Decompose',
        'parameter': param_str,
        'q': int(q),
        'gamma2': int(gamma2),
        'eta': int(eta),
        'entropy_bits': float(h_r0),
        'entropy_r0': float(h_r0),
        'max_entropy_bits': float(max_h),
        'max_entropy': float(max_h),
        'tvd': float(tvd),
        'chi2_stat': float(chi2_stat),
        'chi2_pvalue': float(p_val),
        'chi2_p_value': float(p_val),
        'empirical_p_value': mi_stats['empirical_p_value'],
        'mi_mm_raw': mi_stats['mi_mm_raw'],
        'mi_mm_display': mi_val,
        'mi_null_mean': mi_stats['mi_null_mean'],
        'mi_null_std': mi_stats['mi_null_std'],
        'samples_per_cell': mi_stats['samples_per_cell'],
        'num_bins_used': mi_stats['num_bins_used'],
        'mutual_info_s1': mi_val,
        'mutual_info_s2': 0.0,
        'mutual_information': mi_val,
        'status': status_str,
        'is_safe': is_safe,
        'num_samples': int(num_samples),
        'interpretation': interpretation
    }

    # 5. Exportación a CSV (results/dsa_transform_table.csv)
    if export_csv:
        root_dir = Path(__file__).resolve().parent.parent.parent
        results_dir = root_dir / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        csv_path = results_dir / "dsa_transform_table.csv"

        csv_columns = [
            'scheme', 'function', 'parameter', 'entropy_bits', 'max_entropy_bits',
            'tvd', 'chi2_pvalue', 'mutual_info_s1', 'mutual_info_s2', 'status', 'num_samples'
        ]

        row_data = {col: result_dict[col] for col in csv_columns if col in result_dict}
        df_row = pd.DataFrame([row_data])

        if csv_path.exists():
            try:
                existing_df = pd.read_csv(csv_path)
                combined_df = pd.concat([existing_df, df_row], ignore_index=True)
                combined_df.to_csv(csv_path, index=False)
            except Exception:
                df_row.to_csv(csv_path, mode='a', header=False, index=False)
        else:
            df_row.to_csv(csv_path, mode='w', header=True, index=False)

        print(f"SUCCESS: Resultado de auditoría ML-DSA guardado en '{csv_path}'")

    return result_dict

