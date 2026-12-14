**Español** | [English](README_ENG.md)

# Framework de Evaluación y Auditoría Estadística de LWE / ML-KEM / ML-DSA (Release v2.1.0)
[![DOI](https://zenodo.org/badge/1313642539.svg)](https://doi.org/10.5281/zenodo.21622274)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Release v2.1.0](https://img.shields.io/badge/release-v2.1.0-green.svg)](https://github.com/Hackelman1/pqc-statistical-auditor)


Release oficial v2.1.0 del framework teórico y experimental para el análisis de uniformización estadística de ruido en Learning With Errors (LWE), Ring-LWE, Module-LWE y auditoría estadística y temporal integral de transformaciones reales de implementación en **ML-KEM (FIPS 203)** y **ML-DSA (FIPS 204)**.

---

## 1. Alcance y Descubrimientos Clave

1. **Teorema de Uniformización Modular en LWE (Teorema Matemático Condicional)**: Cota contractiva de distancia estadística mediante convolución circular, sujeta a la condición de independencia estructural ($e \bmod m \perp\!\!\!\perp -k q \bmod m$) verificada con probabilidad $\ge 1 - 2\eta/q$ (despreciable, $10^{-3}$ a $10^{-7}$ según el esquema, para $s \ne 0$) por desacoplamiento en la frontera de envolvente modular (ver Sección 4.2 del paper):
   $$\delta(P(e_{\text{effective}}), U(\mathbb{Z}_m)) \le \delta(P(-k q \bmod m), U(\mathbb{Z}_m))$$
2. **Criterios Algebraicos**: La uniformización completa del ruido efectivo exige $\gcd(q, m) = 1$ y dispersión suficiente del término de envolvente modular $k = \lfloor (A s + e)/q \rfloor \bmod m$.
3. **Prueba Sin Ruido ($e=0$)**: Demostración matemática condicional y empírica de que la uniformización es producida intrínsecamente por el término de envolvente $k$, independientemente de la magnitud de $e$, bajo la condición de independencia estructural ($e \bmod m \perp\!\!\!\perp -k q \bmod m$).
4. **Auditoría de Transformaciones Reales en ML-KEM / Kyber (FIPS 203)**:
   - Compresión ($\text{Compress}_d$) y Descompresión ($\text{Decompress}_d$).
   - Ruido por error de redondeo *round-trip*.
   - Reducción modular real e imprecisa (`exact` vs `biased`).
   - Empaquetamiento de bits/bytes (`coefficient_pack/unpack`).
   - **Conclusión de Auditoría**: Las transformaciones de implementación preservan la independencia estadística del ruido y no filtran información mutua sobre el secreto ($I_{\text{MM}}(S; \text{Salida}) \le 0.00025$ bits).
   - *Nota metodológica*: aunque las transformaciones de Kyber operan sobre espacios de estados nativamente acotados ($\le 2^{10}$ estados) que satisfacen $N \gg K_{XY}$ (con agrupamiento adaptativo a $B=256$ cuando es necesario), los Experimentos T–W ejecutan tests de permutación ($P = 500$ en `full_paper`) con corrección Miller-Madow y participan en el pool global $M = 23$ de control BH-FDR.
5. **Auditoría de Funciones de Redondeo, Descomposición y Pistas en ML-DSA / Dilithium (FIPS 204)**:
   - **`Decompose`**: Verificación empírica de que el residuo de parte baja $r_0 \in [-\gamma_2, \gamma_2]$ generado durante la firma no filtra información sobre la clave secreta $S_1$ ($I_{\text{MM}}(S_1; r_0) = 0.000000$ bits) para todos los niveles de seguridad.
   - **`Power2Round`**: Demostración de que el residuo truncado de la clave pública $t_0 \in [-4095, 4096]$ ($d=13$) actúa como ruido discreto uniforme de $13$ bits, sin revelar información mutua apreciable respecto a $S_1$ ni $S_2$ ($I_{\text{MM}}(S; t_0) \le 0.000067$ bits) y superando la prueba de ajuste de Chi-Cuadrado ($\chi^2\; p\text{-valor} > 0.18$).
   - **`MakeHint` / `UseHint`**: Verificación de que los vectores binarios de pistas $h \in \{0, 1\}^K$ transmitidos públicamente en las firmas digitales no filtran información mutua sobre las claves secretas ($I_{\text{MM}}(S_1; h) \le 0.000011$, $I_{\text{MM}}(S_2; h) = 0.000000$ bits) y presentan una distribución espacial homogénea ($\chi^2\; p\text{-valor} > 0.21$).
6. **Metodología de Auditoría Estadística Estocástica**: Evaluación estocástica mediante agrupamiento en binios fijos ($B = 256$), tests de permutación ($P = 500$, seed = 42) con suavizado add-one (Phipson & Smyth, 2010), agregación interna Bonferroni para barridos paramétricos y control global de multiplicidad Benjamini-Hochberg (BH-FDR) sobre las $M = 23$ hipótesis de fuga.

---

## 2. Estructura del Repositorio

```
pqc-statistical-auditor/
├── src/                         # Módulos centrales de generación, proyección y ataques
├── schemes/                     # Definición de parámetros e instancias (Module-LWE / Kyber)
│   └── module_lwe/              # Kyber512, Kyber768, Kyber1024 y KyberTransformAuditor
├── transformations/             # Operaciones reales Kyber y ML-DSA (compresión, redondeo, hints)
│   └── dsa/                     # Módulos de auditoría FIPS 204 (decompose, power2round, hint)
├── tests/                       # Suite de pruebas unitarias, regresión, controles y timing (62 tests)
├── docs/                        # Documentación teórica y metodológica bilingüe
│   ├── es/                      # 18 documentos en Español
│   └── en/                      # 18 documents in English
├── paper/                       # Manuscrito principal bilingüe (main.md / main_es.md)
├── results/                     # Datasets CSV y reporte consolidado generados al ejecutar
├── config/                      # Configuración centralizada YAML (default.yaml)
├── c_harness/                   # Implementación real C99 (Barrett CT vs vulnerable) y benchmark rdtscp
│   ├── pqc_ops.h
│   ├── pqc_ops.c
│   ├── pqc_timing_bench.c
│   └── Makefile
├── scripts/                     # Scripts de reconstrucción, controles, trazas, KATs y timing
│   ├── clean_results.py
│   ├── rebuild_all.py
│   ├── run_positive_controls.py
│   ├── audit_trace.py
│   ├── audit_timing.py
│   └── validate_kat.py
├── .github/workflows/ci.yml     # CI multi-versión (Python 3.10-3.12), KAT, controles, timing y E2E
├── run_all_experiments.py       # Punto de entrada único para los experimentos (M=23)
├── auditor.py                   # Interfaz principal de auditoría, trazas, KATs y timing TVLA
├── README.md
├── README_ENG.md
├── CHANGELOG.md
├── CHANGELOG_ENG.md
├── requirements.txt
├── LICENSE
└── CITATION.cff
```

---

## 3. Instalación

```bash
git clone https://github.com/Hackelman1/pqc-statistical-auditor.git
cd pqc-statistical-auditor
pip install -r requirements.txt
```

---

## 4. Ejecución y Reproducibilidad

### Reproducción Automatizada Completa Desde Cero (5 pasos)
Para limpiar resultados previos, ejecutar los 62 tests, validar conformidad KAT FIPS 203/204, verificar controles positivos y controles temporales TVLA, correr el pipeline completo ($M=23$) y regenerar los 5 artefactos:

```bash
python scripts/rebuild_all.py --mode fast_demo   # o --mode full_paper
```

### Benchmark de Controles Positivos y Curva de Potencia
Valida la sensibilidad del auditor frente a 6 fallos criptográficos inyectados (colapso de subgrupo, fuga LSB en `Compress_4`, omisión de rechazo ML-DSA, fugas de signo/pista en `Decompose`/`Power2Round`/`MakeHint`) y 2 controles negativos emparejados:

```bash
python scripts/run_positive_controls.py --mode fast_demo --power-curve
```

### Auditoría de Canal Lateral Temporal (TVLA / *dudect*) y Harness Real en C
Mide ciclos reales en C99 (`rdtscp` en `x86_64`, fallback `CLOCK_MONOTONIC`) contrastando variantes constante en tiempo (Barrett sin ramas) frente a implementaciones vulnerables (*KyberSlash* / división restauradora y bucles dependientes de datos) mediante test $t$ de Welch multi-percentil, Kolmogorov-Smirnov e Información Mutua por permutación:

```bash
# Controles sintéticos deterministas con picos de SO (+4000 ciclos)
python scripts/audit_timing.py --synthetic-controls

# Compilación, paridad KAT y auditoría TVLA real en vivo (kyber_compress y mldsa_decompose)
python scripts/audit_timing.py --c-harness --operation all --samples 10000 --reps 64

# Auditar archivo o directorio externo de latencias (.csv / .json / .npz)
python scripts/audit_timing.py --input ruta/traza_tiempo.csv --fail-on-leakage
```
> *Nota*: En hardware dedicado (*bare-metal*) puedes añadir `--strict-ct` para exigir `PASS` estricto en las variantes `ct`; en runners compartidos o VMs con *jitter* de hipervisor, los hard-gates de CI validan la paridad KAT exacta en C, los controles sintéticos deterministas y la detección inequívoca de las variantes `vuln`.

### Auditoría de Trazas Externas Reales (`.json`, `.csv`, `.npz`, hex FIPS 203)
Permite ingestar trazas generadas por implementaciones externas (`pq-crystals`, `liboqs` o bancos propios):

```bash
python scripts/audit_trace.py --input ruta/a/trazas_o_archivo.json --unpack-d 10 --fail-on-leakage
```

### Validación Determinista NIST FIPS 203 / FIPS 204 y Vectores ACVP
Verifica aritmética racional exacta (`Compress_d`/`Decompress_d`, `ByteEncode_d`/`ByteDecode_d`, `SamplePolyCBD`, anillo negacíclico y `Power2Round`/`Decompose`/`MakeHint`/`UseHint`):

```bash
python scripts/validate_kat.py [--acvp-json vectores_acvp.json]
```

### Invocación de la Auditoría Estadística Directa
```python
from auditor import (
    analyze_scheme,
    audit_trace,
    run_positive_controls,
    validate_kat,
    audit_timing,
    run_timing_controls,
    validate_c_harness_kat,
)

# Auditoría de compresión d=10 en Kyber512
analyze_scheme(scheme="Kyber512", transformation="compression", parameters={"d": 10})

# Validación KAT, controles positivos, trazas externas y canal temporal TVLA/C
validate_kat()
run_positive_controls(mode="fast_demo")
audit_trace("mi_traza.json", unpack_d=10)
validate_c_harness_kat()
run_timing_controls()
audit_timing("mi_traza_tiempo.csv")
```

---

## 5. Artefactos Generados (`results/`)

- `final_table.csv`: Dataset unificado de experimentos LWE y proyecciones $Z_q \to Z_m$.
- `kyber_transform_table.csv`: Dataset de auditoría de transformaciones reales en Kyber512 (Exp T–W).
- `dsa_transform_table.csv`: Dataset unificado de auditoría para las transformaciones en ML-DSA (FIPS 204).
- `positive_controls_table.csv`: Resultados del benchmark de 6 controles positivos con fallas inyectadas y 2 controles negativos limpios (`TPR`, `FPR`, BH-FDR).
- `summary_report.md`: Reporte ejecutivo consolidado (BH-FDR sobre $M = 23$ hipótesis).

### Resultados de Auditoría ML-DSA (FIPS 204) — Muestra $N = 500,000$ ($B = 256$, $P = 500$)

| Esquema | Función | Parámetros | Densidad $N/K_{XY}$ | $\chi^2$ $p$-valor | $I_{\text{MM}}$ (bits) | Media Nula $\pm$ Std (bits) | $p$-valor Add-One | Leakage FDR $q$-valor | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ML-DSA-44** | `Decompose` | $\gamma_2=95232, \eta=2$ | $390.6$ | $0.4877$ | $0.000000$ | $-0.00000 \pm 0.00007$ | $0.9621$ | $1.0000$ | **PASS** |
| **ML-DSA-65/87** | `Decompose` | $\gamma_2=261888, \eta=4$ | $217.0$ | $0.2480$ | $0.000000$ | $0.00001 \pm 0.00009$ | $0.6267$ | $1.0000$ | **PASS** |
| **ML-DSA-44** | `Power2Round` | $d=13, \eta=2$ | $390.6$ | $0.1868$ | $0.000067$ | $0.00000 \pm 0.00007$ | $0.2954$ | $0.8493$ | **PASS** |
| **ML-DSA-65/87** | `Power2Round` | $d=13, \eta=4$ | $217.0$ | $0.7169$ | $0.000000$ | $0.00000 \pm 0.00010$ | $1.0000$ | $0.8493$ | **PASS** |
| **ML-DSA-44** | `MakeHint` | $\gamma_2=95232, \eta=2$ | $50000.0$ | $0.2189$ | $0.000000$ | $0.00000 \pm 0.00000$ | $0.9341$ | $0.6765$ | **PASS** |
| **ML-DSA-65/87** | `MakeHint` | $\gamma_2=261888, \eta=4$ | $27777.8$ | $0.2468$ | $0.000011$ | $-0.00000 \pm 0.00001$ | $0.0798$ | $0.6765$ | **PASS** |

---

## 6. Lo Que Demuestra y NO Demuestra Este Framework

- **SÍ Demuestra**:
  - Que las proyecciones modulares con $\gcd(q, m) = 1$ destruyen la estructura estadística observada del ruido bajo la condición de independencia estructural ($e \bmod m \perp\!\!\!\perp -k q \bmod m$) verificada con probabilidad $\ge 1 - 2\eta/q$ (despreciable, $10^{-3}$ a $10^{-7}$ según el esquema, para $s \ne 0$) por desacoplamiento en la frontera de envolvente modular (ver Sección 4.2 del paper).
  - Que las transformaciones reales de compresión, redondeo, descomposición y generación de pistas en Kyber (FIPS 203) y ML-DSA (FIPS 204) conservan una alta uniformidad y no aportan ventaja estadística al atacante, y que el motor temporal TVLA/*dudect* distingue implementaciones C constante en tiempo de variantes vulnerables en ciclos reales de CPU.
- **NO Demuestra**:
  - Una ruptura de la seguridad criptográfica de ML-KEM / Kyber (FIPS 203) o ML-DSA / Dilithium (FIPS 204).
  - Vulnerabilidades físicas de consumo o radiación electromagnética (SPA/DPA) ni cobertura completa de protocolos NTT/KeyGen/Encaps/Decaps/Sign de extremo a extremo.

---

## 7. Cita

```bibtex
@software{Hackelman_PQC_Statistical_Auditor_2026,
  author = {Hackelman},
  title = {Modular Projection Effects and Implementation Audit in LWE, ML-KEM, and ML-DSA},
  year = {2026},
  version = {2.1.0},
  url = {https://github.com/Hackelman1/pqc-statistical-auditor}
}
```

---

## 8. Licencia

Distribuido bajo la Licencia [MIT](LICENSE).
