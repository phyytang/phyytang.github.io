"""一维 Poisson 方程的 Galerkin 有限元解（线性"帽子"基函数）及收敛性测试。

    phi'' = -rho/eps0,  phi(0) = phi(1) = 0
    rho = eps0 * pi^2 * sin(pi x)   =>   精确解 phi = sin(pi x)

刚度矩阵 A_ij = int u_i' u_j' dx = (1/h) tridiag(-1, 2, -1)
载荷向量 b_i = int (rho/eps0) u_i dx = (2 sin(pi x_i) - sin(pi x_{i-1}) - sin(pi x_{i+1}))/h（解析积分）
"""
import numpy as np


def solve(n):
    h = 1.0 / (n + 1)
    x = h * np.arange(1, n + 1)                  # 内节点
    xm, xp = x - h, x + h
    A = (2 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1)) / h
    # b_i = int pi^2 sin(pi x) u_i dx = int (sin pi x)' u_i' dx（分部积分，精确）
    # 非等距网格应为 (sin(pi x_i) - sin(pi x_{i-1}))/h_i + (sin(pi x_i) - sin(pi x_{i+1}))/h_{i+1}
    b = (2 * np.sin(np.pi * x) - np.sin(np.pi * xm) - np.sin(np.pi * xp)) / h
    a = np.linalg.solve(A, b)                    # 节点值 phi(x_i) = a_i
    return np.r_[0.0, x, 1.0], np.r_[0.0, a, 0.0]


def errors(xn, an, nq=20):
    """节点误差、L2 误差、H1 半范数误差（每个单元上用 nq 点 Gauss 积分）。"""
    g, w = np.polynomial.legendre.leggauss(nq)
    e_node = np.abs(an - np.sin(np.pi * xn)).max()
    l2 = h1 = 0.0
    for k in range(len(xn) - 1):
        x0, x1 = xn[k], xn[k + 1]
        h = x1 - x0
        xq = 0.5 * (x0 + x1) + 0.5 * h * g
        uh = an[k] + (an[k + 1] - an[k]) * (xq - x0) / h   # 单元内线性插值
        duh = (an[k + 1] - an[k]) / h
        l2 += 0.5 * h * np.sum(w * (uh - np.sin(np.pi * xq)) ** 2)
        h1 += 0.5 * h * np.sum(w * (duh - np.pi * np.cos(np.pi * xq)) ** 2)
    return e_node, np.sqrt(l2), np.sqrt(h1)


if __name__ == "__main__":
    xn, an = solve(99)
    np.savetxt("poisson_fem.dat", np.c_[xn, an], fmt="%.6f", header="x phi", comments="")
    print("  n      h        node err     L2 err      H1 err")
    rows = []
    for n in [4, 9, 19, 39, 79, 159]:
        xn, an = solve(n)
        e = errors(xn, an)
        rows.append((1 / (n + 1), *e))
        print(f"{n:4d}  {1/(n+1):.5f}  {e[0]:.2e}   {e[1]:.3e}   {e[2]:.3e}")
    np.savetxt("fem_convergence.dat", np.array(rows), fmt="%.6e", header="h node l2 h1", comments="")
