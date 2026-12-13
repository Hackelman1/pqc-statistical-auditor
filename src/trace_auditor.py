from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from scipy.stats import chisquare

from transformations.dsa.audit_utils import (
    compute_mutual_information_robust,
    choose_num_bins,
    apply_fdr_control,
)
from transformations.kyber_transformations import (
    coefficient_unpack,
    compute_kl_divergence,
)


def _infer_format(path: Path, fmt: str) -> str:
    if fmt != "auto":
        fmt_l = fmt.lower().lstrip(".")
        if fmt_l not in ("json", "csv", "npz"):
            raise ValueError(f"Formato no soportado: {fmt}. Use 'json', 'csv' o 'npz'.")
        return fmt_l
    suffix = path.suffix.lower().lstrip(".")
    if suffix not in ("json", "csv", "npz"):
        raise ValueError(f"No se pudo inferir el formato desde '{path.name}'. Especifique fmt.")
    return suffix


def _to_numeric_1d(values: Any, name: str) -> np.ndarray:
    arr = np.asarray(values)
    if arr.ndim != 1:
        raise ValueError(f"'{name}' debe ser un arreglo 1D (se recibió ndim={arr.ndim}).")
    if arr.size == 0:
        raise ValueError(f"'{name}' no puede estar vacío (N=0).")
    if not np.issubdtype(arr.dtype, np.number):
        try:
            arr = arr.astype(np.float64)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"'{name}' contiene valores no numéricos.") from exc
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"'{name}' contiene NaN o valores infinitos.")
    if np.issubdtype(arr.dtype, np.integer):
        return arr.astype(np.int64)
    if np.all(np.equal(np.mod(arr, 1.0), 0.0)) and np.max(np.abs(arr)) < 2**53:
        return arr.astype(np.int64)
    return arr.astype(np.float64)


def _unpack_hex_payload(payload: str | list[str], d: int, length: int | None) -> np.ndarray:
    if isinstance(payload, str):
        raw = bytes.fromhex(payload.strip())
        target_len = length if length is not None else (len(raw) * 8) // d
        return coefficient_unpack(raw, d=d, length=target_len)
    if isinstance(payload, list):
        chunks = []
        for item in payload:
            raw = bytes.fromhex(str(item).strip())
            target_len = length if length is not None else (len(raw) * 8) // d
            chunks.append(coefficient_unpack(raw, d=d, length=target_len))
        return np.concatenate(chunks) if chunks else np.array([], dtype=np.int64)
    raise ValueError("El payload hexadecimal debe ser una cadena hex o una lista de cadenas hex.")


def export_external_trace(
    path: str | Path,
    secret: np.ndarray | list[float | int],
    observation: np.ndarray | list[float | int],
    fmt: str = "auto",
    metadata: dict[str, Any] | None = None,
) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    detected_fmt = _infer_format(out_path, fmt)

    s_arr = _to_numeric_1d(secret, "secret")
    o_arr = _to_numeric_1d(observation, "observation")
    if len(s_arr) != len(o_arr):
        raise ValueError(f"Longitudes incompatibles: secret ({len(s_arr)}) != observation ({len(o_arr)}).")

    meta = dict(metadata or {})
    if detected_fmt == "json":
        payload = {
            "metadata": meta,
            "secret": s_arr.tolist(),
            "observation": o_arr.tolist(),
        }
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f)
    elif detected_fmt == "csv":
        df = pd.DataFrame({"secret": s_arr, "observation": o_arr})
        df.to_csv(out_path, index=False)
    else:
        np.savez(
            out_path,
            secret=s_arr,
            observation=o_arr,
            metadata_json=np.array(json.dumps(meta)),
        )
    return out_path


