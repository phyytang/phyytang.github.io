"""硅晶体（金刚石结构）的聚合能随晶格常数的变化：LDA（Perdew-Zunger），PySCF 周期性计算。

原胞：a1 = a/2 (0,1,1), a2 = a/2 (1,0,1), a3 = a/2 (1,1,0)，两个原子 (0,0,0) 与 a/4 (1,1,1)。
GTH 赝势（只算 3s^2 3p^2 价电子，芯电子冻结在赝势中）+ DZVP 高斯基组，4x4x4 k 点。
聚合能 E_c(a) = U(a)/2 - E_Si，E_Si 为孤立 Si 原子（自旋极化三重态，相同赝势和基组）。
运行约 10 分钟。
数值设置：PySCF 默认 SCF 阈值与积分精度；基组（DZVP）和 k 点（4x4x4）的收敛未作检查。
"""
import warnings
import numpy as np
from pyscf import gto as mgto, dft as mdft
from pyscf.pbc import gto, dft

XC, BASIS, PSEUDO = "lda_x,lda_c_pz", "gth-dzvp", "gth-pade"
HA = 27.211386


def crystal_energy(a, nk=4):
    c = gto.Cell()
    c.atom = f"Si 0 0 0; Si {a/4} {a/4} {a/4}"
    c.a = np.array([[0, a / 2, a / 2], [a / 2, 0, a / 2], [a / 2, a / 2, 0]])
    c.basis, c.pseudo, c.verbose = BASIS, PSEUDO, 0
    c.build()
    mf = dft.KRKS(c, c.make_kpts([nk] * 3))
    mf.xc = XC
    E = mf.kernel()
    if not mf.converged:                    # 未收敛的能量不可信：必须明确提示，不能悄悄使用
        warnings.warn(f"SCF NOT converged for a = {a} A, E = {E:.8f}")
    return E


def atom_energy():
    m = mgto.M(atom="Si 0 0 0", basis=BASIS, pseudo=PSEUDO, spin=2, verbose=0)
    mf = mdft.UKS(m)
    mf.xc = XC
    E = mf.kernel()
    if not mf.converged:
        # 开壳层 3P 原子的 p 轨道简并，默认的 DIIS 容易来回振荡而不收敛（PySCF 2.14 中实际如此），
        # 这会直接影响聚合能 E_c = U/2 - E_Si，结果需要单独核查
        warnings.warn(f"SCF NOT converged for the Si atom, E = {E:.8f}")
    return E


if __name__ == "__main__":
    Ea = atom_energy()
    rows = []
    for a in np.round(np.arange(5.15, 5.76, 0.075), 3):
        Ec = (crystal_energy(a) / 2 - Ea) * HA
        rows.append((a, Ec))
        print(f"a = {a:.3f} A   E_c = {Ec:.4f} eV/atom", flush=True)
    rows = np.array(rows)
    p = np.polyfit(rows[:, 0], rows[:, 1], 3)                  # 三次多项式拟合求极小
    af = np.linspace(rows[0, 0], rows[-1, 0], 400)
    ef = np.polyval(p, af)
    i = ef.argmin()
    # 体弹模量 B = V d^2E/dV^2：每个原胞 V = a^3/4，E_cell = 2 E_c，在极小处 B = 8 E_c''(a) / (9 a)
    B = 8 * np.polyval(np.polyder(p, 2), af[i]) / (9 * af[i]) * 160.2177    # eV/A^3 -> GPa
    print(f"minimum: a0 = {af[i]:.3f} A,  E_c = {ef[i]:.3f} eV/atom,  B = {B:.0f} GPa")
    np.savetxt("si_ec.dat", rows, fmt="%.5f", header="a Ec", comments="")
    np.savetxt("si_ec_fit.dat", np.c_[af, ef], fmt="%.5f", header="a Ec", comments="")
