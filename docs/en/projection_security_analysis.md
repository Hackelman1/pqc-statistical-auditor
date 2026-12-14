[Español](../es/projection_security_analysis.md) | **English**

# Cryptographic Security Analysis of Modular Projections

## Security Diagnosis

This document summarizes the diagnostic criteria for classifying the stochastic security of projective transformations in lattice-based schemes:

1. **Perfect Mixing Condition ($\gcd(q, m) = 1$)**:
   - For standard schemes ($q = 3329$), projecting to $m \in \{2, 3, 4, 5, 6, 8, 12, 16, 32\}$ satisfies $\gcd(3329, m) = 1$.
   - The observable effective noise is indistinguishable from uniform. **No usable secret information is leaked**.

2. **Vulnerability Diagnosis ($\gcd(q, m) > 1$)**:
   - If the modulus $q$ is artificially altered to an even integer or multiple of $m$ (e.g., $q = 3330, m = 6 \implies \gcd = 6$), the generated subgroup collapses to $\{0\}$.
   - The observable noise retains the original CBD distribution and the Bayesian attacker recovers the projected secret with **100% success**.
