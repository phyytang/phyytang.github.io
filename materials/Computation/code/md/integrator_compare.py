"""高偏心率开普勒轨道上比较三种积分方法：显式 Euler、速度 Verlet、四阶 Runge-Kutta。

    d^2 r/dt^2 = -k r / |r|^3,  k = 4 pi^2

单位：长度以轨道半长轴 a 为单位，时间以轨道周期 P 为单位，由开普勒第三定律
GM = 4 pi^2 a^3 / P^2 得 k = 4 pi^2。初始条件取讲义中的值（远日点出发），
对应 a = 1、偏心率 e ≈ 0.9668、周期 P = 1，与哈雷彗星轨道的形状相同
（哈雷彗星 a ≈ 17.9 AU、P ≈ 76 年）。

除能量误差外，还与精确开普勒解（解开普勒方程）比较位置误差。
"""
import numpy as np

k = 4 * np.pi**2
r0 = np.array([1.966843, 0.0]); v0 = np.array([0.0, 0.815795])


def acc(r):
    return -k * r / np.linalg.norm(r)**3


def energy(r, v):
    return 0.5 * v @ v - k / np.linalg.norm(r)


# ---- 精确开普勒解 ----
E0 = energy(r0, v0)
a = -k / (2 * E0)                                  # 半长轴
ecc = np.linalg.norm(r0) / a - 1                   # 从远日点出发：r0 = a(1+e)
b = a * np.sqrt(1 - ecc**2)
P = 2 * np.pi * np.sqrt(a**3 / k)                  # 周期


def kepler_exact(t):
    """t 时刻的精确位置。t = 0 在远日点（偏近点角 E = pi），近日点在 -x 方向。"""
    M = np.pi + 2 * np.pi * t / P                  # 平近点角
    E = M.copy()
    for _ in range(50):                            # 牛顿迭代解 E - e sin E = M
        E -= (E - ecc * np.sin(E) - M) / (1 - ecc * np.cos(E))
    return np.c_[-a * (np.cos(E) - ecc), -b * np.sin(E)]


def euler(h, n):
    r, v = r0.copy(), v0.copy(); out = []
    for _ in range(n):
        r, v = r + h * v, v + h * acc(r)
        out.append((*r, energy(r, v)))
    return np.array(out)


def verlet(h, n):
    r, v = r0.copy(), v0.copy(); a_ = acc(r); out = []
    for _ in range(n):
        r = r + h * v + 0.5 * h * h * a_
        a_new = acc(r)
        v = v + 0.5 * h * (a_ + a_new)
        a_ = a_new
        out.append((*r, energy(r, v)))
    return np.array(out)


def rk4(h, n):
    y = np.r_[r0, v0]; out = []
    f = lambda y: np.r_[y[2:], acc(y[:2])]
    for _ in range(n):
        k1 = f(y); k2 = f(y + 0.5*h*k1); k3 = f(y + 0.5*h*k2); k4 = f(y + h*k3)
        y = y + h * (k1 + 2*k2 + 2*k3 + k4) / 6
        out.append((*y[:2], energy(y[:2], y[2:])))
    return np.array(out)


if __name__ == "__main__":
    print(f"a = {a:.6f}, e = {ecc:.6f}, P = {P:.6f}")
    h, n = 1e-4, 50000                              # t = 5，即 5 个轨道周期
    res = {name: f(h, n) for name, f in [("euler", euler), ("verlet", verlet), ("rk4", rk4)]}
    t = h * np.arange(1, n + 1)
    exact = kepler_exact(t)
    for name, d in res.items():
        dE = np.abs(d[:, 2] / E0 - 1)
        dr = np.linalg.norm(d[:, :2] - exact, axis=1)
        print(f"{name:7s} max |dE/E0| = {dE.max():.2e}   final |dE/E0| = {dE[-1]:.2e}   "
              f"final |r - r_exact| = {dr[-1]:.2e}   max |r - r_exact| = {dr.max():.2e}")
    sel = slice(0, n, 50)
    np.savetxt("integrator_energy.dat",
               np.column_stack([t[sel]] + [np.abs(res[k_][sel, 2] / E0 - 1) + 1e-16 for k_ in ("euler", "verlet", "rk4")]),
               fmt="%.6e", header="t euler verlet rk4", comments="")
    np.savetxt("integrator_poserr.dat",
               np.column_stack([t[sel]] + [np.linalg.norm(res[k_][sel, :2] - exact[sel], axis=1) + 1e-16
                                         for k_ in ("euler", "verlet", "rk4")]),
               fmt="%.6e", header="t euler verlet rk4", comments="")
    np.savetxt("orbit_euler.dat", res["euler"][::20, :2], fmt="%.5f", header="x y", comments="")
    np.savetxt("orbit_verlet.dat", res["verlet"][::20, :2], fmt="%.5f", header="x y", comments="")
