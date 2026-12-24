"""第八章。依赖 numpy scipy matplotlib。默认写到课程目录，可用 --out 指定输出根目录。"""
from pathlib import Path
import argparse
import numpy as np
from scipy.special import wrightomega
from scipy.optimize import least_squares
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font=next((f for f in ['PingFang SC','Heiti TC','Noto Sans CJK SC','Microsoft YaHei','SimHei'] if f in {v.name for v in font_manager.fontManager.ttflist}),None)
def tr(a,b): return a if font else b
mpl.rcParams.update({'font.family':([font] if font else [])+['DejaVu Sans'],'axes.unicode_minus':False,'font.size':12,'axes.grid':True,'grid.alpha':.22,'axes.spines.right':False,'axes.spines.top':False,'legend.frameon':False,'legend.fontsize':10,'axes.titlelocation':'left','axes.titlepad':10,'mathtext.fontset':'stix'})
B,O,T,G='#17629b','#ce5626','#00796b','#465975'
def pair():
    return plt.subplots(1,2,figsize=(11,3.9),layout='constrained')
def save(fig,name):
    fig.savefig(F/(name+'.png'),dpi=170)
    plt.close(fig)
def potential(x,l=2,spin=2):
    # y + log(y) = x/2-1. Retain y even if 1+y rounds to 1.
    y=wrightomega(x/2-1)
    r=2*(1+y)
    return y/(1+y)*(l*(l+1)/r**2+2*(1-spin**2)/r**3)
def evolve(h,end,kind='rw',left=-400,right=500,wall=False):
    dt=h/2
    x=np.linspace(left,right,round((right-left)/h)+1)
    V=potential(x) if kind=='rw' else np.zeros_like(x)
    t=np.arange(round(end/dt)+1)*dt
    obs=round((50-left)/h)
    u=np.exp(-.5*((x-30)/3)**2)
    v=-(x-30)*u/9
    coef=1.5-dt**2*V[1:-1]
    out=np.empty(len(t)); out[0]=u[obs]
    prev=u.copy()
    # Taylor start via a fictitious level t=-dt
    prev[1:-1]+= -dt*v[1:-1]+.125*np.diff(u,2)-.5*dt**2*V[1:-1]*u[1:-1]
    snapshots={0:u.copy()}
    for k in range(1,len(t)):
        nxt=np.empty_like(u)
        nxt[1:-1]=coef*u[1:-1]-prev[1:-1]+.25*(u[2:]+u[:-2])
        # first-order outgoing updates; wall=True reflects at right
        nxt[0]=(u[0]+u[1])/2
        nxt[-1]=0 if wall else (u[-1]+u[-2])/2
        prev,u=u,nxt
        out[k]=u[obs]
        if t[k] in (25,45,68):snapshots[int(t[k])]=u.copy()
    return x,t,out,snapshots
def fit(t,w,start):
    m=(t>=start)&(t<=start+42)
    u=t[m]-start
    def resid(p):
        om,g=p
        A=np.exp(-g*u[:,None])*np.stack([np.cos(om*u),np.sin(om*u)],axis=1)
        return A@np.linalg.lstsq(A,w[m],rcond=None)[0]-w[m]
    p=least_squares(resid,[.37,.09],bounds=([.15,0],[.6,.3]),gtol=1e-14).x
    return [*p,np.linalg.norm(resid(p))/np.linalg.norm(w[m])]
