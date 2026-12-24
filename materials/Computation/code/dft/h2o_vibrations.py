"""水分子：用原子受力做结构优化（带阻尼的 Verlet），再用有限差分构造动态矩阵求振动频率。

电子结构：LDA（Slater + Perdew-Zunger），cc-pVTZ 基组，PySCF。原子单位（长度 bohr，质量 m_e）。
受力取 PySCF 的解析能量梯度 F = -dE/dR。高斯基组随原子移动，这个梯度除了讲义中的
Hellmann-Feynman 项，还包含基组相关的 Pulay 项，所以它不是"纯" Hellmann-Feynman 力。
步骤与讲义一致：
  1. 猜测核坐标；
  2. 自洽求解 Kohn-Sham 方程，得到原子受力 F_I = -dU/dR_I；
  3. 阻尼 Verlet 更新：x_{i+1} = 2/(1+eta) x_i - (1-eta)/(1+eta) x_{i-1} + kappa/(1+eta) F(x_i)；
  4. 收敛后，把每个原子沿 x, y, z 方向位移 ±u（u = 0.01 A），
     D_{Ia,Jb} = -(M_I M_J)^{-1/2} [F_Ia(R_Jb + u) - F_Ia(R_Jb - u)] / (2u)，对角化得到 omega^2。
运行约 2-3 分钟。
"""
import warnings
import numpy as np
from pyscf import gto, dft

XC, BASIS = "lda_x,lda_c_pz", "cc-pvtz"
BOHR, AMU, CM = 0.529177, 1822.888, 219474.63      # bohr->A，amu->m_e，hartree->cm^-1
SYMB = ["O", "H", "H"]
MASS = np.array([15.994915, 1.007825, 1.007825]) * AMU


def forces(X):
    """X: (3, 3) 坐标（bohr）。返回能量与力 F = -grad E（hartree/bohr）"""
    m = gto.M(atom=[[s, tuple(x)] for s, x in zip(SYMB, X)], unit="Bohr", basis=BASIS, verbose=0)
    mf = dft.RKS(m)
    mf.xc = XC
    mf.conv_tol = 1e-11
    E = mf.kernel()
    if not mf.converged:                    # 未收敛的 SCF 给出的力不可信：必须明确提示
        warnings.warn("SCF NOT converged at geometry (bohr):\n" + str(X))
    return E, -mf.nuc_grad_method().kernel()


def optimize(X0, dt=10.0, tau=80.0, ftol=1e-5, nmax=400):
    eta, kappa = dt / tau, dt**2 / MASS[:, None]
    Xold, X = X0.copy(), X0.copy()
    hist = []
    for it in range(nmax):
        E, F = forces(X)
        fmax = np.abs(F).max()
        hist.append((it, E, fmax, np.linalg.norm(X[1] - X[0]) * BOHR, np.linalg.norm(X[2] - X[0]) * BOHR))
        if fmax < ftol:                     # 以最大受力作为停止标准
            break
        Xnew = 2 / (1 + eta) * X - (1 - eta) / (1 + eta) * Xold + kappa / (1 + eta) * F
        Xold, X = X, Xnew
    else:
        raise RuntimeError(f"optimization not converged in {nmax} steps: max |F| = {fmax:.2e} > {ftol:.0e}")
    return X, np.array(hist)


def dynamical_matrix(X, u=0.01 / BOHR):
    D = np.zeros((9, 9))
    for J in range(3):
        for b in range(3):
            Xp, Xm = X.copy(), X.copy()
            Xp[J, b] += u
            Xm[J, b] -= u
            dF = (forces(Xp)[1] - forces(Xm)[1]) / (2 * u)           # (3, 3)：dF_Ia / dR_Jb
            D[:, 3 * J + b] = -dF.ravel() / np.sqrt(np.repeat(MASS, 3) * MASS[J])
    return 0.5 * (D + D.T)                                           # 消除数值误差引起的不对称


if __name__ == "__main__":
    # 初始猜测：O-H 1.05 A，H-O-H 100°（故意偏离平衡）
    a = np.deg2rad(100) / 2
    X0 = np.array([[0, 0, 0], [1.05 * np.sin(a), 1.05 * np.cos(a), 0], [-1.05 * np.sin(a), 1.05 * np.cos(a), 0]]) / BOHR
    X, hist = optimize(X0)
    r = np.linalg.norm(X[1] - X[0]) * BOHR
    ang = np.degrees(np.arccos(np.dot(X[1] - X[0], X[2] - X[0]) / np.linalg.norm(X[1] - X[0]) / np.linalg.norm(X[2] - X[0])))
    print(f"optimized after {len(hist)} steps (max |F| = {hist[-1, 2]:.2e} Ha/bohr): "
          f"d(O-H) = {r:.4f} A, angle = {ang:.2f} deg")
    np.savetxt("h2o_opt.dat", hist, fmt="%.8e", header="it E fmax r1 r2", comments="")
    D = dynamical_matrix(X)
    w2, V = np.linalg.eigh(D)
    freq = np.sign(w2) * np.sqrt(np.abs(w2)) * CM
    print("frequencies (cm^-1):", np.round(freq, 1))
    print("hbar*omega (meV):  ", np.round(freq / 8.0655, 1))
    # 保存三个振动模式的位移（质量加权本征矢还原为笛卡尔位移）
    modes = V[:, -3:] / np.sqrt(np.repeat(MASS, 3))[:, None]
    np.savetxt("h2o_modes.dat", np.c_[np.repeat(X * BOHR, 1, axis=0), modes.reshape(3, 3, 3).transpose(0, 2, 1).reshape(3, 9)],
               fmt="%.6f", header="x y z m1x m1y m1z m2x m2y m2z m3x m3y m3z", comments="")
    np.savetxt("h2o_freq.dat", freq, fmt="%.2f")
