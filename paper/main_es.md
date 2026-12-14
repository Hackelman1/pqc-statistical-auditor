**Español** | [English](main.md)

# Efectos de la Proyección Modular en LWE: Condiciones Algebraicas para la Uniformización Estadística del Ruido y Auditoría de Implementación en ML-KEM y ML-DSA

**Autor**: Hackelman  
**Fecha**: 28 de julio de 2026 (actualizado a v2.1.0 en diciembre de 2026)  
**Clasificación**: Criptografía Matemática / Criptografía Basada en Retículos / Estocástica Aplicada  

---

## Resumen
En criptografía basada en retículos, las instancias de Learning With Errors (LWE) y Module-LWE ocultan vectores secretos añadiendo términos de error no uniformes (como Distribuciones Binomiales Centradas, CBD). Al analizar instancias LWE bajo reducciones homomórficas proyectivas $\pi_m: \mathbb{Z}_q \to \mathbb{Z}_m$ ($m \ll q$), surge una pregunta fundamental: si el ruido observable conserva su estructura no uniforme o sufre uniformización estadística.

En este trabajo demostramos el **Teorema de Uniformización Modular en LWE** y establecemos una cota contractiva de distancia estadística mediante convolución circular:
$$\delta(P(e_{\text{effective}}), U(\mathbb{Z}_m)) \le \delta(P(-k q \bmod m), U(\mathbb{Z}_m))$$
Probamos que la uniformización del ruido efectivo $e_{\text{effective}} = (b_m - A_m s_m) \bmod m$ depende de dos criterios explícitos: una condición algebraica de soporte ($\gcd(q, m) = 1$) y una condición probabilística sobre el término de envolvente modular $k = \lfloor (A s + e)/q \rfloor \bmod m$. Asimismo, demostramos en un régimen LWE sin ruido ($e = 0$) que la uniformización estadística es una propiedad intrínseca generada únicamente por el término de envolvente modular.

