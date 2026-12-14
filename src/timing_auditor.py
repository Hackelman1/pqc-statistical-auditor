from __future__ import annotations

import ctypes
import hashlib
import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from transformations.dsa.audit_utils import (
    compute_mutual_information_robust,
    choose_num_bins,
    aggregate_sweep_p_value,
    apply_fdr_control,
)
from transformations.kyber_transformations import compress_q
from transformations.dsa.decompose import decompose_fips204


def _default_harness_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "c_harness"


def _to_finite_1d(values: Any, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError(f"'{name}' debe ser un arreglo 1D (ndim={arr.ndim}).")
    if arr.size == 0:
        raise ValueError(f"'{name}' no puede estar vacío (N=0).")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"'{name}' contiene NaN o valores infinitos.")
    return arr


def welch_t_test(t0: np.ndarray | list[float | int], t1: np.ndarray | list[float | int]) -> dict[str, Any]:
    """
    Ejecuta el test t de dos muestras de Welch (TVLA) sin asumir varianzas iguales.
    """
    a0 = _to_finite_1d(t0, "t0")
    a1 = _to_finite_1d(t1, "t1")
    n0 = len(a0)
    n1 = len(a1)
    if n0 < 2 or n1 < 2:
        raise ValueError(f"Se requieren al menos 2 muestras por clase (n0={n0}, n1={n1}).")

    mean0 = float(np.mean(a0))
    mean1 = float(np.mean(a1))
    var0 = float(np.var(a0, ddof=1))
    var1 = float(np.var(a1, ddof=1))
    std0 = float(math.sqrt(var0))
    std1 = float(math.sqrt(var1))

    if var0 == 0.0 and var1 == 0.0:
        df = float(n0 + n1 - 2)
        if mean0 == mean1:
            t_stat = 0.0
            p_val = 1.0
        else:
            t_stat = math.inf if mean0 > mean1 else -math.inf
            p_val = 0.0
        return {
            "t_stat": t_stat,
            "abs_t": abs(t_stat),
            "df": df,
            "p_value": p_val,
            "mean0": mean0,
            "mean1": mean1,
            "std0": std0,
            "std1": std1,
            "n0": n0,
            "n1": n1,
        }

    se2_0 = var0 / float(n0)
    se2_1 = var1 / float(n1)
    se2_sum = se2_0 + se2_1
    t_stat = (mean0 - mean1) / math.sqrt(se2_sum)

    denom_df = ((se2_0 * se2_0) / float(n0 - 1)) + ((se2_1 * se2_1) / float(n1 - 1))
    df = (se2_sum * se2_sum) / denom_df if denom_df > 0.0 else float(n0 + n1 - 2)
    p_val = float(2.0 * stats.t.sf(abs(t_stat), df=df))

    return {
        "t_stat": float(t_stat),
        "abs_t": float(abs(t_stat)),
        "df": float(df),
        "p_value": p_val,
        "mean0": mean0,
        "mean1": mean1,
        "std0": std0,
        "std1": std1,
        "n0": n0,
        "n1": n1,
    }


