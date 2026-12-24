"""向前差分格式 (FTCS) 解热方程的稳定性演示：lambda = tau/h^2 略小于 / 略大于 1/2。

初值取"帽子"函数（含高频分量），lambda > 1/2 时最高频分量 G = 1 - 4 lambda < -1，
每步变号并放大，表现为锯齿状振荡。
"""
import numpy as np


def ftcs(lam, J=20, t_end=0.1):
    h = 1.0 / J
    tau = lam * h**2
    x = np.linspace(0, 1, J + 1)
    u = 1 - np.abs(2 * x - 1)
    for _ in range(int(round(t_end / tau))):
        u[1:-1] = u[1:-1] + lam * (u[2:] - 2 * u[1:-1] + u[:-2])
    return x, u


def exact(x, t, terms=200):
    s = np.zeros_like(x)
    for k in range(1, 2 * terms, 2):          # 帽子函数的正弦级数（只有奇数项）
        s += 8 / (k * np.pi) ** 2 * (-1) ** ((k - 1) // 2) * np.exp(-(k * np.pi) ** 2 * t) * np.sin(k * np.pi * x)
    return s


if __name__ == "__main__":
    x, u1 = ftcs(0.48)
    _, u2 = ftcs(0.52)   # t_end / tau 取整后步数略有不同，时间仍为 0.1
    xf = np.linspace(0, 1, 201)
    np.savetxt("heat_ftcs_lam048_052.dat", np.c_[x, u1, u2], fmt="%.6f", header="x lam048 lam052", comments="")
    np.savetxt("heat_exact_t01.dat", np.c_[xf, exact(xf, 0.1)], fmt="%.6f", header="x exact", comments="")
    print("lambda=0.48 max|u| =", np.abs(u1).max(), "  lambda=0.52 max|u| =", np.abs(u2).max())
