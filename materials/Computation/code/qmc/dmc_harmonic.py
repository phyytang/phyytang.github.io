"""扩散（格林函数）量子 Monte Carlo：一维谐振子 H = -1/2 d^2/dx^2 + x^2/2（hbar = m = omega = 1）。

精确基态：E0 = 1/2，psi0 ∝ exp(-x^2/2)。
试探（引导）波函数，故意取得不够好：Phi(x) = exp(-a x^2)，a = 0.3
    VMC 能量  E_VMC(a) = a/2 + 1/(8a) = 0.5667
    漂移速度  u(x)   = d ln Phi / dx = -2 a x
    局域能量  eps(x) = a + x^2 (1/2 - 2 a^2)
按讲义"模拟步骤"实现带重要性抽样的 DMC：
  漂移 + 高斯扩散 -> Metropolis 接受/拒绝 -> 分支 M = int(W + xi) -> 更新 E_c。

每一步分别记录三个量（不要混用）：
  E_mix  以分支因子 W 为权重的局域能量平均（混合估计量，式 (15) 的 MC 估计）——用它估计 E0；
  E_c    参考能量 = E_mix + kappa ln(N0/N)，含种群控制反馈，用于下一步的分支；
  N      行走者数目。
walker 的分布趋于混合分布 F = psi0 * Phi；在 tau -> 0、N0 -> ∞、t -> ∞ 的极限下 <E_mix> -> E0。
有限 tau（时间步长误差）、有限 N0（种群控制偏差）、有限投影时间与统计误差都需要单独检查，见 __main__。
"""
import numpy as np
from blocking import block_error, blocking_curve


def make_trial(a):
    u = lambda x: -2 * a * x
    eps = lambda x: a + x**2 * (0.5 - 2 * a * a)
    logPhi = lambda x: -a * x**2
    return u, eps, logPhi


def dmc(a=0.3, tau=0.01, N0=2000, t_total=60.0, t_eq=10.0, kappa=1.0, seed=5, block_time=2.0, W_warn=2.0):
    # ---- 参数检查 ----
    if not (a > 0 and tau > 0 and N0 >= 1 and kappa >= 0):
        raise ValueError("需要 a > 0, tau > 0, N0 >= 1, kappa >= 0")
    n_steps, n_eq = int(round(t_total / tau)), int(round(t_eq / tau))
    if not 0 <= n_eq < n_steps:
        raise ValueError("需要 0 <= t_eq < t_total")
    rng = np.random.default_rng(seed)
    u, eps, logPhi = make_trial(a)
    log_G = lambda xn, x: -(xn - x - u(x) * tau) ** 2 / (2 * tau)       # ln G_d(xn <- x)，相差常数

    x = rng.normal(0, np.sqrt(1 / (4 * a)), N0)            # 初始系综：取自 |Phi|^2（相当于 VMC 的输出）
    Ec = np.mean(eps(x))
    E_mix, E_c, N, x2 = (np.empty(n_steps) for _ in range(4))
    acc_tot, n_bigW, samples = 0.0, 0, []
    for it in range(n_steps):
        # 3. 漂移 + 高斯随机行走，式 (16)
        xn = x + u(x) * tau + np.sqrt(tau) * rng.standard_normal(x.size)
        # 4. Metropolis–Hastings 接受/拒绝，式 (17)：使不含分支的漂移–扩散核以 Phi^2 为稳态分布
        logw = 2 * logPhi(xn) + log_G(x, xn) - 2 * logPhi(x) - log_G(xn, x)
        ok = np.log(rng.random(x.size)) < logw
        acc_tot += ok.mean()
        e_old = eps(x)
        x = np.where(ok, xn, x)
        # 5. 分支：W = exp{-[(eps(R)+eps(R'))/2 - E_c] tau}，复制 int(W + xi) 份，式 (18)
        e_mid = 0.5 * (e_old + eps(x))
        W = np.exp(-(e_mid - Ec) * tau)
        if W.max() > W_warn:                               # 异常大的分支因子：tau 过大或 Phi 太差
            n_bigW += 1
        M = (W + rng.random(x.size)).astype(int)
        # 6. 混合估计量与参考能量
        E_mix[it] = np.sum(W * e_mid) / np.sum(W)
        x = np.repeat(x, M)
        if x.size == 0:
            raise RuntimeError(f"第 {it} 步行走者全部消亡：减小 tau 或增大 N0")
        if x.size > 20 * N0:
            raise RuntimeError(f"第 {it} 步行走者数目失控（{x.size}）：减小 tau 或检查 kappa")
        Ec = E_mix[it] + kappa * np.log(N0 / x.size)
        E_c[it], N[it], x2[it] = Ec, x.size, np.mean(x**2)
        if it >= n_eq and it % 10 == 0:
            samples.append(x.copy())
    if n_bigW:
        print(f"  警告：{n_bigW} 步出现 W > {W_warn}")
    bl = max(1, int(round(block_time / tau)))
    prod = slice(n_eq, None)
    return dict(t=tau * np.arange(1, n_steps + 1), E_mix=E_mix, E_c=E_c, N=N, x2=x2, samples=np.concatenate(samples), n_eq=n_eq,
                E=E_mix[prod].mean(), dE=block_error(E_mix[prod], block_len=bl),
                Ec_mean=E_c[prod].mean(), dEc=block_error(E_c[prod], block_len=bl),
                x2_mix=x2[prod].mean(), dx2=block_error(x2[prod], block_len=bl),
                acc=acc_tot / n_steps, N_mean=N[prod].mean())


