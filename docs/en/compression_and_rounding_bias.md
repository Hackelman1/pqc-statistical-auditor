[Español](../es/compression_and_rounding_bias.md) | **English**

# Compression and Rounding Bias in ML-KEM / Kyber (`docs/en/compression_and_rounding_bias.md`)

## 1. Mathematical Nature of Compression

In ML-KEM, the function $\text{Compress}_d(x)$ partitions the modulus space $q = 3329$ into $2^d$ intervals. Because $q = 3329$ is not an exact power of 2 ($3329 \neq 2^d$), the quantization bins do not contain exactly the same number of integer elements.

### Quantization Bin Sizes
For $q = 3329$ and $d = 10$ ($2^{10} = 1024$):
- The ratio is $\frac{3329}{1024} \approx 3.250976$.
- Some compressed values in $\mathbb{Z}_{1024}$ correspond to 3 integers in $\mathbb{Z}_q$, whereas others correspond to 4 integers.

This slight mathematical variation introduces an inherent theoretical bias relative to the exact uniform distribution on the compressed output.

---

## 2. Cryptographic Impact and Rounding Noise

### 2.1 Addition of Rounding Noise
The round-trip process introduces a rounding error term $e_{\text{round}} = \text{Decompress}_d(\text{Compress}_d(x)) - x$.
This noise satisfies:
$$|e_{\text{round}}| \le \left\lceil \frac{q}{2^{d+1}} \right\rceil$$

For Kyber512 with $d_u = 10$, $|e_{\text{round}}| \le 2$.

### 2.2 Preservation of Secret Independence
Our empirical experiments (Experiments T and U) show that:
1. Mutual information $I(S; \text{Compress}_d(b))$ remains bounded near $0.000000$ bits.
2. Although compression alters the marginal coefficient distribution, it reveals no information about the secret vector $S$ because the CBD noise in $b = A s + e$ already masks the pre-compression output uniformly.

---

## 3. Audit Conclusion

Compression bias in ML-KEM is a purely deterministic quantization-space effect and **does not constitute a vulnerability or secret leakage**, provided the compression parameter $d$ is chosen within the scheme's decryption correctness bounds.
