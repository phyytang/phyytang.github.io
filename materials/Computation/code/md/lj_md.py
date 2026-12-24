"""三维 Lennard-Jones 液体的分子动力学模拟（约化单位：sigma = epsilon = m = k_B = 1）。

- 初始位置：面心立方（fcc）晶格；初始速度：高斯分布，再去掉质心速度（总动量为零）
- 周期性边界条件 + 最小像力约定；截断半径 r_c = 2.5，势能平移使 V(r_c) = 0
  （平移只让势能在 r_c 处连续，力在 r_c 处仍有一个小的跳跃）
- 积分：速度 Verlet，时间步长 dt = 0.005（时间单位 sqrt(m sigma^2 / epsilon)）
- 平衡阶段：每 rescale_every 步做一次确定性速度标度，把瞬时温度拉回 T0；
  这只是把体系带到目标温度附近的平衡手段，不产生正则系综
- 生产阶段：关闭标度，做微正则（NVE）模拟；平均温度由此时的总能量决定
- 温度定义：T = 2K / (3N - 3)，扣除总动量的 3 个自由度（与正文式 (8)、(9) 一致）
- 测量：动能、势能、总能量、温度（每 every 步记录一次）、径向分布函数 g(r)、
  速度分布、均方位移（用不折回盒内的“展开坐标”计算）
"""
import sys
import numpy as np

RC = 2.5
VSHIFT = 4 * (RC**-12 - RC**-6)


def fcc_lattice(ncell, L):
    a = L / ncell
    base = np.array([[0, 0, 0], [0.5, 0.5, 0], [0.5, 0, 0.5], [0, 0.5, 0.5]])
    cells = np.array([[i, j, k] for i in range(ncell) for j in range(ncell) for k in range(ncell)])
    return ((cells[:, None, :] + base[None, :, :]).reshape(-1, 3)) * a


def forces(r, L):
    d = r[:, None, :] - r[None, :, :]
    d -= L * np.round(d / L)                       # 最小像力约定
    r2 = (d**2).sum(-1)
    np.fill_diagonal(r2, np.inf)
    mask = r2 < RC**2
    inv2 = np.where(mask, 1.0 / r2, 0.0)
    inv6 = inv2**3
    fmag = 24 * inv2 * inv6 * (2 * inv6 - 1)      # 带符号的 F(r)/r，F = -dV/dr；吸引区为负
    F = (fmag[:, :, None] * d).sum(1)
    U = 0.5 * np.sum(np.where(mask, 4 * inv6 * (inv6 - 1) - VSHIFT, 0.0))
    return F, U


def gr_hist(r, L, nbins=100, rmax=None):
    rmax = rmax or L / 2
    d = r[:, None, :] - r[None, :, :]
    d -= L * np.round(d / L)
    dist = np.sqrt((d**2).sum(-1))[np.triu_indices(len(r), 1)]
    h, edges = np.histogram(dist, bins=nbins, range=(0, rmax))
    return h, edges


