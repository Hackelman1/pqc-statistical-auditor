from __future__ import annotations

import argparse
import sys

from src.positive_controls import (
    run_positive_controls_suite,
    evaluate_detection_power,
    check_kem_floor_rounding_marginal_bias,
    export_positive_controls_csv,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Benchmark de controles positivos (bugs inyectados) y negativos limpios para pqc-statistical-auditor"
    )
    parser.add_argument(
        "--mode",
        choices=["fast_demo", "full_paper"],
        default="fast_demo",
        help="Modo de ejecución (fast_demo: N=10000, P=250; full_paper: N=50000, P=500)",
    )
    parser.add_argument(
        "--output",
        default="results/positive_controls_table.csv",
        help="Ruta del archivo CSV de salida",
    )
    parser.add_argument(
        "--no-export",
        action="store_true",
        help="No escribir archivo CSV en disco",
    )
    parser.add_argument(
        "--power-curve",
        action="store_true",
        help="Ejecuta además la curva de potencia estadística sobre PC_DSA_DecomposeSignLeak",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Semilla aleatoria determinista",
    )
    args = parser.parse_args()

    out = run_positive_controls_suite(mode=args.mode, seed=args.seed)
    results = out["results"]
    summary = out["summary"]

    print(
        f"\n[Controles Positivos] mode={summary['mode']}, N={summary['num_samples']}, "
        f"P={summary['n_permutations']}, alpha={summary['alpha']}"
    )
    print("-" * 92)
    print(f"{'ID':26s} {'Suite':6s} {'Esperado':9s} {'p-valor':9s} {'q-valor':9s} {'Detectado':10s} {'Resultado'}")
    print("-" * 92)
    for r in results:
        match_str = "MATCH" if r["outcome_matches"] else "MISMATCH"
        exp_str = "LEAK" if r["expected_detection"] else "CLEAN"
        det_str = "LEAK" if r["detected"] else "CLEAN"
        print(
            f"{r['experiment_id']:26s} {r['suite']:6s} {exp_str:9s} "
            f"{r['empirical_p_value']:9.5f} {r['fdr_q_value']:9.5f} {det_str:10s} {match_str}"
        )
    print("-" * 92)
    print(
        f"TPR={summary['tpr']*100:.1f}% ({summary['detected_positives']}/{summary['positives']}), "
        f"FPR={summary['fpr']*100:.1f}% ({summary['false_positives']}/{summary['negatives']})"
    )

    marginal = check_kem_floor_rounding_marginal_bias(seed=args.seed)
    print(
        f"[Control Marginal ML-KEM floor vs exact] "
        f"mean_err_exact={marginal['mean_error_exact']:+.4f} (unbiased={marginal['exact_unbiased']}), "
        f"mean_err_buggy={marginal['mean_error_buggy']:+.4f}, "
        f"chi2_p_buggy={marginal['chi2_p_buggy']:.3e} (buggy_detected={marginal['buggy_bias_detected']})"
    )

    if args.power_curve:
        curve = evaluate_detection_power(num_samples=summary["num_samples"], seed=args.seed)
        print("\n[Curva de Potencia Estadística — PC_DSA_DecomposeSignLeak]")
        print(f"{'Tasa Fuga':10s} {'Detección':10s} {'MI media (bits)':16s} {'p-valor medio':14s}")
        for pt in curve:
            print(
                f"{pt['leakage_rate']:10.2%} {pt['detection_rate']:10.2%} "
                f"{pt['mean_mi_bits']:16.6f} {pt['mean_p_value']:14.5f}"
            )

    if not args.no_export:
        csv_path = export_positive_controls_csv(results, args.output)
        print(f"\nTabla exportada en '{csv_path}'.")

    ok = summary["all_passed"] and marginal["buggy_bias_detected"] and marginal["exact_unbiased"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
