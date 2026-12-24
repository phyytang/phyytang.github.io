"""复算《分子动力学方法》图 6 的高偏心率轨道，分离拱线转动造成的位置误差。

运行 python3 verlet_precession.py。只依赖 NumPy、Matplotlib，不读写课程数据。
输出图保存在课程目录的 figures/molecular_dynamics 下。长度以半长轴为单位，时间以周期为单位。
"""
from pathlib import Path
import numpy as np

GM = 4 * np.pi**2
r0 = np.array([1.966843, 0.0])
v0 = np.array([0.0, 0.815795])
norm = np.linalg.norm
E0 = v0 @ v0 / 2 - GM / norm(r0)
a = -GM / (2 * E0)
e = norm(r0) / a - 1
P = 2 * np.pi * np.sqrt(a**3 / GM)


def exact(t):
    """仅在接近整数周期时使用，以平近点角作为牛顿迭代的初值。"""
    M = np.pi + 2 * np.pi * t / P
    u = M
    for _ in range(8):
        u -= (u - e * np.sin(u) - M) / (1 - e * np.cos(u))
    return a * np.array([e - np.cos(u), -np.sqrt(1 - e**2) * np.sin(u)])


def eccentricity(r, v):
    return ((v @ v - GM / norm(r)) * r - (r @ v) * v) / GM


def measure(h):
    """取与原脚本相同的 t=1,...,5。旋转量由偏心率矢量独立给出。"""
    r, v = r0.copy(), v0.copy()
    acc = -GM * r / norm(r)**3
    e0 = eccentricity(r, v)
    stride = round(1 / h)
    if not np.isclose(stride * h, 1.0):
        raise ValueError("请选择能整除 1 的步长")
    rows = []
    for i in range(1, 5 * stride + 1):
        r = r + h * v + 0.5 * h * h * acc
        new = -GM * r / norm(r)**3
        v = v + 0.5 * h * (acc + new)
        acc = new
        if i % stride:
            continue
        ev = eccentricity(r, v)
        angle = np.arctan2(e0[0]*ev[1] - e0[1]*ev[0], e0 @ ev)
        c, s = np.cos(angle), np.sin(angle)
        aligned = np.array([[c, s], [-s, c]]) @ r
        ref = exact(i * h)
        rel = abs((0.5 * (v @ v) - GM / norm(r)) / E0 - 1)
        rows.append([i*h, angle, norm(r-ref)/a, norm(aligned-ref)/a, rel])
    return np.array(rows)


def plot(data, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    names = {font.name for font in font_manager.fontManager.ttflist}
    cn = next((s for s in ["PingFang SC", "Heiti SC", "Microsoft YaHei",
                           "Noto Sans CJK SC", "SimHei", "Arial Unicode MS"] if s in names), None)
    if cn:
        plt.rcParams["font.family"] = [cn, "DejaVu Sans"]
    def label(zh, en):
        return zh if cn else en
    navy, orange, gray = "#125387", "#BF5319", "#273F50"
    plt.rcParams.update({"axes.spines.top":False, "axes.spines.right":False,
                         "font.size":12, "axes.edgecolor":"#8B9CA8",
                         "axes.labelcolor":gray, "text.color":gray,
                         "xtick.color":gray, "ytick.color":gray, "axes.unicode_minus":False})
    fig, (l, r) = plt.subplots(1, 2, figsize=(11.6, 4.45), layout="constrained")
    t, angle, err, rem, _ = data[0].T
    l.set_title(label("（a）近心点方向逐圈偏移", "(a) Apsidal drift"),loc="left",pad=13)
    for dat, color, symbol, key in zip(data,[navy,orange],["o-","s--"],
                                       [r"$h=10^{-4}$", r"$h=5\times10^{-5}$"]):
        l.plot(np.r_[0,t], np.r_[0,dat[:,1]*1000], symbol, lw=2, c=color, label=key)
    l.set_ylabel(label("近心点方向变化量", "Apsidal shift")+r" $\Delta\varpi$ (mrad)")
    l.set_xticks(range(6))
    l.set_yticks(np.arange(-14,1,2))
    l.legend(frameon=False, loc="lower left")
    r.set_title(label("（b）对齐拱线前后的位置误差", "(b) Position error before and after alignment"),
                loc="left",pad=13)
    r.semilogy(t,err,"o-",lw=2,c=navy,label=label("原始误差","Original"))
    r.semilogy(t,rem,"s--",lw=2,c=orange,label=label("对齐后剩余误差","After alignment"))
    r.set_ylabel(label("位置误差 / 半长轴","Position error / semimajor axis"))
    r.set_xticks(range(1,6))
    r.set_ylim(3e-7,0.09)
    r.legend(loc="center left",frameon=False,title=r"$h=10^{-4}$")
    for y, color in [(err[-1],navy),(rem[-1],orange)]:
        r.annotate(f"{y:.2e}",(5,y),ha="right",xytext=(0,8),textcoords="offset points",
                   color=color,fontfamily="DejaVu Sans",fontsize=11)
    for ax in [l,r]:
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#DDE5EC",lw=.8)
        ax.set_xlabel(label("时间（轨道周期）","Time (orbital periods)"))
    fig.savefig(path, dpi=190, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    data = [measure(h) for h in [1e-4, 5e-5]]
    for dt, values in zip([1e-4,5e-5],data):
        print(f"h={dt}   t    angle(rad)     error/a      aligned/a     abs(dE/E)")
        for row in values:
            print(f"{row[0]:14.0f}", *(f"{x:13.6e}" for x in row[1:]))
    out = Path(__file__).resolve().parents[2] / "figures/molecular_dynamics"
    out.mkdir(parents=True, exist_ok=True)
    plot(data, out / "apsidal_drift.png")
