"""加权隐式格式求解一维热方程，复现讲义中 u(0.4, 0.4) 的数值表。

    u_t = u_xx,  0<x<1,  u(x,0)=sin(pi x),  u(0,t)=u(1,t)=0
    解析解  u = exp(-pi^2 t) sin(pi x)

格式（theta=0 向前差分，theta=1 向后差分，theta=1/2 Crank-Nicolson）：
    (u^{n+1}-u^n)/tau = [theta*delta^2 u^{n+1} + (1-theta)*delta^2 u^n] / h^2
"""
import numpy as np


def solve(lam, theta, J=10, t_end=0.4):
    h = 1.0 / J
    tau = lam * h**2
    nsteps = int(round(t_end / tau))
    x = np.linspace(0.0, 1.0, J + 1)
    u = np.sin(np.pi * x)

    m = J - 1                                  # 内点个数
    # 二阶差分矩阵 D = tridiag(1, -2, 1)
    D = np.diag(-2.0 * np.ones(m)) + np.diag(np.ones(m - 1), 1) + np.diag(np.ones(m - 1), -1)
    I = np.eye(m)
    A = I - theta * lam * D                    # 新时间层（隐式部分）
    B = I + (1 - theta) * lam * D              # 旧时间层（显式部分）
    for _ in range(nsteps):
        u[1:-1] = np.linalg.solve(A, B @ u[1:-1])
    return x, u


if __name__ == "__main__":
    exact = np.exp(-np.pi**2 * 0.4) * np.sin(0.4 * np.pi)
    print(f"{'lambda':>7} {'theta=0':>14} {'theta=1':>12} {'theta=1/2':>12} {'exact':>11}")
    for lam in [0.25, 0.5, 1.0, 2.0, 4.0, 8.0]:
        row = []
        for theta in [0.0, 1.0, 0.5]:
            x, u = solve(lam, theta)
            row.append(u[4])                   # x = 0.4
        print(f"{lam:7.2f} {row[0]:14.7g} {row[1]:12.7f} {row[2]:12.7f} {exact:11.7f}")