def run(N_cell=3, rho=0.8442, T0=0.722, dt=0.005, n_equil=1000, n_prod=3000,
        rescale_every=10, every=1, sample_every=20, seed=1):
    """返回 dict：log 每行为 (step, t, K/N, U/N, E/N, T)，其中 step 是已完成的步数，
    t = step*dt 是记录时刻；另含 g(r)、生产阶段速度样本、均方位移等。"""
    rng = np.random.default_rng(seed)              # 每次调用独立的随机数生成器
    N = 4 * N_cell**3
    L = (N / rho) ** (1 / 3)
    if RC >= L / 2:
        raise ValueError(f"截断半径 r_c = {RC} 必须小于 L/2 = {L/2:.3f}（最小像力约定）")
    nf = 3 * N - 3                                 # 自由度：扣除总动量的 3 个
    r = fcc_lattice(N_cell, L)
    v = rng.normal(0, np.sqrt(T0), (N, 3))
    v -= v.mean(0)                                 # 总动量为零
    F, U = forces(r, L)
    K = 0.5 * (v**2).sum()
    log = [(0, 0.0, K / N, U / N, (K + U) / N, 2 * K / nf)]
    hist, edges, nsamp, vel = None, None, 0, []
    r_unw = r.copy()                               # 展开坐标：不折回盒内，用于均方位移
    r_ref, msd = None, []
    for step in range(n_equil + n_prod):
        # ---- 速度 Verlet ----
        v += 0.5 * dt * F
        r += dt * v
        r_unw += dt * v
        r %= L                                     # 周期性边界：粒子移出盒子后从对面进入
        F, U = forces(r, L)
        v += 0.5 * dt * F
        n = step + 1                               # 已完成的步数，当前时刻 t = n*dt
        K = 0.5 * (v**2).sum()
        T = 2 * K / nf
        if n <= n_equil and n % rescale_every == 0:   # 平衡阶段：确定性速度标度，式 (9)
            v *= np.sqrt(T0 / T)
            K = 0.5 * (v**2).sum(); T = 2 * K / nf
        if n % every == 0:
            log.append((n, n * dt, K / N, U / N, (K + U) / N, T))
        if n == n_equil:
            r_ref = r_unw.copy()
        if n > n_equil and (n - n_equil) % sample_every == 0:
            h, edges = gr_hist(r, L)
            hist = h if hist is None else hist + h
            nsamp += 1                             # 实际采样次数
            vel.append(v.copy())
            msd.append(((n - n_equil) * dt, ((r_unw - r_ref)**2).sum(1).mean()))
    centers = 0.5 * (edges[1:] + edges[:-1]); dr = edges[1] - edges[0]
    ideal = 4 * np.pi * centers**2 * dr * rho * (N - 1) / 2
    g = hist / nsamp / ideal
    return dict(log=np.array(log), r=centers, g=g, vel=np.concatenate(vel), msd=np.array(msd),
                N=N, L=L, nsamp=nsamp, n_equil=n_equil, dt=dt, seed=seed)


def block_error(x, nblocks=10):
    """块平均法估计时间序列均值的标准误差（考虑时间相关性）。"""
    m = len(x) // nblocks
    b = x[:m * nblocks].reshape(nblocks, m).mean(1)
    return b.std(ddof=1) / np.sqrt(nblocks)


if __name__ == "__main__":
    res = run()
    log, N, L = res["log"], res["N"], res["L"]
    np.savetxt("md_energy.dat", log, fmt="%.6f", header="step t K U E T", comments="")
    np.savetxt("md_gr.dat", np.c_[res["r"], res["g"]], fmt="%.6f", header="r g", comments="")
    np.savetxt("md_msd.dat", res["msd"], fmt="%.6f", header="t msd", comments="")
    prod = log[log[:, 0] > res["n_equil"]]
    T, Uc, E = prod[:, 5], prod[:, 3], prod[:, 4]
    print(f"python {sys.version.split()[0]}, numpy {np.__version__}, seed = {res['seed']}")
    print(f"N = {N}, L = {L:.3f}, g(r) samples = {res['nsamp']}")
    print(f"NVE stage: <T> = {T.mean():.4f}  (std of instantaneous T = {T.std():.4f}, "
          f"block error of <T> = {block_error(T):.4f})")
    print(f"           <U>/N = {Uc.mean():.4f} +- {block_error(Uc):.4f},  "
          f"E/N drift = {E[-1]-E[0]:+.2e},  std(E/N) = {E.std():.2e}")
    for i, part in enumerate(np.array_split(prod, 3)):
        print(f"  segment {i+1}: <T> = {part[:,5].mean():.4f}, <U>/N = {part[:,3].mean():.4f}")
    vx = res["vel"][:, 0]
    h, e = np.histogram(vx, bins=40, range=(-4, 4), density=True)
    c = 0.5 * (e[1:] + e[:-1]); Tm = T.mean()
    mb = np.exp(-c**2 / (2 * Tm)) / np.sqrt(2 * np.pi * Tm)
    np.savetxt("md_vx.dat", np.c_[c, h, mb], fmt="%.6f", header="vx hist mb", comments="")
    print("g(r) first peak at r =", res["r"][np.argmax(res["g"])], " height", res["g"].max())
