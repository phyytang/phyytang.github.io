"""一阶对流方程 u_t + a u_x = 0 的几种显式格式对比（周期边界）。

比较：迎风、Lax-Friedrichs、Lax-Wendroff，以及不稳定的"前差（顺风）"格式。
CFL 数 r = a*tau/h；初值为方波，便于观察数值耗散（抹平）与色散（振荡）。
"""
import numpy as np


def step(u, r, scheme):
    up = np.roll(u, -1)   # u_{j+1}
    um = np.roll(u, 1)    # u_{j-1}
    if scheme == "upwind":            # a > 0：后差
        return u - r * (u - um)
    if scheme == "downwind":          # a > 0 却用前差：不稳定
        return u - r * (up - u)
    if scheme == "lax_friedrichs":
        return 0.5 * (up + um) - 0.5 * r * (up - um)
    if scheme == "lax_wendroff":
        return u - 0.5 * r * (up - um) + 0.5 * r**2 * (up - 2 * u + um)
    raise ValueError(scheme)


def run(scheme, r=0.8, J=200, t_end=0.5, a=1.0):
    h = 1.0 / J
    x = np.arange(J) * h
    u0 = np.where((x > 0.1) & (x < 0.3), 1.0, 0.0)
    tau = r * h / a
    nsteps = int(round(t_end / tau))
    u = u0.copy()
    for _ in range(nsteps):
        u = step(u, r, scheme)
    exact = np.where(((x - a * nsteps * tau) % 1 > 0.1) & ((x - a * nsteps * tau) % 1 < 0.3), 1.0, 0.0)
    return x, u, exact


if __name__ == "__main__":
    cols = []
    for s in ["upwind", "lax_friedrichs", "lax_wendroff"]:
        x, u, ex = run(s)
        cols.append(u)
        print(f"{s:15s} max|u| = {np.abs(u).max():.3f}   L1 error = {np.abs(u - ex).mean():.4f}")
    np.savetxt("advection_r0.8.dat", np.c_[x, ex, *cols], fmt="%.6f",
               header="x exact upwind lf lw", comments="")
    # a > 0 却用前差（顺风）格式
    x, u, _ = run("downwind", t_end=0.05)
    print(f"{'downwind':15s} max|u| = {np.abs(u).max():.3e}  (t = 0.05 时已经发散)")
    # CFL > 1 的迎风格式
    x, u, ex = run("upwind", r=1.2, t_end=0.1)
    print(f"upwind r=1.2    max|u| = {np.abs(u).max():.3e}  (违反 CFL，发散)")
