"""计算物理配套实验。独立运行全套或指定主题，例如 python lecture_experiments.py heat。
依赖 NumPy、SciPy、Matplotlib。图像写入课程下的 figures/experiments。
Ising 和 DMC 分块曲线及 VMC 扫描使用随课提供的抽样数据。其余结果现场计算。
"""
import sys
from pathlib import Path
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "figures" / "experiments"
for sub in ("pde", "finite_difference", "fem", "qmc", "dft", "md"):
    sys.path.insert(0, str(ROOT / sub))

blue, orange, teal, gray = "#125687", "#BD4E13", "#008179", "#384754"
plt.rcParams.update({"font.size": 12, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#738698",
                     "legend.frameon": False, "legend.fontsize": 10.5,
                     "axes.labelcolor": gray, "lines.linewidth": 2,
                     "axes.grid": True, "grid.color": "#E3EAF0",
                     "axes.axisbelow": True, "mathtext.fontset": "stix",
                     "axes.titlelocation": "left", "axes.titlepad": 10})


def save(fig, name):
    OUT.mkdir(exist_ok=True, parents=True)
    fig.savefig(OUT / (name + ".png"), dpi=180, facecolor="white")
    plt.close(fig)


def pair():
    return plt.subplots(1, 2, figsize=(10.5, 3.75), layout="constrained")


def kernel():
    from heat_kernel import crank_nicolson, duhamel
    x = np.linspace(-3, 3, 241)
    u, v = duhamel(x, 1.), crank_nicolson(x, 1.)
    print("Duhamel, CN, max difference", u.max(), v.max(), max(abs(v-u)))
    fig, (a, b) = pair()
    a.plot(x, v, color=blue, label="Crank–Nicolson")
    a.plot(x[::4], u[::4], "o", mfc="white", mec=orange, ms=4.5, label="Duhamel")
    a.set(xlabel="$x$", ylabel="$n(x,1)$", ylim=(-.012,.39), xlim=(-2,2))
    a.legend(loc="upper right", fontsize=9)
    b.plot(x, (v-u)*1e4, color=teal)
    b.axhline(0, lw=.8, color=gray)
    b.set(xlabel="$x$", ylabel=r"$10^4(n_{\rm CN}-n_{\rm Duhamel})$", xlim=(-2,2))
    save(fig, "heat_kernel")


def modes():
    """同一缓慢衰减的温度初值，叠加小幅最高频扰动，测量每步增长率。"""
    J=10
    x=np.arange(1,J)/J
    high=np.sin((J-1)*np.pi*x)
    for lam in (.48,1.):
        u=np.sin(np.pi*x)+1.e-8*high
        coeff=[(u@high)/(high@high)]
        for _ in range(5):
            u=u+lam*np.diff(np.r_[0.,u,0.],n=2)
            coeff.append((u@high)/(high@high))
        measured=np.array(coeff[1:])/coeff[:-1]
        theory=1-4*lam*np.sin((J-1)*np.pi/(2*J))**2
        print("lambda, G, measured ratios", lam, theory, measured)
        assert np.allclose(measured,theory,rtol=2e-6)


def advection():
    from advection_schemes import run
    fig, axes = pair()
    for method, color, txt in zip(("upwind","lax_friedrichs","lax_wendroff"),
                                  (blue,teal,orange), ("Upwind","Lax–Friedrichs","Lax–Wendroff")):
        x, u, ref = run(method, r=.8)
        _, initial, _ = run(method, t_end=0.)
        print(method, "min, max, mass change", u.min(), u.max(), (u-initial).mean())
        for ax in axes:
            ax.plot(x,u,color=color,label=txt)
    for ax, limits in zip(axes, ((.39,1.),(.53,.68))):
        for y in [0,1]:
            ax.axhline(y, lw=.9, ls=":",color=gray)
        ax.step(x,ref,where="mid",ls="--",lw=1.35,color=gray,label="Exact samples")
        ax.set(xlim=limits, ylim=(-.24,1.24), xlabel="$x$",ylabel="$u(x,0.5)$")
    axes[0].legend(loc="upper left",fontsize=9)
    axes[0].set_title("(a)  Periodic advection")
    axes[1].set_title("(b)  Trailing edge")
    save(fig, "advection")


