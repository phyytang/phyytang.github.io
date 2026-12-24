"""Monte Carlo 积分与重要性抽样。

例：S = int_0^3 f(x) dx,  f(x) = (2/sqrt(pi)) exp(-x^2)，精确值为误差函数 erf(3)
- 均匀抽样：x ~ U(0, 3)，S ~ 3 <f>
- 重要性抽样：x ~ W(x) ∝ exp(-x) （截断在 [0,3]），S ~ <f/W>
比较两种方法的统计误差随样本数 M 的变化（都 ∝ 1/sqrt(M)，但前因子不同）。
"""
import numpy as np
from math import erf, exp, sqrt, pi

rng = np.random.default_rng(0)
a, b = 0.0, 3.0
f = lambda x: 2 / np.sqrt(np.pi) * np.exp(-x**2)
exact = erf(3.0)
Z = 1 - exp(-b)                                # W(x) = e^{-x} / Z on [0, b]


def uniform(M):
    x = rng.uniform(a, b, M)
    g = (b - a) * f(x)
    return g.mean(), g.std(ddof=1) / np.sqrt(M)


def importance(M):
    u = rng.uniform(0, 1, M)
    x = -np.log(1 - u * Z)                     # 反函数法抽样 W(x)
    g = f(x) / (np.exp(-x) / Z)
    return g.mean(), g.std(ddof=1) / np.sqrt(M)


if __name__ == "__main__":
    rows = []
    for M in [10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000]:
        su, eu = uniform(M); si, ei = importance(M)
        rows.append((M, abs(su - exact), eu, abs(si - exact), ei))
        print(f"M={M:6d}  uniform: {su:.5f} +- {eu:.5f}   importance: {si:.5f} +- {ei:.5f}   exact {exact:.5f}")
    np.savetxt("mc_error.dat", np.array(rows), fmt="%.6e", header="M err_u sig_u err_i sig_i", comments="")
