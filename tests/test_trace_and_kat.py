from __future__ import annotations

import json
import numpy as np
import pytest

from auditor import SchemeAuditor
from schemes.module_lwe.kyber import ModuleLWEGenerator
from schemes.module_lwe.parameters import KYBER_512
from transformations.kyber_transformations import compress_q, coefficient_pack, decompress_q
from src.trace_auditor import (
    export_external_trace,
    audit_trace_arrays,
    audit_trace_file,
    audit_trace_directory,
)
from src.kat_validator import (
    validate_external_acvp_json,
    run_kat_validation,
)


def _make_clean_and_leaking_lwe(n: int = 4000, seed: int = 123):
    rng = np.random.default_rng(seed)
    q, m = 3329, 6
    a = rng.integers(0, q, size=n, dtype=np.int64)
    s = rng.choice(np.array([-2, -1, 1, 2], dtype=np.int64), size=n)
    e = rng.binomial(2, 0.5, size=n) - rng.binomial(2, 0.5, size=n)
    b_clean = ((a * s + e) % q) % m
    mask = rng.random(n) < 0.20
    b_leak = np.where(mask, (s > 0).astype(np.int64), b_clean)
    return s, b_clean, b_leak


class TestTraceAuditorAndKATValidator:
    @pytest.mark.parametrize("ext", ["json", "csv", "npz"])
    def test_trace_roundtrip_and_audit_json_csv_npz(self, tmp_path, ext):
        s, b_clean, b_leak = _make_clean_and_leaking_lwe(n=4000, seed=7)

        clean_path = export_external_trace(
            tmp_path / f"clean.{ext}",
            secret=s,
            observation=b_clean,
            metadata={"scheme": "LWE-Test", "operation": "mod6_clean"},
        )
        leak_path = export_external_trace(
            tmp_path / f"leak.{ext}",
            secret=s,
            observation=b_leak,
            metadata={"scheme": "LWE-Test", "operation": "mod6_leak"},
        )

        res_clean = audit_trace_file(clean_path, n_permutations=120, seed=42)
        res_leak = audit_trace_file(leak_path, n_permutations=120, seed=42)

        assert res_clean["status"] == "PASS"
        assert res_clean["is_safe"] is True
        assert res_leak["status"] == "WARNING"
        assert res_leak["is_safe"] is False
        assert res_leak["mi_mm_display"] > res_clean["mi_mm_display"]

    def test_trace_hex_packed_fips203_ingestion(self, tmp_path):
        gen = ModuleLWEGenerator(params=KYBER_512, seed=42)
        rng = np.random.default_rng(42)
        num_polys = 20  # 20 * 2 * 256 = 10,240 coeficientes
        comp_chunks, sec_chunks = [], []
        for _ in range(num_polys):
            inst = gen.generate_instance()
            comp_chunks.append(compress_q(inst["b"], KYBER_512.q, 10).flatten())
            sec_chunks.append(inst["s"].flatten())

        comp_all = np.concatenate(comp_chunks)
        sec_all = np.concatenate(sec_chunks)
        s_cent = np.where(sec_all > KYBER_512.q // 2, sec_all - KYBER_512.q, sec_all)

        clean_bytes = coefficient_pack(comp_all, q=KYBER_512.q, d=10)
        leak_mask = rng.random(len(comp_all)) < 0.15
        comp_leak = np.where(leak_mask, (comp_all & ((1 << 9) - 1)) | ((s_cent > 0).astype(np.int64) << 9), comp_all)
        leak_bytes = coefficient_pack(comp_leak, q=KYBER_512.q, d=10)

        clean_json = tmp_path / "kyber_clean.json"
        leak_json = tmp_path / "kyber_leak.json"
        clean_json.write_text(
            json.dumps({"metadata": {"scheme": "ML-KEM-512", "d": 10}, "secret": s_cent.tolist(), "observation_hex": clean_bytes.hex()}),
            encoding="utf-8",
        )
        leak_json.write_text(
            json.dumps({"metadata": {"scheme": "ML-KEM-512", "d": 10}, "secret": s_cent.tolist(), "observation_hex": leak_bytes.hex()}),
            encoding="utf-8",
        )

        r_clean = audit_trace_file(clean_json, unpack_d=10, n_permutations=120, seed=42)
        r_leak = audit_trace_file(leak_json, unpack_d=10, n_permutations=120, seed=42)

        assert r_clean["status"] == "PASS"
        assert r_leak["status"] == "WARNING"

    def test_trace_validation_guards(self):
        with pytest.raises(ValueError, match="constante"):
            audit_trace_arrays(np.ones(1000), np.arange(1000))
        with pytest.raises(ValueError, match="incompatibles"):
            audit_trace_arrays(np.array([1, 2, 3]), np.array([1, 2]))
        with pytest.raises(ValueError, match="vacío"):
            audit_trace_arrays(np.array([]), np.array([]))

    def test_trace_directory_batch_fdr(self, tmp_path):
        s, b_clean, b_leak = _make_clean_and_leaking_lwe(n=4000, seed=99)
        export_external_trace(tmp_path / "01_clean.npz", s, b_clean)
        export_external_trace(tmp_path / "02_leak.npz", s, b_leak)

        batch = audit_trace_directory(tmp_path, n_permutations=200, seed=42, alpha=0.05)
        assert batch["summary"]["total"] == 2
        assert batch["summary"]["passed"] == 1
        assert batch["summary"]["warnings"] == 1

        by_id = {r["experiment_id"]: r for r in batch["results"]}
        assert by_id["01_clean"]["status"] == "PASS"
        assert by_id["02_leak"]["status"] == "WARNING"

    def test_fips203_fips204_kat_validation_all_pass(self):
        summary = run_kat_validation()
        assert summary["all_passed"] is True
        assert summary["total_checks"] >= 5
        assert summary["passed_checks"] == summary["total_checks"]

    def test_external_acvp_json_validator_accepts_valid_and_catches_corrupted(self, tmp_path):
        poly = np.arange(256, dtype=np.int64) % 1024
        valid_vec = {
            "compress_decompress": [
                {"q": 3329, "d": 1, "x": 833, "compress": 1, "y": 1, "decompress": decompress_q(1, 3329, 1)},
            ],
            "byte_encode": [
                {"q": 3329, "d": 10, "coeffs": poly.tolist(), "hex": coefficient_pack(poly, 3329, 10).hex()},
            ],
            "power2round": [
                {"q": 8380417, "d": 13, "r": 8380416, "r1": 1023, "r0": 0},
            ],
            "decompose": [
                {"q": 8380417, "gamma2": 95232, "r": 8380416, "r1": 0, "r0": -1},
            ],
            "hints": [
                {"q": 8380417, "gamma2": 95232, "z0": 10, "z1": 285696, "h": 1, "z": 285696, "r1": 2},
            ],
        }
        acvp_path = tmp_path / "acvp_valid.json"
        acvp_path.write_text(json.dumps(valid_vec), encoding="utf-8")

        ok_res = validate_external_acvp_json(acvp_path)
        assert ok_res["passed"] is True
        assert ok_res["failed_vectors"] == 0

        corrupt_vec = dict(valid_vec)
        corrupt_vec["compress_decompress"] = [{"q": 3329, "d": 1, "x": 833, "compress": 0}]
        bad_path = tmp_path / "acvp_corrupt.json"
        bad_path.write_text(json.dumps(corrupt_vec), encoding="utf-8")

        bad_res = validate_external_acvp_json(bad_path)
        assert bad_res["passed"] is False
        assert bad_res["failed_vectors"] == 1
        assert len(bad_res["mismatches"]) == 1

    def test_scheme_auditor_new_entrypoints(self, tmp_path):
        kat_res = SchemeAuditor.validate_kat()
        assert kat_res["all_passed"] is True

        pc_res = SchemeAuditor.run_positive_controls(
            mode="fast_demo", num_samples=10000, n_permutations=250, seed=42
        )
        assert pc_res["summary"]["all_passed"] is True

        s, b_clean, _ = _make_clean_and_leaking_lwe(n=4000, seed=11)
        t_path = export_external_trace(tmp_path / "clean.json", s, b_clean)
        tr_res = SchemeAuditor.audit_trace(str(t_path), n_permutations=100, seed=42)
        assert tr_res["status"] == "PASS"