def combine(vals):
    """若干独立随机种子的结果：平均值与它的误差（由种子之间的离散估计，不依赖分块）"""
    vals = np.asarray(vals)
    return vals.mean(), vals.std(ddof=1) / np.sqrt(len(vals))


if __name__ == "__main__":
    a = 0.3
    print(f"VMC energy of trial function: {a/2 + 1/(8*a):.4f}   VMC <x^2> = 1/(4a) = {1/(4*a):.4f}")
    r = dmc()
    print(f"DMC (tau=0.01, N0=2000, seed=5): E_mix = {r['E']:.5f} +- {r['dE']:.5f}   "
          f"<E_c> = {r['Ec_mean']:.5f} +- {r['dEc']:.5f}   acc = {r['acc']:.5f}   <N> = {r['N_mean']:.0f}")
    x2v = 1 / (4 * a)
    print(f"  <x^2>_mix = {r['x2_mix']:.4f} +- {r['dx2']:.4f} (理论 1/(1+2a) = {1/(1+2*a):.4f})   "
          f"外推 2<x^2>_mix - <x^2>_VMC = {2*r['x2_mix'] - x2v:.4f}   纯估计 0.5")
    keep = slice(None, None, 20)
    np.savetxt("dmc_E.dat", np.c_[np.r_[0, r['t'][keep]], np.r_[a/2 + 1/(8*a), r['E_mix'][keep]],
                                  np.r_[a/2 + 1/(8*a), r['E_c'][keep]], np.r_[2000, r['N'][keep]]],
               fmt="%.5f", header="t Emix Ec N", comments="")
    # 分块曲线（混合估计量；行走者之间因复制而相关，所以对每步的种群平均再按时间分块）
    b, err = blocking_curve(r['E_mix'][r['n_eq']:], min_blocks=16)
    np.savetxt("dmc_binning.dat", np.c_[b * 0.01, err], fmt="%.6e", header="tb err", comments="")
    print("  分块：块长(时间) / 误差  " + "  ".join(f"{bb*0.01:g}:{e:.1e}" for bb, e in zip(b, err)))

    # 分布直方图：生产阶段每 10 步取一次的全部行走者
    h, edges = np.histogram(r['samples'], bins=60, range=(-3.5, 3.5), density=True)
    xc = 0.5 * (edges[1:] + edges[:-1])
    xf = np.linspace(-3.5, 3.5, 200)
    F = np.exp(-xf**2 / 2 - a * xf**2); F /= np.trapezoid(F, xf)
    P = np.exp(-2 * a * xf**2); P /= np.trapezoid(P, xf)
    np.savetxt("dmc_hist.dat", np.c_[xc, h], fmt="%.5f", header="x p", comments="")
    np.savetxt("dmc_curves.dat", np.c_[xf, F, P], fmt="%.5f", header="x F Phi2", comments="")

    # 时间步长检查：每个 tau 用 4 个随机种子
    print("时间步长（N0 = 2000，t = 60，4 个种子）：")
    tau_rows = []
    for tau in (0.2, 0.1, 0.05, 0.02, 0.01):
        res = [dmc(tau=tau, seed=100 + k) for k in range(4)]
        E, dE = combine([q['E'] for q in res])
        tau_rows.append((tau, E, dE, np.mean([q['acc'] for q in res])))
        print(f"  tau={tau:<5}  E = {E:.5f} +- {dE:.5f}   acc = {tau_rows[-1][3]:.5f}")
    T = np.array(tau_rows)
    wfit = 1 / T[:, 2] ** 2
    A = np.c_[np.ones(len(T)), T[:, 0]]
    cov = np.linalg.inv(A.T @ (A * wfit[:, None]))
    coef = cov @ A.T @ (wfit * T[:, 1])
    chi2 = np.sum(wfit * (T[:, 1] - A @ coef) ** 2)
    print(f"  线性外推 E(tau) = E0 + c tau：E0 = {coef[0]:.5f} +- {np.sqrt(cov[0,0]):.5f}，"
          f"c = {coef[1]:.4f} +- {np.sqrt(cov[1,1]):.4f}，chi2/dof = {chi2:.2f}/{len(T)-2}")
    np.savetxt("dmc_tau.dat", T, fmt="%.6f", header="tau E dE acc", comments="")

    # 种群大小检查：tau = 0.05，t = 200，8 个种子
    print("种群大小（tau = 0.05，t = 200，8 个种子）：")
    for N0 in (25, 50, 100, 400, 2000):
        res = [dmc(tau=0.05, N0=N0, t_total=200.0, seed=200 + k) for k in range(8)]
        E, dE = combine([q['E'] for q in res])
        Ec, dEc = combine([q['Ec_mean'] for q in res])
        print(f"  N0={N0:<5d} E_mix = {E:.5f} +- {dE:.5f}   <E_c> = {Ec:.5f} +- {dEc:.5f}")

    # 准确试探函数的极限：a = 1/2 时局域能量处处为 1/2
    q = dmc(a=0.5, seed=1)
    print(f"a = 1/2：E_mix = {q['E']:.6f} +- {q['dE']:.1e}，N 取值 {np.unique(q['N']).astype(int)}")
