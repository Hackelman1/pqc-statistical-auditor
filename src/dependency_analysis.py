import numpy as np
from typing import Dict, Tuple
from src.lwe_generator import LWEGenerator
from src.general_projection import GeneralProjection
from src.mutual_info import MutualInformationCalculator

class DependencyAnalysis:
    """
    Módulo de Análisis de Dependencias Laterales de k (Fase 6):
    Estudia experimentalmente la independencia condicional de k mod m frente a s_m y A_m.
    Calcula Información Mutua (Miller-Madow), Correlación de Pearson y Distancia Estadística Condicional.
    """

    def __init__(self, mod: int = 6):
        self.m = mod

    def evaluate_k_dependencies(self, q: int = 3329, m: int = 6, n: int = 2, 
                                trials: int = 1000, eta: int = 2, seed: int = None) -> Dict:
        """
        Calcula I(k_m; s_m), I(k_m; A_m), correlación de Pearson y distancia estadística condicional
        sobre instancias LWE independientes para evitar variables degeneradas constantes.
        """
        rng = np.random.default_rng(seed)

        s_all = rng.integers(0, q, size=(trials, n), dtype=np.int64)
        A_all = rng.integers(0, q, size=(trials, n), dtype=np.int64)
        if eta > 0:
            e_all = rng.binomial(eta, 0.5, size=trials) - rng.binomial(eta, 0.5, size=trials)
        else:
            e_all = np.zeros(trials, dtype=np.int64)

        y = np.sum(A_all * s_all, axis=1) + e_all
        k_m = (y // q) % m

        s_m_first = s_all[:, 0] % m
        A_m_first = A_all[:, 0] % m

        mi_calc = MutualInformationCalculator(mod=m)

        # Información Mutua con corrección Miller-Madow
        mi_k_s = mi_calc.miller_madow_mi(k_m, s_m_first)
        mi_k_A = mi_calc.miller_madow_mi(k_m, A_m_first)

        # Correlación de Pearson segura ante varianza nula
        if trials > 1 and np.std(k_m) > 0 and np.std(s_m_first) > 0:
            corr_k_s = float(np.corrcoef(k_m, s_m_first)[0, 1])
        else:
            corr_k_s = 0.0

        if trials > 1 and np.std(k_m) > 0 and np.std(A_m_first) > 0:
            corr_k_A = float(np.corrcoef(k_m, A_m_first)[0, 1])
        else:
            corr_k_A = 0.0

        # Distancia Estadística Condicional: E_s [ d_stat( P(k | s) || P(k) ) ]
        k_uncond_pmf = np.bincount(k_m, minlength=m) / trials

        unique_s = np.unique(s_m_first)
        cond_distances = []

        for val_s in unique_s:
            k_s = k_m[s_m_first == val_s]
            if len(k_s) > 0:
                k_cond_pmf = np.bincount(k_s, minlength=m) / len(k_s)
                d_stat = float(0.5 * np.sum(np.abs(k_cond_pmf - k_uncond_pmf)))
                cond_distances.append(d_stat * (len(k_s) / trials))

        mean_cond_dstat = float(np.sum(cond_distances))

        return {
            'q': q,
            'm': m,
            'n': n,
            'trials': trials,
            'MI_k_sm': mi_k_s,
            'MI_k_Am': mi_k_A,
            'corr_k_sm': corr_k_s,
            'corr_k_Am': corr_k_A,
            'mean_cond_dstat': mean_cond_dstat
        }
