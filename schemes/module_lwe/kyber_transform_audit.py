import numpy as np
import math
from typing import Dict, Any
from scipy.stats import chisquare

from schemes.module_lwe.kyber import ModuleLWEGenerator
from schemes.module_lwe.parameters import KyberParams, KYBER_512
from transformations.kyber_transformations import (
    compress_q,
    decompress_q,
    modular_reduce,
    coefficient_pack,
    coefficient_unpack,
    simulate_kyber_rounding,
    compute_entropy,
    compute_statistical_distance,
    compute_kl_divergence,
    compute_mutual_information
)

class KyberTransformAuditor:
    """
    Auditor de Transformaciones Nivel Implementación para ML-KEM / Kyber.
    Analiza compresión, redondeo, reducción modular y empaquetamiento de coeficientes.
    """

    def __init__(self, params: KyberParams = KYBER_512, seed: int = 42):
        self.params = params
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.generator = ModuleLWEGenerator(params=params, seed=seed)

    def audit_compression_bias(self, d: int = 10, trials: int = 200, n_permutations: int = 500) -> Dict[str, Any]:
        """
        Audita el sesgo introducido por la compresión en Z_{2^d}.
        Mide H(coef_comprimido), KL vs uniforme, distancia estadística e I(secret; compressed).
        """
        compressed_coeffs = []
        secrets = []

        for _ in range(trials):
            inst = self.generator.generate_instance()
            b = inst['b']
            s = inst['s']
            c_b = compress_q(b, self.params.q, d)
            compressed_coeffs.append(c_b.flatten())
            secrets.append(s.flatten())

        all_comp = np.concatenate(compressed_coeffs)
        all_sec = np.concatenate(secrets)

        bins_d = 1 << d
        counts = np.bincount(all_comp, minlength=bins_d)
        emp_pmf = counts / float(np.sum(counts))
        unif_pmf = np.full(bins_d, 1.0 / bins_d)

        h_emp = compute_entropy(all_comp, num_bins=bins_d)
        h_max = float(d)
        kl_div = compute_kl_divergence(emp_pmf, unif_pmf)
        stat_dist = compute_statistical_distance(emp_pmf, unif_pmf)

        # Muestra esperada para Chi^2
        exp_counts = unif_pmf * len(all_comp)
        exp_counts = np.maximum(exp_counts, 1e-6)
        chi2_stat, p_val = chisquare(counts, f_exp=exp_counts)

        # Ventaja Atacante Bayesiano
        p_prior = 1.0 / bins_d
        p_max_obs = float(np.max(emp_pmf))
        bayes_gain = float(max(0.0, p_max_obs - p_prior))

        from transformations.dsa.audit_utils import compute_mutual_information_robust
        k_x = len(np.unique(all_sec))
        native_density = len(all_comp) / float(max(1, k_x * bins_d))
        num_bins_mi = None if native_density >= 50.0 else min(256, bins_d)
        mi_stats = compute_mutual_information_robust(
            s_vec=all_sec,
            out_vec=all_comp,
            num_bins=num_bins_mi,
            n_permutations=n_permutations,
            seed=self.seed
        )

        if kl_div < 0.05 and mi_stats['empirical_p_value'] > 0.01:
            interpretation = "Compress transformation preserves high uniformity (Low risk)"
        else:
            interpretation = "WARNING: Compression introduces detectable statistical bias or variance reduction"

        return {
            'scheme': self.params.name,
            'transformation': 'compression',
            'd': d,
            'entropy_before': float(np.log2(self.params.q)),
            'entropy_after': float(h_emp),
            'max_entropy_after': h_max,
            'kl_divergence': float(kl_div),
            'statistical_distance': float(stat_dist),
            'chi2_stat': float(chi2_stat),
            'chi2_pvalue': float(p_val),
            'chi2_p_value': float(p_val),
            'empirical_p_value': mi_stats['empirical_p_value'],
            'mi_mm_display': mi_stats['mi_mm_display'],
            'mi_null_mean': mi_stats['mi_null_mean'],
            'mi_null_std': mi_stats['mi_null_std'],
            'samples_per_cell': mi_stats['samples_per_cell'],
            'mutual_information': float(mi_stats['mi_mm_display']),
            'bayesian_attacker_gain': bayes_gain,
            'interpretation': interpretation
        }

    def audit_rounding_bias(self, d: int = 10, trials: int = 200, n_permutations: int = 500) -> Dict[str, Any]:
        """
        Audita el ruido introducido por el ciclo round-trip (Compress_d -> Decompress_d).
        """
        rounding_errors = []
        secrets = []

        for _ in range(trials):
            inst = self.generator.generate_instance()
            b = inst['b']
            s = inst['s']
            sim = simulate_kyber_rounding(b, self.params.q, d)
            rounding_errors.append(sim['rounding_error'].flatten())
            secrets.append(s.flatten())

        all_err = np.concatenate(rounding_errors)
        all_sec = np.concatenate(secrets)

        # Distribución del error de redondeo
        shift_err = all_err + (self.params.q // 2)
        bins_err = self.params.q
        counts = np.bincount(shift_err, minlength=bins_err)

        h_err = compute_entropy(shift_err, num_bins=bins_err)
        mean_err = float(np.mean(all_err))
        std_err = float(np.std(all_err))

        # Divergencia KL comparada con una distribución de error redondeado ideal acotada
        max_round_err = self.params.q / float(1 << (d + 1))
        ideal_width = max(1, int(2 * math.ceil(max_round_err) + 1))
        unif_err_pmf = np.full(ideal_width, 1.0 / ideal_width)

        obs_width_counts = counts[counts > 0]
        obs_width_pmf = obs_width_counts / float(np.sum(obs_width_counts))

        if len(obs_width_pmf) == len(unif_err_pmf):
            kl_div = compute_kl_divergence(obs_width_pmf, unif_err_pmf)
            stat_dist = compute_statistical_distance(obs_width_pmf, unif_err_pmf)
        else:
            kl_div = float(abs(h_err - np.log2(ideal_width)))
            stat_dist = float(abs(1.0 - (len(obs_width_pmf) / float(ideal_width))))

        bayes_gain = float(max(0.0, (1.0 / len(obs_width_pmf)) - (1.0 / ideal_width))) if len(obs_width_pmf) > 0 else 0.0

        from transformations.dsa.audit_utils import compute_mutual_information_robust
        k_x = len(np.unique(all_sec))
        k_y_native = max(1, len(obs_width_pmf))
        native_density = len(all_err) / float(max(1, k_x * k_y_native))
        num_bins_mi = None if native_density >= 50.0 else min(256, max(2, k_y_native))
        mi_stats = compute_mutual_information_robust(
            s_vec=all_sec,
            out_vec=all_err,
            num_bins=num_bins_mi,
            n_permutations=n_permutations,
            seed=self.seed
        )

        if abs(mean_err) < 0.5 and mi_stats['empirical_p_value'] > 0.01:
            interpretation = "Rounding introduces zero-centered bounded error with negligible secret correlation"
        else:
            interpretation = "WARNING: Rounding error is non-zero centered or exhibits dependence with secret"

        return {
            'scheme': self.params.name,
            'transformation': 'rounding',
            'd': d,
            'entropy_rounding_error': float(h_err),
            'mean_error': mean_err,
            'std_error': std_err,
            'kl_divergence': float(kl_div),
            'statistical_distance': float(stat_dist),
            'empirical_p_value': mi_stats['empirical_p_value'],
            'mi_mm_display': mi_stats['mi_mm_display'],
            'mi_null_mean': mi_stats['mi_null_mean'],
            'mi_null_std': mi_stats['mi_null_std'],
            'samples_per_cell': mi_stats['samples_per_cell'],
            'mutual_information': float(mi_stats['mi_mm_display']),
            'bayesian_attacker_gain': bayes_gain,
            'interpretation': interpretation
        }

    def audit_modular_reduction(self, trials: int = 200, reduction_type: str = "biased", n_permutations: int = 500) -> Dict[str, Any]:
        """
        Audita el comportamiento de reducciones modulares reales/imprecisas frente a la reducción exacta mod q.
        """
        reduced_values = []
        secrets = []

        for _ in range(trials):
            inst = self.generator.generate_instance()
            b = inst['b']
            s = inst['s']
            # b + un desplazamiento arbitrario para evaluar reducción
            raw = b + self.rng.integers(0, 2 * self.params.q, size=b.shape)
            red = modular_reduce(raw, self.params.q, mode=reduction_type)
            reduced_values.append(red.flatten())
            secrets.append(s.flatten())

        all_red = np.concatenate(reduced_values) % self.params.q
        all_sec = np.concatenate(secrets)

        if len(all_red) >= 15 * self.params.q:
            n_eval_bins = self.params.q
            counts = np.bincount(all_red, minlength=self.params.q)
        else:
            n_eval_bins = 256
            counts, _ = np.histogram(all_red, bins=n_eval_bins, range=(0, self.params.q))

        emp_pmf = counts / float(np.sum(counts))
        unif_pmf = np.full(n_eval_bins, 1.0 / n_eval_bins)

        h_emp = compute_entropy(all_red, num_bins=self.params.q)
        h_max = float(np.log2(self.params.q))
        kl_div = compute_kl_divergence(emp_pmf, unif_pmf)
        stat_dist = compute_statistical_distance(emp_pmf, unif_pmf)

        exp_counts = unif_pmf * len(all_red)
        exp_counts = np.maximum(exp_counts, 1e-6)
        chi2_stat, p_val = chisquare(counts, f_exp=exp_counts)

        bayes_gain = float(max(0.0, np.max(emp_pmf) - (1.0 / n_eval_bins)))

        from transformations.dsa.audit_utils import compute_mutual_information_robust
        mi_stats = compute_mutual_information_robust(
            s_vec=all_sec,
            out_vec=all_red,
            num_bins=min(256, self.params.q),
            n_permutations=n_permutations,
            seed=self.seed
        )

        if p_val > 0.01 and kl_div < 0.05:
            interpretation = "Modular reduction preserves coefficient distribution uniformity"
        else:
            interpretation = "WARNING: Biased modular reduction introduces observable frequency skewness"

        return {
            'scheme': self.params.name,
            'transformation': f'modular_reduction_{reduction_type}',
            'reduction_type': reduction_type,
            'entropy_before': h_max,
            'entropy_after': float(h_emp),
            'kl_divergence': float(kl_div),
            'statistical_distance': float(stat_dist),
            'chi2_stat': float(chi2_stat),
            'chi2_pvalue': float(p_val),
            'chi2_p_value': float(p_val),
            'empirical_p_value': mi_stats['empirical_p_value'],
            'mi_mm_display': mi_stats['mi_mm_display'],
            'mi_null_mean': mi_stats['mi_null_mean'],
            'mi_null_std': mi_stats['mi_null_std'],
            'samples_per_cell': mi_stats['samples_per_cell'],
            'mutual_information': float(mi_stats['mi_mm_display']),
            'bayesian_attacker_gain': bayes_gain,
            'interpretation': interpretation
        }

    def audit_pack_unpack_leakage(self, d: int = 12, trials: int = 200, n_permutations: int = 500) -> Dict[str, Any]:
        """
        Audita el flujo de bytes serializado producido por coefficient_pack / coefficient_unpack.
        Mide la entropía a nivel de byte (frente a 8 bits) y sesgos en el empaquetado.
        """
        all_bytes = bytearray()
        sec_aligned = []
        byte_aligned = []

        for _ in range(trials):
            inst = self.generator.generate_instance()
            poly = inst['b'][0]  # tomar el primer polinomio del vector
            poly_to_pack = compress_q(poly, self.params.q, d) if d < 12 else (poly % self.params.q)
            packed_bytes = coefficient_pack(poly_to_pack, self.params.q, d)
            all_bytes.extend(packed_bytes)

            s0 = inst['s'][0]
            for i in range(self.params.n):
                byte_idx = (i * d) // 8
                sec_aligned.append(int(s0[i]))
                byte_aligned.append(packed_bytes[byte_idx])

        byte_arr = np.frombuffer(bytes(all_bytes), dtype=np.uint8)
        counts = np.bincount(byte_arr, minlength=256)
        emp_pmf = counts / float(np.sum(counts))
        unif_pmf = np.full(256, 1.0 / 256)

        h_byte = compute_entropy(byte_arr, num_bins=256)
        h_max = 8.0
        kl_div = compute_kl_divergence(emp_pmf, unif_pmf)
        stat_dist = compute_statistical_distance(emp_pmf, unif_pmf)

        exp_counts = unif_pmf * len(byte_arr)
        exp_counts = np.maximum(exp_counts, 1e-6)
        chi2_stat, p_val = chisquare(counts, f_exp=exp_counts)

        sec_sample = np.array(sec_aligned, dtype=np.int64)
        byte_sample = np.array(byte_aligned, dtype=np.uint8)
        bayes_gain = float(max(0.0, np.max(emp_pmf) - (1.0 / 256)))

        from transformations.dsa.audit_utils import compute_mutual_information_robust
        k_x = len(np.unique(sec_sample))
        native_density = len(sec_sample) / float(max(1, k_x * 256))
        num_bins_mi = None if native_density >= 50.0 else min(256, max(2, int(len(sec_sample) / (50.0 * max(1, k_x)))))
        mi_stats = compute_mutual_information_robust(
            s_vec=sec_sample,
            out_vec=byte_sample,
            num_bins=num_bins_mi,
            n_permutations=n_permutations,
            seed=self.seed
        )

        if d < 12:
            if kl_div < 0.05 and mi_stats['empirical_p_value'] > 0.01:
                interpretation = "Byte packing stream exhibits high byte-entropy and no structural leakage"
            else:
                interpretation = "WARNING: Coefficient bit-packing produces non-uniform byte distribution or secret leakage"
        else:
            if h_byte > 7.5 and mi_stats['empirical_p_value'] > 0.01:
                interpretation = "Byte packing stream exhibits expected FIPS 203 byte-entropy (q < 2^12) and no secret leakage"
            else:
                interpretation = "WARNING: Coefficient bit-packing produces anomalous byte distribution or secret leakage"

        return {
            'scheme': self.params.name,
            'transformation': 'pack_unpack',
            'd': d,
            'byte_entropy': float(h_byte),
            'max_byte_entropy': h_max,
            'kl_divergence': float(kl_div),
            'statistical_distance': float(stat_dist),
            'chi2_stat': float(chi2_stat),
            'chi2_pvalue': float(p_val),
            'chi2_p_value': float(p_val),
            'empirical_p_value': mi_stats['empirical_p_value'],
            'mi_mm_display': mi_stats['mi_mm_display'],
            'mi_null_mean': mi_stats['mi_null_mean'],
            'mi_null_std': mi_stats['mi_null_std'],
            'samples_per_cell': mi_stats['samples_per_cell'],
            'mutual_information': float(mi_stats['mi_mm_display']),
            'bayesian_attacker_gain': bayes_gain,
            'interpretation': interpretation
        }

    def audit_secret_leakage_after_transform(self, transformation_name: str = "compression",
                                             transform_kwargs: Dict = None, trials: int = 200,
                                             n_permutations: int = 500) -> Dict[str, Any]:
        """
        Método genérico para evaluar filtración respecto al secreto tras cualquier transformador Kyber.
        """
        if transform_kwargs is None:
            transform_kwargs = {'d': 10}

        if transformation_name == "compression":
            res = self.audit_compression_bias(d=transform_kwargs.get('d', 10), trials=trials, n_permutations=n_permutations)
        elif transformation_name == "rounding":
            res = self.audit_rounding_bias(d=transform_kwargs.get('d', 10), trials=trials, n_permutations=n_permutations)
        elif transformation_name == "modular_reduction":
            res = self.audit_modular_reduction(trials=trials, reduction_type=transform_kwargs.get('reduction_type', 'biased'), n_permutations=n_permutations)
        elif transformation_name == "pack_unpack":
            res = self.audit_pack_unpack_leakage(d=transform_kwargs.get('d', 12), trials=trials, n_permutations=n_permutations)
        else:
            raise ValueError(f"Transformación desconocida: {transformation_name}")

        return res
