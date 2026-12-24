"""一维扩散方程的有限元半离散 + Crank-Nicolson 时间推进。

    u_t = D u_xx,  u(0,t)=u(1,t)=0,  u(x,0)=sin(pi x)    精确解 exp(-D pi^2 t) sin(pi x)

空间：线性有限元 -> M a'(t) + K a(t) = 0，M 为质量矩阵，K 为刚度矩阵（含 D）
时间：Crank-Nicolson  (M + tau/2 K) a^{n+1} = (M - tau/2 K) a^n
"""
import numpy as np


def run(n=19, D=1.0, tau=0.01, t_end=0.4, lumped=False):
    h = 1.0 / (n + 1)
    x = h * np.arange(1, n + 1)
    K = D * (2 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1)) / h
    M = h * np.eye(n) if lumped else (h / 6) * (4 * np.eye(n) + np.eye(n, k=1) + np.eye(n, k=-1))
    A = M + 0.5 * tau * K
    B = M - 0.5 * tau * K
    a = np.sin(np.pi * x)
    for _ in range(int(round(t_end / tau))):
        a = np.linalg.solve(A, B @ a)
    return x, a


if __name__ == "__main__":
    t = 0.4
    for lumped in (False, True):
        x, a = run(lumped=lumped)
        exact = np.exp(-np.pi**2 * t) * np.sin(np.pi * x)
        print(f"{'lumped' if lumped else 'consistent'} mass: u(0.4,0.4) = {a[7]:.7f}"
              f"  exact = {exact[7]:.7f}  max err = {np.abs(a-exact).max():.2e}")
