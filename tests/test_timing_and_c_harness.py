from __future__ import annotations

import math
import numpy as np
import pytest

from auditor import SchemeAuditor
from src.timing_auditor import (
    welch_t_test,
    audit_timing_arrays,
    export_timing_trace,
    audit_timing_trace_file,
    audit_timing_directory,
    run_timing_synthetic_controls,
    validate_c_harness_kat,
    run_c_harness_timing_audit,
)


class TestTimingSideChannelAndCHarness:
    def test_welch_t_test_known_and_edge_cases(self):
        eq = welch_t_test([100.0, 100.0, 100.0], [100.0, 100.0, 100.0])
        assert eq["t_stat"] == 0.0
        assert eq["p_value"] == 1.0

        neq = welch_t_test([100.0, 100.0, 100.0], [110.0, 110.0, 110.0])
        assert math.isinf(neq["abs_t"])
        assert neq["p_value"] == 0.0

        shifted = welch_t_test([10.0, 12.0, 11.0, 13.0], [20.0, 22.0, 21.0, 23.0])
        assert shifted["abs_t"] > 10.0
        assert shifted["p_value"] < 1e-4

        with pytest.raises(ValueError, match="al menos 2 muestras"):
            welch_t_test([100.0], [100.0, 101.0])

    def test_timing_synthetic_controls_tpr_fpr(self):
        out = run_timing_synthetic_controls(num_samples=15000, n_permutations=200, seed=42)
        summary = out["summary"]
        assert summary["total"] == 4
        assert summary["positives"] == 3
        assert summary["negatives"] == 1
        assert summary["tpr"] == 1.0
        assert summary["fpr"] == 0.0
        assert summary["all_passed"] is True

        by_id = {r["experiment_id"]: r for r in out["results"]}
        assert by_id["TIMING_NC_ConstantTime"]["detected"] is False
        assert by_id["TIMING_NC_ConstantTime"]["is_safe"] is True

        ms = by_id["TIMING_PC_MeanShift_KyberSlash"]
        assert ms["detected"] is True
        assert ms["tvla_leak_detected"] is True
        assert ms["max_abs_t"] > 4.5

        bm = by_id["TIMING_PC_BimodalBranch"]
        assert bm["detected"] is True
        assert bm["tvla_leak_detected"] is True

        vl = by_id["TIMING_PC_VarianceOnlyLeak"]
        assert vl["detected"] is True
        assert vl["ks_leak_detected"] is True
        assert vl["mi_leak_detected"] is True
        crop95 = next(c for c in vl["per_percentile"] if abs(c["percentile"] - 95.0) < 1e-9)
        assert crop95["abs_t"] < 4.5

    @pytest.mark.parametrize("ext", ["csv", "json", "npz"])
    def test_timing_trace_io_roundtrip_and_batch_fdr(self, tmp_path, ext):
        rng = np.random.default_rng(123)
        n = 4000
        cls = rng.integers(0, 2, size=n, dtype=np.int64)
        t_clean = rng.normal(loc=500.0, scale=6.0, size=n)
        t_leak = np.where(cls == 1, t_clean + 25.0, t_clean)

        p_clean = export_timing_trace(tmp_path / f"01_ct.{ext}", cls, t_clean, metadata={"operation": "test_ct"})
        p_leak = export_timing_trace(tmp_path / f"02_vuln.{ext}", cls, t_leak, metadata={"operation": "test_vuln"})

        res_clean = audit_timing_trace_file(p_clean, n_permutations=120, seed=42)
        res_leak = audit_timing_trace_file(p_leak, n_permutations=120, seed=42)
        assert res_clean["status"] == "PASS"
        assert res_leak["status"] == "WARNING"
        assert res_leak["tvla_leak_detected"] is True

        if ext == "csv":
            batch = audit_timing_directory(tmp_path, fmt="csv", n_permutations=120, seed=42)
            assert batch["summary"]["total"] == 2
            assert batch["summary"]["passed"] == 1
            assert batch["summary"]["warnings"] == 1

    def test_timing_single_class_raises_value_error(self):
        with pytest.raises(ValueError, match="2 clases"):
            audit_timing_arrays(np.zeros(200), np.linspace(100.0, 120.0, 200))

    def test_c_harness_build_and_exact_fips_kat_equivalence(self):
        kat = validate_c_harness_kat()
        assert kat["all_passed"] is True
        assert kat["total_vectors"] >= 24800
        assert all(c["passed"] for c in kat["checks"])

    @pytest.mark.parametrize("operation", ["kyber_compress", "mldsa_decompose"])
    def test_c_harness_live_timing_detects_vulnerable_kyber_and_mldsa(self, operation):
        audit = run_c_harness_timing_audit(
            operation=operation,
            num_samples=8000,
            reps=64,
            seed=42,
            n_permutations=120,
        )
        assert audit["vuln_detected"] is True
        assert audit["vuln"]["max_abs_t"] > 4.5
        assert audit["vuln"]["max_abs_t"] > audit["ct"]["max_abs_t"] * 2.0
        assert audit["separation_ratio"] > 2.0

    def test_scheme_auditor_timing_entrypoints(self, tmp_path):
        assert SchemeAuditor.validate_c_harness_kat()["all_passed"] is True
        syn = SchemeAuditor.run_timing_controls(num_samples=8000, n_permutations=120, seed=42)
        assert syn["summary"]["all_passed"] is True

        rng = np.random.default_rng(77)
        cls = rng.integers(0, 2, size=3000, dtype=np.int64)
        tim = rng.normal(loc=250.0, scale=4.0, size=3000)
        f_path = export_timing_trace(tmp_path / "ct_trace.csv", cls, tim)
        tr = SchemeAuditor.audit_timing(str(f_path), n_permutations=100, seed=42)
        assert tr["status"] == "PASS"
