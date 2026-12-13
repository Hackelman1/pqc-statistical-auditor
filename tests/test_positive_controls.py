from __future__ import annotations

import pandas as pd

from src.positive_controls import (
    run_positive_controls_suite,
    evaluate_detection_power,
    check_kem_floor_rounding_marginal_bias,
    export_positive_controls_csv,
)


class TestPositiveControlsBenchmark:
    def test_positive_controls_suite_fast_demo_tpr_fpr(self):
        out = run_positive_controls_suite(mode="fast_demo", seed=42)
        summary = out["summary"]
        results = out["results"]

        assert summary["total"] == 8
        assert summary["positives"] == 6
        assert summary["negatives"] == 2
        assert summary["tpr"] == 1.0
        assert summary["fpr"] == 0.0
        assert summary["all_passed"] is True

        for r in results:
            if r["expected_detection"]:
                assert r["fdr_q_value"] <= 0.05
                assert r["detected"] is True
                assert r["outcome_matches"] is True
            else:
                assert r["fdr_q_value"] > 0.05
                assert r["detected"] is False
                assert r["outcome_matches"] is True

    def test_detection_power_curve_monotonicity(self):
        curve = evaluate_detection_power(
            leakage_rates=(0.0, 0.04, 0.12),
            num_samples=8000,
            n_trials=4,
            n_permutations=100,
            seed=42,
        )
        assert len(curve) == 3
        assert curve[0]["leakage_rate"] == 0.0
        assert curve[0]["detection_rate"] <= 0.25
        assert curve[-1]["leakage_rate"] == 0.12
        assert curve[-1]["detection_rate"] == 1.0
        assert curve[-1]["mean_mi_bits"] > curve[0]["mean_mi_bits"]

    def test_kem_floor_rounding_marginal_bias_detected(self):
        res = check_kem_floor_rounding_marginal_bias(q=3329, d=10, num_samples=10000, seed=42)
        assert res["exact_unbiased"] is True
        assert res["buggy_bias_detected"] is True
        assert abs(res["mean_error_buggy"]) > 0.5
        assert abs(res["mean_error_exact"]) < 0.1

    def test_positive_controls_csv_export(self, tmp_path):
        out = run_positive_controls_suite(mode="fast_demo", num_samples=2000, n_permutations=60, seed=42)
        csv_file = export_positive_controls_csv(out["results"], tmp_path / "positive_controls.csv")
        assert csv_file.exists()
        df = pd.read_csv(csv_file)
        assert len(df) == 8
        assert "fdr_q_value" in df.columns
        assert "outcome_matches" in df.columns