def elements():
    from poisson_galerkin_1d import solve, errors
    fig,(a,b)=pair()
    x, u=solve(5)
    z=np.linspace(0,1,401)
    mid=(x[2]+x[3])/2
    a.plot(z, np.sin(np.pi*z),color=blue,label=r"$\sin(\pi x)$")
    a.plot(x,u,"o-",color=orange,label=r"$\phi_h$")
    a.vlines(mid, (u[2]+u[3])/2,np.sin(np.pi*mid),color=gray,lw=2)
    a.set(xlim=(.32,.52),ylim=(.83,1.022),xlabel="$x$",ylabel=r"$\phi(x)$")
    a.set_title("(a)  One element, $J=6$")
    a.legend(loc="lower right")
    rows=[]
    for J in (10,20,40,80,160):
        x,u=solve(J-1)
        node,l2,h1=errors(x,u)
        xm=(x[:-1]+x[1:])/2
        err=max(abs((u[:-1]+u[1:])/2-np.sin(np.pi*xm)))
        print(J,"node, midpoint, L2, H1 seminorm",node,err,l2,h1)
        rows.append((1/J,l2,h1))
    h,l2,h1=np.array(rows).T
    b.loglog(h,h1,"o-",color=blue,label=r"$|\phi_h-\phi|_{H^1}\propto h$")
    b.loglog(h,l2,"s-",color=orange,label=r"$\|\phi_h-\phi\|_{L^2}\propto h^2$")
    b.set(xlabel="$h$",ylabel="Error",ylim=(8e-6,1.0))
    b.set_title("(b)  Convergence on the full interval")
    b.legend(loc="lower right")
    save(fig,"element_error")


def heat():
    from heat_weighted_implicit import solve
    from heat_fem_1d import run
    for J in (10,20,40):
        dt=.01
        x,fd=solve(lam=dt*J**2,theta=.5,J=J,t_end=.4)
        xf,lump=run(n=J-1,tau=dt,t_end=.4,lumped=True)
        _,full=run(n=J-1,tau=dt,t_end=.4,lumped=False)
        assert np.allclose(x[1:-1],xf)
        d=max(abs(fd[1:-1]-lump))
        assert d < 1e-12
        i=round(.4*J)
        print(J,"FD, lumped, consistent, max difference",fd[i],lump[i-1],full[i-1],d)
        if J!=20:
            continue
        fig,(a,b)=pair()
        z=np.linspace(0,1,401)
        exact=lambda y:np.exp(-np.pi**2*.4)*np.sin(np.pi*y)
        a.plot(z,exact(z),color=gray,label="Exact")
        a.plot(xf,lump,"o",color=blue,ms=5,mfc="white",label="FD / lumped FEM")
        a.plot(xf,full,"+",color=orange,ms=7,label="Consistent FEM")
        a.set(xlabel="$x$",ylabel="$u(x,0.4)$",ylim=(-.001,.029))
        a.legend(loc="upper center")
        b.axhline(0,lw=.9,color=gray)
        for u,col,marker in [(lump,blue,"o-"),(full,orange,"+-")]:
            b.plot(x,1e4*(np.r_[0,u,0]-exact(x)),marker,color=col,ms=5)
        b.set(xlabel="$x$",ylabel=r"$10^4(u_h-u)$")
        save(fig,"heat_methods")


