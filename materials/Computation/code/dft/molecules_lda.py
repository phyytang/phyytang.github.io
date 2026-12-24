"""分子的 LDA 计算（PySCF，交换关联取 Slater 交换 + Perdew-Zunger 关联，cc-pVTZ 基组）。

1) N2：结合能曲线 E_b(d) = U(d) - 2 E_N，键长、结合能、振动频率
2) H2：单态（闭壳层 RKS）与三重态（高自旋 UKS, S_z = 1）势能曲线
运行约 1 分钟。需要 pip install pyscf。

说明：分子都用闭壳层 RKS（n_up = n_down，每个空间轨道放两个电子）计算。键拉长后
RKS-LDA 不趋于两个自旋极化原子之和，这是近似泛函的静态关联误差，而不是"自旋非极化"
本身的问题：精确泛函在 n_up = n_down 时也应给出正确的单态解离极限。
数值设置：PySCF 默认 DFT 积分格点，SCF 收敛阈值 conv_tol = 1e-10；基组收敛未作检查。
"""
import warnings
import numpy as np
from pyscf import gto, dft

XC, BASIS = "lda_x,lda_c_pz", "cc-pvtz"
HA, BOHR = 27.211386, 0.529177
AMU = 1822.888          # 原子质量单位 / 电子质量


def energy(atom, spin=0, unrestricted=False):
    m = gto.M(atom=atom, basis=BASIS, spin=spin, verbose=0)
    mf = dft.UKS(m) if (unrestricted or spin) else dft.RKS(m)
    mf.xc = XC
    mf.conv_tol = 1e-10
    E = mf.kernel()
    if not mf.converged:                    # 未收敛的能量不可信：必须明确提示，不能悄悄使用
        warnings.warn(f"SCF NOT converged: {atom!r}, spin = {spin}, E = {E:.8f}")
    return E


def n2_curve():
    EN = energy("N 0 0 0", spin=3)                      # N 原子：2p^3，自旋极化四重态
    d = np.r_[np.arange(0.95, 1.30, 0.025), np.arange(1.3, 3.01, 0.1)]
    Eb = np.array([(energy(f"N 0 0 0; N 0 0 {x}") - 2 * EN) * HA for x in d])   # 闭壳层 RKS 的 N2
    # 极小值附近四次多项式拟合 -> 平衡键长、结合能、力常数
    m = d < 1.25
    p = np.polyfit(d[m] - 1.1, Eb[m], 4)
    xf = np.linspace(d[m][0], d[m][-1], 2000)
    ef = np.polyval(p, xf - 1.1)
    i = ef.argmin()
    K = np.polyval(np.polyder(p, 2), xf[i] - 1.1)      # eV/A^2
    mu = 14.003074 / 2 * AMU                          # 约化质量 M_N/2
    K_au = K / HA * BOHR**2
    hw = np.sqrt(K_au / mu) * HA * 1000                # meV
    print(f"N2: d0 = {xf[i]:.4f} A,  E_b = {ef[i]:.3f} eV,  K = {K:.1f} eV/A^2,  hbar*omega = {hw:.1f} meV")
    print(f"    E_b at d = 3.0 A: {Eb[-1]:.2f} eV (closed-shell RKS-LDA; the exact curve -> 0 for separated atoms)")
    return d, Eb, xf, ef


def h2_curves():
    EH = energy("H 0 0 0", spin=1)
    R = np.r_[np.arange(0.8, 3.0, 0.1), np.arange(3.0, 8.01, 0.25)]        # bohr
    Es, Et = [], []
    for x in R:
        at = f"H 0 0 0; H 0 0 {x*BOHR}"
        Es.append((energy(at) - 2 * EH) * HA)
        Et.append((energy(at, spin=2) - 2 * EH) * HA)
    Es, Et = np.array(Es), np.array(Et)
    m = (R > 1.1) & (R < 1.9)                       # 极小值附近四次多项式拟合
    p = np.polyfit(R[m], Es[m], 4)
    xf = np.linspace(1.2, 1.8, 1000)
    i = np.polyval(p, xf).argmin()
    print(f"H2 LDA singlet: R_e = {xf[i]:.2f} bohr, D_e = {-np.polyval(p, xf[i]):.2f} eV;  E_t - E_s at R = 1.4: "
          f"{np.interp(1.4, R, Et - Es):.2f} eV")
    return R, Es, Et


if __name__ == "__main__":
    d, Eb, xf, ef = n2_curve()
    np.savetxt("n2_eb.dat", np.c_[d, Eb], fmt="%.5f", header="d Eb", comments="")
    np.savetxt("n2_fit.dat", np.c_[xf, ef][::20], fmt="%.5f", header="d Eb", comments="")
    R, Es, Et = h2_curves()
    np.savetxt("h2_lda.dat", np.c_[R, Es, Et, (Es - Et) / 2], fmt="%.5f", header="R Es Et J", comments="")
