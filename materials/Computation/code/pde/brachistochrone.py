"""最速降线：比较直线、圆弧、摆线三条路径从 A(0,0) 滑到 B(x1,y1) 的时间（y 轴向下）。

    T = int ds / sqrt(2 g y)
"""
import numpy as np
from scipy.optimize import brentq

g = 9.8
x1, y1 = 1.0, 0.65


def t_line():
    return np.sqrt(2 * (x1**2 + y1**2) / (g * y1))


def t_circle():
    """圆心在 x 轴上 (c, 0)、半径 c 的圆弧（在 A 处切线竖直）。"""
    c = (x1**2 + y1**2) / (2 * x1)
    phi1 = np.arctan2(y1, c - x1) if x1 < c else np.pi - np.arctan2(y1, x1 - c)
    # 参数化 x = c - c cos(phi), y = c sin(phi);  ds = c dphi;  令 phi = q^2 消去端点奇异性
    q = np.linspace(0, np.sqrt(phi1), 20001)[1:]
    integrand = c * 2 * q / np.sqrt(2 * g * c * np.sin(q**2))
    qq = np.r_[0, q]; ii = np.r_[np.sqrt(2 * c / g), integrand]       # q->0 极限
    return np.trapezoid(ii, qq), c, phi1


def cycloid_params():
    """x = R(th - sin th), y = R(1 - cos th) 过 B：先由 x1/y1 解出 th1。"""
    f = lambda th: (th - np.sin(th)) / (1 - np.cos(th)) - x1 / y1
    th1 = brentq(f, 1e-6, 2 * np.pi - 1e-6)
    R = y1 / (1 - np.cos(th1))
    return th1, R


def t_cycloid():
    th1, R = cycloid_params()
    return th1 * np.sqrt(R / g)


if __name__ == "__main__":
    tc, c, phi1 = t_circle()
    th1, R = cycloid_params()
    print(f"straight line : T = {t_line():.4f} s")
    print(f"circular arc  : T = {tc:.4f} s")
    print(f"cycloid       : T = {t_cycloid():.4f} s   (R = {R:.4f}, theta1 = {th1:.4f})")
    th = np.linspace(0, th1, 200)
    np.savetxt("brach_cycloid.dat", np.c_[R * (th - np.sin(th)), R * (1 - np.cos(th))], fmt="%.6f", header="x y", comments="")
    ph = np.linspace(0, phi1, 200)
    np.savetxt("brach_circle.dat", np.c_[c - c * np.cos(ph), c * np.sin(ph)], fmt="%.6f", header="x y", comments="")
