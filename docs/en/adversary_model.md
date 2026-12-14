[Español](../es/adversary_model.md) | **English**

# Cryptographic Adversary Model and Attacker Capabilities

This document explicitly defines the capabilities, knowledge, and constraints of the adversary model considered in the **LWE Projection Evaluation Framework**.

---

## 1. Information Available to the Attacker

### What the Attacker KNOWS ($\mathcal{K}$):
1. **Ring Parameters**: Primary modulus $q$, projected modulus $m$, dimension $n$, and noise parameter $\eta$.
2. **Prior Theoretical Distributions**: Secret distribution $s$ (e.g., $U(\mathbb{Z}_q)$) and original noise distribution $e \sim \text{CBD}(\eta)$.
3. **Projected Public Observations**: The projected matrix $A_m = A \bmod m$ and projected sample vector $b_m = b \bmod m$.
4. **Actual Effective Noise Distribution**: The empirical or theoretical PMF of the effective noise $e_{\text{effective}} = (b_m - A_m s_m) \bmod m$.

### What the Attacker DOES NOT KNOW ($\mathcal{U}$):
1. **The True Secret**: Neither the original secret $s \in \mathbb{Z}_q^n$ nor its projection $s_m = s \bmod m$.
2. **The Unreduced Internal Noise**: The original error vector $e \in \mathbb{Z}^{m_{\text{samples}}}$.
3. **The Wrapping Quotient**: Neither the integer vector $k = \lfloor (A s + e)/q \rfloor \in \mathbb{Z}^{m_{\text{samples}}}$ nor its reduction $k \bmod m$.

---

## 2. Taxonomy of Evaluated Attackers

### 1. Naive Attacker
- **Definition**: An attacker that erroneously assumes the observable noise in the projection preserves the reduced original noise probability distribution $P(e \bmod m)$.
- **Likelihood**: $L_{\text{naive}}(s') = \prod_{i=1}^{m_{\text{samples}}} P_{\text{CBD}}((b_{m,i} - A_{m,i} s') \bmod m)$.
- **Result**: Systematically fails with a strongly negative Log-Likelihood Ratio ($\text{LLR}$), since the actual distribution differs from the CBD.

### 2. Ideal Attacker
- **Definition**: An optimal Bayesian attacker that knows the true distribution of the effective noise $P(e_{\text{effective}})$.
- **Likelihood**: $L_{\text{ideal}}(s') = \prod_{i=1}^{m_{\text{samples}}} P_{e_{\text{effective}}}((b_{m,i} - A_{m,i} s') \bmod m)$.
- **Result**: When $\gcd(q, m) = 1$, $P(e_{\text{effective}}) \equiv U(\mathbb{Z}_m)$, so $L_{\text{ideal}}(s') = (1/m)^{m_{\text{samples}}}$ is constant for all candidates $s'$. Success rate: $1/m^n$ (identical to uniform random guessing).

### 3. Full Bayesian Posterior-Entropy Attacker
- **Definition**: An attacker evaluating the exact posterior distribution $P(s_m \mid A_m, b_m) = \frac{P(b_m \mid A_m, s_m) P(s_m)}{\sum_{s'} P(b_m \mid A_m, s') P(s')}$.
- **Result**: Confirms that the posterior entropy $H(S_m \mid A_m, B_m)$ equals the prior entropy $H(S_m)$, recording a mutual information gain of $0.0000$ bits.
