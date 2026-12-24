"""两端固定弦的简正模与"拨弦"问题的 Fourier 级数解。

    u_tt = c^2 u_xx,  u(0,t) = u(L,t) = 0
    u(x,0) = 三角形（中点拉起高度 h），u_t(x,0) = 0
    =>  u(x,t) = sum_n b_n cos(w_n t) sin(k_n x),
        k_n = n pi / L,  w_n = c k_n,  b_n = 8h/(n pi)^2 * sin(n pi/2)
"""
import numpy as np

L, c, h = 1.0, 1.0, 0.1


def b(n):
    return 8 * h / (n * np.pi) ** 2 * np.sin(n * np.pi / 2)


def u(x, t, N=200):
    s = np.zeros_like(x)
    for n in range(1, N + 1):
        kn = n * np.pi / L
        s += b(n) * np.cos(c * kn * t) * np.sin(kn * x)
    return s


if __name__ == "__main__":
    x = np.linspace(0, L, 401)
    # 前三个简正模（形状）
    np.savetxt("modes.dat", np.c_[x, np.sin(np.pi * x), np.sin(2 * np.pi * x), np.sin(3 * np.pi * x)],
               fmt="%.6f", header="x n1 n2 n3", comments="")
    # 部分和逼近初始形状
    tri = h * (1 - np.abs(2 * x / L - 1))
    np.savetxt("pluck_partial.dat", np.c_[x, tri, u(x, 0, 1), u(x, 0, 3), u(x, 0, 9)],
               fmt="%.6f", header="x exact N1 N3 N9", comments="")
    # 不同时刻的弦形（周期 T = 2L/c）
    T = 2 * L / c
    ts = [0, T / 8, T / 4, 3 * T / 8, T / 2]
    np.savetxt("pluck_snapshots.dat", np.c_[x, *[u(x, t) for t in ts]],
               fmt="%.6f", header="x t0 t1 t2 t3 t4", comments="")
    for n in range(1, 8):
        print(f"b_{n} = {b(n):+.6f}")
    print("u(L/2, 0) with N=200:", u(np.array([0.5]), 0)[0], " exact:", h)
