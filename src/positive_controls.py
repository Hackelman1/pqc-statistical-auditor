from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from scipy.stats import chisquare

from schemes.module_lwe.kyber import ModuleLWEGenerator
from schemes.module_lwe.parameters import KYBER_512
from transformations.kyber_transformations import (
    compress_q,
    compute_kl_divergence,
    simulate_kyber_rounding,
)
from transformations.dsa.decompose import decompose_fips204
from transformations.dsa.power2round import power2round_fips204
from transformations.dsa.hint import make_hint_fips204
from transformations.dsa.audit_utils import (
    compute_mutual_information_robust,
    choose_num_bins,
    aggregate_sweep_p_value,
    apply_fdr_control,
)


def _choose_safe_bins(
    k_x: int,
    k_y_native: int,
    num_samples: int,
    max_bins: int = 256,
    target_density: float = 50.0,
) -> int | None:
    chosen = choose_num_bins(k_x, k_y_native, num_samples, target_density=target_density)
    if chosen is None:
        return None if k_y_native <= max_bins else max_bins
    return min(max_bins, chosen)


def _uniform_chi2_p_value(idx_values: np.ndarray, k_native: int, max_bins: int = 256) -> float:
    n = len(idx_values)
    b_chi = min(max_bins, k_native)
    if b_chi <= 1 or n == 0:
        return 1.0
    bin_idx = (np.asarray(idx_values, dtype=np.int64) * b_chi) // k_native
    bin_counts = np.bincount(bin_idx, minlength=b_chi)
    bin_caps = np.bincount((np.arange(k_native, dtype=np.int64) * b_chi) // k_native, minlength=b_chi)
    exp_counts = np.maximum((bin_caps / float(k_native)) * n, 1e-6)
    _, p_val = chisquare(bin_counts, f_exp=exp_counts)
    return float(p_val)


def _simulate_lwe_subgroup_control(
    q: int,
    modulus: int,
    num_samples: int,
    n_permutations: int,
    seed: int,
    expected_detection: bool,
    exp_id: str,
    description: str,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    a = rng.integers(0, q, size=num_samples, dtype=np.int64)
    s = rng.integers(1, 6, size=num_samples, dtype=np.int64)
    e = rng.binomial(1, 0.5, size=num_samples) - rng.binomial(1, 0.5, size=num_samples)
    b_m = ((a * s + e) % q) % modulus

    mi_stats = compute_mutual_information_robust(
        s_vec=s,
        out_vec=b_m,
        num_bins=None,
        n_permutations=n_permutations,
        seed=seed,
    )
    chi2_p = _uniform_chi2_p_value(b_m, modulus, max_bins=modulus)
    return {
        "experiment_id": exp_id,
        "suite": "lwe",
        "description": description,
        "fault_rate": 0.0,
        "num_samples": int(num_samples),
        "expected_detection": expected_detection,
        "chi2_p_value": chi2_p,
        **mi_stats,
    }


def _simulate_kem_compress_bit_leak(
    num_samples: int,
    n_permutations: int,
    seed: int,
    leakage_rate: float = 0.10,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    gen = ModuleLWEGenerator(params=KYBER_512, seed=seed)
    coeffs_per_trial = KYBER_512.k * KYBER_512.n
    trials = max(1, (num_samples + coeffs_per_trial - 1) // coeffs_per_trial)

    comp_list, sec_list = [], []
    for _ in range(trials):
        inst = gen.generate_instance()
        comp_list.append(compress_q(inst["b"], KYBER_512.q, 4).flatten())
        sec_list.append(inst["s"].flatten())

    all_comp = np.concatenate(comp_list)[:num_samples]
    all_sec = np.concatenate(sec_list)[:num_samples]
    s_cent = np.where(all_sec > KYBER_512.q // 2, all_sec - KYBER_512.q, all_sec)

    fault_mask = rng.random(num_samples) < leakage_rate
    faulty_comp = np.where(fault_mask, (all_comp & ~1) | (s_cent > 0).astype(np.int64), all_comp)

    bins = _choose_safe_bins(len(np.unique(s_cent)), 16, num_samples, max_bins=16)
    mi_stats = compute_mutual_information_robust(
        s_vec=s_cent,
        out_vec=faulty_comp,
        num_bins=bins,
        n_permutations=n_permutations,
        seed=seed,
    )
    chi2_p = _uniform_chi2_p_value(faulty_comp, 16, max_bins=16)
    return {
        "experiment_id": "PC_KEM_CompressBitLeak",
        "suite": "kem",
        "description": f"ML-KEM-512 Compress_4 con fuga LSB del {int(leakage_rate * 100)}% correlacionada con signo(s)",
        "fault_rate": float(leakage_rate),
        "num_samples": int(num_samples),
        "expected_detection": True,
        "chi2_p_value": chi2_p,
        **mi_stats,
    }


def _simulate_dsa_rejection_control(
    num_samples: int,
    n_permutations: int,
    seed: int,
    apply_rejection: bool,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    gamma1_eff = 16
    eta = 2
    bound = gamma1_eff - eta

    if not apply_rejection:
        s1 = rng.integers(-eta, eta + 1, size=num_samples, dtype=np.int64)
        y = rng.integers(-gamma1_eff, gamma1_eff + 1, size=num_samples, dtype=np.int64)
        c = rng.choice(np.array([-1, 1], dtype=np.int64), size=num_samples)
        z_signed = c * (y + c * s1)
    else:
        acc_s1, acc_zs = [], []
        collected = 0
        batch = max(num_samples, 2000)
        while collected < num_samples:
            bs = rng.integers(-eta, eta + 1, size=batch, dtype=np.int64)
            by = rng.integers(-gamma1_eff, gamma1_eff + 1, size=batch, dtype=np.int64)
            bc = rng.choice(np.array([-1, 1], dtype=np.int64), size=batch)
            bz = by + bc * bs
            keep = np.abs(bz) <= bound
            acc_s1.append(bs[keep])
            acc_zs.append((bc * bz)[keep])
            collected += int(np.sum(keep))
        s1 = np.concatenate(acc_s1)[:num_samples]
        z_signed = np.concatenate(acc_zs)[:num_samples]

    k_native = int(np.max(z_signed) - np.min(z_signed) + 1)
    bins = _choose_safe_bins(len(np.unique(s1)), k_native, num_samples, max_bins=256)
    mi_stats = compute_mutual_information_robust(
        s_vec=s1,
        out_vec=z_signed,
        num_bins=bins,
        n_permutations=n_permutations,
        seed=seed,
    )
    shifted = z_signed - int(np.min(z_signed))
    chi2_p = _uniform_chi2_p_value(shifted, k_native, max_bins=min(256, k_native))

    if apply_rejection:
        return {
            "experiment_id": "NC_DSA_ValidRejection",
            "suite": "dsa",
            "description": "ML-DSA con muestreo por rechazo FIPS 204 valido (|z| <= gamma1 - eta)",
            "fault_rate": 0.0,
            "num_samples": int(num_samples),
            "expected_detection": False,
            "chi2_p_value": chi2_p,
            **mi_stats,
        }
    return {
        "experiment_id": "PC_DSA_MissingRejection",
        "suite": "dsa",
        "description": "ML-DSA sin rechazo de frontera (z = y + c*s1 filtra signo y magnitud de s1)",
        "fault_rate": 1.0,
        "num_samples": int(num_samples),
        "expected_detection": True,
        "chi2_p_value": chi2_p,
        **mi_stats,
    }


def _simulate_dsa_decompose_sign_leak(
    num_samples: int,
    leakage_rate: float,
    n_permutations: int,
    seed: int,
    q: int = 8380417,
    gamma2: int = 95232,
    eta: int = 2,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    s1 = rng.integers(-eta, eta + 1, size=num_samples, dtype=np.int64)
    y = rng.integers(0, q, size=num_samples, dtype=np.int64)
    c = rng.choice(np.array([-1, 0, 1], dtype=np.int64), size=num_samples)
    r = (y + c * s1) % q
    _, r0 = decompose_fips204(r, gamma2, q)

    fault_mask = rng.random(num_samples) < leakage_rate
    r0_faulty = np.where(
        fault_mask & (s1 > 0),
        np.abs(r0),
        np.where(fault_mask & (s1 < 0), -np.abs(r0), r0),
    )

    k_native = 2 * gamma2 + 1
    r0_idx = (r0_faulty + gamma2).astype(np.int64)
    bins = _choose_safe_bins(len(np.unique(s1)), k_native, num_samples, max_bins=256)
    mi_stats = compute_mutual_information_robust(
        s_vec=s1,
        out_vec=r0_idx,
        num_bins=bins,
        n_permutations=n_permutations,
        seed=seed,
    )
    chi2_p = _uniform_chi2_p_value(r0_idx, k_native, max_bins=256)
    return {
        "experiment_id": "PC_DSA_DecomposeSignLeak",
        "suite": "dsa",
        "description": f"ML-DSA-44 Decompose r0 con fuga de signo del {int(leakage_rate * 100)}% correlacionada con s1",
        "fault_rate": float(leakage_rate),
        "num_samples": int(num_samples),
        "expected_detection": True,
        "chi2_p_value": chi2_p,
        **mi_stats,
    }


def _simulate_dsa_power2round_leak(
    num_samples: int,
    n_permutations: int,
    seed: int,
    leakage_rate: float = 0.10,
    q: int = 8380417,
    d: int = 13,
    eta: int = 2,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    l_dim = 4
    s1_vec = rng.integers(-eta, eta + 1, size=(num_samples, l_dim), dtype=np.int64)
    mask_zero = np.all(s1_vec == 0, axis=1)
    if np.any(mask_zero):
        s1_vec[mask_zero, 0] = 1
    a_vec = rng.integers(0, q, size=(num_samples, l_dim), dtype=np.int64)
    s2 = rng.integers(-eta, eta + 1, size=num_samples, dtype=np.int64)
    t = (np.sum(a_vec * s1_vec, axis=1) + s2) % q
    _, t0 = power2round_fips204(t, d=d, q=q)

    half = 1 << (d - 1)
    fault_mask = rng.random(num_samples) < leakage_rate
    t0_faulty = np.where(
        fault_mask & (s2 > 0),
        np.abs(t0),
        np.where(fault_mask & (s2 < 0), -np.abs(t0), t0),
    )
    t0_faulty = np.clip(t0_faulty, -(half - 1), half)

    k_native = 1 << d
    t0_idx = (t0_faulty + (half - 1)).astype(np.int64)
    k_x = max(len(np.unique(s1_vec[:, 0])), len(np.unique(s2)))
    bins = _choose_safe_bins(k_x, k_native, num_samples, max_bins=256)

    mi_s1 = compute_mutual_information_robust(
        s_vec=s1_vec[:, 0], out_vec=t0_idx, num_bins=bins, n_permutations=n_permutations, seed=seed
    )
    mi_s2 = compute_mutual_information_robust(
        s_vec=s2, out_vec=t0_idx, num_bins=bins, n_permutations=n_permutations, seed=seed
    )
    p_agg = float(aggregate_sweep_p_value([mi_s1["empirical_p_value"], mi_s2["empirical_p_value"]]))
    best = mi_s2 if mi_s2["empirical_p_value"] <= mi_s1["empirical_p_value"] else mi_s1
    chi2_p = _uniform_chi2_p_value(t0_idx, k_native, max_bins=256)

    res = dict(best)
    res["empirical_p_value"] = p_agg
    return {
        "experiment_id": "PC_DSA_Power2RoundLeak",
        "suite": "dsa",
        "description": f"ML-DSA-44 Power2Round t0 con fuga de signo del {int(leakage_rate * 100)}% correlacionada con s2",
        "fault_rate": float(leakage_rate),
        "num_samples": int(num_samples),
        "expected_detection": True,
        "chi2_p_value": chi2_p,
        **res,
    }


def _simulate_dsa_makehint_leak(
    num_samples: int,
    n_permutations: int,
    seed: int,
    leakage_rate: float = 0.05,
    q: int = 8380417,
    gamma2: int = 95232,
    eta: int = 2,
    gamma1: int = 131072,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    l_dim = 4
    s1_vec = rng.integers(-eta, eta + 1, size=(num_samples, l_dim), dtype=np.int64)
    s2_vec = rng.integers(-eta, eta + 1, size=(num_samples, l_dim), dtype=np.int64)
    mask_zero = np.all(s1_vec == 0, axis=1)
    if np.any(mask_zero):
        s1_vec[mask_zero, 0] = 1

    a_vec = rng.integers(0, q, size=(num_samples, l_dim), dtype=np.int64)
    t = (np.sum(a_vec * s1_vec, axis=1) + s2_vec[:, 0]) % q
    _, t0 = power2round_fips204(t, d=13, q=q)

    y_vec = rng.integers(-gamma1 + 1, gamma1 + 1, size=(num_samples, l_dim), dtype=np.int64)
    w = np.sum(a_vec * y_vec, axis=1) % q
    c = rng.choice(np.array([-1, 0, 1], dtype=np.int64), size=num_samples)

    h_clean = make_hint_fips204(-c * t0, (w - c * s2_vec[:, 0] + c * t0) % q, gamma2=gamma2, q=q)
    fault_mask = rng.random(num_samples) < leakage_rate
    h_faulty = np.where(fault_mask & (s2_vec[:, 0] > 0), 1, h_clean)

    mi_s1 = compute_mutual_information_robust(
        s_vec=s1_vec[:, 0], out_vec=h_faulty, num_bins=None, n_permutations=n_permutations, seed=seed
    )
    mi_s2 = compute_mutual_information_robust(
        s_vec=s2_vec[:, 0], out_vec=h_faulty, num_bins=None, n_permutations=n_permutations, seed=seed
    )
    p_agg = float(aggregate_sweep_p_value([mi_s1["empirical_p_value"], mi_s2["empirical_p_value"]]))
    best = mi_s2 if mi_s2["empirical_p_value"] <= mi_s1["empirical_p_value"] else mi_s1
    chi2_p = _uniform_chi2_p_value(h_faulty, 2, max_bins=2)

    res = dict(best)
    res["empirical_p_value"] = p_agg
    return {
        "experiment_id": "PC_DSA_MakeHintLeak",
        "suite": "dsa",
        "description": f"ML-DSA-44 MakeHint h con fuga condicional del {int(leakage_rate * 100)}% cuando s2 > 0",
        "fault_rate": float(leakage_rate),
        "num_samples": int(num_samples),
        "expected_detection": True,
        "chi2_p_value": chi2_p,
        **res,
    }


def run_positive_controls_suite(
    mode: str = "fast_demo",
    num_samples: int | None = None,
    n_permutations: int | None = None,
    seed: int = 42,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """
    Ejecuta el benchmark de 6 controles positivos (bugs inyectados) y 2 controles
    negativos limpios emparejados aplicando BH-FDR con alpha=0.05.
    """
    if mode not in ("fast_demo", "full_paper"):
        raise ValueError(f"Modo desconocido: {mode}. Use 'fast_demo' o 'full_paper'.")

    n_val = int(num_samples if num_samples is not None else (50000 if mode == "full_paper" else 10000))
    p_val = int(n_permutations if n_permutations is not None else (500 if mode == "full_paper" else 250))

    results = [
        _simulate_lwe_subgroup_control(
            q=3330,
            modulus=6,
            num_samples=n_val,
            n_permutations=p_val,
            seed=seed,
            expected_detection=True,
            exp_id="PC_LWE_SubgroupCollapse",
            description="LWE proyectado mod 6 con q=3330 no coprimo (gcd=6, colapso de subgrupo, eta=1)",
        ),
        _simulate_lwe_subgroup_control(
            q=3329,
            modulus=6,
            num_samples=n_val,
            n_permutations=p_val,
            seed=seed + 1,
            expected_detection=False,
            exp_id="NC_LWE_CoprimeClean",
            description="LWE proyectado mod 6 con q=3329 coprimo limpio (gcd=1, eta=1)",
        ),
        _simulate_kem_compress_bit_leak(
            num_samples=n_val,
            n_permutations=p_val,
            seed=seed + 2,
            leakage_rate=0.10,
        ),
        _simulate_dsa_rejection_control(
            num_samples=n_val,
            n_permutations=p_val,
            seed=seed + 3,
            apply_rejection=False,
        ),
        _simulate_dsa_rejection_control(
            num_samples=n_val,
            n_permutations=p_val,
            seed=seed + 4,
            apply_rejection=True,
        ),
        _simulate_dsa_decompose_sign_leak(
            num_samples=n_val,
            leakage_rate=0.10,
            n_permutations=p_val,
            seed=seed + 5,
        ),
        _simulate_dsa_power2round_leak(
            num_samples=n_val,
            n_permutations=p_val,
            seed=seed + 6,
            leakage_rate=0.10,
        ),
        _simulate_dsa_makehint_leak(
            num_samples=n_val,
            n_permutations=p_val,
            seed=seed + 7,
            leakage_rate=0.05,
        ),
    ]

    adjusted = apply_fdr_control(
        results,
        alpha=alpha,
        family_scope="positive_controls_validation",
        p_value_key="empirical_p_value",
    )

    positives = 0
    negatives = 0
    detected_positives = 0
    false_positives = 0

    for res in adjusted:
        detected = not bool(res["is_safe"])
        expected = bool(res["expected_detection"])
        res["detected"] = detected
        res["outcome_matches"] = (detected == expected)
        if expected:
            positives += 1
            if detected:
                detected_positives += 1
        else:
            negatives += 1
            if detected:
                false_positives += 1

    tpr = float(detected_positives / positives) if positives > 0 else 0.0
    fpr = float(false_positives / negatives) if negatives > 0 else 0.0

    return {
        "results": adjusted,
        "summary": {
            "mode": mode,
            "num_samples": n_val,
            "n_permutations": p_val,
            "alpha": float(alpha),
            "total": len(adjusted),
            "positives": positives,
            "negatives": negatives,
            "detected_positives": detected_positives,
            "false_positives": false_positives,
            "tpr": tpr,
            "fpr": fpr,
            "all_passed": bool(tpr == 1.0 and fpr == 0.0),
        },
    }


def evaluate_detection_power(
    leakage_rates: tuple[float, ...] = (0.0, 0.02, 0.04, 0.08, 0.12),
    num_samples: int = 10000,
    n_trials: int = 5,
    n_permutations: int = 100,
    alpha: float = 0.05,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """
    Mide la curva de potencia estadística (tasa de detección empírica) variando
    la tasa de falla epsilon en PC_DSA_DecomposeSignLeak a lo largo de n_trials.
    """
    curve = []
    for idx_rate, rate in enumerate(leakage_rates):
        detections = 0
        mis = []
        p_vals = []
        for trial in range(n_trials):
            trial_seed = seed + idx_rate * 100 + trial
            res = _simulate_dsa_decompose_sign_leak(
                num_samples=num_samples,
                leakage_rate=float(rate),
                n_permutations=n_permutations,
                seed=trial_seed,
            )
            mis.append(float(res["mi_mm_display"]))
            p_vals.append(float(res["empirical_p_value"]))
            if res["empirical_p_value"] <= alpha:
                detections += 1

        curve.append({
            "leakage_rate": float(rate),
            "detection_rate": float(detections / n_trials) if n_trials > 0 else 0.0,
            "mean_mi_bits": float(np.mean(mis)),
            "mean_p_value": float(np.mean(p_vals)),
            "n_trials": int(n_trials),
        })
    return curve


def check_kem_floor_rounding_marginal_bias(
    q: int = 3329,
    d: int = 10,
    num_samples: int = 10000,
    seed: int = 42,
) -> dict[str, Any]:
    """
    Compara Compress_d/Decompress_d exacto (FIPS 203 half-up) frente a un truncado
    defectuoso tipo floor en ambos extremos, verificando sesgo de error medio y Chi2.
    """
    rng = np.random.default_rng(seed)
    x = rng.integers(0, q, size=num_samples, dtype=np.int64)

    sim_exact = simulate_kyber_rounding(x, q=q, d=d)
    comp_exact = sim_exact["compressed"]
    err_exact = sim_exact["rounding_error"]

    comp_buggy = ((x << d) // q) % (1 << d)
    decomp_buggy = ((comp_buggy * q) >> d) % q
    err_buggy = (decomp_buggy - x + (q // 2)) % q - (q // 2)

    bins_d = 1 << d
    unif_pmf = np.full(bins_d, 1.0 / bins_d)

    counts_exact = np.bincount(comp_exact, minlength=bins_d)
    kl_exact = compute_kl_divergence(counts_exact / float(num_samples), unif_pmf)
    _, chi2_p_exact = chisquare(counts_exact, f_exp=np.maximum(unif_pmf * num_samples, 1e-6))

    counts_buggy = np.bincount(comp_buggy, minlength=bins_d)
    kl_buggy = compute_kl_divergence(counts_buggy / float(num_samples), unif_pmf)
    _, chi2_p_buggy = chisquare(counts_buggy, f_exp=np.maximum(unif_pmf * num_samples, 1e-6))

    mean_err_exact = float(np.mean(err_exact))
    mean_err_buggy = float(np.mean(err_buggy))

    return {
        "q": int(q),
        "d": int(d),
        "num_samples": int(num_samples),
        "mean_error_exact": mean_err_exact,
        "kl_exact": float(kl_exact),
        "chi2_p_exact": float(chi2_p_exact),
        "mean_error_buggy": mean_err_buggy,
        "kl_buggy": float(kl_buggy),
        "chi2_p_buggy": float(chi2_p_buggy),
        "exact_unbiased": bool(abs(mean_err_exact) < 0.1),
        "buggy_bias_detected": bool(abs(mean_err_buggy) > 0.5 and float(chi2_p_buggy) < 0.01),
    }


def export_positive_controls_csv(results: list[dict[str, Any]], output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    records = [{k: v for k, v in r.items() if not isinstance(v, (dict, list))} for r in results]
    df = pd.DataFrame(records)
    df.to_csv(out, index=False)
    return out
