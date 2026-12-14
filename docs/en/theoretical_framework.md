[Español](../es/theoretical_framework.md) | **English**

# Theoretical Framework and LWE Modular Uniformization Theorem (v2.1.0)

**Project:** `pqc-statistical-auditor`  
**Author:** Hackelman  
**Version:** 2.1.0  

---

## 1. Three Levels of Formal Certainty

The modular uniformization theoretical framework is structured into three explicit certainty tiers:

1. **Level 1 (Conditional Contraction Bound Theorem):**  
   Contractive statistical distance bound via circular convolution:
   $$\delta(P(e_{\text{effective}}), U(\mathbb{Z}_m)) \le \delta(P(-k q \bmod m), U(\mathbb{Z}_m))$$
   *Cryptographic Condition:* Requires stochastic independence between the modular components $e \bmod m \perp\!\!\!\perp -k q \bmod m$ (for $s \ne 0$). In practical schemes (ML-KEM / ML-DSA) with prime $q$, this holds outside boundary probability $2\eta/q$ due to exact uniformity of $A s \bmod q$.

2. **Level 2 (Hypothesis-Conditioned Result):**  
   If the wrapping variable satisfies $P(-k q \bmod m) = U(\mathbb{Z}_m)$, then the observable effective noise $e_{\text{effective}}$ is strictly uniform over $\mathbb{Z}_m$.

3. **Level 3 (Monte Carlo & Permutation-FDR Empirical Validation):**  
   Numerical-empirical confirmation ($KL < 0.004$ bits in Kyber) and inferential validation via permutation tests under global BH-FDR control ($M = 23$, $q > 0.67$).

---

## 2. Noise-Free Proof ($e = 0$)

When $e = 0$, the LWE sample takes the form $b = A s \pmod q$. The effective noise modulo $m$ is:
$$e_{\text{effective}} = (b \bmod m - A_m s_m) \bmod m = -k q \bmod m$$
This proves mathematically that statistical uniformization is generated **intrinsically by the wrapping variable $k = \lfloor A s / q \rfloor$**, independently of the existence or magnitude of the original noise term $e$.
