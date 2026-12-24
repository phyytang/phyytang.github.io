"""氦原子的自洽场计算：径向网格 + 有限差分（原子单位）。

两个电子都占据 1s 轨道 phi(r) = u(r)/(sqrt(4 pi) r)，n(r) = 2 |phi|^2。
求解径向方程  -1/2 u'' + V_eff(r) u = eps u，u(0) = u(R) = 0。
三种有效势（都用同一个程序，只差 V_eff）：
  Hartree（含自相互作用）： V_eff = -2/r + V_H
  Hartree-Fock：            V_eff = -2/r + V_H/2   （He 的 1s^2 中交换项正好抵消一半 Hartree 势）
  LDA（Perdew-Zunger）：    V_eff = -2/r + V_H + v_xc(n)
总能量 E = T_s + int n V_n + E_ee + E_xc，用每次迭代的输出密度计算。
另外按讲义的做法，对单指数 1s 轨道 phi ∝ exp(-Z r) 做"有效电荷"迭代。

收敛性要分开检查：SCF 是否收敛（scf 返回的迭代历史和 converged 标志），
以及径向网格点数 N、盒子半径 rmax 带来的离散误差（python he_atom_scf.py check）。
"""
import sys
import warnings
import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.optimize import minimize_scalar


def set_grid(N=4000, rmax=30.0, r0=0.05):
    """非均匀网格 r = r0 (exp(x) - 1)，x 均匀；变量代换后仍可写成对称三对角矩阵。
    网格保存在模块级变量 dx, r, rp, w 中，供下面各函数使用。"""
    global dx, r, rp, w
    x = np.linspace(0, np.log(rmax / r0 + 1), N + 2)[1:-1]
    dx = x[1] - x[0]
    r = r0 * (np.exp(x) - 1)
    rp = r0 * np.exp(x)                      # dr/dx
    w = 4 * np.pi * r**2 * rp * dx           # 体积分权重 int f d^3r = sum f w


set_grid()                                   # 默认网格：N = 4000，rmax = 30 bohr


def solve_radial(Veff):
    """-1/2 u'' + V u = eps u 在网格 r = r0 (e^x - 1) 上求最低本征态。
    令 u = sqrt(r') v（r' = dr/dx = r0 e^x），方程化为 -1/2 v_xx + (1/8 + r'^2 V) v = eps r'^2 v；
    再令 v = y / r'，得到对称三对角矩阵的标准本征值问题。"""
    diag = (1.0 / dx**2 + 0.125) / rp**2 + Veff
    off = -0.5 / dx**2 / (rp[:-1] * rp[1:])
    eps, y = eigh_tridiagonal(diag, off, select="i", select_range=(0, 0))
    u = y[:, 0] / np.sqrt(rp)
    phi2 = u**2 / (4 * np.pi * r**2)
    phi2 /= np.sum(phi2 * w)             # 归一化 int |phi|^2 d^3r = 1
    return eps[0], phi2


def hartree(n):
    """V_H(r) = (1/r) int_0^r n 4 pi r'^2 dr' + int_r^inf n 4 pi r' dr'"""
    q = np.cumsum(n * w)
    outer = np.cumsum((n * w / r)[::-1])[::-1]
    return q / r + outer - n * w / r


def lda_xc(n):
    n = np.maximum(n, 1e-30)
    rs = (3 / (4 * np.pi * n)) ** (1 / 3)
    ex = -0.75 * (3 / np.pi) ** (1 / 3) * n ** (1 / 3)
    vx = 4 / 3 * ex
    g, b1, b2 = -0.1423, 1.0529, 0.3334
    A, B, C, D = 0.0311, -0.048, 0.0020, -0.0116
    lo = rs < 1
    ec = np.where(lo, A * np.log(rs) + B + C * rs * np.log(rs) + D * rs,
                  g / (1 + b1 * np.sqrt(rs) + b2 * rs))
    vc = np.where(lo, A * np.log(rs) + B - A / 3 + 2 / 3 * C * rs * np.log(rs) + (2 * D - C) / 3 * rs,
                  ec * (1 + 7 / 6 * b1 * np.sqrt(rs) + 4 / 3 * b2 * rs) / (1 + b1 * np.sqrt(rs) + b2 * rs))
    return ex + ec, vx + vc


