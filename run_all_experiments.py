import argparse
import logging
import sys
from pathlib import Path
import pandas as pd
import yaml
from transformations.dsa.audit_utils import apply_fdr_control
from src.experiments_lwe import run_lwe_suite          # Experimentos A a P (LWE - 16)
from transformations.kem.audit_kem import run_kem_suite # Experimentos T a W (ML-KEM - 4)
from transformations.dsa.audit_dsa import run_dsa_suite # Auditoría ML-DSA (FIPS 204 - 3)


def load_config(mode_override: str | None = None) -> dict:
    cfg_path = Path(__file__).resolve().parent / "config" / "default.yaml"
    cfg = {}
    if cfg_path.exists():
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}

    mode = mode_override or cfg.get("mode", "full_paper")
    modes = cfg.get("modes", {})
    default_params = (
        {"N": 10000, "B": 256, "P": 20, "seed": 42}
        if mode == "fast_demo"
        else {"N": 500000, "B": 256, "P": 500, "seed": 42}
    )
    mode_params = modes.get(mode, default_params)
    return {
        "mode": mode,
        "N": int(mode_params.get("N", default_params["N"])),
        "B": int(mode_params.get("B", default_params["B"])),
        "P": int(mode_params.get("P", default_params["P"])),
        "seed": int(mode_params.get("seed", default_params["seed"])),
    }


def save_suite_table(results_list: list[dict], relative_csv_path: str):
    if not results_list:
        return
    out_path = Path(relative_csv_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    
    records = []
    for r in results_list:
        flat_r = {k: v for k, v in r.items() if not isinstance(v, (dict, list))}
        records.append(flat_r)
    
    df = pd.DataFrame(records)
    df.to_csv(out_path, index=False)
    logging.info(f"Tabla guardada en '{out_path}' ({len(records)} registros).")


def generate_summary_reports(adjusted_results: list[dict]):
    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)

    summary_file = results_dir / "summary_report.md"
    lines = [
        "# Reporte Consolidado de Auditoría Estadística Global (BH-FDR, M=23)",
        "\n## Resultados Globales de Auditoría de Fuga (BH-FDR Ajustado)\n",
        "| ID Experimento | Suite | p-valor Empírico | FDR q-valor | Estado |",
        "|:---|:---:|:---:|:---:|:---:|"
    ]

    for r in adjusted_results:
        exp_id = r.get("experiment_id", "?")
        suite = r.get("suite", "?")
        p_val = r.get("empirical_p_value", 0.0)
        q_val = r.get("fdr_q_value", 0.0)
        status = r.get("status", "PASS")
        lines.append(f"| **{exp_id}** | `{suite}` | `{p_val:.6f}` | `{q_val:.6f}` | **{status}** |")

    with open(summary_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    logging.info(f"Reporte resumen generado en '{summary_file}'.")


def save_dsa_table(dsa_results: list[dict], relative_csv_path: str):
    out_path = Path(relative_csv_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for parent in dsa_results:
        q_val = parent["fdr_q_value"]
        for sub in parent.get("sub_results", []):
            sub["fdr_q_value"] = q_val
            sub["status"] = "PASS" if q_val > 0.05 else "WARNING"
            flat_r = {k: v for k, v in sub.items() if not isinstance(v, (dict, list))}
            records.append(flat_r)
    if records:
        df = pd.DataFrame(records)
        df.to_csv(out_path, index=False)
        logging.info(f"Tabla DSA guardada en '{out_path}' ({len(records)} registros).")
    else:
        save_suite_table(dsa_results, relative_csv_path)


def main(mode_override: str | None = None):
    cfg = load_config(mode_override)
    mode = cfg["mode"]
    N = cfg["N"]
    B = cfg["B"]
    P = cfg["P"]
    seed = cfg["seed"]
    kem_trials = 200 if mode == "full_paper" else 50

    # 1. Logger para consola
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    logging.info(
        f"Iniciando pipeline de ejecución global (23 Experimentos) "
        f"[mode={mode}, N={N}, B={B}, P={P}, seed={seed}]..."
    )
    
    global_results_pool = []
    
    # 2. Recolección y etiquetado explícito de procedencia
    lwe_results = run_lwe_suite(mode=mode, N=N, B=B, P=P, seed=seed)
    for r in lwe_results:
        r["suite"] = "lwe"
    global_results_pool.extend(lwe_results)
    
    kem_results = run_kem_suite(trials=kem_trials, n_permutations=P, seed=seed)
    for r in kem_results:
        r["suite"] = "kem"
    global_results_pool.extend(kem_results)
    
    dsa_results = run_dsa_suite(num_samples=N, n_permutations=P, seed=seed)
    for r in dsa_results:
        r["suite"] = "dsa"
    global_results_pool.extend(dsa_results)
    
    # 3. Sanity Check: Confirmar exactamente la estructura 16 LWE + 4 ML-KEM + 3 ML-DSA = 23
    lwe_count = len([r for r in global_results_pool if r["suite"] == "lwe"])
    kem_count = len([r for r in global_results_pool if r["suite"] == "kem"])
    dsa_count = len([r for r in global_results_pool if r["suite"] == "dsa"])
    assert lwe_count == 16, f"Error de integridad: Se esperaban 16 experimentos LWE, se obtuvieron {lwe_count}"
    assert kem_count == 4, f"Error de integridad: Se esperaban 4 experimentos ML-KEM, se obtuvieron {kem_count}"
    assert dsa_count == 3, f"Error de integridad: Se esperaban 3 experimentos ML-DSA, se obtuvieron {dsa_count}"
    assert len(global_results_pool) == 23, (
        f"Error de integridad: Se esperaban 23 experimentos, se obtuvieron {len(global_results_pool)}"
    )
    
    # 4. Chequeo de Esquema: Validar clave 'empirical_p_value'
    missing_keys = [
        r.get("experiment_id", f"idx_{i}") 
        for i, r in enumerate(global_results_pool) 
        if "empirical_p_value" not in r
    ]
    if missing_keys:
        raise ValueError(f"Error de esquema: Entradas sin 'empirical_p_value': {missing_keys}")

    # 5. Invocación Única de BH-FDR sobre el pool global de M=23
    adjusted_global_results = apply_fdr_control(
        global_results_pool, 
        alpha=0.05, 
        family_scope="leakage_global",
        p_value_key="empirical_p_value"
    )
    
    # 6. Persistencia filtrada por 'suite'
    save_suite_table([r for r in adjusted_global_results if r["suite"] == "lwe"], "results/final_table.csv")
    save_suite_table([r for r in adjusted_global_results if r["suite"] == "kem"], "results/kyber_transform_table.csv")
    save_dsa_table([r for r in adjusted_global_results if r["suite"] == "dsa"], "results/dsa_transform_table.csv")
    
    generate_summary_reports(adjusted_global_results)
    logging.info("Pipeline completado exitosamente. Se aplicó BH-FDR sobre la familia de M=23 hipótesis.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pipeline global de auditoría estadística PQC (M=23)")
    parser.add_argument(
        "--mode",
        choices=["fast_demo", "full_paper"],
        default=None,
        help="Sobreescribe el modo definido en config/default.yaml",
    )
    args = parser.parse_args()
    main(mode_override=args.mode)
