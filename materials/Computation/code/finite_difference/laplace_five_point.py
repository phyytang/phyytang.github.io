"""五点差分格式求解单位正方形上的 Laplace 方程（第一边值问题）。

    u_xx + u_yy = 0,  (x, y) in [0,1]^2
    u = log[(1+x)^2 + y^2]  在边界上（它本身也是 Laplace 方程的精确解）

N=3 (h = k = 1/3) 时复现讲义中 u1..u4；增大 N 可观察 O(h^2) 收敛。
"""
import numpy as np


def g(x, y):
    return np.log((1 + x)**2 + y**2)


def solve(N):
    """N 等分，内点 (N-1)^2 个，按 x 优先编号: P_k, k = (i-1) + (j-1)(N-1)。"""
    h = 1.0 / N
    m = N - 1
    A = np.zeros((m * m, m * m))
    b = np.zeros(m * m)
    k = lambda i, j: (i - 1) + (j - 1) * m
    for j in range(1, N):
        for i in range(1, N):
            row = k(i, j)
            A[row, row] = 4.0
            for di, dj in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                ii, jj = i + di, j + dj
                if 1 <= ii <= m and 1 <= jj <= m:
                    A[row, k(ii, jj)] = -1.0          # 内点邻居：留在左边
                else:
                    b[row] += g(ii * h, jj * h)       # 边界邻居：移到右边
    u = np.linalg.solve(A, b)
    X, Y = np.meshgrid(np.arange(1, N) * h, np.arange(1, N) * h)
    return u, g(X, Y).ravel(), A


if __name__ == "__main__":
    u, exact, A = solve(3)
    print("A =\n", A.astype(int))
    for n, (a, e) in enumerate(zip(u, exact), 1):
        print(f"u{n} = {a:.6f}   exact = {e:.6f}")
    print("\n   N      h        max error")
    for N in [3, 6, 12, 24]:
        u, exact, _ = solve(N)
        print(f"{N:4d}  {1/N:.4f}   {np.abs(u - exact).max():.3e}")
