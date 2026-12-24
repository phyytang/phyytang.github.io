"""弦的本征值问题 -u'' = lambda u, u(0)=u(1)=0 的有限元解与有限差分解对比。

精确值 lambda_n = (n pi)^2。线性有限元：K a = lambda M a，
    K = (1/h) tridiag(-1, 2, -1),   M = (h/6) tridiag(1, 4, 1)（一致质量矩阵）
有限差分：(1/h^2) tridiag(-1, 2, -1) u = lambda u
"""
import numpy as np
from scipy.linalg import eigh


def matrices(n):
    h = 1.0 / (n + 1)
    T = 2 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1)
    K = T / h
    M = (h / 6) * (4 * np.eye(n) + np.eye(n, k=1) + np.eye(n, k=-1))
    return h, T, K, M


if __name__ == "__main__":
    n = 19                                     # 20 个单元
    h, T, K, M = matrices(n)
    lam_fem = eigh(K, M, eigvals_only=True)
    lam_fd = np.linalg.eigvalsh(T / h**2)
    lam_lump = np.linalg.eigvalsh(K / h)       # 质量集中（M -> h I）后与有限差分相同
    exact = (np.arange(1, n + 1) * np.pi) ** 2
    print(" n    exact        FEM          FD     relerr(FEM)  relerr(FD)")
    for k in range(6):
        print(f"{k+1:2d} {exact[k]:10.4f} {lam_fem[k]:11.4f} {lam_fd[k]:11.4f}"
              f"   {lam_fem[k]/exact[k]-1:+.2e}   {lam_fd[k]/exact[k]-1:+.2e}")
    print("lumped mass == FD:", np.allclose(lam_lump, lam_fd))
    m = np.arange(1, n + 1)
    np.savetxt("eigen_relerr.dat", np.c_[m, lam_fem / exact - 1, lam_fd / exact - 1],
               fmt="%.6e", header="n fem fd", comments="")