def scf(method, mix=0.4, tol=1e-9, maxit=200, verbose=False):
    n = 2 * 8 / np.pi * np.exp(-4 * r)           # 初始猜测：两个 Z = 2 的类氢 1s 电子
    hist = []
    for it in range(maxit):
        VH = hartree(n)
        exc, vxc = lda_xc(n) if method == "LDA" else (0 * n, 0 * n)
        Vee = 0.5 * VH if method == "HF" else VH
        eps, phi2 = solve_radial(-2 / r + Vee + vxc)
        n_new = 2 * phi2
        # 用输出密度计算 Kohn-Sham 总能量泛函：E = T_s + int n V_n + E_ee + E_xc（变分形式，误差 ~ |dn|^2）
        Ts = 2 * (eps - np.sum(phi2 * (-2 / r + Vee + vxc) * w))
        cee = 0.25 if method == "HF" else 0.5
        exc_new = lda_xc(n_new)[0] if method == "LDA" else 0 * n
        E = Ts + np.sum(n_new * (-2 / r) * w) + cee * np.sum(n_new * hartree(n_new) * w) + np.sum(n_new * exc_new * w)
        dn = np.sum(np.abs(n_new - n) * w)
        hist.append((it, E, eps, dn))
        if verbose:
            print(f"  it={it:3d}  E={E:.6f}  eps={eps:.6f}  |dn|={dn:.2e}")
        if dn < tol:
            break
        n = (1 - mix) * n + mix * n_new          # 线性混合
    else:
        # 达到最大迭代次数仍未满足 |dn| < tol：结果不可信，必须明确提示
        warnings.warn(f"{method}: SCF 在 {maxit} 次迭代内未收敛（|dn| = {dn:.2e} > tol = {tol:.0e}）")
    return E, eps, n, np.array(hist), VH, vxc


def converged(hist, tol=1e-9):
    """由迭代历史判断 SCF 是否收敛（最后一步的密度残差 |dn| 小于 tol）"""
    return hist[-1, 3] < tol


def convergence_check():
    """在 SCF 收敛的前提下，分别改变径向网格点数和盒子半径，检查总能量的离散误差。"""
    print("grid/box convergence (HF and LDA total energies, Ha):")
    for N, rmax in [(1000, 30), (2000, 30), (4000, 30), (8000, 30), (4000, 20), (4000, 40)]:
        set_grid(N, rmax)
        res = [scf(m) for m in ("HF", "LDA")]
        flags = "".join("" if converged(x[3]) else " (SCF NOT converged)" for x in res)
        print(f"  N = {N:5d}, rmax = {rmax:4.0f}:  E_HF = {res[0][0]:.9f}   E_LDA = {res[1][0]:.9f}{flags}")
    set_grid()


def z_iteration():
    """讲义中的有效电荷迭代：用 Z_old 的 1s 密度构造 V_tot = -2/r + V_H/2，再求使 <E_1s> 最小的 Z"""
    def e1s(Z, Z0):
        # <phi_Z| -1/2 nabla^2 - 2/r + V_H[Z0]/2 |phi_Z>，V_H[Z0] = (2/r)[1 - (1 + Z0 r) e^{-2 Z0 r}]
        a = 2 * Z0
        t = Z**2 / 2 - 2 * Z
        # <(1/r)(1 - (1 + Z0 r)e^{-a r})> = Z - [4Z^3/(2Z+a)^2 + Z0 * 8 Z^3/(2Z+a)^3]
        vh = Z - (4 * Z**3 / (2 * Z + a) ** 2 + Z0 * 8 * Z**3 / (2 * Z + a) ** 3)
        return t + vh
    Z, rows = 2.0, []
    for k in range(1, 30):
        Z = minimize_scalar(lambda z: e1s(z, Z), bounds=(0.5, 3), method="bounded").x
        rows.append((k, Z, Z**2 - 27 * Z / 8))
    return rows


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        convergence_check()
        sys.exit()
    # 检验：氢原子
    eH, _ = solve_radial(-1 / r)
    print(f"hydrogen 1s: {eH:.6f}  (exact -0.5)")
    for k, Z, E in z_iteration()[:6] + z_iteration()[-1:]:
        print(f"Z-iteration {k:2d}: Z = {Z:.4f}   E = Z^2 - 27Z/8 = {E:.4f}")
    out = {}
    for m in ("Hartree", "HF", "LDA"):
        E, eps, n, hist, VH, vxc = scf(m)
        out[m] = (E, eps, n, hist, VH, vxc)
        status = "converged" if converged(hist) else "NOT converged"
        print(f"{m:8s}: E = {E:.5f}  eps_1s = {eps:.5f}  iterations = {len(hist)}  ({status})")
    # HF 能量的分解：E = 2h + E_H + E_x，E_H = 1/2 int n V_H，He 中 E_x = -E_H/2
    E, eps, n, hist, VH, vxc = out["HF"]
    EH = 0.5 * np.sum(n * hartree(n) * w)
    print(f"HF decomposition: 2h = {E - EH / 2:.4f}  E_H = {EH:.4f}  E_x = {-EH / 2:.4f}")
    E, eps, n, hist, VH, vxc = out["LDA"]
    np.savetxt("he_scf_hist.dat", np.c_[hist[:, 0], hist[:, 1], np.abs(hist[:, 1] - E) + 1e-16, hist[:, 3]],
               fmt="%.8e", header="it E dE dn", comments="")
    m = r < 4
    sel = np.arange(m.sum())[::8]
    np.savetxt("he_profiles.dat", np.c_[r[m][sel], (4 * np.pi * r**2 * n)[m][sel], -2 / r[m][sel], VH[m][sel],
                                         vxc[m][sel], (-2 / r + VH + vxc)[m][sel]],
               fmt="%.6e", header="r rad Vn VH Vxc Vtot", comments="")
