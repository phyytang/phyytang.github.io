"""速度 Verlet 计算高偏心率开普勒轨道（e ≈ 0.967，与哈雷彗星轨道形状相同）。
d^2 r/dt^2 = -k r / |r|^3, k = 4 pi^2；长度以半长轴 a、时间以周期 P 为单位。"""
import numpy as np

def run(n=20000, t_end=2.0, k=4*np.pi**2, x0=1.966843, vy0=0.815795):
    h = t_end/(n-1)
    r = np.array([x0, 0.0]); v = np.array([0.0, vy0])
    g = -k*r/np.linalg.norm(r)**3
    t = np.zeros(n); dist = np.zeros(n); dist[0] = x0
    for i in range(n-1):
        r = r + h*v + 0.5*h*h*g              # position update
        g_new = -k*r/np.linalg.norm(r)**3    # new acceleration
        v = v + 0.5*h*(g + g_new)            # velocity uses average of old/new
        g = g_new
        t[i+1] = h*(i+1); dist[i+1] = np.linalg.norm(r)
    return t, dist

if __name__ == "__main__":
    t, d = run()
    np.savetxt("halley_r_t.dat", np.c_[t[::50], d[::50]], header="t r", comments="", fmt="%.6f")
    print("r range:", d.min(), d.max())
