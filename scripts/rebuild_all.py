import argparse
import os
import sys
import subprocess
from pathlib import Path


def rebuild_all(mode: str | None = None):
    """
    Script maestro de reconstrucción desde cero para la Release v2.1.0.
    """
    root_dir = Path(__file__).resolve().parent.parent
    os.chdir(root_dir)
    env = {**os.environ, "PYTHONPATH": str(root_dir)}

    print("==========================================================================")
    print(" RECONSTRUCCIÓN COMPLETA Y VALIDACIÓN DESDE CERO (Release v2.1.0)")
    print("==========================================================================")

    # 1. Limpieza de resultados previos
    print("\n[Paso 1/5] Limpiando resultados previos...")
    clean_script = root_dir / "scripts" / "clean_results.py"
    res_clean = subprocess.run([sys.executable, str(clean_script)], capture_output=True, text=True, env=env)
    if res_clean.returncode != 0:
        print(f"ERROR al limpiar resultados: {res_clean.stderr}")
        sys.exit(1)
    print(res_clean.stdout.strip())

    # 2. Ejecución de pruebas unitarias
    print("\n[Paso 2/5] Ejecutando suite de pruebas unitarias (pytest tests/)...")
    res_test = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-v", "--disable-warnings"],
        capture_output=True,
        text=True,
        env=env,
    )
    print(res_test.stdout)
    if res_test.returncode != 0:
        print(f"ERROR en pruebas unitarias: {res_test.stderr}")
        sys.exit(1)

    # 3. Validación KAT (FIPS 203/204) y Benchmark de Controles Positivos
    print("\n[Paso 3/5] Ejecutando validación KAT FIPS 203/204 y controles positivos...")
    kat_script = root_dir / "scripts" / "validate_kat.py"
    res_kat = subprocess.run([sys.executable, str(kat_script)], capture_output=True, text=True, env=env)
    print(res_kat.stdout)
    if res_kat.returncode != 0:
        print(f"ERROR en validación KAT: {res_kat.stderr}")
        sys.exit(1)

    pc_script = root_dir / "scripts" / "run_positive_controls.py"
    cmd_pc = [sys.executable, str(pc_script), "--output", "results/positive_controls_table.csv"]
    if mode is not None:
        cmd_pc.extend(["--mode", mode])
    res_pc = subprocess.run(cmd_pc, capture_output=True, text=True, env=env)
    print(res_pc.stdout)
    if res_pc.returncode != 0:
        print(f"ERROR en benchmark de controles positivos: {res_pc.stderr}")
        sys.exit(1)

    timing_script = root_dir / "scripts" / "audit_timing.py"
    res_timing = subprocess.run(
        [sys.executable, str(timing_script), "--synthetic-controls"],
        capture_output=True,
        text=True,
        env=env,
    )
    print(res_timing.stdout)
    if res_timing.returncode != 0:
        print(f"ERROR en controles sintéticos temporales TVLA: {res_timing.stderr}")
        sys.exit(1)

    # 4. Ejecución de la suite completa (M=23)
    print("\n[Paso 4/5] Ejecutando suite de experimentos y auditorías (run_all_experiments.py)...")
    runner_script = root_dir / "run_all_experiments.py"
    cmd_run = [sys.executable, str(runner_script)]
    if mode is not None:
        cmd_run.extend(["--mode", mode])
    res_run = subprocess.run(cmd_run, capture_output=True, text=True, env=env)
    print(res_run.stdout)
    if res_run.returncode != 0:
        print(f"ERROR durante la ejecución: {res_run.stderr}")
        sys.exit(1)

    # 5. Verificación de artefactos generados
    print("\n[Paso 5/5] Verificando integridad de los 5 artefactos exportados...")
    results_dir = root_dir / "results"
    required_files = [
        "final_table.csv",
        "kyber_transform_table.csv",
        "dsa_transform_table.csv",
        "positive_controls_table.csv",
        "summary_report.md",
    ]

    missing = []
    for req in required_files:
        fpath = results_dir / req
        if not fpath.exists() or fpath.stat().st_size == 0:
            missing.append(req)

    if missing:
        print(f"ERROR: Los siguientes artefactos requeridos no fueron generados correctamente: {missing}")
        sys.exit(1)

    print("SUCCESS: Todos los artefactos fueron verificados e inspeccionados correctamente.")
    print("==========================================================================")
    print(" RECONSTRUCCIÓN COMPLETA CONCLUIDA EXITOSAMENTE (Release v2.1.0 Listo)")
    print("==========================================================================")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Reconstrucción completa desde cero (Release v2.1.0)")
    parser.add_argument(
        "--mode",
        choices=["fast_demo", "full_paper"],
        default=None,
        help="Modo de ejecución pasado a run_all_experiments.py y controles positivos",
    )
    args = parser.parse_args()
    rebuild_all(mode=args.mode)
