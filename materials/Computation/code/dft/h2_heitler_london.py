"""氢分子的 Heitler-London (1927) 理论：单态与三重态的势能曲线和电荷密度（原子单位）。

phi_A, phi_B 为分别位于两个核上的氢 1s 轨道，核间距 R。
  单态   psi_s = [phi_A(1) phi_B(2) + phi_A(2) phi_B(1)] / sqrt(2(1+S^2))，自旋部分 (up down - down up)/sqrt2
  三重态 psi_t = [phi_A(1) phi_B(2) - phi_A(2) phi_B(1)] / sqrt(2(1-S^2))，自旋部分对称
  E_{s,t} = 2 E_1s + (Q ± A) / (1 ± S^2)
Q 为库仑积分（含核间排斥 1/R），A 为交换积分（含 S^2/R）；所有积分都有解析式（Sugiura 1927）。

注意区分两个量（讲义中的记号 K = S）：
  J_int = A - S^2/R          讲义中定义的交换积分（只含电子的哈密顿量）
  J_eff = (E_s - E_t) / 2    由单态-三重态能量差定义的有效交换耦合（Heisenberg 模型用它）
  J_eff = (J_int - W S^2) / (1 - S^4)，W = Q - 1/R；只有 S^2 << 1 时 J_eff ≈ J_int。
在 R = 1.4 bohr 时 S^2 ≈ 0.57，两者相差很大（约 -15.5 eV 与 -6.5 eV）。
"""
import numpy as np
from scipy.special import expi

HA = 27.211386
GAMMA = 0.5772156649


def integrals(R):
    S = np.exp(-R) * (1 + R + R**2 / 3)                         # 重叠积分
    Sp = np.exp(R) * (1 - R + R**2 / 3)
    j = 1 / R - np.exp(-2 * R) * (1 + 1 / R)                    # int phi_A^2 / r_B
    k = np.exp(-R) * (1 + R)                                    # int phi_A phi_B / r_A
    jp = 1 / R - np.exp(-2 * R) * (1 / R + 11 / 8 + 3 * R / 4 + R**2 / 6)   # 双电子库仑积分
    kp = 0.2 * (-np.exp(-2 * R) * (-25 / 8 + 23 * R / 4 + 3 * R**2 + R**3 / 3)
                + 6 / R * (S**2 * (GAMMA + np.log(R)) + Sp**2 * expi(-4 * R) - 2 * S * Sp * expi(-2 * R)))
    Q = 1 / R - 2 * j + jp
    A = S**2 / R - 2 * S * k + kp
    return S, Q, A


def energies(R):
    S, Q, A = integrals(R)
    Es = -1 + (Q + A) / (1 + S**2)
    Et = -1 + (Q - A) / (1 - S**2)
    return Es, Et


def density_on_axis(R, x):
    """沿键轴 (y = z = 0) 的电子密度：n = [phi_A^2 + phi_B^2 ± 2 S phi_A phi_B] / (1 ± S^2)"""
    S, _, _ = integrals(R)
    pa = np.exp(-np.abs(x + R / 2)) / np.sqrt(np.pi)
    pb = np.exp(-np.abs(x - R / 2)) / np.sqrt(np.pi)
    ns = (pa**2 + pb**2 + 2 * S * pa * pb) / (1 + S**2)
    nt = (pa**2 + pb**2 - 2 * S * pa * pb) / (1 - S**2)
    return ns, nt


if __name__ == "__main__":
    R = np.linspace(0.6, 8, 400)
    Es, Et = energies(R)
    i = Es.argmin()
    print(f"singlet minimum: R = {R[i]:.3f} bohr = {R[i]*0.529177:.3f} A,  D_e = {-(Es[i]+1)*HA:.3f} eV")
    for R0 in (1.4, R[i]):
        es, et = energies(np.array([R0]))
        S, Q, A = integrals(np.array([R0]))
        J_int = (A - S**2 / R0)[0] * HA
        print(f"R = {R0:.3f}: E_t - E_s = {(et-es)[0]*HA:.2f} eV,  J_eff = (E_s - E_t)/2 = {(es-et)[0]/2*HA:.2f} eV,"
              f"  J_int = {J_int:.2f} eV,  S^2 = {S[0]**2:.3f}")
    # h2_hl.dat 的第 4 列 J 是 J_eff = (E_s - E_t)/2
    np.savetxt("h2_hl.dat", np.c_[R, (Es + 1) * HA, (Et + 1) * HA, (Es - Et) / 2 * HA],
               fmt="%.6f", header="R Es Et J", comments="")
    x = np.linspace(-4, 4, 401)
    ns, nt = density_on_axis(1.4, x)
    np.savetxt("h2_density.dat", np.c_[x, ns, nt], fmt="%.6f", header="x ns nt", comments="")
