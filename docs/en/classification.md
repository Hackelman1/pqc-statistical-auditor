[Español](../es/classification.md) | **English**

# General Classification of LWE Projections $\mathbb{Z}_q \to \mathbb{Z}_m$

This document establishes the complete taxonomy and technical classification of the observable effective noise $e_{\text{effective}} = (b_m - A_m s_m) \bmod m$ when projecting LWE instances from a primary ring $\mathbb{Z}_q$ to any target modular ring $\mathbb{Z}_m$ ($m \ge 2$).

---

## 1. Three-Case Projection Taxonomy

```
                      LWE Projection: Z_q  ───>  Z_m
                                   │
              ┌────────────────────┴────────────────────┐
              ▼                                         ▼
      gcd(q, m) = 1                             gcd(q, m) > 1
   [Full Subgroup |<q>| = m]                [Proper Subgroup |<q>| = m/g < m]
              │                                         │
     ┌────────┴────────┐                                │
     ▼                 ▼                                ▼
P(k mod m) ≈ U   P(k mod m) !≈ U                   CASE B:
   CASE A:           CASE C:                 Restricted Mixing
Complete Mixing   Partial Mixing             (Residual Noise / Vulnerable)
  (UNIFORM)      (Residual Bias)
```

### Case A: Complete Mixing (Absolute Uniformization)
- **Conditions**: $\gcd(q, m) = 1$ AND $P(k \bmod m) \approx U(\mathbb{Z}_m)$.
- **Subgroup Structure**: $G(q,m) = \langle q \rangle = \mathbb{Z}_m$ (order $|G| = m$).
- **Effective Noise Outcome**: $P(e_{\text{effective}}) \equiv P(e \bmod m) \circledast U(\mathbb{Z}_m) = U(\mathbb{Z}_m)$.
- **KL Divergence**: $KL(e_{\text{effective}} \parallel U(\mathbb{Z}_m)) \approx 0.0000$ bits.
- **Cryptographic Impact**: Complete destruction of the observable statistical error structure. The ideal Bayesian attacker gains zero advantage over uniform guessing.

### Case B: Subgroup-Restricted Mixing (Residual Vulnerability)
- **Conditions**: $\gcd(q, m) = g > 1$.
- **Subgroup Structure**: $G(q,m) = \langle q \rangle \subset \mathbb{Z}_m$ is a strict proper subgroup of order $|G| = m/g < m$.
- **Effective Noise Outcome**: Circular convolution is restricted to the subgroup $G(q,m)$, preventing coverage of all $m$ residue classes in $\mathbb{Z}_m$.
- **KL Divergence**: $KL(e_{\text{effective}} \parallel U(\mathbb{Z}_m)) > 0$ bits (significant).
- **Extreme Case ($q \equiv 0 \pmod m$)**: $G(q,m) = \{0\}$, the wrapping term vanishes mod $m$, and $e_{\text{effective}} \equiv e \bmod m$ fully retains the original noise non-uniformity, yielding **100% success for the MLE attacker**.

### Case C: Partial Mixing from Wrapping Bias (Small Modulus $q$)
- **Conditions**: $\gcd(q, m) = 1$, but the ratio $q / m$ is small, causing $P(k \bmod m)$ to deviate slightly from perfect uniformity.
- **Effective Noise Outcome**: Exhibits small residual deviations $KL > 0$ that decay rapidly as $q$ increases.

---

## 2. General Classification Table by $(q, m)$ Pairs

| Modulus $q$ | Modulus $m$ | $\gcd(q,m)$ | Generated Subgroup $G(q,m)$ | $|G(q,m)|$ | Projection Class | Expected KL vs $U(\mathbb{Z}_m)$ | Ideal MLE Success Rate |
|:-----------:|:-----------:|:-----------:|:---------------------------:|:----------:|:----------------:|:--------------------------------:|:----------------------:|
| **3329** (Kyber) | **2** | **1** | $\mathbb{Z}_2 = \{0, 1\}$ | **2 / 2** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 2^n$ (Random) |
| **3329** (Kyber) | **3** | **1** | $\mathbb{Z}_3 = \{0, 1, 2\}$ | **3 / 3** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 3^n$ (Random) |
| **3329** (Kyber) | **4** | **1** | $\mathbb{Z}_4 = \{0, 1, 2, 3\}$ | **4 / 4** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 4^n$ (Random) |
| **3329** (Kyber) | **5** | **1** | $\mathbb{Z}_5 = \{0, \dots, 4\}$ | **5 / 5** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 5^n$ (Random) |
| **3329** (Kyber) | **6** | **1** | $\mathbb{Z}_6 = \{0, \dots, 5\}$ | **6 / 6** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 6^n$ (Random) |
| **3329** (Kyber) | **12** | **1** | $\mathbb{Z}_{12} = \{0, \dots, 11\}$ | **12 / 12** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 12^n$ (Random) |
| 3328 | 4 | 4 | $\{0\}$ | 1 / 4 | **Case B (Restricted)** | $\approx 0.0900$ bits | High |
| 3328 | 8 | 8 | $\{0\}$ | 1 / 8 | **Case B (Restricted)** | $\approx 0.9606$ bits | High |
| 3330 | 5 | 5 | $\{0\}$ | 1 / 5 | **Case B (Restricted)** | $\approx 0.2862$ bits | High |
| **3330** | **6** | **6** | **$\{0\}$** | **1 / 6** | **Case B (100% Vulnerable)** | **`0.5632` bits** | **100.0% (Full Recovery)** |
| 3330 | 9 | 9 | $\{0\}$ | 1 / 9 | **Case B (Restricted)** | $\approx 1.1396$ bits | High |
| **7681** (Falcon) | **6** | **1** | $\mathbb{Z}_6 = \{0, \dots, 5\}$ | **6 / 6** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 6^n$ (Random) |
| **12289** (NewHope) | **6** | **1** | $\mathbb{Z}_6 = \{0, \dots, 5\}$ | **6 / 6** | **Case A (Complete Mixing)** | $\approx 0.0000$ bits | $1 / 6^n$ (Random) |
