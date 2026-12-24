"""扩散方程的格林函数（热核）与脉冲法（Duhamel 原理）的数值验证（一维）。

    n_t - D n_xx = S(x,t),  n(x,0) = 0
    G(x,t) = exp(-x^2/(4Dt)) / sqrt(4 pi D t)
    n(x,t) = int_0^t dtau int dx' G(x-x', t-tau) S(x', tau)

源项：在 |x| 附近的高斯形分布，强度随时间正弦变化 S = exp(-x^2/(2 s^2)) * (1 + sin(2 pi tau))。
用 Duhamel 积分与 Crank-Nicolson 有限差分两种方法计算 n(x, t=1)，二者应一致。
差分解在截断区间 [x_0, x_M] 上计算，端点取 n = 0（Dirichlet），只求解内点；
区间取得足够大，截断边界对 t = 1 的结果没有实质影响。
"""
import numpy as np

D, s = 0.1, 0.1


def G(x, t):
    return np.exp(-x**2 / (4 * D * t)) / np.sqrt(4 * np.pi * D * t)


def S(x, tau):
    return np.exp(-x**2 / (2 * s**2)) * (1 + np.sin(2 * np.pi * tau))


def duhamel(x, t, ntau=400):
    """对 tau 用中点公式；对 x' 的积分解析完成（两个高斯的卷积仍是高斯）。"""
    taus = (np.arange(ntau) + 0.5) * t / ntau
    out = np.zeros_like(x)
    for tau in taus:
        var = s**2 + 2 * D * (t - tau)                     # 卷积后的方差
        out += s / np.sqrt(var) * np.exp(-x**2 / (2 * var)) * (1 + np.sin(2 * np.pi * tau))
    return out * t / ntau


def tridiag_factor(a, b, c):
    """三对角矩阵（下对角 a、主对角 b、上对角 c）的 LU 分解（Thomas 算法），只做一次。"""
    m = len(b)
    cp, denom = np.zeros(m - 1), np.zeros(m)
    denom[0] = b[0]
    for i in range(1, m):
        cp[i-1] = c[i-1] / denom[i-1]
        denom[i] = b[i] - a[i-1] * cp[i-1]
    return a, cp, denom


def tridiag_solve(fac, d):
    a, cp, denom = fac
    m = len(d)
    y = np.empty(m)
    y[0] = d[0] / denom[0]
    for i in range(1, m):                      # 前代
        y[i] = (d[i] - a[i-1] * y[i-1]) / denom[i]
    for i in range(m - 2, -1, -1):             # 回代
        y[i] -= cp[i] * y[i+1]
    return y


def crank_nicolson(x, t, nt=2000):
    """端点 x[0]、x[-1] 上取 n = 0，只求解内点 x[1:-1]。"""
    h = x[1] - x[0]
    tau = t / nt
    lam = D * tau / h**2
    xi = x[1:-1]
    m = len(xi)
    off = -0.5 * lam * np.ones(m - 1)
    fac = tridiag_factor(off, (1 + lam) * np.ones(m), off)   # 左端矩阵 A，预先分解
    ni = np.zeros(m)
    for k in range(nt):
        tm = (k + 0.5) * tau
        # 右端 B n：B = tridiag(lam/2, 1 - lam, lam/2)，端点值为 0
        Bn = (1 - lam) * ni
        Bn[1:] += 0.5 * lam * ni[:-1]
        Bn[:-1] += 0.5 * lam * ni[1:]
        ni = tridiag_solve(fac, Bn + tau * S(xi, tm))
    return np.r_[0.0, ni, 0.0]


if __name__ == "__main__":
    x = np.linspace(-3, 3, 241)
    for t in [0.05, 0.2, 0.8]:
        print(f"t = {t}: kernel width sqrt(2Dt) = {np.sqrt(2*D*t):.3f}")
    np.savetxt("heat_kernel.dat", np.c_[x, G(x, 0.05), G(x, 0.2), G(x, 0.8)], fmt="%.6f",
               header="x t005 t02 t08", comments="")
    nd = duhamel(x, 1.0)
    nf = crank_nicolson(x, 1.0)
    print("max |Duhamel - CN| =", np.abs(nd - nf).max(), "  max n =", nd.max())
    np.savetxt("duhamel_compare.dat", np.c_[x, nd, nf], fmt="%.6f", header="x duhamel cn", comments="")