def waves():
    x,t,w,s=evolve(.1,520)
    _,tc,wc,_=evolve(.2,180)
    _,tf,wf,_=evolve(.05,180)
    _,_,free,_=evolve(.1,180,'free')
    _,ts,wall,_=evolve(.1,260,right=100,wall=True)
    _,_,abc,_=evolve(.1,260,right=100)
    print('free',np.max(abs(free)))
    for start in [86,96,106,116,126]:
        print('fit',start,fit(t,w,start))
    mask=(tc>=70)&(tc<=140)
    e1=wc-w[:2*len(tc):2]
    e2=w[:2*len(tc):2]-wf[::4]
    Q=np.linalg.norm(e1[mask])/np.linalg.norm(e2[mask])
    print('Q,p',Q,np.log2(Q))
    for tt in [80,100,120,150,180,200,220]:
        j=round(tt/.05)
        print(tt,w[j],wall[j],abc[j])
    np.savetxt(D/'wave.csv',np.c_[t,w],delimiter=',',header='t_over_M,psi_at_x50',comments='')
    fig,(a,b)=pair()
    r=np.linspace(2.00001,10,1200)
    a.plot(r,r+2*np.log(r/2-1),color=B)
    a.axvline(2,ls=':',color=O)
    a.scatter([3,4],[3+2*np.log(.5),4],color=O)
    a.set(xlabel='$r/M$',ylabel='$r_*/M$',ylim=(-12,14),title=tr('（a）视界外的径向坐标','(a) Radial coordinates'))
    xx=np.linspace(-25,45,1200)
    for ell,spin,col,ls in [(2,2,B,'-'),(3,2,O,'--'),(2,0,T,'-.')]:
        b.plot(xx,potential(xx,ell,spin),color=col,ls=ls,label=fr'$s={spin},\ \ell={ell}$')
    b.set(xlabel='$x=r_*/M$',ylabel='$M^2 V$',title=tr('（b）曲率与角动量形成势垒','(b) Effective potentials'))
    b.legend()
    save(fig,'potential')
    fig,axs=plt.subplots(2,2,figsize=(10,5),sharex=True,sharey=True,layout='constrained')
    for ax,(tm,y) in zip(axs.flat,s.items()):
        ax.fill_between(x,0,3*potential(x),color='#f0cdb1')
        ax.plot(x,y,color=B)
        ax.axvline(50,ls=':',color=G)
        ax.text(.04,.8,fr'$t/M={tm}$',transform=ax.transAxes)
        ax.set(xlim=(-73,72),ylim=(-1.1,1.15))
    fig.supxlabel('$r_*/M$');fig.supylabel(r'$\Psi$')
    save(fig,'packet')
    fig,(a,b)=pair()
    a.plot(t,w,color=B)
    a.axvspan(106,148,color=T,alpha=.12)
    a.set(xlim=(45,170),xlabel='$t/M$',ylabel=r'$\Psi$',title=tr('（a）固定在 x = 50 的记录','(a) Signal at x = 50'))
    b.semilogy(t,np.maximum(abs(w),1e-17),color=B,lw=1)
    xx=np.linspace(105,335)
    b.semilogy(xx,.1*np.exp(-.08896*(xx-105)),ls='--',color=O,label=tr('指数斜率参照','Exponential slope'))
    b.set(xlim=(60,520),ylim=(1e-15,3),xlabel='$t/M$',ylabel=r'$|\Psi|$',title=tr('（b）包络何时偏离指数？','(b) Late-time response'))
    b.legend()
    save(fig,'signal')
    fig,(a,b)=pair()
    a.plot(tc,e1,color=B,label=r'$u_{0.2}-u_{0.1}$')
    a.plot(tc,4*e2,color=O,ls='--',label=r'$4(u_{0.1}-u_{0.05})$')
    a.set(xlim=(65,140),xlabel='$t/M$',title=tr('（a）三组网格的波形差','(a) Resolution differences'))
    a.ticklabel_format(axis='y',style='sci',scilimits=(0,0))
    a.legend(loc='upper right')
    for arr,col,lab in [(wall,O,tr('固定端','Wall')),(abc,T,tr('出射近似','Outgoing'))]:
        b.semilogy(ts,np.maximum(abs(arr-w[:len(ts)]),1e-16),color=col,label=lab,lw=1)
    b.set(xlim=(110,250),ylim=(1e-12,3),xlabel='$t/M$',ylabel=r'$|\Psi_{\rm short}-\Psi_{\rm long}|$',title=tr('（b）把外边界移到 x = 100','(b) Outer boundary at x = 100'))
    b.legend(loc='lower right')
    save(fig,'tests')
    return t,w


