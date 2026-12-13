from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

from src.trace_auditor import (
    export_external_trace,
    audit_trace_file,
    audit_trace_directory,
)


def _generate_sample_trace(path: str | Path, num_samples: int = 10000, seed: int = 42) -> Path:
    rng = np.random.default_rng(seed)
    q, m = 3329, 6
    a = rng.integers(0, q, size=num_samples, dtype=np.int64)
    s = rng.choice(np.array([-2, -1, 1, 2], dtype=np.int64), size=num_samples)
    e = rng.binomial(2, 0.5, size=num_samples) - rng.binomial(2, 0.5, size=num_samples)
    b_m = ((a * s + e) % q) % m
    return export_external_trace(
        path,
        secret=s,
        observation=b_m,
        metadata={"scheme": "LWE-Sample", "operation": "projection_mod6", "q": q, "modulus": m},
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Auditor estadístico de trazas externas PQC (.json, .csv, .npz, hex)"
    )
    parser.add_argument("--input", help="Ruta al archivo o directorio de trazas")
    parser.add_argument("--format", default="auto", choices=["auto", "json", "csv", "npz"])
    parser.add_argument("--secret-col", default="secret", help="Nombre de clave/columna del secreto")
    parser.add_argument("--observation-col", default="observation", help="Nombre de clave/columna de observación")
    parser.add_argument("--unpack-d", type=int, default=None, help="Bits por coeficiente al desempaquetar hex FIPS 203")
    parser.add_argument("--unpack-length", type=int, default=None, help="Longitud por bloque hex al desempaquetar")
    parser.add_argument("--n-permutations", type=int, default=500, help="Número de permutaciones para test nulo")
    parser.add_argument("--seed", type=int, default=42, help="Semilla aleatoria determinista")
    parser.add_argument("--alpha", type=float, default=0.05, help="Nivel de significancia alpha")
    parser.add_argument("--output", default=None, help="Ruta opcional (.csv o .json) para exportar resultados")
    parser.add_argument(
        "--fail-on-leakage",
        action="store_true",
        help="Devuelve código de salida 1 si se detecta WARNING/fuga en alguna traza",
    )
    parser.add_argument(
        "--generate-sample",
        default=None,
        help="Genera una traza sintética limpia en la ruta dada para pruebas y termina",
    )
    args = parser.parse_args()

    if args.generate_sample:
        out = _generate_sample_trace(args.generate_sample, seed=args.seed)
        print(f"Traza de muestra generada en '{out}'.")
        return 0

    if not args.input:
        parser.error("Debe especificar --input o --generate-sample.")

    in_path = Path(args.input)
    if in_path.is_dir():
        batch = audit_trace_directory(
            in_path,
            fmt=args.format,
            secret_col=args.secret_col,
            observation_col=args.observation_col,
            unpack_d=args.unpack_d,
            unpack_length=args.unpack_length,
            n_permutations=args.n_permutations,
            seed=args.seed,
            alpha=args.alpha,
        )
        results = batch["results"]
        for r in results:
            print(r["formatted_report"])
            print("-" * 60)
        summary = batch["summary"]
        print(
            f"Resumen directorio: {summary['total']} trazas "
            f"(PASS={summary['passed']}, WARNING={summary['warnings']})"
        )
        has_warning = summary["warnings"] > 0
    else:
        res = audit_trace_file(
            in_path,
            fmt=args.format,
            secret_col=args.secret_col,
            observation_col=args.observation_col,
            unpack_d=args.unpack_d,
            unpack_length=args.unpack_length,
            n_permutations=args.n_permutations,
            seed=args.seed,
            alpha=args.alpha,
        )
        results = [res]
        print(res["formatted_report"])
        has_warning = not res["is_safe"]

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        clean_records = [
            {k: v for k, v in r.items() if k != "formatted_report" and not isinstance(v, (dict, list))}
            for r in results
        ]
        if out_path.suffix.lower() == ".json":
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(clean_records, f, indent=2)
        else:
            pd.DataFrame(clean_records).to_csv(out_path, index=False)
        print(f"Resultados exportados en '{out_path}'.")

    if args.fail_on_leakage and has_warning:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
