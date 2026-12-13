import unittest
import numpy as np

from schemes.module_lwe.kyber import ModuleLWEGenerator
from schemes.module_lwe.parameters import KYBER_512
from schemes.module_lwe.kyber_transform_audit import KyberTransformAuditor
from transformations.kyber_transformations import compress_q, decompress_q
from transformations.dsa.audit_utils import compute_mutual_information_robust
from transformations.dsa.audit_dsa import audit_dsa_make_hint
from src.convolution_theorem import ConvolutionTheorem
from src.dependency_analysis import DependencyAnalysis
from src.mle_attacker import MLEAttacker
from src.theoretical_independence import TheoreticalIndependence
from src.experiments import ExperimentRunner


class TestAuditRegressions(unittest.TestCase):

    def test_module_lwe_generator_distinct_instances_with_seed(self):
        gen = ModuleLWEGenerator(params=KYBER_512, seed=42)
        inst1 = gen.generate_instance()
        inst2 = gen.generate_instance()
        self.assertFalse(np.array_equal(inst1["s"], inst2["s"]))
        self.assertFalse(np.array_equal(inst1["b"], inst2["b"]))

    def test_fips203_compress_decompress_exact_rounding(self):
        q = 3329
        self.assertEqual(decompress_q(1, q=q, d=1), 1665)
        x_all = np.arange(q, dtype=np.int64)
        for d in [1, 4, 5, 10, 11]:
            y = compress_q(x_all, q=q, d=d)
            x_rec = decompress_q(y, q=q, d=d)
            err = np.abs(((x_rec - x_all + q // 2) % q) - q // 2)
            bound = int(np.ceil(q / float(1 << (d + 1))))
            self.assertTrue(np.all(err <= bound), f"Failed bound for d={d}")

    def test_convolution_theorem_negative_wrap_sign(self):
        # Con e concentrado en 0, e_eff ≡ (-k*q) mod m
        e_pmf = np.array([1.0, 0.0, 0.0, 0.0, 0.0])
        # wrap_pmf concentrado en k=1
        wrap_pmf = np.array([0.0, 1.0, 0.0, 0.0, 0.0])
        res = ConvolutionTheorem.verify_uniformization(e_pmf, wrap_pmf, q=7, m=5)
        # -1 * 7 mod 5 = -7 mod 5 = 3
        expected = [0.0, 0.0, 0.0, 1.0, 0.0]
        self.assertEqual(res["effective_pmf"], expected)

    def test_robust_mi_detects_deterministic_leakage_and_float_inputs(self):
        rng = np.random.default_rng(42)
        s = rng.integers(-2, 3, size=2000)
        res_leak = compute_mutual_information_robust(
            s, s.copy(), num_bins=None, n_permutations=100, seed=42
        )
        self.assertLess(res_leak["empirical_p_value"], 0.05)
        self.assertGreater(res_leak["mi_mm_display"], 0.5)

        # Entradas float discretas no deben colapsar al mismo bin
        out_float = s.astype(float) * 0.1
        res_float = compute_mutual_information_robust(
            s, out_float, num_bins=None, n_permutations=100, seed=42
        )
        self.assertEqual(res_float["num_bins_used"], 5)
        self.assertLess(res_float["empirical_p_value"], 0.05)

    def test_dependency_analysis_finite_correlation_and_non_constant_secret(self):
        dep = DependencyAnalysis(mod=6)
        res = dep.evaluate_k_dependencies(q=3329, m=6, n=2, trials=500, eta=2, seed=42)
        self.assertTrue(np.isfinite(res["corr_k_sm"]))
        self.assertTrue(np.isfinite(res["corr_k_Am"]))

    def test_mle_attacker_uniform_tie_breaking_near_chance(self):
        rng = np.random.default_rng(42)
        np.random.seed(42)
        unif_pmf = np.full(6, 1.0 / 6.0)
        attacker = MLEAttacker(noise_pmf=unif_pmf, model_name="Uniform", mod=6)
        successes = 0
        trials = 20
        for _ in range(trials):
            A6 = rng.integers(0, 6, size=(16, 4))
            s6 = rng.integers(0, 6, size=4)
            b6 = rng.integers(0, 6, size=16)
            res = attacker.attack_sampled(A6, b6, s6, num_samples=200)
            if res["is_success"]:
                successes += 1
        self.assertLess(successes / float(trials), 0.5)

    def test_theoretical_independence_arbitrary_eta(self):
        res = TheoreticalIndependence.evaluate_exact_joint_distribution(
            q=17, m=6, n=1, eta=3
        )
        self.assertEqual(res["total_space_size"], 17 * 17 * 7)
        self.assertGreaterEqual(res["exact_MI_k_sm"], 0.0)

    def test_kyber_modular_reduction_statistical_classification(self):
        auditor = KyberTransformAuditor(params=KYBER_512, seed=42)
        res_exact = auditor.audit_modular_reduction(
            trials=30, reduction_type="exact", n_permutations=20
        )
        res_biased = auditor.audit_modular_reduction(
            trials=30, reduction_type="biased", n_permutations=20
        )
        self.assertNotIn("WARNING", res_exact["interpretation"])
        self.assertGreater(res_exact["chi2_pvalue"], 0.01)
        self.assertIn("WARNING", res_biased["interpretation"])
        self.assertLess(res_biased["chi2_pvalue"], 0.01)

    def test_audit_dsa_make_hint_sparse_homogeneity(self):
        rng = np.random.default_rng(42)
        s1 = rng.integers(-2, 3, size=50000)
        h = rng.binomial(1, 0.015, size=50000)
        res = audit_dsa_make_hint(s1, h, gamma2=95232)
        self.assertGreater(res["chi2_p_value"], 0.01)
        self.assertGreater(res["empirical_p_value"], 0.01)

    def test_experiment_runner_regressions_fast_demo(self):
        q_before = KYBER_512.q
        runner = ExperimentRunner(seed=42, mode="fast_demo")

        res_h = runner.run_experiment_h(q_range=[3329, 3330], m_values=[6], num_instances=5)
        self.assertEqual(res_h[3329][6]["gcd"], 1)
        self.assertEqual(res_h[3330][6]["gcd"], 6)
        self.assertGreater(res_h[3330][6]["kl_vs_uniform"], 0.2)

        res_i = runner.run_experiment_i(q=3329, m_values=[6])
        self.assertGreater(res_i[6]["mi_stats"]["k_xy_cells"], 6)

        res_j1 = runner.run_experiment_j_part1(q_list=[3329], m_values=[6], trials=50)
        self.assertGreater(res_j1[3329][6]["mi_stats"]["k_xy_cells"], 6)

        res_j2 = runner.run_experiment_j_part2(q_magnitudes=[3329], m=6, trials=50)
        self.assertGreater(res_j2[3329]["mi_stats"]["k_xy_cells"], 6)

        res_q = runner.run_experiment_q(m_values=[6], trials=3)
        self.assertGreater(res_q[6]["mi_stats"]["k_xy_cells"], 6)

        res_r = runner.run_experiment_r(q_values=[3329, 3330], m_values=[6], trials=3)
        self.assertEqual(KYBER_512.q, q_before)
        self.assertGreater(res_r[3330][6]["mi_stats"]["k_xy_cells"], 6)

        res_s = runner.run_experiment_s(q=3329, m=6, trials=3)
        self.assertIn("mi_stats_lwe", res_s)
        self.assertIn("mi_stats_rlwe", res_s)
        self.assertGreater(res_s["mi_stats"]["k_xy_cells"], 6)


if __name__ == "__main__":
    unittest.main()
