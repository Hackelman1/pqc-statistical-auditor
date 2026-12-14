from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import pandas as pd

from src.timing_auditor import (
    audit_timing_trace_file,
    audit_timing_directory,
    run_timing_synthetic_controls,
    validate_c_harness_kat,
    run_c_harness_timing_audit,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Auditor estadístico de canal lateral temporal (TVLA / dudect / KS / MI) para PQC y harness C"
    )
    parser.add_argument("--synthetic-controls", action="store_true", help="Ejecuta los 4 controles sintéticos TVLA")
    parser.add_argument("--c-harness-kat-only", action="store_true", help="Compila y valida solo paridad KAT del harness C")
    parser.add_argument("--c-harness", action="store_true", help="Compila, valida KAT y ejecuta benchmark TVLA real en C")
    parser.add_argument("--operation", choices=["kyber_compress", "mldsa_decompose", "all"], default="all")
    parser.add_argument("--samples", type=int, default=None, help="Número de muestras por auditoría")
    parser.add_argument("--reps", type=int, default=64, help="Repeticiones internas por muestra en pqc_timing_bench")
    parser.add_argument("--n-permutations", type=int, default=200, help="Permutaciones para test de MI")
    parser.add_argument("--seed", type=int, default=42, help="Semilla aleatoria determinista")
    parser.add_argument("--strict-ct", action="store_true", help="Exige también PASS estricto en la variante ct (uso bare-metal)")
    parser.add_argument("--input", default=None, help="Archivo o directorio de trazas temporales externas (.csv/.json/.npz)")
    parser.add_argument("--class-col", default="class", help="Nombre de columna/clave de clase (0/1)")
    parser.add_argument("--timing-col", default="timing_cycles", help="Nombre de columna/clave de latencia")
    parser.add_argument("--output", default=None, help="Ruta opcional (.csv o .json) para exportar resultados")
    parser.add_argument("--fail-on-leakage", action="store_true", help="Retorna código 1 si detecta fuga temporal")
    args = parser.parse_args()

    if not any((args.synthetic_controls, args.c_harness_kat_only, args.c_harness, args.input)):
        parser.error("Especifique --synthetic-controls, --c-harness-kat-only, --c-harness o --input.")

    exit_code = 0

    if args.synthetic_controls:
        n_syn = args.samples if args.samples is not None else 20000
        out = run_timing_synthetic_controls(
            num_samples=n_syn,
            n_permutations=args.n_permutations,
            seed=args.seed,
        )
        summary = out["summary"]
        print(f"\n[Controles Temporales Sintéticos TVLA/dudect] N={summary['num_samples']}, P={summary['n_permutations']}")
        print("-" * 108)
        print(f"{'ID':30s} {'Exp':6s} {'max_|t|':9s} {'p_welch':10s} {'p_mi':8s} {'p_ks':10s} {'q_fdr':9s} {'Resultado'}")
        print("-" * 108)
        for r in out["results"]:
            exp_s = "LEAK" if r["expected_detection"] else "CLEAN"
            match_s = "MATCH" if r["outcome_matches"] else "MISMATCH"
            print(
                f"{r['experiment_id']:30s} {exp_s:6s} {r['max_abs_t']:9.2f} "
                f"{r['welch_p_value']:10.3e} {r['mi_p_value']:8.4f} {r['ks_p_value']:10.3e} "
                f"{r['fdr_q_value']:9.5f} {match_s}"
            )
        print("-" * 108)
        print(
            f"TPR={summary['tpr']*100:.1f}% ({summary['detected_positives']}/{summary['positives']}), "
            f"FPR={summary['fpr']*100:.1f}% ({summary['false_positives']}/{summary['negatives']})"
        )
        if not summary["all_passed"]:
            exit_code = 1

    if args.c_harness_kat_only or args.c_harness:
        kat = validate_c_harness_kat()
        print("\n[Validación de Paridad KAT: C Harness vs FIPS 203 / FIPS 204]")
        print("-" * 74)
        for c in kat["checks"]:
            st = "PASS" if c["passed"] else "FAIL"
            print(f"{c['check_id']:40s} {c['vectors_checked']:<10d} {st}")
            for err in c["mismatches"]:
                print(f"  -> MISMATCH: {err}")
        print("-" * 74)
        if not kat["all_passed"]:
            return 1

    if args.c_harness:
        n_c = args.samples if args.samples is not None else 10000
        ops = ["kyber_compress", "mldsa_decompose"] if args.operation == "all" else [args.operation]
        print(f"\n[Auditoría Temporal en Vivo sobre C Harness] N={n_c}, reps={args.reps}, P={args.n_permutations}")
        print("-" * 106)
        print(
            f"{'Operación':16s} {'Var':5s} {'mean0':9s} {'mean1':9s} {'max_|t|':10s} "
            f"{'MI(bits)':10s} {'p_ks':10s} {'Estado':8s} {'Ratio V/CT'}"
        )
        print("-" * 106)
        for op in ops:
            res = run_c_harness_timing_audit(
                operation=op,
                num_samples=n_c,
                reps=args.reps,
                seed=args.seed,
                n_permutations=args.n_permutations,
            )
            for vname, vr in (("ct", res["ct"]), ("vuln", res["vuln"])):
                ratio_s = f"{res['separation_ratio']:.2f}x" if vname == "vuln" else "-"
                print(
                    f"{op:16s} {vname:5s} {vr['mean0']:9.2f} {vr['mean1']:9.2f} {vr['max_abs_t']:10.2f} "
                    f"{vr['mi_mm_display']:10.5f} {vr['ks_p_value']:10.3e} {vr['status']:8s} {ratio_s}"
                )
            if not res["vuln_detected"]:
                exit_code = 1
            if args.strict_ct and res["ct"]["leak_detected"]:
                exit_code = 1
        print("-" * 106)

    if args.input:
        in_path = Path(args.input)
        if in_path.is_dir():
            batch = audit_timing_directory(
                in_path,
                class_col=args.class_col,
                timing_col=args.timing_col,
                n_permutations=args.n_permutations,
                seed=args.seed,
            )
            results = batch["results"]
            for r in results:
                print(r["formatted_report"])
                print("-" * 60)
            has_leak = batch["summary"]["warnings"] > 0
        else:
            res = audit_timing_trace_file(
                in_path,
                class_col=args.class_col,
                timing_col=args.timing_col,
                n_permutations=args.n_permutations,
                seed=args.seed,
            )
            results = [res]
            print(res["formatted_report"])
            has_leak = res["leak_detected"]

        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            records = [
                {k: v for k, v in r.items() if k != "formatted_report" and not isinstance(v, (dict, list))}
                for r in results
            ]
            if out_path.suffix.lower() == ".json":
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump(records, f, indent=2)
            else:
                pd.DataFrame(records).to_csv(out_path, index=False)
            print(f"Resultados exportados en '{out_path}'.")

        if args.fail_on_leakage and has_leak:
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