def geometry():
    fig,(a,b)=pair()
    for k in range(3):
        a.fill_between([0,5],[k]*2,[k+.025]*2,color=B)
        a.text(4.15,k+.085,fr'$\Sigma_{k}$',color=B)
        a.scatter([1+k],[k],color=G,zorder=5)
    for k in range(2):
        for p,q,c in [((1+k,k),(1+k,k+1),T),((1+k,k+1),(2+k,k+1),O),((1+k,k),(2+k,k+1),G)]:
            a.annotate('',xy=q,xytext=p,arrowprops=dict(arrowstyle='->',color=c,lw=2))
    a.text(.12,.47,r'$\alpha\,dt$',color=T)
    a.text(1.1,1.15,r'$\beta\,dt$',color=O)
    a.text(2,.4,r'$t^\mu dt$',color=G)
    a.set(xlim=(-.2,5.2),ylim=(-.25,2.45),title=tr('（a）切片与坐标时间推进','(a) Slicing and time flow'))
    a.axis('off')
    x=np.linspace(-4,4,480)
    X,Z=np.meshgrid(x,x)
    psi=1+.5/np.hypot(X-1,Z)+.5/np.hypot(X+1,Z)
    cs=b.contour(X,Z,psi,[1.32,1.45,1.65,1.85,2.15,2.6,3.5],colors=B,linewidths=1.2)
    b.clabel(cs,fontsize=9)
    b.scatter([-1,1],[0,0],color=O,marker='x')
    b.set(aspect='equal',xlim=(-4,4),ylim=(-3.2,3.2),xlabel='$x/m$',ylabel='$z/m$',title=tr('（b）两穿刺的共形因子','(b) Conformal factor'))
    save(fig,'geometry')
    for h in [.2,.1,.05]:
        # xyz=(0,0,1) in units m=1
        def val(p):
            return 1+sum(.5/np.linalg.norm(p-[k,0,0]) for k in [-1,1])
        p=np.array([0,0,1])
        print('BL',h,sum(val(p+h*i)+val(p-h*i)-2*val(p) for i in np.eye(3))/h**2)

def posterior(t,w):
    # Unknown sine and cosine coefficients with independent N(0,1) priors.
    mask=(t>=106)&(t<=148)&(np.arange(len(t))%10==0)
    obs=w[mask]
    ms=4.92549095e-3
    time=(t[mask]-106)*60*ms
    sig=.004
    data=obs+np.random.default_rng(88).normal(0,sig,len(time))
    np.savetxt(D/'observations.csv',np.c_[time,obs,data],delimiter=',',header='ms,clean,noisy',comments='')
    def logp(m):
        u=time/(m*ms)
        A=np.exp(-.088962*u[:,None])*np.stack([np.cos(.373672*u),np.sin(.373672*u)],axis=1)
        H=np.eye(2)+A.T@A/sig**2
        c=np.linalg.solve(H,A.T@data/sig**2)
        return -.5*(np.sum(((data-A@c)/sig)**2)+c@c+np.linalg.slogdet(H)[1]),A@c
    mass=np.linspace(40,80,4001)
    lp=np.array([logp(m)[0] for m in mass])
    pdf=np.exp(lp-lp.max()); pdf/=pdf.sum()
    best=mass[lp.argmax()]
    print('mass',best,np.interp([.025,.16,.5,.84,.975],pdf.cumsum()-.5*pdf,mass))
    rng=np.random.default_rng(42)
    trace=[]
    for start in [48,56,66,74]:
        m=start;score=logp(m)[0];row=[]
        for i in range(8000):
            new=m+rng.normal(0,1.6)
            if 40<=new<=80:
                ls=logp(new)[0]
                if np.log(rng.random())<ls-score:m,score=new,ls
            if i>=1000:row.append(m)
        trace.append(row)
    print('chains',np.mean(trace,axis=1),np.quantile(trace,[.025,.16,.5,.84,.975]))
    fig,(a,b)=pair()
    a.scatter(time,data,s=10,color=G,label=tr('加噪样本','Mock data'))
    a.plot(time,obs,color=B,label=tr('演化波形','Evolution'))
    a.plot(time,logp(best)[1],ls='--',color=O,label=tr('单模拟合','Fit'))
    a.set(xlabel=tr('相对时间','Time')+' (ms)',ylabel=tr('模拟读数','Amplitude'),title=tr('（a）从数值解制作模拟数据','(a) Simulated observation'))
    a.legend()
    b.hist(np.ravel(trace),bins=60,density=True,color='#add7ea',label='MCMC')
    b.plot(mass,pdf/.01,color=B,label=tr('网格积分','Grid'))
    b.axvline(60,ls='--',color=O,label=tr('注入值','Injected'))
    b.set(xlim=(54,66),xlabel=r'$M/M_\odot$',ylabel=tr('后验密度','Posterior density'),title=tr('（b）质量的边缘后验','(b) Mass posterior'))
    b.legend()
    save(fig,'posterior')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[2])
    root=p.parse_args().out
    F=root/'figures/nr'; D=root/'code/nr'
    for folder in [F,D]:folder.mkdir(exist_ok=True,parents=True)
    t,w=waves()
    geometry()
    posterior(t,w)

