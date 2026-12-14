[Español](../es/final_theorem.md) | **English**

# Formal Technical Manuscript: Modular Uniformization Theorem for LWE Projections $\mathbb{Z}_q \to \mathbb{Z}_m$

**Author**: Hackelman  
**Date**: 2026-07-24  
**Classification**: Mathematical Cryptography / Stochastic Analysis of LWE  

---

## 1. Formal Problem Statement

Consider the **Learning With Errors (LWE)** problem over the modular integer ring $\mathbb{Z}_q$, where $q \ge 3$ is an odd integer. An LWE instance is defined as a tuple $(A, b) \in \mathbb{Z}_q^{m_{\text{samples}} \times n} \times \mathbb{Z}_q^{m_{\text{samples}}}$ such that:
$$b = A s + e \pmod q$$
where $s \leftarrow U(\mathbb{Z}_q^n)$ is the uniform secret and $e \sim \mathcal{D}^{m_{\text{samples}}}$ is centered non-uniform noise over a bounded support $[-\eta, \eta] \subset \mathbb{Z}$ (typically a Centered Binomial Distribution $\text{CBD}(\eta)$).

Consider the modular projection into the residual ring $\mathbb{Z}_m$ with $m \ge 2$:
$$\pi_m: \mathbb{Z}_q \to \mathbb{Z}_m, \quad x \mapsto x \bmod m$$

The goal is to characterize the probability law of the **observable effective noise**:
$$e_{\text{effective}} = \pi_m(b) - \pi_m(A) \pi_m(s) \pmod m$$

---

## 2. Probabilistic Model and Wrapping Term

Over the unreduced integers $\mathbb{Z}$, the linear combination satisfies the exact identity:
$$A s + e = k q + b$$
where the integer vector $k = \left\lfloor \frac{A s + e}{q} \right\rfloor \in \mathbb{Z}^{m_{\text{samples}}}$ represents the **modular wrapping quotients**.

Projecting modulo $m$:
$$e_{\text{effective}} \equiv \pi_m(e) - k \pi_m(q) \pmod m$$

---

## 3. Fundamental Lemmas

### Lemma 1 (Support of the Generated Subgroup)
*The masking term $-k \pi_m(q) \pmod m$ has its support restricted to the cyclic additive subgroup $G(q,m) = \langle \pi_m(q) \rangle \subseteq \mathbb{Z}_m$, whose order is:*
$$|G(q,m)| = \frac{m}{\gcd(q, m)}$$

### Lemma 2 (Statistical Distance Contraction Bound under Convolution)
*Let $\delta(P, Q) = \frac{1}{2} \sum_x |P(x) - Q(x)|$ denote total variation distance. For any error distribution $P_e$ on $\mathbb{Z}_m$, under conditional independence of $(e \bmod m, -k q \bmod m)$ (holding outside boundary probability $2\eta/q$ when $s \ne 0$), the discrete circular convolution $P_{e_{\text{effective}}} = P_e \circledast P_{-kq}$ satisfies:*
$$\delta(P_{e_{\text{effective}}}, U(\mathbb{Z}_m)) \le \delta(P_{-kq \bmod m}, U(\mathbb{Z}_m))$$

*Proof*:
Since the uniform distribution $U(\mathbb{Z}_m)$ is translation-invariant under convolution with any probability distribution ($P_e \circledast U = U$), by the $L_1$ triangle inequality:
$$\delta(P_e \circledast P_{-kq}, U) = \delta(P_e \circledast P_{-kq}, P_e \circledast U) = \frac{1}{2} \sum_{r} \left| \sum_{j} P_e(j) (P_{-kq}(r-j) - U(r-j)) \right|$$
$$\le \frac{1}{2} \sum_{j} P_e(j) \sum_{r} |P_{-kq}(r-j) - U(r-j)| = \sum_{j} P_e(j) \cdot \delta(P_{-kq}, U) = 1 \cdot \delta(P_{-kq}, U) = \delta(P_{-kq}, U)$$
$\blacksquare$

---

## 4. LWE Modular Uniformization Theorem

> **Main Theorem (LWE Modular Uniformization)**:
> Let an LWE instance over $\mathbb{Z}_q$ ($q$ prime, $s \ne 0$) be projected into the modular ring $\mathbb{Z}_m$. Under modular boundary decoupling (coupling distance $\le 2\eta/q$), the observable effective noise $e_{\text{effective}} = (b_m - A_m s_m) \bmod m$ follows approximately the circular convolution $P_{e_{\text{effective}}} \approx P(e \bmod m) \circledast P(-k q \bmod m)$.
>
> If both conditions hold:
> 1. **Algebraic Condition**: $\gcd(q, m) = 1$ ($G(q,m) = \mathbb{Z}_m$).
> 2. **Probabilistic Condition**: $\delta(P(-k q \bmod m), U(\mathbb{Z}_m)) \le \epsilon$.
>
> **Then**, the total variation distance satisfies:
> $$\delta(P(e_{\text{effective}}), U(\mathbb{Z}_m)) \le \epsilon + \frac{2\eta}{q}$$
> **regardless of the original noise distribution $e$**.

---

## 5. Robustness Results from Experiments L and M

- **Experiment L (Secret Independence)**: Uniformization occurs with identical precision ($\text{KL} < 0.003$ bits) across uniform secrets $s \sim U(\mathbb{Z}_q)$, ternary $\{-1, 0, 1\}$, binomial, and fixed non-zero secrets.
- **Experiment M (Noise Robustness)**: In the limiting case where **$e = 0$ (zero noise)**, $e_{\text{effective}} \equiv -k q \bmod m$. For $q=3329, m=6$, $\text{KL}(e_{\text{effective}} \parallel U(\mathbb{Z}_6)) = 0.0023$ bits, demonstrating that uniformization is driven **purely by the wrapping term**.
