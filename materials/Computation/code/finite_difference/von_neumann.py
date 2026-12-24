"""von Neumann 稳定性分析：几种对流格式的放大因子 |G(xi)|，xi = k h。

把 u_j^n = G^n e^{i j xi} 代入格式即可得到 G；|G| <= 1 对所有 xi 成立才稳定。
"""
import numpy as np

xi = np.linspace(0, np.pi, 181)


def G(scheme, r):
    if scheme == "central":        # FTCS 中心差分：|G|^2 = 1 + r^2 sin^2 xi > 1
        return 1 - 1j * r * np.sin(xi)
    if scheme == "upwind":
        return 1 - r * (1 - np.exp(-1j * xi))
    if scheme == "lax_friedrichs":
        return np.cos(xi) - 1j * r * np.sin(xi)
    if scheme == "lax_wendroff":
        return 1 - 1j * r * np.sin(xi) - r**2 * (1 - np.cos(xi))
    raise ValueError(scheme)


if __name__ == "__main__":
    r = 0.8
    data = [xi] + [np.abs(G(s, r)) for s in ["central", "upwind", "lax_friedrichs", "lax_wendroff"]]
    np.savetxt("amplification_r0.8.dat", np.c_[tuple(data)], fmt="%.6f",
               header="xi central upwind lf lw", comments="")
    for s in ["central", "upwind", "lax_friedrichs", "lax_wendroff"]:
        for rr in [0.8, 1.2]:
            print(f"{s:15s} r={rr}: max|G| = {np.abs(G(s, rr)).max():.4f}")
