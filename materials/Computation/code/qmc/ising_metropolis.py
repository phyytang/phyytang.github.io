"""二维 Ising 模型的 Monte Carlo 模拟（J = k_B = 1，B = 0，周期性边界）。

    H = -J sum_<ij> s_i s_j
单自旋更新只需局域场 h_i = J * (四个近邻之和)：翻转的能量差 dE = 2 s_i h_i。

棋盘格（checkerboard）更新：同色格点互不相邻，可以同时更新——前提是周期格子的边长 L 为偶数，
否则同色格点会跨过边界相邻。

三种单自旋规则（参数 method）：
  "heatbath"   热浴：直接按条件分布取 s_i = +1 的概率 1/(1 + exp(-2 h_i / T))。默认。
  "metropolis" 每个格点以概率 1/2 尝试翻转，再以 min(1, exp(-dE/T)) 接受。
  "naive"      每个格点都尝试，dE <= 0 总是接受（修改前的写法）。它不是遍历的：
               条纹态 s_ij = (-1)^j 的每个局域场都为零，一次 sweep 后全部自旋反号、下一次又回到原态，
               链被永远困在两个构型之间。见 ergodicity_test()。
前两种规则在任何构型下翻转与不翻转的概率都大于零，链不可约且非周期。

关于平衡条件：单个子格的更新对 Boltzmann 分布满足细致平衡；“先黑后白”的固定顺序组成的完整 sweep
保持 Boltzmann 分布不变（整体平衡），但一般不满足细致平衡。

与精确解比较：T < Tc 时 |m| = (1 - sinh(2/T)^-4)^(1/8)（Onsager 宣布，杨振宁 1952 年推导），
Tc = 2/ln(1+sqrt 2) ≈ 2.269。
"""
import numpy as np
from blocking import block_error, blocking_curve, tau_int

Tc = 2 / np.log(1 + np.sqrt(2))
_masks = {}


def checkerboard(L):
    if L % 2:
        raise ValueError("棋盘格并行更新要求周期格子的边长 L 为偶数")
    if L not in _masks:
        ii, jj = np.indices((L, L))
        _masks[L] = [(ii + jj) % 2 == p for p in (0, 1)]
    return _masks[L]


def local_field(s):
    return np.roll(s, 1, 0) + np.roll(s, -1, 0) + np.roll(s, 1, 1) + np.roll(s, -1, 1)


def sweep(s, T, rng, method="heatbath"):
    for mask in checkerboard(s.shape[0]):
        h = local_field(s)
        if method == "heatbath":
            new = np.where(rng.random(s.shape) < 1 / (1 + np.exp(-2 * h / T)), 1, -1)
            s[mask] = new[mask]
        elif method == "metropolis":
            dE = 2 * s * h
            flip = (rng.random(s.shape) < 0.5) & (rng.random(s.shape) < np.exp(-dE / T))
            s[mask & flip] *= -1
        elif method == "naive":
            dE = 2 * s * h
            flip = (dE <= 0) | (rng.random(s.shape) < np.exp(-dE / T))
            s[mask & flip] *= -1
        else:
            raise ValueError(method)
    return s


def energy(s):
    """每个自旋的能量 e = -(1/N) sum_<ij> s_i s_j"""
    return -(s * (np.roll(s, 1, 0) + np.roll(s, 1, 1))).mean()


def simulate(L, T, rng, n_eq=2000, n_meas=2**15, s=None, method="heatbath"):
    """返回各次测量的时间序列：m（带符号）、e"""
    s = np.ones((L, L), dtype=int) if s is None else s
    for _ in range(n_eq):
        sweep(s, T, rng, method)
    m, e = np.empty(n_meas), np.empty(n_meas)
    for k in range(n_meas):
        sweep(s, T, rng, method)
        m[k], e[k] = s.mean(), energy(s)
    return m, e, s


def onsager(T):
    T = np.asarray(T, dtype=float)
    return np.where(T < Tc, np.clip(1 - np.sinh(2 / T) ** -4, 0, None) ** 0.125, 0.0)


