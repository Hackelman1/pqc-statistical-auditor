[Español](../es/formal_proof.md) | **English**

# Formal Mathematical Proof: Wrapping Quotient Distribution and Uniformization Theorem

## 1. Induced Distribution of the Modular Quotient $k$

Given an LWE instance over $\mathbb{Z}_q$:
$$b = A s + e - k q$$
where $A \in \mathbb{Z}_q^{m_{\text{samples}} \times n}$, $s \in \mathbb{Z}_q^n$, and $e \sim \text{CBD}(\eta)^{m_{\text{samples}}}$.

Define the unreduced value in $\mathbb{R}^{m_{\text{samples}}}$:
$$x = A s + e$$

The integer wrapping quotient is defined via the floor operator:
$$k = \left\lfloor \frac{A s + e}{q} \right\rfloor \in \mathbb{Z}^{m_{\text{samples}}}$$

### Range of the Quotient $k$
Since $s_j \in \{0, \dots, q-1\}$, $A_{i,j} \in \{0, \dots, q-1\}$, and $e_i \in [-\eta, \eta]$, the linear combination $x_i = \sum_{j=1}^n A_{i,j} s_j + e_i$ satisfies the integer range:
$$-\eta \le x_i \le n (q-1)^2 + \eta$$

Therefore, the discrete variable $k_i = \lfloor x_i / q \rfloor$ takes values in the integer interval:
$$k_i \in \left[ \left\lfloor \frac{-\eta}{q} \right\rfloor, \left\lfloor \frac{n(q-1)^2 + \eta}{q} \right\rfloor \right] \approx [0, n q]$$

---

## 2. Analysis of the Conditional Distribution $P(k \bmod m \mid A_m, s_m)$

Let $A_m = A \bmod m$ and $s_m = s \bmod m$. We do not assume conditional independence of $k \bmod m$ *a priori*.

Decomposing the variables into quotient and remainder modulo $m$:
$$A = m \cdot Q_A + A_m, \quad s = m \cdot Q_s + s_m$$
where $Q_A = \lfloor A / m \rfloor$ and $Q_s = \lfloor s / m \rfloor$.

Substituting into $x$:
$$x = (m Q_A + A_m)(m Q_s + s_m) + e = m^2 Q_A Q_s + m (Q_A s_m + A_m Q_s) + A_m s_m + e$$

Dividing by $q$ and applying the floor function:
$$k = \left\lfloor \frac{m^2 Q_A Q_s + m (Q_A s_m + A_m Q_s) + A_m s_m + e}{q} \right\rfloor$$

Because $Q_A$ is distributed uniformly over $\{0, \dots, \lfloor q/m \rfloor\}^{m_{\text{samples}} \times n}$ independently of $A_m$ and $s_m$, the dominant variability in the numerator comes from the random term $m^2 Q_A Q_s$.

Since $q / m \gg 1$, for any fixed residue classes $(A_m, s_m)$, the variable $k \bmod m$ traverses all $m$ equivalence classes of $\mathbb{Z}_m$ uniformly, demonstrating asymptotic conditional independence:
$$P(k \bmod m \mid A_m, s_m) = P(k \bmod m) + O\left(\frac{m}{q}\right)$$

---

## 3. Asymptotic Heuristic Analysis of Uniformity

> **Heuristic Proposition (Asymptotic Uniformization Limit)**:
> Let $A \sim U(\mathbb{Z}_q^{m_{\text{samples}} \times n})$ with sufficiently large $n$, $s \sim U(\mathbb{Z}_q^n)$, and $e \sim \text{CBD}(\eta)$.
> For any fixed projected modulus $m \ge 2$:
> $$\lim_{q \to \infty} D_{\text{KL}}(P(k \bmod m) \parallel U(\mathbb{Z}_m)) = 0$$

### Asymptotic Heuristic Intuition (and Scope for Small $n$)
For sufficiently large dimension $n$, the sum of independent products $x = A s + e$ is approximated by a smooth density envelope $f_x(u)$ of variance $\sigma_x^2 = \Theta(n q^4)$ (a continuous Berry-Esseen analogy).

The probability that $k \bmod m = r$ sums over intervals of width $q$ spaced by $m q$:
$$P(k \bmod m = r) = \sum_{j \in \mathbb{Z}} P(k = j m + r) \approx \sum_{j \in \mathbb{Z}} \int_{(j m + r) q}^{(j m + r + 1) q} f_x(u) \, du$$

Under a smooth continuous approximation via the Poisson summation formula, since the interval scale $q \cdot m$ is orders of magnitude smaller than the standard deviation $\sigma_x = \Omega(q^2)$, non-zero harmonic frequencies decay rapidly as $\sigma_x / (m q)$ grows.

*Formal Rigor Note*: For discrete $n = 2$, the continuous Berry-Esseen / Poisson-summation argument serves strictly as asymptotic heuristic intuition (the exact distribution of $\sum_{j=1}^2 A_j s_j$ over $\mathbb{Z}$ is discrete and piecewise-stepped, not smooth). The exact formal proof of decoupling for prime $q$ ($s \ne 0$) relies on exact uniformity of $A s \bmod q$ over $\mathbb{F}_q$ and the boundary coupling bound $\le 2\eta/q$ detailed in Section 4.2 of `paper/main.md`.

---

## 4. Sufficient Conditions for Uniformization

For the LWE projection $\mathbb{Z}_q \to \mathbb{Z}_m$ to produce observable effective noise indistinguishable from uniform ($P(e_{\text{effective}}) \approx U(\mathbb{Z}_m)$), the following conditions are jointly required:

1. **Algebraic Support Condition**: $\gcd(q, m) = 1$ (guarantees $G(q,m) = \langle q \rangle = \mathbb{Z}_m$).
2. **Asymptotic Modulus Condition**: Scale ratio $q / m \gg 1$ (ensures convergence of $k \bmod m \to U(\mathbb{Z}_m)$).
3. **Minimum Dimension**: Secret dimension $n \ge 2$ with secrets $s$ and matrices $A$ sampled from uniform distributions over $\mathbb{Z}_q$.
