from typing import List, Dict, Any
from schemes.module_lwe.kyber_transform_audit import KyberTransformAuditor
from schemes.module_lwe.parameters import KYBER_512
from transformations.dsa.audit_utils import aggregate_sweep_p_value, compute_mutual_information_robust


def run_kem_suite(
    trials: int = 200, n_permutations: int = 500, seed: int = 42
) -> List[Dict[str, Any]]:
    """Ejecuta la suite de auditoría ML-KEM / Kyber (FIPS 203) (Experimentos T a W - 4 Experimentos)."""
    auditor = KyberTransformAuditor(params=KYBER_512, seed=seed)

    # Exp T - Compresión (Compress_10)
    res_t = auditor.audit_compression_bias(d=10, trials=trials, n_permutations=n_permutations)
    res_t["experiment_id"] = "Exp_T_Kyber_Compress"

    # Exp U - Redondeo round-trip
    res_u = auditor.audit_rounding_bias(d=10, trials=trials, n_permutations=n_permutations)
    res_u["experiment_id"] = "Exp_U_Kyber_Rounding"

    # Exp V - Reducción Modular sesgada (verifica ausencia de fuga de secreto pese a sesgo marginal)
    res_v = auditor.audit_modular_reduction(trials=trials, reduction_type="biased", n_permutations=n_permutations)
    res_v["experiment_id"] = "Exp_V_Kyber_ModularReduction"

    # Exp W - Pack/Unpack sobre coeficientes comprimidos (ByteEncode_10(Compress_10))
    res_w = auditor.audit_pack_unpack_leakage(d=10, trials=trials, n_permutations=n_permutations)
    res_w["experiment_id"] = "Exp_W_Kyber_PackUnpack"

    return [res_t, res_u, res_v, res_w]