def helium():
    import he_atom_scf as he
    E,eps,n,hist,VH,vxc=he.scf("LDA")
    assert he.converged(hist)
    print("He iterations, residual, N, E, eps",len(hist),hist[-1,3],n@he.w,E,eps)
    fig=plt.figure(figsize=(11,5.2),layout="constrained")
    grid=fig.add_gridspec(2,2,width_ratios=(1,1.07))
    a=fig.add_subplot(grid[:,0])
    b=fig.add_subplot(grid[0,1])
    c=fig.add_subplot(grid[1,1],sharex=b)
    k=hist[:,0]+1
    diff=abs(hist[:,1]-E)
    ok=diff>0
    a.semilogy(k[ok],diff[ok],"o-",ms=3,color=blue,label=r"$|E_k-E_{\rm last}|\,/\,{\rm Ha}$")
    a.semilogy(k,hist[:,3],"s-",ms=3,color=orange,label=r"$\int|n_{\rm out}-n_{\rm in}|\,d^3r$")
    a.axhline(1e-9,ls="--",lw=1.25,color=orange,label="Density tolerance")
    a.set(xlabel="SCF iteration",ylabel="Absolute difference",ylim=(1e-13,3))
    a.legend(loc="lower left")
    r=he.r
    b.plot(r,4*np.pi*r*r*n,color=teal)
    b.fill_between(r,4*np.pi*r*r*n,alpha=.09,color=teal)
    b.set(xlim=(0,4),ylim=(0,2.25),ylabel=r"$4\pi r^2 n$ (bohr$^{-1}$)")
    b.tick_params(labelbottom=False)
    for y,col,ls,name in [(-2/r,blue,"--","nuc"),(VH,orange,"-","H"),
                          (vxc,teal,"-.","xc"),(-2/r+VH+vxc,gray,"-","KS")]:
        c.plot(r,y,color=col,ls=ls,label="$V_{"+name+"}$")
    c.set(xlim=(0,4),ylim=(-4,4),xlabel="$r$ (bohr)",ylabel="Potential (Ha)")
    c.legend(loc="upper right",ncol=2,columnspacing=1)
    save(fig,"helium_scf")


def sampling():
    from vmc_atoms import hydrogen
    for alpha in (.8,1.):
        print("H alpha, E, SE, variance, acceptance",alpha,*hydrogen(alpha)[:4])
    def data(name):
        return np.loadtxt(ROOT.parent/"figures"/"qmc"/(name+".dat"),skiprows=1).T
    for name in ("ising","dmc"):
        fig,ax=plt.subplots(figsize=(6.8,3.3),layout="constrained")
        x,*ys=data(name+"_binning")
        for y,fmt,col,label in zip(ys,["o-","s-"],[blue,orange],["$T=2.0$","$T=2.3$"]):
            ax.loglog(x,y,fmt,ms=5,color=col,label=label)
        if name=="ising":
            ax.legend(loc="upper left")
            ax.set(xlabel="Block length (sweeps)",ylabel=r"SE of $\langle |m|\rangle$")
        else:
            ax.set(xlabel="Block length (imaginary time)",ylabel=r"SE of $E_{\rm mix}$")
        save(fig,name+"_blocks")
    fig,axes=pair()
    for ax,name in zip(axes,("h","he")):
        x,y,dy,*_=data("vmc_"+name)
        ax.plot(*data("vmc_"+name+"_exact"),color=blue,label="Trial-state expectation")
        ax.errorbar(x,y,dy,fmt="o",color=orange,ms=4,capsize=3,label="VMC")
        ax.set(xlabel=r"$\alpha$",ylabel="Energy (Ha)")
    axes[0].annotate(r"$\mathrm{Var}(E_L)=0$",xy=(1,-.5),xytext=(1,-.455),
                     ha="center",arrowprops=dict(arrowstyle="->",color=gray))
    axes[0].set_title("(a)  H")
    axes[1].axhline(-2.903724,ls="--",color=gray,lw=1.3,label="Benchmark")
    axes[1].set_title("(b)  He")
    axes[1].legend(loc="lower center",fontsize=9,ncol=2,bbox_to_anchor=(.5,.06))
    save(fig,"vmc_energies")


def liquid():
    from lj_md import run,block_error
    z=run(seed=1)
    p=z["log"][z["log"][:,0]>z["n_equil"]]
    T=p[:,5]
    print("LJ T, SE, energy range, first peak",T.mean(),block_error(T),np.ptp(p[:,4]),z["r"][z["g"].argmax()])


if __name__=="__main__":
    tasks={f.__name__:f for f in (kernel,modes,advection,elements,heat,helium,sampling,liquid)}
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic",nargs="?",default="all",choices=["all",*tasks])
    selected=parser.parse_args().topic
    for name,task in tasks.items():
        if selected in ("all",name):
            task()