def load_external_trace(
    path: str | Path,
    fmt: str = "auto",
    secret_col: str = "secret",
    observation_col: str = "observation",
    unpack_d: int | None = None,
    unpack_length: int | None = None,
) -> dict[str, Any]:
    in_path = Path(path)
    if not in_path.exists():
        raise FileNotFoundError(f"Archivo de traza no encontrado: {in_path}")
    detected_fmt = _infer_format(in_path, fmt)

    metadata: dict[str, Any] = {}
    if detected_fmt == "json":
        with open(in_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("El JSON de traza externa debe ser un objeto con campos 'secret' y 'observation'.")
        if isinstance(data.get("metadata"), dict):
            metadata = dict(data["metadata"])

        eff_d = int(unpack_d if unpack_d is not None else metadata.get("d", 12))

        if observation_col in data:
            obs_raw = data[observation_col]
        else:
            hex_key = next(
                (k for k in ("observation_hex", "ciphertext_hex", "public_key_hex") if k in data),
                None,
            )
            if hex_key is None:
                raise ValueError(
                    f"El JSON no contiene '{observation_col}' ni campo hex ('observation_hex', 'ciphertext_hex', 'public_key_hex')."
                )
            obs_raw = _unpack_hex_payload(data[hex_key], d=eff_d, length=unpack_length)

        if secret_col in data:
            sec_raw = data[secret_col]
        elif "secret_hex" in data:
            sec_d = int(metadata.get("secret_d", eff_d))
            sec_raw = _unpack_hex_payload(data["secret_hex"], d=sec_d, length=unpack_length)
        else:
            raise ValueError(f"El JSON no contiene '{secret_col}' ni 'secret_hex'.")

        s_arr = _to_numeric_1d(sec_raw, "secret")
        o_arr = _to_numeric_1d(obs_raw, "observation")

    elif detected_fmt == "csv":
        df = pd.read_csv(in_path)
        if secret_col not in df.columns or observation_col not in df.columns:
            raise ValueError(
                f"El CSV debe incluir las columnas '{secret_col}' y '{observation_col}'. Encontradas: {list(df.columns)}"
            )
        s_arr = _to_numeric_1d(df[secret_col].to_numpy(), secret_col)
        o_arr = _to_numeric_1d(df[observation_col].to_numpy(), observation_col)

    else:
        with np.load(in_path, allow_pickle=False) as npz:
            if secret_col not in npz or observation_col not in npz:
                raise ValueError(
                    f"El archivo NPZ debe incluir los arreglos '{secret_col}' y '{observation_col}'. Encontrados: {list(npz.files)}"
                )
            s_arr = _to_numeric_1d(npz[secret_col], secret_col)
            o_arr = _to_numeric_1d(npz[observation_col], observation_col)
            if "metadata_json" in npz:
                try:
                    metadata = json.loads(str(npz["metadata_json"].item()))
                except (ValueError, json.JSONDecodeError):
                    metadata = {}

    if len(s_arr) != len(o_arr):
        raise ValueError(f"Longitudes incompatibles: secret ({len(s_arr)}) != observation ({len(o_arr)}).")

    return {
        "secret": s_arr,
        "observation": o_arr,
        "metadata": metadata,
    }


def _compute_marginal_metrics(obs_arr: np.ndarray) -> dict[str, float]:
    n = len(obs_arr)
    unique_vals, obs_inv, counts_native = np.unique(obs_arr, return_inverse=True, return_counts=True)
    k_y_native = len(unique_vals)

    if k_y_native <= 1:
        return {
            "entropy_bits": 0.0,
            "max_entropy_bits": 0.0,
            "tvd": 0.0,
            "kl_divergence": 0.0,
            "chi2_p_value": 1.0,
        }

    if k_y_native == 2:
        probs = counts_native / float(n)
        nz = probs[probs > 0]
        h_bits = float(-np.sum(nz * np.log2(nz)))
        unif = np.array([0.5, 0.5])
        tvd = float(0.5 * np.sum(np.abs(probs - unif)))
        kl = compute_kl_divergence(probs, unif)

        if float(np.min(probs)) < 0.1 and n >= 100:
            minority_idx = int(np.argmin(counts_native))
            indicator = (obs_inv == minority_idx).astype(np.int64)
            n_chunks = 100
            chunk_size = max(1, n // n_chunks)
            n_used = (n // chunk_size) * chunk_size
            reshaped = indicator[:n_used].reshape(-1, chunk_size)
            chunk_sums = np.sum(reshaped, axis=1)
            mean_cnt = float(np.mean(chunk_sums))
            if mean_cnt > 0 and len(chunk_sums) > 2:
                _, chi2_p = chisquare(chunk_sums, f_exp=np.full(len(chunk_sums), mean_cnt), ddof=1)
            else:
                chi2_p = 1.0
        else:
            _, chi2_p = chisquare(counts_native, f_exp=np.full(2, n / 2.0))

        return {
            "entropy_bits": h_bits,
            "max_entropy_bits": 1.0,
            "tvd": tvd,
            "kl_divergence": float(kl),
            "chi2_p_value": float(chi2_p),
        }

    # Multivalor: usar bines discretos exactos si k_y_native <= 256, o histograma en 256 bines si es mayor
    if k_y_native <= 256:
        counts_b = counts_native
        k_eff = k_y_native
    else:
        counts_b, _ = np.histogram(obs_arr.astype(np.float64), bins=256)
        k_eff = 256

    probs = counts_b / float(n)
    nz = probs[probs > 0]
    h_bits = float(-np.sum(nz * np.log2(nz)))
    max_h = float(math.log2(k_eff))
    unif = np.full(k_eff, 1.0 / k_eff)
    tvd = float(0.5 * np.sum(np.abs(probs - unif)))
    kl = compute_kl_divergence(probs, unif)
    _, chi2_p = chisquare(counts_b, f_exp=np.maximum(unif * n, 1e-6))

    return {
        "entropy_bits": h_bits,
        "max_entropy_bits": max_h,
        "tvd": tvd,
        "kl_divergence": float(kl),
        "chi2_p_value": float(chi2_p),
    }


def audit_trace_arrays(
    secret: np.ndarray | list[float | int],
    observation: np.ndarray | list[float | int],
    trace_id: str = "external_trace",
    scheme: str = "external",
    operation: str = "generic",
    num_bins: int = 256,
    n_permutations: int = 500,
    seed: int = 42,
    alpha: float = 0.05,
    allow_degenerate_secret: bool = False,
    target_density: float = 50.0,
) -> dict[str, Any]:
    """
    Audita pares (secreto, observacion) provenientes de trazas externas reales
    separando fuga de información por permutación de la uniformidad marginal.
    """
    sec_arr = _to_numeric_1d(secret, "secret")
    obs_arr = _to_numeric_1d(observation, "observation")
    if len(sec_arr) != len(obs_arr):
        raise ValueError(f"Longitudes incompatibles: secret ({len(sec_arr)}) != observation ({len(obs_arr)}).")

    n = len(sec_arr)
    k_x = int(len(np.unique(sec_arr)))
    k_y_native = int(len(np.unique(obs_arr)))

    if k_x < 2 and not allow_degenerate_secret:
        raise ValueError(
            f"El vector secreto '{trace_id}' es constante (K_X={k_x} < 2); "
            "un secreto degenerado produciría MI=0 y un falso PASS inválido."
        )

    if k_x < 2:
        bins_for_mi = min(num_bins, k_y_native) if k_y_native > num_bins else None
    else:
        chosen = choose_num_bins(k_x, k_y_native, n, target_density=target_density)
        if chosen is None:
            bins_for_mi = None if k_y_native <= num_bins else num_bins
        else:
            bins_for_mi = min(num_bins, chosen)

    mi_stats = compute_mutual_information_robust(
        s_vec=sec_arr,
        out_vec=obs_arr,
        num_bins=bins_for_mi,
        n_permutations=n_permutations,
        seed=seed,
    )
    marginal = _compute_marginal_metrics(obs_arr)

    is_safe = bool(mi_stats["empirical_p_value"] > alpha)
    status = "PASS" if is_safe else "WARNING"

    if is_safe and marginal["chi2_p_value"] > 0.01:
        interpretation = (
            f"Trace reveals no secret leakage (MI={mi_stats['mi_mm_display']:.6f} bits, "
            f"p_perm={mi_stats['empirical_p_value']:.4f}) and preserves marginal uniformity "
            f"(p_chi2={marginal['chi2_p_value']:.4f}) [PASS]"
        )
    elif is_safe:
        interpretation = (
            f"Trace reveals no secret leakage (MI={mi_stats['mi_mm_display']:.6f} bits, "
            f"p_perm={mi_stats['empirical_p_value']:.4f}); marginal skewness observed "
            f"(p_chi2={marginal['chi2_p_value']:.4e}) [PASS]"
        )
    else:
        interpretation = (
            f"WARNING: Statistically significant secret leakage detected in trace "
            f"(MI={mi_stats['mi_mm_display']:.6f} bits, p_perm={mi_stats['empirical_p_value']:.4f}, "
            f"alpha={alpha}) [WARNING]"
        )

    report_lines = [
        f"Trace ID: {trace_id} (scheme={scheme}, operation={operation}, N={n})",
        f"Domain: K_X={k_x}, K_Y_native={k_y_native}, bins_used={mi_stats['num_bins_used']}, density={mi_stats['samples_per_cell']:.2f}/cell",
        f"Marginal analysis: H={marginal['entropy_bits']:.4f}/{marginal['max_entropy_bits']:.4f} bits, KL={marginal['kl_divergence']:.6f}, TVD={marginal['tvd']:.6f}, chi2_p={marginal['chi2_p_value']:.4e}",
        f"Leakage analysis: MI_MM={mi_stats['mi_mm_display']:.6f} bits (null={mi_stats['mi_null_mean']:.6f}±{mi_stats['mi_null_std']:.6f}), p_perm={mi_stats['empirical_p_value']:.4f}",
        f"Security interpretation: {interpretation}",
    ]

    return {
        "experiment_id": trace_id,
        "suite": "external_trace",
        "scheme": scheme,
        "operation": operation,
        "num_samples": n,
        "k_x": k_x,
        "k_y_native": k_y_native,
        "entropy_bits": marginal["entropy_bits"],
        "max_entropy_bits": marginal["max_entropy_bits"],
        "kl_divergence": marginal["kl_divergence"],
        "tvd": marginal["tvd"],
        "chi2_p_value": marginal["chi2_p_value"],
        "mi_mm_raw": mi_stats["mi_mm_raw"],
        "mi_mm_display": mi_stats["mi_mm_display"],
        "mi_null_mean": mi_stats["mi_null_mean"],
        "mi_null_std": mi_stats["mi_null_std"],
        "empirical_p_value": mi_stats["empirical_p_value"],
        "samples_per_cell": mi_stats["samples_per_cell"],
        "num_bins_used": mi_stats["num_bins_used"],
        "is_safe": is_safe,
        "status": status,
        "interpretation": interpretation,
        "formatted_report": "\n".join(report_lines),
    }


def audit_trace_file(
    path: str | Path,
    fmt: str = "auto",
    secret_col: str = "secret",
    observation_col: str = "observation",
    unpack_d: int | None = None,
    unpack_length: int | None = None,
    num_bins: int = 256,
    n_permutations: int = 500,
    seed: int = 42,
    alpha: float = 0.05,
    allow_degenerate_secret: bool = False,
) -> dict[str, Any]:
    file_path = Path(path)
    loaded = load_external_trace(
        file_path,
        fmt=fmt,
        secret_col=secret_col,
        observation_col=observation_col,
        unpack_d=unpack_d,
        unpack_length=unpack_length,
    )
    meta = loaded.get("metadata", {})
    res = audit_trace_arrays(
        secret=loaded["secret"],
        observation=loaded["observation"],
        trace_id=file_path.stem,
        scheme=str(meta.get("scheme", "external")),
        operation=str(meta.get("operation", "generic")),
        num_bins=num_bins,
        n_permutations=n_permutations,
        seed=seed,
        alpha=alpha,
        allow_degenerate_secret=allow_degenerate_secret,
    )
    res["source_file"] = str(file_path)
    return res


def audit_trace_directory(
    directory: str | Path,
    fmt: str = "auto",
    secret_col: str = "secret",
    observation_col: str = "observation",
    unpack_d: int | None = None,
    unpack_length: int | None = None,
    num_bins: int = 256,
    n_permutations: int = 500,
    seed: int = 42,
    alpha: float = 0.05,
    allow_degenerate_secret: bool = False,
) -> dict[str, Any]:
    dir_path = Path(directory)
    if not dir_path.is_dir():
        raise NotADirectoryError(f"No es un directorio válido: {dir_path}")

    trace_files = sorted(
        p for p in dir_path.iterdir()
        if p.is_file() and p.suffix.lower() in (".json", ".csv", ".npz")
    )
    if not trace_files:
        raise ValueError(f"No se encontraron archivos .json, .csv o .npz en '{dir_path}'.")

    results = []
    for idx, fpath in enumerate(trace_files):
        res = audit_trace_file(
            fpath,
            fmt=fmt,
            secret_col=secret_col,
            observation_col=observation_col,
            unpack_d=unpack_d,
            unpack_length=unpack_length,
            num_bins=num_bins,
            n_permutations=n_permutations,
            seed=seed + idx,
            alpha=alpha,
            allow_degenerate_secret=allow_degenerate_secret,
        )
        results.append(res)

    adjusted = apply_fdr_control(
        results,
        alpha=alpha,
        family_scope="external_traces_global",
        p_value_key="empirical_p_value",
    )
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