Validamos nuestros resultados analíticos sobre un conjunto canónico de 23 evaluaciones experimentales con control FDR (16 Experimentos LWE A–P, 4 Experimentos ML-KEM T–W y 3 Experimentos ML-DSA FIPS 204). Evaluaciones exploratorias Q, R y S complementan el marco analizando uniformización marginal de coeficientes y mapas estructurales fuera del grupo de control múltiple. Finalmente, extendemos el framework a una auditoría estadística empírica integral de transformaciones a nivel de implementación en **ML-KEM (FIPS 203)** y **ML-DSA (FIPS 204)**. Evaluando $N = 500,000$ muestras (y $N = 102,400$ coeficientes en 200 ensayos de Kyber512) con información mutua corregida por sesgo de Miller-Madow y tests de permutación, demostramos que los operadores reales de implementación —compresión, redondeo, empaquetamiento de coeficientes, descomposición (`Decompose`), redondeo de clave pública (`Power2Round`) y generación de bits de pista (`MakeHint` / `UseHint`)— preservan la independencia estadística del ruido y filtran información mutua despreciable respecto a los vectores secretos ($I_{\text{MM}}(S; \text{Salida}) \le 0.00025$ bits, todos los BH-FDR $q > 0.67$). Complementamos el estudio con controles positivos calibrados, validación determinista de conformidad KAT y auditoría temporal TVLA/*dudect* sobre implementaciones reales en C99.

---

## 1. Introducción
Los esquemas criptográficos basados en retículos estandarizados por NIST, como **ML-KEM (Kyber / FIPS 203)** y **ML-DSA (Dilithium / FIPS 204)**, fundamentan su dureza en los problemas Learning With Errors (LWE), Module-LWE (M-LWE) y Module Short Integer Solution (M-SIS) sobre anillos enteros $\mathbb{Z}_q$ y anillos polinómicos $R_q = \mathbb{Z}_q[x] / (x^N + 1)$. Las observaciones públicas $b = A s + e \pmod q$ enmascaran los vectores secretos $s \in \mathbb{Z}_q^n$ mediante ruido centrado $e \sim \text{CBD}(\eta)$ o distribuciones secretas discretas uniformes acotadas.

Las reducciones homomórficas proyectivas a anillos menores $\mathbb{Z}_m$ ($m \ge 2$), así como los operadores prácticos de redondeo y descomposición, constituyen herramientas analíticas clave. Este artículo deriva las condiciones algebraicas exactas bajo las cuales la reducción modular destruye por completo la estructura estadística observable del error, y presenta una auditoría empírica completa de las transformaciones de implementación en los estándares post-cuánticos.

---

## 2. Fundamentos Matemáticos
Sea $q \ge 3$ un entero impar y $n = 256$ el grado del anillo polinómico $R_q = \mathbb{Z}_q[x]/(x^n + 1)$. Una muestra M-LWE $(A, b) \in R_q^{k \times l} \times R_q^k$ satisface:
$$b = A s_1 + s_2 \pmod q$$
donde $s_1 \in R_q^l$ y $s_2 \in R_q^k$ son los vectores secreto y de ruido, $A \leftarrow U(R_q^{k \times l})$ es la matriz pública y $b \in R_q^k$ es el vector de observación pública.

### 2.1 Distribuciones de Secreto y Ruido
1. **Distribución Binomial Centrada ($\text{CBD}$)**: Empleada en ML-KEM, donde $\text{CBD}(\eta)$ se define como $e = \sum_{i=1}^\eta a_i - \sum_{i=1}^\eta b_i$ con $a_i, b_i \leftarrow U(\{0, 1\})$.
2. **Distribución Discreta Uniforme Acotada $U([-\eta, \eta])$**: Empleada en ML-DSA (FIPS 204) para los vectores secretos $S_1, S_2$, con coeficientes equiprobables en $[-\eta, \eta]$ y $\eta \in \{2, 4\}$.

### 2.2 Parámetros Aritméticos de ML-DSA (FIPS 204)
Las operaciones de ML-DSA se ejecutan sobre el módulo primario $q = 8380417 = 2^{23} - 2^{13} + 1$:
- **Truncado de Clave Pública ($d$)**: $d = 13$ bits, con espacio residual $2^d = 8192$.
- **Parámetro de Descomposición ($\gamma_2$)**: $\gamma_2 = 95232 = (q-1)/88$ (ML-DSA-44) o $\gamma_2 = 261888 = (q-1)/32$ (ML-DSA-65/87).
- **Cota de Enmascaramiento ($\gamma_1$)**: $\gamma_1 = 2^{17} = 131072$ (ML-DSA-44) o $\gamma_1 = 524288$ (ML-DSA-65/87).

---

## 3. Modelo de Proyección Modular
Aplicando la reducción $\pi_m: x \mapsto x \bmod m$:
$$A_m = A \bmod m, \quad b_m = b \bmod m, \quad s_m = s \bmod m$$
El observador público calcula el ruido efectivo:
$$e_{\text{effective}} = (b_m - A_m s_m) \bmod m$$

En aritmética no reducida $\mathbb{Z}$:
$$A s + e = k q + b \implies b_m = (A_m s_m + e_m - k q) \bmod m$$
Por tanto, $e_{\text{effective}} \equiv (e \bmod m - k (q \bmod m)) \pmod m$.

---

## 4. Teorema de Uniformización por Envolvente y Criterios de Independencia

### 4.1 Tres Niveles de Certeza Formal
Nuestro marco teórico y empírico exige tres niveles explícitos de rigor formal:
- **Nivel 1 (Teorema Matemático Condicional)**: Cota contractiva de distancia estadística mediante convolución circular, condicionada a la independencia estocástica de los componentes modulares (y $s \ne 0$).
- **Nivel 2 (Resultado Condicionado por Hipótesis)**: Si la variable de envolvente satisface $P(-k q \bmod m) = U(\mathbb{Z}_m)$, entonces el ruido efectivo observable $e_{\text{effective}}$ se distribuye estrictamente uniforme sobre $\mathbb{Z}_m$.
- **Nivel 3 (Monte Carlo y Tests de Permutación con Control FDR)**: Evaluaciones numéricas mostrando $KL < 0.004$ bits para parámetros Kyber ($q=3329, m=6$), junto con tests de permutación empíricos ($P = 500$) bajo control de Tasa de Falsos Descubrimientos de Benjamini-Hochberg (BH-FDR) demostrando $q$-valores $> 0.67$ en toda la familia de $M = 23$ hipótesis de fuga.

### 4.2 Demostración Matemática de la Cota de Contracción
Sea $e_{\text{effective}} \equiv (e \bmod m - k (q \bmod m)) \pmod m$, donde $k = \lfloor (A s + e)/q \rfloor$.

*Condición de Independencia Estructural*: Dado que tanto $q = 3329$ en ML-KEM como $q = 8380417$ en ML-DSA son primos y $A$ se muestrea uniformemente al azar con independencia de $s$, para cualquier $s \ne 0$ fijo el producto $A s \bmod q$ es **exactamente** uniforme sobre $\mathbb{Z}_q$ —consecuencia directa del álgebra lineal sobre un cuerpo finito, no una mera heurística de "alta entropía".

Sea $x_0 = (A s) \bmod q \in [0, q)$. Añadir ruido $e \sim \text{CBD}(\eta)$ (con soporte $[-\eta, \eta]$) altera el cociente de envolvente $k$ respecto al caso sin ruido si y solo si $x_0$ cae a distancia menor o igual a $\eta$ de la frontera modular. Como $x_0$ es exactamente uniforme sobre $q$ enteros:
$$P\big(k(As+e) \ne k(As)\big) \le \frac{2\eta}{q}$$

Para los parámetros auditados en este trabajo, esta probabilidad es:
- ML-KEM/Kyber ($q = 3329$): $\eta = 2 \Rightarrow 1.2\times10^{-3}$; $\eta = 3 \Rightarrow 1.8\times10^{-3}$
- ML-DSA ($q = 8380417$): $\eta = 2 \Rightarrow 4.8\times10^{-7}$; $\eta = 4 \Rightarrow 9.5\times10^{-7}$

Esta cota analítica $2\eta/q$ se verifica empíricamente en el **Experimento A**, que mide la información mutua $I(k \bmod m; e \bmod m)$ mediante permutaciones sobre pares acoplados de envolvente y error CBD.

Por un argumento estándar de acoplamiento, dos variables aleatorias que coinciden salvo probabilidad $p$ tienen distancia de variación total a lo sumo $p$. Aplicándolo al acoplamiento entre la distribución conjunta real de $(e \bmod m, -k q \bmod m)$ y el producto independiente supuesto en la convolución se obtiene:
$$\left| \delta\big(P(e_{\text{effective}}), U\big) - \delta\big(P_e \circledast P_{-kq}, U\big) \right| \le \frac{2\eta}{q}$$
despreciable frente al suelo de ruido del estimador reportado en la Sección 7.

Bajo esta independencia condicional, la densidad satisface la convolución circular discreta $P(e_{\text{effective}}) = P(e \bmod m) \circledast P(-k q \bmod m)$. Definiendo $\delta(P, Q) = \frac{1}{2} \sum_x |P(x) - Q(x)|$ y usando $P_e \circledast U = U$:

$$\delta(P_e \circledast P_{-kq}, U) = \delta(P_e \circledast P_{-kq}, P_e \circledast U) \le \sum_j P_e(j) \cdot \delta(P_{-kq}, U) = \delta(P_{-kq}, U)$$

### 4.3 Régimen Sin Ruido ($e = 0$)
Cuando $e = 0$, $b = A s \pmod q$, de modo que $e_{\text{effective}} \equiv -k q \pmod m$. Por tanto:
$$P(e_{\text{effective}}) = P(-k q \bmod m)$$
Esto demuestra que la uniformización del ruido es producida **exclusivamente por el término de envolvente modular $k$**, independientemente de la presencia o distribución de $e$.

---

## 5. Validación Experimental Teórica en LWE (Experimentos A–P)
Ejecutamos 16 protocolos experimentales canónicos sobre proyecciones LWE:
- **Experimento A**: Verificación empírica del Teorema 4.2 midiendo $I(k \bmod m; e \bmod m)$.
- **Experimentos B–C**: Fuga del secreto $I(s; b \bmod 6)$ en barridos de dimensión $n \in \{2..5\}$ y número de muestras $m \in \{4..64\}$.
- **Experimentos D–F**: Información mutua condicional $I(S_m; B_m \mid A_m) \equiv I(S_m; (A_m, B_m))$ y tests de independencia Miller-Madow.
- **Experimentos G–I**: Mapa completo de sensibilidad $q \times m$, restricciones de subgrupo ($\gcd(q, m) > 1$) y verificación de convolución circular.
- **Experimentos J–K**: Análisis probabilístico de $k \bmod m$ y dependencia multivariada del vector de envolvente $I(S_m; \mathbf{k}_m)$.
- **Experimentos L–M**: Robustez frente a distribuciones del secreto (uniforme, CBD, binomial, ternario, fijo) y del ruido (CBD1–3, gaussiano, ruido cero).
- **Experimentos N–O**: Escalado en dimensiones secretas $n \in [1..32]$ y reducción condicional de entropía $H(S_m) - H(S_m \mid A_m, B_m)$.
- **Experimento P**: Escalado muestral ($N = 10^3, 10^4, 10^5, 10^6$), verificando convergencia asintótica.

Los protocolos exploratorios **Q, R y S** evalúan la uniformización de coeficientes Kyber, mapas de calor $q \times m$ y comparaciones estructurales LWE/RLWE/Module-LWE fuera del grupo de control múltiple.

---

## 6. Transformaciones a Nivel de Implementación en ML-KEM (FIPS 203)

Mientras que las proyecciones algebraicas $\pi_m: \mathbb{Z}_q \to \mathbb{Z}_m$ modelan abstracciones matemáticas ideales, las implementaciones reales de ML-KEM (FIPS 203) emplean operadores numéricos y de serialización específicos. Auditamos cuatro operaciones concretas:
1. **Compresión de Coeficientes ($\text{Compress}_d$)**: Cuantización $x \in \mathbb{Z}_q \to \mathbb{Z}_{2^d}$ vía $\lfloor (2^d/q) x \rceil \bmod 2^d$ (redondeo exacto half-up).
2. **Descompresión ($\text{Decompress}_d$)**: Reconstrucción $y \in \mathbb{Z}_{2^d} \to \mathbb{Z}_q$ vía $\lfloor (q/2^d) y \rceil \bmod q$ (redondeo exacto half-up).
3. **Ruido de Redondeo**: Error *round-trip* $\Delta = (\text{Decompress}_d(\text{Compress}_d(x)) - x) \bmod q$.
4. **Reducción Modular**: Comparación entre reducción exacta $x \bmod q$ y reducciones sesgadas en implementaciones software.
5. **Empaquetamiento de Bits/Bytes (`coefficient_pack`)**: Empaquetamiento continuo en flujos de bytes (coeficientes de $d$ bits a bytes de 8 bits).

### 6.1 Hallazgos Empíricos (Experimentos T–W)
Evaluados sobre 200 ensayos de Kyber512 ($102{,}400$ coeficientes, $P = 500$ permutaciones, `seed = 42`):
- **Compresión (Exp T)**: Para Kyber512 ($q = 3329, d = 10$), la entropía comprimida alcanza $9.9801 / 10.0$ bits, con $KL(\text{Compress}_{10} \parallel U(\mathbb{Z}_{1024})) = 0.01994$ bits (reflejando la razón no potencia de dos $3329/1024$) e $I_{\text{MM}}(S; \text{Compress}_{10}) = 0.000191$ bits ($p_{\text{perm}} = 0.4232$, FDR $q = 0.8110$).
- **Redondeo (Exp U)**: El error $\Delta$ se mantiene centrado en cero ($\mu = 0.0003, \sigma = 0.9624$) con información mutua despreciable respecto al secreto $S$ ($I_{\text{MM}} = 0.000029$ bits, $p_{\text{perm}} = 0.2455$, FDR $q = 0.8067$).
- **Reducción Modular (Exp V)**: La reducción exacta preserva uniformidad marginal ($KL = 0.02228$ sobre $3329$ estados, $\chi^2\; p = 0.9902$, $I_{\text{MM}} = 0.000000$ bits), mientras que la reducción sesgada en frontera introduce asimetría de frecuencia estadísticamente detectable ($KL = 0.06155$ bits, $\chi^2\; p < 10^{-296}$) manteniendo la independencia del secreto ($I_{\text{MM}} = 0.000070$ bits, $p_{\text{perm}} = 0.5549$, FDR $q = 0.8493$).
- **Empaquetamiento (Exp W)**: Los flujos comprimidos empaquetados (`ByteEncode_10(Compress_10)`) alcanzan entropía por byte de $7.9973 / 8.0$ bits ($KL = 0.00273$ bits, $\chi^2\; p = 0.7084$) con $I_{\text{MM}} = 0.000249$ bits ($p_{\text{perm}} = 0.4890$, FDR $q = 0.8493$). El empaquetamiento sin comprimir a 12 bits (`ByteEncode_12`, acotado por $q = 3329 < 2^{12}$) alcanza $7.9565 / 8.0$ bits e $I_{\text{MM}} = 0.000625$ bits ($p_{\text{perm}} = 0.2455$), confirmando ausencia de fuga estructural por corte de bytes.

---

## 7. Metodología de Auditoría Estadística Empírica para ML-DSA (FIPS 204)

Extendiendo el framework a firmas digitales, evaluamos las transformaciones aritméticas de **FIPS 204 (ML-DSA)**: `Decompose`, `Power2Round` y `MakeHint` / `UseHint`.

### 7.1 Agrupamiento Fijo ($B = 256$), Tests de Permutación y Separación de Familias
Para eliminar sesgo muestral finito al auditar espacios discretos grandes ($|R_0| = 190,465$ a $523,777$ estados), las salidas amplias (`Decompose` y `Power2Round`) se discretizan en $B = 256$ binios de ancho fijo antes de estimar histogramas. Para $N = 500,000$ muestras, esto acota el espacio conjunto a $K_{XY} = |S| \times B \le 2,304$ celdas, asegurando alta densidad muestral $N / K_{XY} \ge 217.0$ muestras por celda ($N \gg K_{XY}$).

La información mutua bruta $I_{\text{plugin}}$ se corrige mediante el sesgo analítico de Miller-Madow en **bits**:

$$I_{\text{MM, raw}} = I_{\text{plugin}}(S; Y) - \frac{K_{XY} - K_X - K_Y + 1}{2 N \ln 2}$$

Los tests de permutación se ejecutan sobre la representación agrupada $B = 256$ durante $P = 500$ iteraciones aleatorias (`seed = 42` para reproducibilidad estricta). Los $p$-valores empíricos con suavizado Add-One se calculan según Phipson & Smyth (2010):

$$p = \frac{1 + \sum_{i=1}^P \mathbb{I}\left(I_{\text{null, raw}}^{(i)} \ge I_{\text{MM, raw}}\right)}{P + 1}$$

*Nota sobre Permutaciones en Barridos Paramétricos ($P_{\text{sweep}} = 50$)*: Los tests de instancia única usan $P = 500$ permutaciones. Para barridos paramétricos con múltiples subconfiguraciones (como barridos de dimensión $n \in [2..5]$ o muestras $m \in [4..64]$), los tests de permutación se evalúan a $P_{\text{sweep}} = 50$ por subconfiguración por coste computacional. El mínimo $p$-valor Add-One alcanzable por subconfiguración es $1/51 \approx 0.0196$, agregado posteriormente mediante corrección interna de Bonferroni antes del control global BH-FDR sobre la familia de $M = 23$ hipótesis.

### 7.2 Control de Multiplicidad, Agregación Bonferroni Interna y Convergencia de FDR
Separamos estrictamente los contrastes en dos familias independientes de hipótesis:
1. **Familia de Uniformidad Marginal ($\mathbb{H}_0^{\text{uniformity}}$)**: Evaluada mediante pruebas $\chi^2$ ($P_Y = U$ sobre $B = 256$ binios para `Decompose`/`Power2Round`, o homogeneidad espacial en $100$ segmentos para `MakeHint`).
2. **Familia de Fuga de Información ($\mathbb{H}_0^{\text{leakage}}$)**: Evaluada mediante tests de permutación de información mutua ($I_{\text{net}} = 0$).

Para protocolos con barridos internos de $K$ subconfiguraciones, los $p$-valores mínimos brutos ($p_{\min}$) son anticonservadores ($P(p_{\min} \le t) \approx K \cdot t$ bajo $\mathbb{H}_0$). Para preservar validez en el ajuste FDR posterior, cada barrido se consolida mediante Bonferroni interno:

$$\tilde{p}_m = \min\left(K_m \cdot \min_{k \in \{1\dots K_m\}} p_{m, k}, \; 1.0\right)$$

Por la cota de la unión, $P(\tilde{p}_m \le t) \le t$, satisfaciendo el conservadurismo estocástico requerido por Benjamini-Hochberg (BH) FDR. Esto acota la familia global de fuga a $M = 23$ $p$-valores canónicos válidos (16 LWE + 4 ML-KEM + 3 ML-DSA).

Bajo la hipótesis nula global ($\mathbb{H}_0^{\text{global}}$: ausencia total de fuga en todas las transformaciones auditadas), todo rechazo es por definición un falso descubrimiento ($V = R$), por lo que el FDR colapsa matemáticamente al Family-Wise Error Rate (FWER):

$$\text{FDR} = \mathbb{E}\left[\frac{V}{R} \;\middle|\; R > 0\right] \cdot \mathbb{P}(R > 0) = 1 \cdot \mathbb{P}(V \ge 1) = \text{FWER}$$

Un resultado se declara **PASS** si su $q$-valor ajustado satisface $q > 0.05$.

### 7.3 Benchmark Consolidado de Auditoría ML-DSA
La Tabla 1 presenta las métricas empíricas para FIPS 204 bajo agrupamiento fijo $B = 256$ (estados nativos binarios $K_Y = 2$ para `MakeHint`), $P = 500$ permutaciones y control BH-FDR sobre la familia de $M = 23$ hipótesis de fuga ($N = 500,000$).

*Nota sobre Agregación en ML-DSA*: `Power2Round` y `MakeHint` evalúan información mutua frente a ambos vectores secretos $S_1$ y $S_2$ mediante Bonferroni interno ($K = 2$) por nivel de seguridad, reportando $\max(I_{\text{MM}}(S_1; Y), I_{\text{MM}}(S_2; Y))$. Entre las variantes ML-DSA-44 y ML-DSA-65/87, el $p$-valor padre se consolida mediante Bonferroni interno ($\tilde{p} = \min(2 \cdot \min(p_{44}, p_{65}), 1.0)$) antes del ajuste global BH-FDR, lo que explica que ambas variantes compartan idéntico $q$-valor ajustado.

**Tabla 1**: Métricas consolidadas de auditoría estadística para transformaciones FIPS 204 ($N = 500,000$, $B = 256$, $P = 500$ permutaciones, $p$-valores con suavizado Add-One, $q$-valores BH-FDR de fuga, `seed = 42`).

| Esquema | Función | Parámetros | Densidad $N/K_{XY}$ | $\chi^2$ $p$-valor | $I_{\text{MM}}$ (bits) | Media Nula $\pm$ Std (bits) | $p$-valor Add-One | Leakage FDR $q$-valor | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ML-DSA-44** | `Decompose` | $\gamma_2=95232, \eta=2$ | $390.6$ | $0.4877$ | $0.000000$ | $-0.00000 \pm 0.00007$ | $0.9621$ | $1.0000$ | **PASS** |
| **ML-DSA-65/87** | `Decompose` | $\gamma_2=261888, \eta=4$ | $217.0$ | $0.2480$ | $0.000000$ | $0.00001 \pm 0.00009$ | $0.6267$ | $1.0000$ | **PASS** |
| **ML-DSA-44** | `Power2Round` | $d=13, \eta=2$ | $390.6$ | $0.1868$ | $0.000067$ | $0.00000 \pm 0.00007$ | $0.2954$ | $0.8493$ | **PASS** |
| **ML-DSA-65/87** | `Power2Round` | $d=13, \eta=4$ | $217.0$ | $0.7169$ | $0.000000$ | $0.00000 \pm 0.00010$ | $1.0000$ | $0.8493$ | **PASS** |
| **ML-DSA-44** | `MakeHint` | $\gamma_2=95232, \eta=2$ | $50000.0$ | $0.2189$ | $0.000000$ | $0.00000 \pm 0.00000$ | $0.9341$ | $0.6765$ | **PASS** |
| **ML-DSA-65/87** | `MakeHint` | $\gamma_2=261888, \eta=4$ | $27777.8$ | $0.2468$ | $0.000011$ | $-0.00000 \pm 0.00001$ | $0.0798$ | $0.6765$ | **PASS** |

### 7.4 Calibración por Controles Positivos, Conformidad KAT y Evaluación Temporal TVLA en C99
Dado que las $M = 23$ configuraciones estandarizadas obtienen **PASS** bajo control global BH-FDR, validar la potencia estadística (sensibilidad) del auditor frente a defectos conocidos es esencial para descartar falsos negativos:

1. **Controles Positivos con Fallos Inyectados (`src/positive_controls.py`)**: Se evaluaron seis variantes defectuosas cubriendo las tres familias —colapso de subgrupo en LWE ($q = 3330, m = 6$), fuga LSB del 10% correlacionada con el secreto en ML-KEM `Compress_4`, omisión de muestreo por rechazo en ML-DSA, fallos de signo del 10% en `Decompose` ($r_0$) y `Power2Round` ($t_0$), y fuga condicional del 5% en `MakeHint` ($h$)— junto con dos controles negativos limpios emparejados bajo BH-FDR (`fast_demo`: $N = 10,000, P = 250, \alpha = 0.05$). El auditor logró **TPR $= 100.0\%$ ($6/6$, $q \le 0.01062$)** y **FPR $= 0.0\%$ ($0/2$, $q \ge 0.23677$)**, y detectó el sesgo marginal por truncado `floor` en `Compress_10` ($\chi^2\; p = 6.30 \times 10^{-5}$ frente al redondeo exacto FIPS 203 no sesgado).
2. **Conformidad Determinista KAT FIPS 203 / FIPS 204 (`src/kat_validator.py`)**: La validación mediante aritmética racional exacta (`fractions.Fraction`) y semillas `SHAKE256` verificó 5/5 suites de conformidad ($40,321$ vectores) cubriendo `Compress_d`/`Decompress_d`, `ByteEncode_d`/`ByteDecode_d`, `SamplePolyCBD`, multiplicación en anillo negacíclico, `Power2Round`, `Decompose` (incluyendo $r - r_0 = q - 1$) y `MakeHint`/`UseHint`, junto con soporte para vectores externos ACVP JSON e ingesta de trazas externas (`src/trace_auditor.py`).
3. **Evaluación de Canal Lateral Temporal sobre Implementaciones Reales en C99 (`src/timing_auditor.py`, `c_harness/`)**: Para extender la auditoría más allá de los valores de salida al tiempo de ejecución software, implementamos variantes constante en tiempo por Barrett sin ramas (`kyber_compress_ct`, `mldsa_decompose_ct`) y variantes vulnerables bit-idénticas (`kyber_compress_vuln` con división restauradora de salida temprana modelando *KyberSlash*, y `mldsa_decompose_vuln` con bucles de resta dependientes de datos) en C99, verificamos el 100% de paridad KAT sobre $24,897$ vectores C vía `ctypes`, y evaluamos trazas de ciclos de CPU (`rdtscp`, $N = 10,000, \text{reps} = 64, P = 200$) mediante tests $t$ de Welch multi-percentil estilo *dudect* ($|t| > 4.5$), Kolmogorov-Smirnov e información mutua por permutación:
   - **`kyber_compress`**: `ct` obtuvo $\max |t| = 1.28$ ($I_{\text{MM}} = 0.00035$ bits, **PASS**) frente a `vuln` $\max |t| = 2079.04$ ($I_{\text{MM}} = 0.99642$ bits, **WARNING**, razón de separación $1627.87\times$).
   - **`mldsa_decompose`**: `ct` obtuvo $\max |t| = 1.35$ ($I_{\text{MM}} = 0.00000$ bits, **PASS**) frente a `vuln` $\max |t| = 1828.67$ ($I_{\text{MM}} = 0.99634$ bits, **WARNING**, razón de separación $1355.64\times$).
   - Cuatro controles temporales sintéticos deterministas con picos pesados de interrupción de SO ($+4000$ ciclos) confirmaron **TPR $= 100.0\%$ ($3/3$)** y **FPR $= 0.0\%$ ($0/1$)**, incluyendo fuga pura de varianza detectada por KS e información mutua por permutación.

---

## 8. Interpretación de Seguridad
Nuestros resultados demuestran que proyectar muestras LWE/M-LWE a $\mathbb{Z}_m$ cuando $\gcd(q, m) = 1$ destruye la estructura estadística observable del ruido. Además, auditar los operadores de implementación en ML-KEM y ML-DSA verifica que los bits de pista públicos, residuos truncados de clave pública y residuos de descomposición de firma filtran cero información mutua estadística sobre los vectores secretos, validando los supuestos de diseño de FIPS 203 y FIPS 204.

---

## 9. Limitaciones y Consideraciones Metodológicas
1. **No constituye una ruptura de seguridad** de ML-KEM, ML-DSA ni Falcon.
2. **Criterio de Independencia Condicional**: El teorema matemático de contracción se apoya en el desacoplamiento modular de frontera de $A s \bmod q$ ($s \ne 0$) para acotar la distancia de variación total de acoplamiento respecto a distribuciones producto independientes por $2\eta/q$ (Sección 4.2).
3. **Agregación Bonferroni Interna y Control Global FDR**: Los barridos paramétricos sobre $K$ subconfiguraciones se agregan mediante ajuste interno de Bonferroni ($\tilde{p}_m = \min(K_m \cdot p_{\min}, 1.0)$), asegurando entradas estocásticamente conservadoras ($P(\tilde{p} \le t) \le t$) en la familia de $M = 23$ hipótesis de fuga (16 LWE + 4 ML-KEM + 3 ML-DSA). El control BH-FDR se aplica globalmente sobre esta familia, convergiendo al control exacto de FWER bajo $\mathbb{H}_0^{\text{global}}$. Las pruebas de uniformidad marginal ($\chi^2$) forman una familia separada reportada independientemente. Todos los $q$-valores de fuga ajustados superan $0.67$, confirmando ausencia de fuga estadística.
4. **Modelo de Amenazas Estadístico y de Tiempo Software**: Las auditorías a nivel de datos cubren salidas numéricas observables y trazas externas, mientras que el módulo TVLA/*dudect* audita fugas temporales en ciclos de CPU sobre primitivas aritméticas aisladas en C99 (`Compress_d`, `Decompose`). Los ataques físicos de canal lateral por consumo o radiación electromagnética (DPA, SPA), la inyección de fallos y la auditoría de extremo a extremo de protocolos completos (NTT/KeyGen/Encaps/Decaps/Sign) quedan fuera del alcance de este trabajo.
5. **Limitación Metodológica de Potencia en Exp K ($n = 4$)**: Para la evaluación multivariada en dimensión $n = 4$, la potencia para caracterizar fugas finas por celda está acotada por el tamaño muestral disponible ($N = 500,000$). El resultado PASS refleja ausencia de fuga detectable a la resolución de agrupamiento adaptativo alcanzable ($B = 7$), no una caracterización exhaustiva de los 1296 estados nativos completos.

---

## 10. Conclusión
El Teorema de Uniformización Modular en LWE establece que las proyecciones modulares $\mathbb{Z}_q \to \mathbb{Z}_m$ uniformizan el ruido efectivo si y solo si $\gcd(q, m) = 1$ y $k \bmod m$ es suficientemente uniforme. Extender el marco a transformaciones de implementación en ML-KEM (FIPS 203) y ML-DSA (FIPS 204) —respaldado por controles positivos calibrados, conformidad KAT determinista y evaluación temporal TVLA/*dudect* sobre código real en C99— confirma que las operaciones estándar de compresión, redondeo, descomposición y pistas preservan la independencia estadística y permiten detectar defectos de implementación de forma reproducible.

---

## Referencias
1. O. Regev. "On lattices, learning with errors, random linear codes, and cryptography." *Journal of the ACM*, 56(6):1–40, 2009.
2. NIST FIPS 203. "Module-Lattice-Based Key-Encapsulation Mechanism Standard (ML-KEM)." National Institute of Standards and Technology, 2024.
3. NIST FIPS 204. "Module-Lattice-Based Digital Signature Standard (ML-DSA)." National Institute of Standards and Technology, 2024.
4. T. Albrecht et al. "On the security of LWE with small secret." *NIST PQC Workshop*, 2017.
5. G. A. Miller. "Note on the bias of information measures." *Information Theory in Psychology: Problems and Methods*, II-B:95–100, 1955.
6. B. Phipson and G. K. Smyth. "Permutation p-values should never be zero: calculating exact p-values when permutations are randomly drawn." *Statistical Applications in Genetics and Molecular Biology*, 9(1):Article 39, 2010.
7. Y. Benjamini and Y. Hochberg. "Controlling the false discovery rate: a practical and powerful approach to multiple testing." *Journal of the Royal Statistical Society: Series B (Methodological)*, 57(1):289–300, 1995.
8. O. Reparaz, J. Balasch, and I. Verbauwhede. "Dude, is my code constant time?" *Design, Automation & Test in Europe (DATE)*, pp. 1697–1702, 2017.
