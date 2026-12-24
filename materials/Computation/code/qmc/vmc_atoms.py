"""变分量子 Monte Carlo（VMC）：氢原子与氦原子（原子单位 hbar = m_e = e = 1）。

1) 氢原子，试探波函数 Phi = exp(-alpha r)
   局域能量 eps(r) = -alpha^2/2 + (alpha - 1)/r
   解析结果 E(alpha) = alpha^2/2 - alpha，alpha = 1 时为精确基态 -0.5，且方差为 0。
2) 氦原子，试探波函数 Phi = exp(-alpha (r1 + r2))（两个电子各自感受"屏蔽后"的核电荷 alpha）
   eps = -alpha^2 + (alpha - 2)(1/r1 + 1/r2) + 1/r12
   解析结果 E(alpha) = alpha^2 - 27 alpha / 8，最小值 alpha = 27/16，E = -2.8477；
   基准值 -2.903724：非相对论、核质量无穷大（定核）模型下的高精度变分结果，不是实验值。
3) 氦原子，加 Pade–Jastrow 因子：
   Phi = exp[-alpha (r1 + r2) + r12 / (2 (1 + beta r12))]
   对称的空间波函数；完整的电子态还要乘上反对称的自旋单态。
   d ln Phi / d r12 |_{r12=0} = 1/2：满足（反平行自旋）电子–电子尖点条件，1/r12 的发散被抵消；
   电子–核尖点条件要求 alpha = Z = 2，alpha != 2 时 1/r1、1/r2 的发散仍在。
   eps = -alpha^2 + (alpha - 2)(1/r1 + 1/r2) + [1 - (1 + beta r12)^-3] / r12
         + alpha (r1_hat - r2_hat).(r1 - r2) / [2 r12 (1 + beta r12)^2] - 1 / [4 (1 + beta r12)^4]
   （已用数值拉普拉斯逐点检查，见 check_jastrow_eloc()）
用 Metropolis 方法对 W(R) ∝ |Phi(R)|^2 抽样，E = <eps>。误差棒是分块法给出的一倍标准误。
注意：变分上界 E(alpha) >= E0 约束的是准确的期望值，有限样本的估计值可能随机地落在上界以下。
"""
import numpy as np
from blocking import blocking_curve

E_HE = -2.903724         # 非相对论定核氦原子基态能量（高精度基准）

rng = np.random.default_rng(3)


def metropolis(logw, eloc, R0, step, n_eq=2000, n_meas=20000, n_walk=200):
    """n_walk 条独立的 Markov 链并行推进；返回能量平均、分块误差、局域能量方差、接受率、每步的能量序列。"""
    R = np.repeat(R0[None], n_walk, axis=0) + 0.1 * rng.standard_normal((n_walk,) + R0.shape)
    lw = logw(R)
    E, E2, acc = [], [], 0
    for it in range(n_eq + n_meas):
        Rn = R + step * (2 * rng.random(R.shape) - 1)          # 式中的 h(2 alpha - 1) 试探移动
        lwn = logw(Rn)
        ok = np.log(rng.random(n_walk)) < lwn - lw             # 以概率 min(1, W'/W) 接受
        R[ok], lw[ok] = Rn[ok], lwn[ok]
        if it >= n_eq:
            acc += ok.mean()
            el = eloc(R)
            E.append(el.mean())
            E2.append((el**2).mean())
    E = np.array(E)
    nb = 50
    Eb = E.reshape(nb, -1).mean(1)
    var = np.mean(E2) - E.mean() ** 2                          # 局域能量的方差 <eps^2> - <eps>^2
    return E.mean(), Eb.std(ddof=1) / np.sqrt(nb), var, acc / n_meas, E


def hydrogen(alpha):
    r = lambda R: np.linalg.norm(R, axis=-1)
    logw = lambda R: -2 * alpha * r(R)
    eloc = lambda R: -alpha**2 / 2 + (alpha - 1) / r(R)
    return metropolis(logw, eloc, np.array([1.0, 0, 0]), step=1.0 / alpha)


def helium(alpha):
    def parts(R):
        r1 = np.linalg.norm(R[:, 0], axis=-1)
        r2 = np.linalg.norm(R[:, 1], axis=-1)
        r12 = np.linalg.norm(R[:, 0] - R[:, 1], axis=-1)
        return r1, r2, r12
    def logw(R):
        r1, r2, _ = parts(R)
        return -2 * alpha * (r1 + r2)
    def eloc(R):
        r1, r2, r12 = parts(R)
        return -alpha**2 + (alpha - 2) * (1 / r1 + 1 / r2) + 1 / r12
    return metropolis(logw, eloc, np.array([[0.5, 0, 0], [-0.5, 0, 0]]), step=0.6)


def jastrow_parts(R, alpha, beta):
    x1, x2 = R[..., 0, :], R[..., 1, :]
    r1, r2 = np.linalg.norm(x1, axis=-1), np.linalg.norm(x2, axis=-1)
    d = x1 - x2
    r12 = np.linalg.norm(d, axis=-1)
    q = 1 + beta * r12
    logPhi = -alpha * (r1 + r2) + r12 / (2 * q)
    proj = np.sum((x1 / r1[..., None] - x2 / r2[..., None]) * d, axis=-1) / r12
    eloc = (-alpha**2 + (alpha - 2) * (1 / r1 + 1 / r2) + (1 - q**-3) / r12
            + alpha * proj / (2 * q**2) - 1 / (4 * q**4))
    return logPhi, eloc


