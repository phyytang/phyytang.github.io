"""波动方程显式三层格式 (15)：一阶启动与二阶启动的收敛阶对比。

    u_tt = a^2 u_xx,  0<x<1,  u(0,t)=u(1,t)=0
    精确解 u = sin(pi x) [cos(pi a t) + sin(pi a t)]，即 f = sin(pi x), g = pi a sin(pi x)
固定 r = a*tau/h = 0.5，计算到 T = 0.5。
"""
import numpy as np


def solve(J, start, a=1.0, r=0.5, T=0.5):
    h = 1.0 / J
    tau = r * h / a
    nsteps = int(round(T / tau))
    x = np.linspace(0.0, 1.0, J + 1)
    f = np.sin(np.pi * x)
    g = np.pi * a * np.sin(np.pi * x)
    u_old = f.copy()
    u = np.zeros_like(f)
    if start == "first":      # (u^1 - u^0)/tau = g ：一阶
        u[1:-1] = f[1:-1] + tau * g[1:-1]
    else:                     # 二阶启动：u^1 = f + tau g + r^2/2 * delta_x^2 f
        u[1:-1] = f[1:-1] + tau * g[1:-1] + 0.5 * r**2 * (f[2:] - 2 * f[1:-1] + f[:-2])
    for _ in range(nsteps - 1):
        u_new = np.zeros_like(u)
        u_new[1:-1] = 2 * u[1:-1] - u_old[1:-1] + r**2 * (u[2:] - 2 * u[1:-1] + u[:-2])
        u_old, u = u, u_new
    t = nsteps * tau
    ex = np.sin(np.pi * x) * (np.cos(np.pi * a * t) + np.sin(np.pi * a * t))
    return np.abs(u - ex).max()


if __name__ == "__main__":
    print("   J     一阶启动误差   阶     二阶启动误差   阶")
    prev = None
    for J in [20, 40, 80, 160, 320]:
        e1, e2 = solve(J, "first"), solve(J, "second")
        if prev is None:
            print(f"{J:4d}   {e1:12.3e}          {e2:12.3e}")
        else:
            print(f"{J:4d}   {e1:12.3e}  {np.log2(prev[0]/e1):4.2f}    {e2:12.3e}  {np.log2(prev[1]/e2):4.2f}")
        prev = (e1, e2)