def audit_timing_arrays(
    classes: np.ndarray | list[int],
    timings: np.ndarray | list[float | int],
    trace_id: str = "timing_trace",
    operation: str = "generic",
    percentiles: tuple[float, ...] = (100.0, 99.0, 95.0, 90.0, 75.0, 50.0),
    t_threshold: float = 4.5,
    alpha: float = 0.05,
    n_permutations: int = 200,
    seed: int = 42,
) -> dict[str, Any]:
    """
    Audita una traza temporal TVLA (Fixed-vs-Random o dos clases) combinando:
    1. Recorte multi-percentil estilo dudect con test t de Welch y Bonferroni interno.
    2. Test de Kolmogorov-Smirnov de 2 muestras sobre el recorte 95%.
    3. Información Mutua por permutación Add-One consciente de densidad sobre clases y latencias.
    """
    cls_raw = _to_finite_1d(classes, "classes")
    t_arr = _to_finite_1d(timings, "timings")
    if len(cls_raw) != len(t_arr):
        raise ValueError(f"Longitudes incompatibles: classes ({len(cls_raw)}) != timings ({len(t_arr)}).")

    unique_cls, cls_bin = np.unique(cls_raw, return_inverse=True)
    if len(unique_cls) != 2:
        raise ValueError(
            f"Se requieren exactamente 2 clases distintas para auditoría temporal TVLA (encontradas: {len(unique_cls)})."
        )

    n_total = len(t_arr)
    crops = []
    crop_95_data = None

    for pct in percentiles:
        if pct >= 100.0:
            mask = np.ones(n_total, dtype=bool)
            thresh = float(np.max(t_arr))
        else:
            thresh = float(np.percentile(t_arr, pct))
            mask = t_arr <= thresh

        t0_sub = t_arr[mask & (cls_bin == 0)]
        t1_sub = t_arr[mask & (cls_bin == 1)]
        if len(t0_sub) >= 30 and len(t1_sub) >= 30:
            wt = welch_t_test(t0_sub, t1_sub)
            crops.append({
                "percentile": float(pct),
                "threshold": thresh,
                **wt,
            })
            if abs(pct - 95.0) < 1e-9:
                crop_95_data = (cls_bin[mask], t_arr[mask], t0_sub, t1_sub)

    if not crops:
        t0_full = t_arr[cls_bin == 0]
        t1_full = t_arr[cls_bin == 1]
        wt = welch_t_test(t0_full, t1_full)
        crops.append({"percentile": 100.0, "threshold": float(np.max(t_arr)), **wt})

    best_crop = max(crops, key=lambda c: c["abs_t"])
    max_abs_t = float(best_crop["abs_t"])
    best_pct = float(best_crop["percentile"])
    welch_p_value = float(aggregate_sweep_p_value([c["p_value"] for c in crops]))

    if crop_95_data is not None:
        cls_crop, t_crop, t0_crop, t1_crop = crop_95_data
    else:
        mask_best = t_arr <= best_crop["threshold"]
        cls_crop = cls_bin[mask_best]
        t_crop = t_arr[mask_best]
        t0_crop = t_arr[mask_best & (cls_bin == 0)]
        t1_crop = t_arr[mask_best & (cls_bin == 1)]

    ks_res = stats.ks_2samp(t0_crop, t1_crop)
    ks_stat = float(ks_res.statistic)
    ks_p_value = float(ks_res.pvalue)

    k_y_native = len(np.unique(t_crop))
    if k_y_native <= 1:
        num_bins_mi = None
    else:
        try:
            chosen = choose_num_bins(2, k_y_native, len(t_crop), target_density=50.0)
            if chosen is None:
                num_bins_mi = None if k_y_native <= 64 else 64
            else:
                num_bins_mi = min(64, max(8, chosen))
        except ValueError:
            num_bins_mi = 8

    mi_stats = compute_mutual_information_robust(
        s_vec=cls_crop,
        out_vec=t_crop,
        num_bins=num_bins_mi,
        n_permutations=n_permutations,
        seed=seed,
    )

    empirical_p_value = float(aggregate_sweep_p_value([welch_p_value, mi_stats["empirical_p_value"]]))

    tvla_leak_detected = bool(max_abs_t > t_threshold)
    mi_leak_detected = bool(mi_stats["empirical_p_value"] <= alpha)
    ks_leak_detected = bool(ks_p_value <= 1e-5)
    leak_detected = bool(tvla_leak_detected or mi_leak_detected or ks_leak_detected)
    is_safe = not leak_detected
    status = "PASS" if is_safe else "WARNING"

    crop95_summary = next((c for c in crops if abs(c["percentile"] - 95.0) < 1e-9), best_crop)
    mean0_ref = crop95_summary["mean0"]
    mean1_ref = crop95_summary["mean1"]
    std0_ref = crop95_summary["std0"]
    std1_ref = crop95_summary["std1"]

    if is_safe:
        interpretation = (
            f"Constant-time behavior verified (max_|t|={max_abs_t:.2f} <= {t_threshold}, "
            f"p_mi={mi_stats['empirical_p_value']:.4f}, p_ks={ks_p_value:.4e}) [PASS]"
        )
    else:
        reasons = []
        if tvla_leak_detected:
            reasons.append(f"TVLA |t|={max_abs_t:.2f}>{t_threshold} @p{best_pct:.0f}")
        if mi_leak_detected:
            reasons.append(f"MI={mi_stats['mi_mm_display']:.5f} bits (p={mi_stats['empirical_p_value']:.4f})")
        if ks_leak_detected:
            reasons.append(f"KS={ks_stat:.4f} (p={ks_p_value:.2e})")
        interpretation = f"WARNING: Timing side-channel leakage detected ({'; '.join(reasons)}) [WARNING]"

    report_lines = [
        f"Timing Trace: {trace_id} (operation={operation}, N={n_total})",
        f"dudect 95%-crop stats: mean0={mean0_ref:.2f}±{std0_ref:.2f}, mean1={mean1_ref:.2f}±{std1_ref:.2f}",
        f"TVLA Welch sweep: max_|t|={max_abs_t:.2f} (best_pct={best_pct:.0f}%), p_welch_bonf={welch_p_value:.4e}",
        f"Distribution checks (95% crop): KS={ks_stat:.4f} (p={ks_p_value:.4e}), MI_MM={mi_stats['mi_mm_display']:.6f} bits (p_perm={mi_stats['empirical_p_value']:.4f})",
        f"Security interpretation: {interpretation}",
    ]

    return {
        "experiment_id": trace_id,
        "suite": "timing_tvla",
        "operation": operation,
        "num_samples": int(n_total),
        "max_abs_t": max_abs_t,
        "best_percentile": best_pct,
        "welch_p_value": welch_p_value,
        "mean0": float(mean0_ref),
        "mean1": float(mean1_ref),
        "std0": float(std0_ref),
        "std1": float(std1_ref),
        "ks_stat": ks_stat,
        "ks_p_value": ks_p_value,
        "mi_mm_raw": mi_stats["mi_mm_raw"],
        "mi_mm_display": mi_stats["mi_mm_display"],
        "mi_p_value": mi_stats["empirical_p_value"],
        "empirical_p_value": empirical_p_value,
        "tvla_leak_detected": tvla_leak_detected,
        "mi_leak_detected": mi_leak_detected,
        "ks_leak_detected": ks_leak_detected,
        "leak_detected": leak_detected,
        "is_safe": is_safe,
        "status": status,
        "per_percentile": crops,
        "interpretation": interpretation,
        "formatted_report": "\n".join(report_lines),
    }


