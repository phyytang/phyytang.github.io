"""变密度弦的本征频率：把本征值问题用有限差分化为矩阵本征值问题。

    T u'' + w^2 rho(x) u = 0,   u(0) = u(L) = 0
离散后  (T/h^2) * tridiag(-1, 2, -1) u = w^2 diag(rho_j) u   （广义本征值问题）
"""
import numpy as np
from numpy.linalg import eigh


def eigenfrequencies(rho, T=1.0, L=1.0, J=400, nmodes=5):
    h = L / J
    x = np.arange(1, J) * h
    K = (T / h**2) * (2 * np.eye(J - 1) - np.eye(J - 1, k=1) - np.eye(J - 1, k=-1))
    r = rho(x)
    # 对称化：M^{-1/2} K M^{-1/2} v = w^2 v
    Ms = 1 / np.sqrt(r)
    w2, V = eigh(Ms[:, None] * K * Ms[None, :])
    modes = Ms[:, None] * V
    return np.sqrt(w2[:nmodes]), x, modes[:, :nmodes]


if __name__ == "__main__":
    w_uni, _, _ = eigenfrequencies(lambda x: np.ones_like(x))
    w_var, x, modes = eigenfrequencies(lambda x: 1 + x)        # 密度从 1 线性增加到 2
    print(" n   uniform(FD)   n*pi (exact)   rho = 1 + x")
    for n in range(5):
        print(f"{n+1:2d}   {w_uni[n]:10.5f}   {np.pi*(n+1):10.5f}   {w_var[n]:10.5f}")
    m = modes / np.abs(modes).max(axis=0)
    m = m * np.sign(m[len(x) // 8])                               # 统一符号
    np.savetxt("variable_density_modes.dat", np.c_[np.r_[0, x, 1], np.r_[np.zeros((1, 3)), m[:, :3], np.zeros((1, 3))]],
               fmt="%.6f", header="x m1 m2 m3", comments="")
