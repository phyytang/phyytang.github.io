"""变系数一维泊松方程的松弛迭代：Jacobi、Gauss-Seidel 与逐次超松弛（SOR）。

    (eps(x) phi')' = -rho(x),  phi(0) = phi(1) = 0
离散（由泛函变分得到）：
    eps_{k+1/2} phi_{k+1} - (eps_{k+1/2} + eps_{k-1/2}) phi_k + eps_{k-1/2} phi_{k-1} = -h^2 rho_k
迭代：phi_k <- (1-p) phi_k + p * phi_k^*,  phi_k^* 由上式解出（用邻点的当前值）
"""
import numpy as np

N = 50                      # 内点个数
h = 1.0 / (N + 1)
x = np.linspace(0, 1, N + 2)
eps = lambda x: 1 + x
rho = np.ones(N + 2)
ep = eps(x[1:-1] + h / 2)   # eps_{k+1/2}
em = eps(x[1:-1] - h / 2)   # eps_{k-1/2}

# 直接求解作为"精确"离散解
A = np.diag(-(ep + em)) + np.diag(ep[:-1], 1) + np.diag(em[1:], -1)
phi_exact = np.r_[0, np.linalg.solve(A, -h**2 * rho[1:-1]), 0]


def iterate(method, p=1.0, nit=3000):
    phi = np.zeros(N + 2)
    err = []
    for _ in range(nit):
        if method == "jacobi":
            star = (ep * phi[2:] + em * phi[:-2] + h**2 * rho[1:-1]) / (ep + em)
            phi[1:-1] = (1 - p) * phi[1:-1] + p * star
        else:                               # Gauss-Seidel / SOR：立即使用刚更新的值
            for k in range(1, N + 1):
                star = (ep[k-1] * phi[k+1] + em[k-1] * phi[k-1] + h**2 * rho[k]) / (ep[k-1] + em[k-1])
                phi[k] = (1 - p) * phi[k] + p * star
        err.append(np.abs(phi - phi_exact).max())
    return np.array(err)


if __name__ == "__main__":
    p_opt = 2 / (1 + np.sin(np.pi * h))     # 常系数问题的最优超松弛因子；对 eps = 1 + x 只是近似最优
    runs = {"jacobi": iterate("jacobi"),
            "gs": iterate("sor", 1.0),
            "sor15": iterate("sor", 1.5),
            "soropt": iterate("sor", p_opt)}
    for k, e in runs.items():
        # e[i] 是第 i+1 次迭代后的误差，所以迭代次数 = 数组下标 + 1
        n = np.argmax(e < 1e-8) + 1 if (e < 1e-8).any() else None
        print(f"{k:8s} iterations to 1e-8: {n}")
    print("p_opt =", p_opt)
    # 离散误差：离散方程的精确解与微分方程精确解 phi = -x + ln(1+x)/ln2 之差
    phi_true = -x + np.log(1 + x) / np.log(2)
    print("discretization error max|phi_h - phi| =", np.abs(phi_exact - phi_true).max())
    it = np.arange(1, 3001)
    sel = np.unique(np.r_[np.arange(0, 100), np.arange(100, 3000, 10)])
    np.savetxt("relaxation_error.dat", np.column_stack([it[sel]] + [np.maximum(runs[k][sel], 1e-16) for k in runs]),
               fmt="%.6e", header="it jacobi gs sor15 soropt", comments="")