def _infer_timing_format(path: Path, fmt: str) -> str:
    if fmt != "auto":
        f = fmt.lower().lstrip(".")
        if f not in ("csv", "json", "npz"):
            raise ValueError(f"Formato no soportado: {fmt}")
        return f
    suf = path.suffix.lower().lstrip(".")
    if suf not in ("csv", "json", "npz"):
        raise ValueError(f"No se pudo inferir formato desde '{path.name}'")
    return suf


def export_timing_trace(
    path: str | Path,
    classes: np.ndarray | list[int],
    timings: np.ndarray | list[float | int],
    fmt: str = "auto",
    metadata: dict[str, Any] | None = None,
) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    detected_fmt = _infer_timing_format(out, fmt)

    c_arr = _to_finite_1d(classes, "classes").astype(np.int64)
    t_arr = _to_finite_1d(timings, "timings")
    if len(c_arr) != len(t_arr):
        raise ValueError(f"Longitudes incompatibles: classes ({len(c_arr)}) != timings ({len(t_arr)}).")

    meta = dict(metadata or {})
    if detected_fmt == "csv":
        pd.DataFrame({"class": c_arr, "timing_cycles": t_arr}).to_csv(out, index=False)
    elif detected_fmt == "json":
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"metadata": meta, "class": c_arr.tolist(), "timing_cycles": t_arr.tolist()}, f)
    else:
        np.savez(out, **{"class": c_arr, "timing_cycles": t_arr, "metadata_json": np.array(json.dumps(meta))})
    return out


