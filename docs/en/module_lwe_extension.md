[Español](../es/module_lwe_extension.md) | **English**

# Theoretical Extension to Module-LWE and Polynomial Rings

## 1. From LWE to Module-LWE

In the classical scalar LWE problem, samples are vectors $(A, b) \in \mathbb{Z}_q^{m \times n} \times \mathbb{Z}_q^m$.

In **Module-LWE**, scalar algebra over $\mathbb{Z}_q$ is replaced by the quotient polynomial ring:
$$R_q = \frac{\mathbb{Z}_q[x]}{\langle x^N + 1 \rangle}$$

where $N = 256$ is a power of two. Observations take the polynomial matrix form:
$$b(x) = A(x) \cdot s(x) + e(x) \pmod q$$
where $A(x) \in R_q^{k \times k}$, $s(x) \in R_q^k$, and $e(x) \in R_q^k$ are vectors of polynomials of degree at most $N - 1$.

---

## 2. Coefficient Projection and Target Ring $R_m$

Define the modular projection onto the target ring $R_m = \mathbb{Z}_m[x] / \langle x^N + 1 \rangle$:
$$\pi_m: R_q \to R_m, \quad a(x) = \sum_{i=0}^{N-1} a_i x^i \mapsto \sum_{i=0}^{N-1} (a_i \bmod m) x^i$$

The component-wise effective polynomial noise is:
$$e_{\text{effective}, i}(x) = (b_{m, i}(x) - (A_m \cdot s_m)_i(x)) \bmod m$$

Because each coefficient $a_i$ undergoes negacyclic convolution over $\mathbb{Z}_m$, the wrapping term acts coefficient-by-coefficient across all $N \cdot k$ components of the Module-LWE samples, directly inheriting the LWE Modular Uniformization Theorem.
