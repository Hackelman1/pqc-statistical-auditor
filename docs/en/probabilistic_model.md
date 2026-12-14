[Español](../es/probabilistic_model.md) | **English**

# Complete Probabilistic Model of LWE Projections

This document formalizes the probability space $(\Omega, \mathcal{F}, P)$ and the Directed Acyclic Graph (DAG) of stochastic dependencies for projecting LWE instances from a modular ring $\mathbb{Z}_q$ into a residual ring $\mathbb{Z}_m$.

---

## 1. Definition of the Probability Space

We define the sample space of the LWE system as the Cartesian product:
$$\Omega = \mathbb{Z}_q^{m_{\text{samples}} \times n} \times \mathbb{Z}_q^n \times [-\eta, \eta]^{m_{\text{samples}}}$$

whose elementary outcomes are tuples of the form:
$$\omega = (A, s, e) \in \Omega$$

We assume the product probability measure $P = P_A \otimes P_s \otimes P_e$, ensuring **a priori stochastic independence** of the fundamental variables:
$$A \perp s \perp e$$

---

## 2. Classification of System Random Variables

| Random Variable | Domain / State Space | Variable Type | Probability Distribution | Variable Nature |
|:----------------|:---------------------|:--------------|:-------------------------|:----------------|
| **$A$** | $\mathbb{Z}_q^{m_{\text{samples}} \times n}$ | Fundamental | Uniform $U(\mathbb{Z}_q^{m_{\text{samples}} \times n})$ | Independent |
| **$s$** | $\mathbb{Z}_q^n$ | Fundamental | Uniform $U(\mathbb{Z}_q^n)$ (or $\text{CBD}(\eta_s)$ / Ternary) | Independent |
| **$e$** | $[-\eta, \eta]^{m_{\text{samples}}}$ | Fundamental | Centered $\text{CBD}(\eta)$ | Independent |
| **$y = A s + e$** | $\mathbb{Z}^{m_{\text{samples}}}$ | Derived | Convolution $A s + e$ over $\mathbb{Z}$ | Dependent on $(A, s, e)$ |
| **$b = y \bmod q$** | $\mathbb{Z}_q^{m_{\text{samples}}}$ | Derived | Near-uniform in $\mathbb{Z}_q$ | Dependent on $(A, s, e)$ |
| **$k = \lfloor y / q \rfloor$** | $\mathbb{Z}^{m_{\text{samples}}}$ | Derived | Discrete wrapping quotient | Dependent on $(A, s, e)$ |
| **$s_m = s \bmod m$** | $\mathbb{Z}_m^n$ | Projected | Uniform in $\mathbb{Z}_m^n$ (if $\gcd(q,m)=1$) | Deterministic projection of $s$ |
| **$A_m = A \bmod m$** | $\mathbb{Z}_m^{m_{\text{samples}} \times n}$ | Projected | Uniform in $\mathbb{Z}_m^{m_{\text{samples}} \times n}$ | Deterministic projection of $A$ |
| **$e_{\text{effective}}$** | $\mathbb{Z}_m^{m_{\text{samples}}}$ | Observable | $P(e_{\text{effective}}) = P(e_m) \circledast P(-k q \bmod m)$ | Dependent on $(e_m, k)$ |

---

## 3. Causal Graph and Joint Density Factorization

```
       ┌───┐            ┌───┐           ┌───┐
       │ A │            │ s │           │ e │
       └───┘            └───┘           └───┘
         │                │               │
         └───────┬────────┘               │
                 ▼                        │
          y = A * s + e ◄─────────────────┘
                 │
         ┌───────┴───────┐
         ▼               ▼
   b = y mod q     k = floor(y / q)
         │               │
         ▼               ▼
      b mod m        k mod m
         │               │
         └───────┬───────┘
                 ▼
     e_eff = (b_m - A_m * s_m) mod m
```

The joint density of the projected system factorizes exactly as:
$$P(A_m, s_m, e_m, k_m) = P(A_m) \cdot P(s_m) \cdot P(e_m) \cdot P(k_m \mid A_m, s_m, e_m)$$

When the modulus $q$ is substantially larger than $m$ ($q / m \gg 1$), fluctuations of the wrapping term $k_m = k \bmod m$ are asymptotically independent of the residue classes $(A_m, s_m)$ (boundary decoupling $\le 2\eta/q$ for $s \ne 0$), yielding the marginal law of the observable effective noise:
$$P(e_{\text{effective}} \bmod m) = P(e \bmod m) \circledast P(-k q \bmod m)$$

---

## 4. Terminological Rigor

To maintain strict mathematical precision and avoid logical leaps:
1. **Proven Results**: Strictly algebraic deductions derived from cyclic subgroup theory $G(q,m) = \langle q \rangle \subseteq \mathbb{Z}_m$ and the Circular Convolution Theorem.
2. **Asymptotic Results**: The limit $\lim_{q \to \infty} KL(P(k \bmod m) \parallel U) = 0$ under continuous-density approximation hypotheses.
3. **Empirical Evidence**: Mutual Information estimates $I(k_m ; s_m)$ and MLE success rates obtained via stochastic Monte Carlo sampling.