def load_timing_trace(
    path: str | Path,
    fmt: str = "auto",
    class_col: str = "class",
    timing_col: str = "timing_cycles",
) -> dict[str, Any]:
    in_path = Path(path)
    if not in_path.exists():
        raise FileNotFoundError(f"Archivo de traza temporal no encontrado: {in_path}")
    detected_fmt = _infer_timing_format(in_path, fmt)

    metadata: dict[str, Any] = {}
    fallback_t_cols = (timing_col, "timing_cycles", "timing_ns", "timing")

    if detected_fmt == "csv":
        df = pd.read_csv(in_path)
        if class_col not in df.columns:
            raise ValueError(f"Columna '{class_col}' no encontrada en CSV: {list(df.columns)}")
        chosen_t = next((c for c in fallback_t_cols if c in df.columns), None)
        if chosen_t is None:
            raise ValueError(f"No se encontró columna de tiempo {fallback_t_cols} en CSV: {list(df.columns)}")
        c_arr = _to_finite_1d(df[class_col].to_numpy(), class_col)
        t_arr = _to_finite_1d(df[chosen_t].to_numpy(), chosen_t)

    elif detected_fmt == "json":
        with open(in_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("El JSON de traza temporal debe ser un objeto.")
        if isinstance(data.get("metadata"), dict):
            metadata = dict(data["metadata"])
        if class_col not in data:
            raise ValueError(f"Clave '{class_col}' no encontrada en JSON.")
        chosen_t = next((k for k in fallback_t_cols if k in data), None)
        if chosen_t is None:
            raise ValueError(f"No se encontró clave de tiempo {fallback_t_cols} en JSON.")
        c_arr = _to_finite_1d(data[class_col], class_col)
        t_arr = _to_finite_1d(data[chosen_t], chosen_t)

    else:
        with np.load(in_path, allow_pickle=False) as npz:
            if class_col not in npz:
                raise ValueError(f"Arreglo '{class_col}' no encontrado en NPZ: {list(npz.files)}")
            chosen_t = next((k for k in fallback_t_cols if k in npz), None)
            if chosen_t is None:
                raise ValueError(f"No se encontró arreglo de tiempo {fallback_t_cols} en NPZ: {list(npz.files)}")
            c_arr = _to_finite_1d(npz[class_col], class_col)
            t_arr = _to_finite_1d(npz[chosen_t], chosen_t)
            if "metadata_json" in npz:
                try:
                    metadata = json.loads(str(npz["metadata_json"].item()))
                except (ValueError, json.JSONDecodeError):
                    metadata = {}

    if len(c_arr) != len(t_arr):
        raise ValueError(f"Longitudes incompatibles: {len(c_arr)} != {len(t_arr)}")

    return {"classes": c_arr, "timings": t_arr, "metadata": metadata}


def audit_timing_trace_file(
    path: str | Path,
    fmt: str = "auto",
    class_col: str = "class",
    timing_col: str = "timing_cycles",
    t_threshold: float = 4.5,
    alpha: float = 0.05,
    n_permutations: int = 200,
    seed: int = 42,
) -> dict[str, Any]:
    in_path = Path(path)
    loaded = load_timing_trace(in_path, fmt=fmt, class_col=class_col, timing_col=timing_col)
    meta = loaded.get("metadata", {})
    res = audit_timing_arrays(
        classes=loaded["classes"],
        timings=loaded["timings"],
        trace_id=in_path.stem,
        operation=str(meta.get("operation", "external_timing")),
        t_threshold=t_threshold,
        alpha=alpha,
        n_permutations=n_permutations,
        seed=seed,
    )
    res["source_file"] = str(in_path)
    return res


def audit_timing_directory(
    directory: str | Path,
    fmt: str = "auto",
    class_col: str = "class",
    timing_col: str = "timing_cycles",
    t_threshold: float = 4.5,
    alpha: float = 0.05,
    n_permutations: int = 200,
    seed: int = 42,
) -> dict[str, Any]:
    dir_path = Path(directory)
    if not dir_path.is_dir():
        raise NotADirectoryError(f"No es un directorio válido: {dir_path}")

    files = sorted(
        p for p in dir_path.iterdir()
        if p.is_file() and p.suffix.lower() in (".csv", ".json", ".npz")
    )
    if not files:
        raise ValueError(f"No se encontraron archivos temporales (.csv/.json/.npz) en '{dir_path}'.")

    results = []
    for idx, fpath in enumerate(files):
        res = audit_timing_trace_file(
            fpath,
            fmt=fmt,
            class_col=class_col,
            timing_col=timing_col,
            t_threshold=t_threshold,
            alpha=alpha,
            n_permutations=n_permutations,
            seed=seed + idx,
        )
        results.append(res)

    adjusted = apply_fdr_control(
        results,
        alpha=alpha,
        family_scope="timing_tvla_global",
        p_value_key="empirical_p_value",
    )
    for r in adjusted:
        combined_leak = bool((not r["is_safe"]) or r["tvla_leak_detected"] or r["ks_leak_detected"])
        r["leak_detected"] = combined_leak
        r["is_safe"] = not combined_leak
        r["status"] = "PASS" if r["is_safe"] else "WARNING"

    passed = sum(1 for r in adjusted if r["is_safe"])
    warnings = len(adjusted) - passed
    return {
        "results": adjusted,
        "summary": {
            "total": len(adjusted),
            "passed": passed,
            "warnings": warnings,
            "alpha": float(alpha),
        },
    }


def run_timing_synthetic_controls(
    num_samples: int = 20000,
    n_permutations: int = 200,
    seed: int = 42,
    alpha: float = 0.05,
    t_threshold: float = 4.5,
) -> dict[str, Any]:
    """
    Ejecuta 4 controles temporales sintéticos deterministas con picos pesados de SO (+4000 ciclos):
    - TIMING_NC_ConstantTime (limpio)
    - TIMING_PC_MeanShift_KyberSlash (desplazamiento +12 ciclos oculto bajo picos)
    - TIMING_PC_BimodalBranch (rama lenta +35 ciclos en 15% de clase 1)
    - TIMING_PC_VarianceOnlyLeak (misma media 100, std 5 vs 20 capturada por KS/MI)
    """
    specs = [
        ("TIMING_NC_ConstantTime", False, "constant_time", seed),
        ("TIMING_PC_MeanShift_KyberSlash", True, "mean_shift", seed + 1),
        ("TIMING_PC_BimodalBranch", True, "bimodal_branch", seed + 2),
        ("TIMING_PC_VarianceOnlyLeak", True, "variance_only", seed + 3),
    ]

    results = []
    for trace_id, expected_det, kind, s_val in specs:
        rng = np.random.default_rng(s_val)
        cls = rng.integers(0, 2, size=num_samples, dtype=np.int64)
        base = rng.normal(loc=100.0, scale=5.0, size=num_samples)

        if kind == "mean_shift":
            base = np.where(cls == 1, base + 12.0, base)
        elif kind == "bimodal_branch":
            slow_mask = (cls == 1) & (rng.random(num_samples) < 0.15)
            base = np.where(slow_mask, base + 35.0, base)
        elif kind == "variance_only":
            base_c1 = rng.normal(loc=100.0, scale=20.0, size=num_samples)
            base = np.where(cls == 1, base_c1, base)

        os_spikes = rng.random(num_samples) < 0.05
        timings = np.maximum(1.0, base + np.where(os_spikes, 4000.0, 0.0))

        audit_res = audit_timing_arrays(
            classes=cls,
            timings=timings,
            trace_id=trace_id,
            operation=kind,
            t_threshold=t_threshold,
            alpha=alpha,
            n_permutations=n_permutations,
            seed=s_val,
        )
        audit_res["expected_detection"] = expected_det
        results.append(audit_res)

    adjusted = apply_fdr_control(
        results,
        alpha=alpha,
        family_scope="timing_synthetic_controls",
        p_value_key="empirical_p_value",
    )

    positives = 0
    negatives = 0
    detected_positives = 0
    false_positives = 0
    for r in adjusted:
        detected = bool((not r["is_safe"]) or r["tvla_leak_detected"] or r["ks_leak_detected"])
        expected = bool(r["expected_detection"])
        r["detected"] = detected
        r["outcome_matches"] = (detected == expected)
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
            "num_samples": int(num_samples),
            "n_permutations": int(n_permutations),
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


def build_c_harness(harness_dir: str | Path | None = None) -> dict[str, Path]:
    hdir = Path(harness_dir) if harness_dir is not None else _default_harness_dir()
    if not hdir.is_dir():
        raise FileNotFoundError(f"Directorio c_harness no encontrado: {hdir}")

    proc = subprocess.run(
        ["make", "-C", str(hdir)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Fallo compilando c_harness:\n{proc.stdout}\n{proc.stderr}")

    lib_path = hdir / "libpqc_ops.so"
    bench_path = hdir / "pqc_timing_bench"
    if not lib_path.exists() or not bench_path.exists():
        raise RuntimeError("Faltan libpqc_ops.so o pqc_timing_bench tras make.")

    return {"harness_dir": hdir, "lib_path": lib_path, "bench_path": bench_path}


def _shake256_ints_local(label: bytes, count: int, modulus: int) -> list[int]:
    digest = hashlib.shake_256(label).digest(count * 4)
    return [
        int.from_bytes(digest[4 * i : 4 * (i + 1)], "little") % modulus
        for i in range(count)
    ]


def validate_c_harness_kat(harness_dir: str | Path | None = None) -> dict[str, Any]:
    """
    Compila (si es necesario) c_harness/ y valida por ctypes que ambas variantes (ct y vuln)
    coinciden bit a bit con FIPS 203 Compress_d y FIPS 204 Decompose.
    """
    built = build_c_harness(harness_dir)
    lib = ctypes.CDLL(str(built["lib_path"]))

    lib.kyber_compress_ct.argtypes = [ctypes.c_uint16, ctypes.c_int]
    lib.kyber_compress_ct.restype = ctypes.c_uint16
    lib.kyber_compress_vuln.argtypes = [ctypes.c_uint16, ctypes.c_int]
    lib.kyber_compress_vuln.restype = ctypes.c_uint16

    lib.mldsa_decompose_ct.argtypes = [
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
    ]
    lib.mldsa_decompose_vuln.argtypes = [
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
    ]

    checks = []
    total_vectors = 0

    # 1. ML-KEM Compress_d exhaustivo en Z_3329 + desbordamientos uint16
    kem_mismatches = []
    kem_vectors = 0
    x_inputs = list(range(3329)) + [3329, 3330, 4000, 6657, 6658, 65535]
    for d in (1, 4, 5, 10, 11):
        for x in x_inputs:
            kem_vectors += 1
            exp = compress_q(x, 3329, d)
            got_ct = int(lib.kyber_compress_ct(x, d))
            got_vn = int(lib.kyber_compress_vuln(x, d))
            if got_ct != exp:
                kem_mismatches.append(f"kyber_compress_ct({x}, d={d}): {got_ct} != {exp}")
                break
            if got_vn != exp:
                kem_mismatches.append(f"kyber_compress_vuln({x}, d={d}): {got_vn} != {exp}")
                break
    total_vectors += kem_vectors
    checks.append({
        "check_id": "C_FIPS203_Compress_CT_vs_Vuln",
        "passed": len(kem_mismatches) == 0,
        "vectors_checked": kem_vectors,
        "mismatches": kem_mismatches[:10],
    })

    # 2. ML-DSA Decompose fronteras + 4096 muestras SHAKE256 por gamma2
    dsa_mismatches = []
    dsa_vectors = 0
    q_dsa = 8380417
    r1_ct, r0_ct = ctypes.c_int32(), ctypes.c_int32()
    r1_vn, r0_vn = ctypes.c_int32(), ctypes.c_int32()

    for gamma2 in (95232, 261888):
        boundaries = [
            -q_dsa - 1, -q_dsa, -1, 0, 1, gamma2 - 1, gamma2, gamma2 + 1,
            2 * gamma2 - 1, 2 * gamma2, q_dsa - 1 - gamma2, q_dsa - 2, q_dsa - 1, q_dsa, 10000000,
        ]
        samples = boundaries + _shake256_ints_local(f"c-kat-decompose-{gamma2}".encode(), 4096, q_dsa)
        for r in samples:
            dsa_vectors += 1
            exp_r1, exp_r0 = decompose_fips204(r, gamma2, q_dsa)
            lib.mldsa_decompose_ct(r, gamma2, ctypes.byref(r1_ct), ctypes.byref(r0_ct))
            lib.mldsa_decompose_vuln(r, gamma2, ctypes.byref(r1_vn), ctypes.byref(r0_vn))
            if (r1_ct.value, r0_ct.value) != (exp_r1, exp_r0):
                dsa_mismatches.append(
                    f"mldsa_decompose_ct({r}, g2={gamma2}): ({r1_ct.value},{r0_ct.value}) != ({exp_r1},{exp_r0})"
                )
                break
            if (r1_vn.value, r0_vn.value) != (exp_r1, exp_r0):
                dsa_mismatches.append(
                    f"mldsa_decompose_vuln({r}, g2={gamma2}): ({r1_vn.value},{r0_vn.value}) != ({exp_r1},{exp_r0})"
                )
                break

    total_vectors += dsa_vectors
    checks.append({
        "check_id": "C_FIPS204_Decompose_CT_vs_Vuln",
        "passed": len(dsa_mismatches) == 0,
        "vectors_checked": dsa_vectors,
        "mismatches": dsa_mismatches[:10],
    })

    return {
        "all_passed": all(c["passed"] for c in checks),
        "checks": checks,
        "total_vectors": total_vectors,
    }


def run_c_harness_timing_audit(
    operation: str = "kyber_compress",
    num_samples: int = 10000,
    reps: int = 64,
    seed: int = 42,
    n_permutations: int = 200,
    harness_dir: str | Path | None = None,
) -> dict[str, Any]:
    """
    Compila c_harness/, ejecuta pqc_timing_bench sobre las variantes 'ct' y 'vuln'
    y audita ambas trazas reales mediante TVLA/dudect + KS + MI por permutación.
    """
    if operation not in ("kyber_compress", "mldsa_decompose"):
        raise ValueError(f"Operación desconocida: {operation}. Use 'kyber_compress' o 'mldsa_decompose'.")

    built = build_c_harness(harness_dir)
    bench_bin = str(built["bench_path"])

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        ct_csv = tmp_path / f"{operation}_ct.csv"
        vuln_csv = tmp_path / f"{operation}_vuln.csv"

        for variant, out_file, s_val in (
            ("ct", ct_csv, seed),
            ("vuln", vuln_csv, seed + 1),
        ):
            proc = subprocess.run(
                [bench_bin, operation, variant, str(num_samples), str(reps), str(s_val), str(out_file)],
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"Error ejecutando pqc_timing_bench {operation} {variant}:\n{proc.stderr}"
                )

        res_ct = audit_timing_trace_file(
            ct_csv,
            n_permutations=n_permutations,
            seed=seed,
        )
        res_ct["experiment_id"] = f"{operation}_ct"
        res_ct["operation"] = operation

        res_vuln = audit_timing_trace_file(
            vuln_csv,
            n_permutations=n_permutations,
            seed=seed + 1,
        )
        res_vuln["experiment_id"] = f"{operation}_vuln"
        res_vuln["operation"] = operation

    ratio = float(res_vuln["max_abs_t"] / max(res_ct["max_abs_t"], 1e-6))
    return {
        "operation": operation,
        "num_samples": int(num_samples),
        "reps": int(reps),
        "ct": res_ct,
        "vuln": res_vuln,
        "vuln_detected": bool(res_vuln["leak_detected"]),
        "separation_ratio": ratio,
    }
