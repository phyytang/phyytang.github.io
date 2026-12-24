"""二维线性三角形单元：单位圆盘上的 Poisson 方程。

    -lap u = 1  (r < 1),   u = 0  (r = 1)        精确解 u = (1 - r^2)/4

步骤：生成节点 -> Delaunay 三角剖分 -> 逐个单元计算单元刚度矩阵并组装（稀疏）
      -> 施加边界条件 -> 求解 -> 计算节点最大误差、L2 误差、H1 半范数误差及实测收敛阶。

L2、H1 误差在多边形区域上用 6 点 Gauss 求积计算（不含多边形与圆之间的区域）。
"""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay


def disk_mesh(nr):
    """同心圆上布点：第 k 圈半径 k/nr，放 6k 个点；中心一个点。"""
    pts = [(0.0, 0.0)]
    for k in range(1, nr + 1):
        r = k / nr
        th = 2 * np.pi * np.arange(6 * k) / (6 * k)
        pts += list(zip(r * np.cos(th), r * np.sin(th)))
    pts = np.array(pts)
    tri = Delaunay(pts).simplices
    boundary = np.where(np.isclose(np.hypot(pts[:, 0], pts[:, 1]), 1.0))[0]
    return pts, tri, boundary


def element_coeffs(xy):
    """线性三角形单元：N_i = (alpha_i + b_i x + c_i y) / Delta，Delta 带符号（= ±2A）。"""
    x, y = xy[:, 0], xy[:, 1]
    b = np.array([y[1] - y[2], y[2] - y[0], y[0] - y[1]])
    c = np.array([x[2] - x[1], x[0] - x[2], x[1] - x[0]])
    Delta = b[0] * c[1] - b[1] * c[0]
    return b, c, Delta


def element_matrices(xy):
    b, c, Delta = element_coeffs(xy)
    area = 0.5 * abs(Delta)
    Ke = (np.outer(b, b) + np.outer(c, c)) / (4 * area)   # int grad N_i . grad N_j，与顶点顺序无关
    fe = np.full(3, area / 3)                              # int f N_i，f = 1
    return Ke, fe


def solve(nr):
    pts, tri, bnd = disk_mesh(nr)
    N = len(pts)
    rows, cols, vals = [], [], []
    F = np.zeros(N)
    for t in tri:                       # 组装：局部编号 -> 全局编号
        Ke, fe = element_matrices(pts[t])
        rows += list(np.repeat(t, 3)); cols += list(np.tile(t, 3)); vals += list(Ke.ravel())
        F[t] += fe
    K = sp.coo_matrix((vals, (rows, cols)), shape=(N, N)).tocsr()   # 重复的 (i,j) 自动相加
    interior = np.setdiff1d(np.arange(N), bnd)
    u = np.zeros(N)                     # 本质边界条件 u = 0：只对内部节点求解
    u[interior] = spsolve(K[interior][:, interior].tocsc(), F[interior])
    return pts, tri, u


# 三角形上的 6 点 Gauss 求积（对 4 次多项式精确）：重心坐标与权重（权重之和为 1）
_L = np.array([[0.445948490915965, 0.445948490915965, 0.108103018168070],
               [0.445948490915965, 0.108103018168070, 0.445948490915965],
               [0.108103018168070, 0.445948490915965, 0.445948490915965],
               [0.091576213509771, 0.091576213509771, 0.816847572980459],
               [0.091576213509771, 0.816847572980459, 0.091576213509771],
               [0.816847572980459, 0.091576213509771, 0.091576213509771]])
_W = np.array([0.223381589678011] * 3 + [0.109951743655322] * 3)


def errors(pts, tri, u):
    """节点最大误差、L2 误差、H1 半范数误差。"""
    exact = (1 - (pts ** 2).sum(1)) / 4
    e_max = np.abs(u - exact).max()
    l2 = h1 = 0.0
    for t in tri:
        xy = pts[t]
        b, c, Delta = element_coeffs(xy)
        area = 0.5 * abs(Delta)
        grad = np.array([b @ u[t], c @ u[t]]) / Delta        # 单元内常数梯度
        for lam, w in zip(_L, _W):
            xq, yq = lam @ xy
            uq = lam @ u[t]
            l2 += w * area * (uq - (1 - xq**2 - yq**2) / 4) ** 2
            h1 += w * area * ((grad[0] + xq / 2) ** 2 + (grad[1] + yq / 2) ** 2)
    return e_max, np.sqrt(l2), np.sqrt(h1)


if __name__ == "__main__":
    print("  nr   nodes  triangles   max err   order    L2 err   order    H1 err   order")
    rows, prev = [], None
    for nr in [2, 4, 8, 16, 32, 64, 128]:
        pts, tri, u = solve(nr)
        e = np.array(errors(pts, tri, u))
        order = np.log2(prev / e) if prev is not None else np.full(3, np.nan)
        rows.append((1 / nr, *e))
        print(f"{nr:4d} {len(pts):7d} {len(tri):8d}   {e[0]:.3e} {order[0]:6.3f}"
              f"   {e[1]:.3e} {order[1]:6.3f}   {e[2]:.3e} {order[2]:6.3f}")
        prev = e
    np.savetxt("disk_convergence.dat", np.array(rows), fmt="%.6e",
               header="h maxerr l2 h1", comments="")
    pts, tri, u = solve(6)
    np.savetxt("disk_nodes.dat", np.c_[pts, u], fmt="%.6f", header="x y u", comments="")
    np.savetxt("disk_triangles.dat", tri, fmt="%d")
    print("u(0) =", u[0], " exact 0.25")