def helium_jastrow(alpha, beta, **kw):
    return metropolis(lambda R: 2 * jastrow_parts(R, alpha, beta)[0],
                      lambda R: jastrow_parts(R, alpha, beta)[1],
                      np.array([[0.5, 0, 0], [-0.5, 0, 0]]), step=0.6, **kw)


def check_jastrow_eloc(alpha=1.85, beta=0.35, n=5, h=1e-4):
    """用数值拉普拉斯检查 Jastrow 局域能量：eps = -1/2 (nabla^2 Phi)/Phi + V"""
    g = np.random.default_rng(0)
    worst = 0.0
    for _ in range(n):
        R = g.normal(size=(2, 3))
        lp = jastrow_parts(R, alpha, beta)[0]
        lap = 0.0
        for i in range(2):
            for k in range(3):
                dR = np.zeros((2, 3)); dR[i, k] = h
                lap += (np.exp(jastrow_parts(R + dR, alpha, beta)[0] - lp)
                        + np.exp(jastrow_parts(R - dR, alpha, beta)[0] - lp) - 2) / h**2
        r1, r2, r12 = np.linalg.norm(R[0]), np.linalg.norm(R[1]), np.linalg.norm(R[0] - R[1])
        num = -0.5 * lap - 2 / r1 - 2 / r2 + 1 / r12
        worst = max(worst, abs(num - jastrow_parts(R, alpha, beta)[1]))
    return worst


if __name__ == "__main__":
    rows = []
    for a in np.round(np.arange(0.6, 1.41, 0.1), 3):
        E, dE, var, acc, _ = hydrogen(a)
        rows.append((a, E, dE, var, a * a / 2 - a))
        print(f"H : alpha={a:.2f}  E={E:.5f} +- {dE:.5f}  var={var:.4f}  exact={a*a/2-a:.5f}  acc={acc:.2f}")
    np.savetxt("vmc_h.dat", rows, fmt="%.6f", header="alpha E dE var exact", comments="")
    pulls = [(r[1] - r[4]) / r[2] for r in rows if r[2] > 0]
    rows = []
    for a in np.round(np.arange(1.4, 2.01, 0.05), 3):
        E, dE, var, acc, Es = helium(a)
        if abs(a - 1.95) < 1e-9:
            E195 = Es
        rows.append((a, E, dE, var, a * a - 27 * a / 8))
        pulls.append((E - rows[-1][4]) / dE)
        print(f"He: alpha={a:.3f}  E={E:.5f} +- {dE:.5f}  var={var:.4f}  exact={a*a-27*a/8:.5f}  acc={acc:.2f}")
    np.savetxt("vmc_he.dat", rows, fmt="%.6f", header="alpha E dE var exact", comments="")
    af = np.linspace(1.35, 2.05, 100)
    np.savetxt("vmc_he_exact.dat", np.c_[af, af**2 - 27 * af / 8], fmt="%.6f", header="alpha E", comments="")
    af = np.linspace(0.55, 1.45, 100)
    np.savetxt("vmc_h_exact.dat", np.c_[af, af**2 / 2 - af], fmt="%.6f", header="alpha E", comments="")

    # 与解析曲线的偏差（以一倍标准误为单位）：独立高斯误差时约 32% 超出 1σ、约 5% 超出 2σ
    z = np.abs(pulls)
    print(f"偏差统计：{len(z)} 个点，|z| > 1 的 {np.mean(z > 1):.0%}，|z| > 2 的 {np.mean(z > 2):.0%}，"
          f"最大 |z| = {z.max():.2f}")
    b, err = blocking_curve(E195, min_blocks=25)
    print("He alpha=1.95 分块曲线（块长/误差）：" + "  ".join(f"{bb}:{e:.2e}" for bb, e in zip(b, err)))

    # Pade–Jastrow 因子
    print(f"Jastrow 局域能量与数值拉普拉斯的最大偏差：{check_jastrow_eloc():.1e}")
    grid = []
    for al in (1.75, 1.80, 1.85, 1.90, 2.00):
        for be in (0.15, 0.25, 0.35, 0.45):
            E, dE, var, acc, _ = helium_jastrow(al, be, n_meas=5000)
            grid.append((al, be, E, dE, var))
            print(f"He+J: alpha={al:.2f} beta={be:.2f}  E={E:.5f} +- {dE:.5f}  var={var:.4f}  acc={acc:.2f}")
    np.savetxt("vmc_he_jastrow.dat", grid, fmt="%.6f", header="alpha beta E dE var", comments="")
    # 网格上的最低点受统计涨落影响（选中的往往是“运气好”的点），所以对最低的三个点各做一次长程运行
    for al, be, *_ in sorted(grid, key=lambda g: g[2])[:3]:
        E, dE, var, acc, _ = helium_jastrow(al, be, n_meas=40000)
        print(f"长程运行 alpha={al:.2f} beta={be:.2f}: E = {E:.5f} +- {dE:.5f}，var = {var:.4f}，"
              f"比基准 {E_HE} 高 {E - E_HE:.4f}")
    E, dE, var, acc, _ = helium_jastrow(2.0, 0.15, n_meas=40000)
    print(f"alpha=2（满足两种尖点条件）beta=0.15: E = {E:.5f} +- {dE:.5f}，var = {var:.4f}")
