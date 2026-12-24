"""第三类（Robin）边界条件的收敛实验：虚拟点法 vs 单边差商。

    u_t = u_xx,  0<x<1
    u_x(0,t) = alpha*u(0,t) + mu(t),   u_x(1,t) = beta*u(1,t) + nu(t)

取精确解 u = exp(-t) cos(x + 0.3)（它本身满足热方程），由它反算 mu(t), nu(t) 和初值，
这就是"制造解"（manufactured solution）方法。alpha = 1, beta = -1 为耗散型边界。
时间推进用向前差分格式 (16)，固定 lambda = tau/h^2 = 0.4。
"""
import numpy as np

ALPHA, BETA, PHI = 1.0, -1.0, 0.3


def exact(x, t):
    return np.exp(-t) * np.cos(x + PHI)


def mu(t):    # u_x(0) - alpha*u(0)
    return np.exp(-t) * (-np.sin(PHI) - ALPHA * np.cos(PHI))


def nu(t):    # u_x(1) - beta*u(1)
    return np.exp(-t) * (-np.sin(1 + PHI) - BETA * np.cos(1 + PHI))


def solve(J, method, lam=0.4, T=0.5):
    h = 1.0 / J
    tau = lam * h**2
    nsteps = int(round(T / tau))
    x = np.linspace(0.0, 1.0, J + 1)
    u = exact(x, 0.0)
    for n in range(nsteps):
        t = n * tau
        new = u.copy()
        new[1:-1] = u[1:-1] + lam * (u[2:] - 2 * u[1:-1] + u[:-2])
        if method == "ghost":      # 做法二：中心差商 + 虚拟点（正文中的边界公式）
            new[0] = (1 - 2 * lam * (1 + ALPHA * h)) * u[0] + 2 * lam * u[1] - 2 * lam * h * mu(t)
            new[-1] = (1 - 2 * lam * (1 - BETA * h)) * u[-1] + 2 * lam * u[-2] + 2 * lam * h * nu(t)
        else:                      # 做法一：单边差商，在新时间层上直接解出边界值
            new[0] = (new[1] - h * mu(t + tau)) / (1 + ALPHA * h)
            new[-1] = (new[-2] + h * nu(t + tau)) / (1 - BETA * h)
        u = new
    return np.abs(u - exact(x, nsteps * tau)).max()


def boundary_truncation(h, t=0.2, lam=0.4):
    """把精确解代入左边界的更新公式，得到边界方程的局部截断误差。"""
    tau = lam * h**2
    u0, u1 = exact(0.0, t), exact(h, t)
    lhs = (exact(0.0, t + tau) - u0) / tau
    rhs = (2 * u1 - 2 * u0 - 2 * h * (ALPHA * u0 + mu(t))) / h**2
    return abs(lhs - rhs)


if __name__ == "__main__":
    print("   J     虚拟点法误差   阶     单边差商误差   阶     边界截断误差   阶")
    prev = None
    for J in [10, 20, 40, 80, 160]:
        e_g, e_o, tr = solve(J, "ghost"), solve(J, "one_sided"), boundary_truncation(1.0 / J)
        if prev is None:
            print(f"{J:4d}   {e_g:12.3e}          {e_o:12.3e}          {tr:12.3e}")
        else:
            p = [np.log2(a / b) for a, b in zip(prev, (e_g, e_o, tr))]
            print(f"{J:4d}   {e_g:12.3e}  {p[0]:4.2f}    {e_o:12.3e}  {p[1]:4.2f}    {tr:12.3e}  {p[2]:4.2f}")
        prev = (e_g, e_o, tr)
