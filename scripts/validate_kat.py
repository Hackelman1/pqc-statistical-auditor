from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.kat_validator import run_kat_validation


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validador determinista de conformidad NIST FIPS 203 (ML-KEM) y FIPS 204 (ML-DSA)"
    )
    parser.add_argument(
        "--acvp-json",
        default=None,
        help="Ruta opcional a un archivo JSON con vectores de prueba ACVP/KAT externos",
    )
    parser.add_argument(
        "--json-output",
        default=None,
        help="Ruta opcional para exportar el resultado de conformidad en JSON",
    )
    args = parser.parse_args()

    summary = run_kat_validation(acvp_json_path=args.acvp_json)

    print("\n[Validación de Conformidad NIST FIPS 203 / FIPS 204]")
    print("-" * 76)
    print(f"{'Comprobación':40s} {'Vectores':10s} {'Estado'}")
    print("-" * 76)
    for c in summary["checks"]:
        status = "PASS" if c["passed"] else "FAIL"
        print(f"{c['check_id']:40s} {c['vectors_checked']:<10d} {status}")
        if c["mismatches"]:
            for err in c["mismatches"]:
                print(f"  -> MISMATCH: {err}")
    print("-" * 76)
    print(f"Resultado: {summary['passed_checks']}/{summary['total_checks']} suites aprobadas.")

    if args.json_output:
        out = Path(args.json_output)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        print(f"Reporte JSON exportado en '{out}'.")

    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
