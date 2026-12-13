import numpy as np

class PolynomialRing:
    """
    Operaciones en el anillo R_q = Z_q[x] / (x^N + 1).
    Soporta polinomios de grado N-1 con reducción por x^N + 1 (negacycle convolution).
    """

    def __init__(self, N: int = 256, q: int = 3329):
        self.N = N
        self.q = q

    def poly_mul(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        """
        Multiplicación de polinomios en Z_q[x] / (x^N + 1).
        a, b son arreglos de coeficientes de tamaño N.
        """
        full = np.convolve(np.asarray(a, dtype=np.int64), np.asarray(b, dtype=np.int64))
        c = full[:self.N].copy()
        if len(full) > self.N:
            c[:len(full) - self.N] -= full[self.N:]
        return (c % self.q).astype(int)

    def poly_add(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return (a + b) % self.q

    def poly_sub(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return (a - b) % self.q
