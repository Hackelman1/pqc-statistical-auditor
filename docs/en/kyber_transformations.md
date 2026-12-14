[Español](../es/kyber_transformations.md) | **English**

# Real Transformation Modeler for ML-KEM / Kyber (`transformations/kyber_transformations.py`)

## 1. Introduction and Cryptographic Context

In module-lattice cryptography schemes (Module-LWE) such as **ML-KEM (FIPS 203 / Kyber)**, key exchange and encryption do not operate solely on raw algebraic coefficients in $\mathbb{Z}_q$, but through serialized, compressed, and quantized representations.

The module `transformations/kyber_transformations.py` implements the exact coefficient- and byte-level operations specified in FIPS 203.

---

## 2. Modeled Operations

### 2.1 Compression ($\text{Compress}_d$)
The compression function maps an element $x \in \mathbb{Z}_q$ to $\mathbb{Z}_{2^d}$ using exact FIPS 203 integer round-half-up arithmetic:
$$\text{Compress}_d(x) = \left\lceil \frac{2^d}{q} \cdot (x \bmod q) \right\rfloor \bmod 2^d$$

In Python:
```python
def compress_q(x, q=3329, d=10):
    x_arr = np.asarray(x, dtype=np.int64) % q
    return (((x_arr << (d + 1)) + q) // (2 * q)) % (1 << d)
```

### 2.2 Decompression ($\text{Decompress}_d$)
The inverse operation approximates the original value in $\mathbb{Z}_q$ from its $d$-bit compressed representation using exact integer round-half-up arithmetic:
$$\text{Decompress}_d(y) = \left\lceil \frac{q}{2^d} \cdot y \right\rfloor \bmod q$$

```python
def decompress_q(y, q=3329, d=10):
    y_arr = np.asarray(y, dtype=np.int64) % (1 << d)
    return (((y_arr * q) + (1 << (d - 1))) >> d) % q
```

### 2.3 Exact vs. Biased Modular Reduction
Evaluates the difference between mathematically exact reduction $x \bmod q$ and implementations with upper-boundary folding or conditional bias (e.g., flawed Barrett or Montgomery reductions):
- `mode="exact"`: $x \bmod q \in [0, q-1]$
- `mode="centered"`: $x \bmod q \in [-\lfloor q/2 \rfloor, \lfloor q/2 \rfloor]$
- `mode="biased"`: Simulation of frequency skewness caused by imperfect boundary reduction.

### 2.4 Coefficient Serialization (`coefficient_pack` / `coefficient_unpack`)
$d$-bit coefficients are packed into little-endian byte streams with continuous alignment and no delimiters (FIPS 203 `ByteEncode_d` / `ByteDecode_d`).

### 2.5 Round-Trip Rounding Simulation (`simulate_kyber_rounding`)
Analyzes the intrinsic rounding error introduced by consecutive compression and decompression:
$$\Delta = (\text{Decompress}_d(\text{Compress}_d(x)) - x) \bmod^\pm q$$

---

## 3. Module Statistical Metrics

The module exposes statistical auditing utilities:
- **Shannon Entropy**: $H(X) = -\sum P(x) \log_2 P(x)$
- **Statistical Distance (TVD)**: $\text{SD}(P, Q) = \frac{1}{2} \sum |P(x) - Q(x)|$
- **KL Divergence**: $D_{\text{KL}}(P \parallel Q) = \sum P(x) \log_2 \frac{P(x)}{Q(x)}$
- **Mutual Information**: $I(X; Y) = H(X) + H(Y) - H(X, Y)$