def ergodicity_test(L=32, Ts=(1.5, Tc, 3.5), n_sweeps=400, seed=7):
    """从两种“局域场处处为零”的构型出发：竖条纹 (-1)^j 和对角条纹 (-1)^floor((i+j)/2)（要求 L 是 4 的倍数）。
    naive 规则下链每两步精确回到初态；热浴规则下能量很快弛豫到平衡值附近。"""
    rng = np.random.default_rng(seed)
    i, j = np.indices((L, L))
    starts = {"stripe": (-1) ** j, "diagonal": (-1) ** (((i + j) // 2) % 2)}
    for name, s0 in starts.items():
        assert np.all(local_field(s0) == 0)
        for T in Ts:
            for method in ("naive", "heatbath"):
                s, back = s0.copy(), 0
                for k in range(n_sweeps):
                    sweep(s, T, rng, method)
                    if k % 2 == 1 and np.array_equal(s, s0):
                        back += 1
                print(f"  {name:8s} T={T:.3f} {method:9s}: 回到初态 {back:3d}/{n_sweeps // 2} 次，"
                      f"{n_sweeps} 步后 e = {energy(s):+.3f}")


if __name__ == "__main__":
    print("遍历性检查（每两步检查一次是否精确回到初态）：")
    ergodicity_test()

    rng = np.random.default_rng(2)
    L, N = 32, 32 * 32
    Ts = np.round(np.arange(1.5, 3.51, 0.1), 3)
    BLOCK = 1024                                   # 分块长度（sweep）：T ≈ 2.3 时 tau_int ≈ 140，见下面的分块曲线
    rows = []
    s = None
    for T in Ts:                                   # 从低温到高温，上一温度的末态作为初值
        m, e, s = simulate(L, T, rng, s=s)
        am = np.abs(m)
        m2 = np.mean(m**2)
        chi_abs = N * (m2 - am.mean() ** 2) / T     # 有限尺寸涨落指标 chi_|m|
        chi_0 = N * m2 / T                          # 零场线性响应 N(<m^2> - <m>^2)/T，取 <m> = 0（对称性）
        flips = np.count_nonzero(np.diff(np.sign(m)) != 0)
        rows.append((T, am.mean(), block_error(am, block_len=BLOCK), e.mean(), block_error(e, block_len=BLOCK),
                     chi_abs, chi_0, m.mean(), float(onsager(T))))
        print(f"T={T:.2f}  |m|={am.mean():.4f} +- {rows[-1][2]:.4f}  <m>={m.mean():+.4f}  e={e.mean():.4f}"
              f"  chi_|m|={chi_abs:7.3f}  N<m^2>/T={chi_0:8.2f}  m 变号 {flips:5d} 次  Onsager={rows[-1][-1]:.4f}")
    np.savetxt("ising_m.dat", np.array(rows), fmt="%.6f",
               header="T m dm e de chiabs chi0 msigned exact", comments="")

    # Onsager 曲线：在 Tc 附近按 (Tc - T) ∝ x^8 加密，使 m ∝ (Tc - T)^{1/8} 连续地降到零
    x = np.linspace(1, 0, 120)
    Tf = np.r_[np.linspace(1.5, 2.15, 60), Tc - (Tc - 2.15) * x[1:] ** 8]
    np.savetxt("ising_onsager.dat", np.c_[np.r_[Tf, 3.5], np.r_[onsager(Tf), 0]], fmt="%.8f",
               header="T m", comments="")

    # 分块曲线：误差估计随块长的变化（远离与靠近 Tc）
    curves = []
    for T in (2.0, 2.3):
        m, e, _ = simulate(L, T, rng, n_eq=4000, n_meas=2**18)
        b, err = blocking_curve(np.abs(m), min_blocks=32)
        curves.append(err)
        print(f"分块：T={T}  naive 误差 {err[0]:.2e}  块长 {BLOCK} 时 {err[list(b).index(BLOCK)]:.2e}  "
              f"最大块长 {b[-1]} 时 {err[-1]:.2e}  tau_int ≈ {tau_int(np.abs(m), 32):.0f} sweep")
    np.savetxt("ising_binning.dat", np.c_[b, curves[0], curves[1]], fmt="%.6e", header="b err20 err23", comments="")

    # 三个温度下的构型快照（L = 64），并给出最近邻关联 <s_i s_j> = -e/2
    for T, tag in [(1.8, "low"), (2.27, "crit"), (3.0, "high")]:
        s0 = rng.choice([-1, 1], size=(64, 64))
        _, e, snap = simulate(64, T, rng, n_eq=2000, n_meas=500, s=s0)
        print(f"快照 T={T}: 最近邻关联 <s_i s_j> = {-e.mean() / 2:.3f}")
        ii, jj = np.indices(snap.shape)
        np.savetxt(f"ising_snap_{tag}.dat", np.c_[jj.ravel(), ii.ravel(), snap.ravel()], fmt="%d",
                   header="x y s", comments="")
