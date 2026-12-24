"""研究生计算物理 · 参数估计。全部为教学数据，非实验/巡天发布数据。
在任意工作目录运行 python3 路径/fit_examples.py。依赖 numpy、scipy、matplotlib。
可选 --out 指定输出根目录。默认在课程树内重绘本章图片并写出两份 CSV。
"""
from pathlib import Path
import argparse
import numpy as np
from scipy.optimize import minimize_scalar, brentq
from scipy.integrate import quad
from scipy.special import gammaln, softmax, xlogy
from scipy.stats import gamma, poisson, chi2
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

FONT = next((n for n in ['PingFang SC','Heiti TC','Microsoft YaHei','Noto Sans CJK SC',
                         'SimHei','Source Han Sans SC','Arial Unicode MS']
             if n in {f.name for f in font_manager.fontManager.ttflist}),None)
def tr(zh,en):
    return zh if FONT else en

mpl.rcParams.update({"font.family":[FONT,"DejaVu Sans"] if FONT else ["DejaVu Sans"],
    "axes.unicode_minus":False,"font.size":12.5,"mathtext.fontset":"stix",
    "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#8392a1",
    "axes.titlelocation":"left","axes.titlepad":10,"axes.titlesize":14,
    "axes.axisbelow":True,"legend.frameon":False,"legend.fontsize":11,
    "axes.grid":True,"grid.color":"#e5eaf0","grid.linewidth":.7,
    "lines.linewidth":2.1,"text.color":"#183249","axes.labelcolor":"#243e51"})
B,O,T,G="#155a94","#c25317","#007f76","#536678"
def pair():
    return plt.subplots(1,2,figsize=(11,4.15),layout="constrained")

def save(fig, name):
    fig.savefig(FIG/(name+".png"),dpi=184,facecolor="white")
    plt.close(fig)


def foundations():
    """同一组读数分别用于抽样分布、似然、置信区间和后验。"""
    from scipy.stats import norm
    data=np.array([9.8,10.,10.2,10.4])
    sigma=.20
    se=sigma/np.sqrt(len(data))
    xbar=data.mean()
    mu0,sd0=9.90,.10
    post_sd=(1/se**2+1/sd0**2)**(-.5)
    post_mu=post_sd**2*(xbar/se**2+mu0/sd0**2)
    print('Mean, SE, sample SD',xbar,se,data.std(ddof=1))
    print('CI, posterior mean and SD, CrI',norm.interval(.95,loc=xbar,scale=se),
          post_mu,post_sd,norm.interval(.95,loc=post_mu,scale=post_sd))
    print('p-value for 10.0',2*norm.sf(abs(xbar-10)/se))
    x=np.linspace(9.36,10.64,1001)
    fig,(a,b)=pair()
    for sd,col,lab,ls in [(sigma,G,tr('一次读数','One reading'),'--'),(se,B,tr('四次读数的均值','Mean of four'),'-')]:
        a.plot(x,norm.pdf(x,10,sd),ls=ls,color=col,label=lab)
    a.set(xlabel=tr('读数或均值（cm）','Reading or mean (cm)'),ylabel=tr('概率密度','Density')+r' ($\mathrm{cm}^{-1}$)',xlim=(9.4,10.6),ylim=(0,5.2))
    a.legend(ncol=2,loc='upper center')
    a.set_title(tr('（a）固定真值 10.00 cm，重复实验','(a) Fixed length, random readings'))
    L=np.exp(-.5*((x-xbar)/se)**2)
    b.plot(x,L,color=T)
    b.axvline(xbar,color=G,ls=':',lw=1.2)
    b.scatter([9.9,10,10.1],[np.exp(-2),np.exp(-.5),1],color=O,zorder=4)
    b.set(xlim=(9.7,10.5),ylim=(0,1.12),xticks=np.arange(9.7,10.51,.1),
          xlabel=tr('候选长度','Candidate length')+r' $\theta$ (cm)',ylabel=tr('相对似然','Relative likelihood'))
    b.set_title(tr('（b）固定样本均值 10.10 cm，改变参数','(b) Fixed data, varying length'))
    save(fig,'theory_sampling')
    # 正态均值置信区间，用固定随机种子保留同一组课堂图。
    means=np.random.default_rng(7).normal(10.,sigma,(20,4)).mean(axis=1)
    half=norm.ppf(.975)*se
    hit=np.abs(means-10.)<=half
    print('Missed intervals',np.where(~hit)[0]+1)
    fig,ax=plt.subplots(figsize=(8.6,4),layout="constrained")
    nums=np.arange(1,len(means)+1)
    for good,col,mk in [(True,B,'o'),(False,O,'X')]:
        ax.errorbar(nums[hit==good],means[hit==good],yerr=half,fmt=mk,ms=6,
                    lw=1.7,capsize=4,color=col)
    ax.axhline(10,color=G,ls='--',lw=1.7)
    ax.set(xticks=nums,xlim=(.35,20.65),ylabel=tr('长度（cm）','Length (cm)'),
           xlabel=tr('实验编号（每次实验测量四次）','Experiment (four readings each)'))
    save(fig,'theory_coverage')
    # 每次实验又重新独立测四次。分别看 20、200、20000 组的经验覆盖率。
    many=np.random.default_rng(7).normal(10.,sigma,(20000,4)).mean(axis=1)
    for nrep in (20,200,20000):
        print('Repeat count, coverage',nrep,np.mean(np.abs(many[:nrep]-10.)<=half))
    for width in (.05,.10,.30):
        var=1/(1/se**2+1/width**2)
        print('Prior SD, posterior mean and SD',width,
              (mu0/width**2+xbar/se**2)*var,np.sqrt(var))
    fig,(a,b)=pair()
    for mean,sd,col,lab,ls in [(mu0,sd0,O,tr('先验','Prior'),'--'),
        (xbar,se,B,tr('似然','Likelihood'),':'),(post_mu,post_sd,T,tr('后验','Posterior'),'-')]:
        a.plot(x,np.exp(-.5*((x-mean)/sd)**2),color=col,label=lab,ls=ls)
    a.set(xlim=(9.55,10.45),ylim=(0,1.24),ylabel=tr('相对高度（峰值取 1）','Relative height'))
    a.set_title(tr('（a）旧信息与新测量如何结合？','(a) Prior, likelihood and posterior'))
    a.legend(loc='upper center',ncol=3)
    pdf=norm.pdf(x,post_mu,post_sd)
    b.plot(x,pdf,color=T)
    l,r=norm.interval(.95,loc=post_mu,scale=post_sd)
    b.fill_between(x,0,pdf,where=(x>=l)&(x<=r),color=T,alpha=.24)
    b.text(10,2.25,'95%',color=T,ha='center',fontsize=15)
    for pos in (l,r):
        b.axvline(pos,color=G,ls='--',lw=1.2)
        b.text(pos,4.4,f'{pos:.3f}',ha='center',bbox=dict(fc='white',ec='none',pad=2))
    b.set(xlim=(9.7,10.3),ylim=(0,6.25),ylabel=tr('后验概率密度','Posterior density')+r' ($\mathrm{cm}^{-1}$)')
    b.set_title(tr('（b）对归一化后的后验求面积','(b) Probability under the posterior'))
    for ax in (a,b):
        ax.set_xlabel(tr('候选长度','Candidate length')+r' $\theta$ (cm)')
    save(fig,'theory_bayes')



def on_off():
    # 为课堂手算选取整数，中心窗宽 4 GeV，左右侧带总宽 16 GeV。
    counts=np.array([9,11,8,14,11,7,10,10,12,17,18,13,8,11,12,6,9,15,7,12])
    edges=np.arange(115,136)
    center=(edges[:-1]>=123)&(edges[:-1]<127)
    n,m=counts[center].sum(),counts[~center].sum()
    tau=(~center).sum()/center.sum()
    np.savetxt(DATA/"diphoton.csv",np.c_[edges[:-1],edges[1:],counts,center],
               delimiter=",",fmt="%d",header="lo_GeV,hi_GeV,events,in_window",comments="")
    sh=max(0.,n-m/tau)
    bh=m/tau if sh>0 else (n+m)/(1+tau)
    def bprof(s):
        u=n+m-(1+tau)*s
        return (u+np.sqrt(u*u+4*(1+tau)*m*s))/(2*(1+tau))
    def dev(s,b):
        return 2*((s+b-n)+xlogy(n,n/(s+b))+(tau*b-m)+xlogy(m,m/(tau*b)))
    def q(s):
        return dev(s,bprof(s))-dev(sh,bh)
    def interval(c):
        return (0. if q(0)<=c else brentq(lambda s:q(s)-c,0,sh),
                brentq(lambda s:q(s)-c,sh,n+100))
    # 展开 (s+b)^n。第 j 项对应 s^j，归一化后为 Gamma(j+1, rate=1)。
    j=np.arange(n+1)
    lw=gammaln(m+n-j+1)-gammaln(n-j+1)-(m+n-j+1)*np.log1p(tau)
    weights=softmax(lw)
    def cdf(s):return weights@gamma.cdf(s,j+1)
    def ppf(p):return brentq(lambda s:cdf(s)-p,0,n+100)
    lev=chi2.ppf(.95,1)
    print("on,off,tau,s,b,se",n,m,tau,sh,bh,np.sqrt(n+m/tau**2))
    print("profile q=1,95%, q0",interval(1),interval(lev),q(0.))
    print("posterior mean, quantiles",weights@(j+1),[ppf(x) for x in (.025,.16,.5,.84,.975)])
    print("bprof(10,30)",bprof(10),bprof(30))
    assert np.isclose(q(sh),0) and np.isclose(cdf(200),1)
    # 实验 1 保持观测量不变，只改背景外推模型。三组解都在内点。
    def compare_sidebands(ratio):
        best=n-m/ratio
        def delta(s):
            u=n+m-(1+ratio)*s
            b=(u+np.sqrt(u*u+4*(1+ratio)*m*s))/(2*(1+ratio))
            return 2*((s+b-n)+xlogy(n,n/(s+b))+(ratio*b-m)+xlogy(m,m/(ratio*b)))
        assert best>0 and abs(delta(best))<1e-9
        f=lambda s:delta(s)-1
        return best,brentq(f,0,best),brentq(f,best,n+100)
    for ratio in (3.8,4.,4.2):
        print("Lab 1: tau, s_hat, q=1 endpoints",ratio,compare_sidebands(ratio))
    fig,(a,b)=pair()
    a.axvspan(123,127,color=O,alpha=.09)
    a.bar(edges[:-1]+.5,counts,width=.88,color=np.where(center,O,B),alpha=.91)
    a.axhline(bh/4,color=G,ls="--",lw=1.75)
    for pos,txt in [(119,"80"),(125,"60"),(131,"80")]:
        a.text(pos,20.5,txt,ha="center",fontsize=15,color=O if pos==125 else B)
    a.set(xlim=(115,135),ylim=(0,23),xticks=[115,119,123,127,131,135],
          xlabel=r"$m_{\gamma\gamma}$ (GeV)",ylabel=tr("每 1 GeV 的事件数","Events per GeV"))
    a.set_title(tr("（a）先选定质量窗，再计数","(a) Window and sidebands"))
    # 入门部分先读质量谱，二维似然留到附录。
    fig0,ax=plt.subplots(figsize=(8.6,3.35),layout='constrained')
    ax.axvspan(123,127,color=O,alpha=.10)
    ax.bar(edges[:-1]+.5,counts,width=.88,color=np.where(center,O,B))
    ax.axhline(bh/4,color=G,ls='--',lw=1.6)
    for pos,lab in [(119,tr('左侧带','Left sideband')),(125,tr('峰区','Window')),(131,tr('右侧带','Right sideband'))]:
        total=n if pos==125 else counts[(edges[:-1]>=pos-4)&(edges[:-1]<pos+4)].sum()
        ax.text(pos,20.5,lab+'  '+str(total),ha='center',color=O if pos==125 else B,fontsize=14)
    ax.set(xticks=[115,119,123,127,131,135],xlim=(115,135),ylim=(0,23),
           xlabel=r"$m_{\gamma\gamma}$ (GeV)",ylabel=tr('每 1 GeV 的事件数','Events per GeV'))
    save(fig0,"mass_counts")
    ss=np.linspace(.001,53,320)
    bb=np.linspace(22,59,300)
    S,D=np.meshgrid(ss,bb)
    b.plot(ss, n-ss,ls="--",color=G,label=tr("只用峰区","Window only"))
    levels=[0,chi2.ppf(.683,2),chi2.ppf(.95,2)]
    b.contourf(S,D,dev(S,D),levels,colors=["#b2d9e9","#e7f2f7"])
    b.contour(S,D,dev(S,D),levels[1:],colors=[B,B],linewidths=[1.8,1])
    b.plot(ss,bprof(ss),color=O,label=r"$\widehat b(s)$")
    b.plot(sh,bh,"o",color=G)
    b.set(xlim=(0,53),ylim=(22,59),xlabel=tr("信号期望数","Signal")+" $s$",ylabel=tr("峰区背景期望数","Background")+" $b$")
    b.set_title(tr("（b）侧带排除了哪些背景？","(b) With sidebands"))
    b.legend(loc="upper right")
    save(fig,"01_windows")
    fig,(a,b)=pair()
    xs=np.linspace(0,52,521)
    a.plot(xs,q(xs),color=B,label=tr("剖面似然","Profile"))
    a.plot(xs,dev(xs,bh),color=O,ls="--",label=tr("固定背景","Fixed background"))
    for level in [1,lev]:
        a.axhline(level,color=G,lw=.95,ls=":")
        a.plot(interval(level),[level]*2,'o',color=B,ms=5)
    a.set(xlim=(0,52),ylim=(0,8),xlabel="$s$",ylabel=r"$-2\ln\lambda(s)$")
    a.set_title(tr("（a）背景的不确定性让区间变宽","(a) Profiling vs. fixing the background"))
    a.legend(loc="upper center",ncol=2)
    pdf=gamma.pdf(xs[:,None],j[None,:]+1)@weights
    b.plot(xs,pdf,color=T)
    b.fill_between(xs,pdf,where=(xs>=ppf(.16))&(xs<=ppf(.84)),color=T,alpha=.25)
    b.axvline(ppf(.5),color=T,lw=1.25,ls="--")
    b.text(20.5,.019,"68%",ha="center",bbox=dict(fc="white",ec="none",pad=3))
    b.set(xlim=(0,52),ylim=(0,.055),xlabel="$s$",ylabel=r"$p(s\mid n,m)$")
    b.set_title(tr("（b）边缘后验按面积给出区间","(b) Equal-tailed posterior interval"))
    save(fig,"02_intervals")


def coverage():
    # 背景为零的独立反例。对所有整数观测值求和，尾部截断误差小于 1e-13。
    s=np.linspace(.01,20,4000)
    k=np.arange(100)[:,None]
    q=2*(s-k+xlogy(k,k/s))
    pmf=poisson.pmf(k,s)
    assert np.max(np.abs(pmf.sum(axis=0)-1))<1.e-13
    fig,ax=plt.subplots(figsize=(9,3.35),layout="constrained")
    for c,color in [(1,B),(chi2.ppf(.95,1),O)]:
        prob=((q<=c)*pmf).sum(axis=0)
        target=chi2.cdf(c,1)
        ax.plot(s,prob,color=color,lw=1.35,label=rf"$q\leq {c:.2f}$")
        ax.axhline(target,color=color,linestyle="--",lw=1.15)
        print("coverage threshold",c)
        for mu in (.5,1.,3.,10.):
            qk=2*(mu-k+xlogy(k,k/mu))
            print(mu,poisson.pmf(k,mu)[qk<=c].sum())
    ax.set(xlim=(0,20),ylim=(.28,1.025),xticks=np.arange(0,21,2),
           xlabel=tr("真实期望计数","True mean count")+" $s$",ylabel=tr("实际覆盖率","Coverage"))
    ax.legend(loc="lower right",ncol=2)
    save(fig,"03_coverage")


def supernova():
    z=np.array([.025,.045,.07,.10,.15,.22,.30,.40,.52,.65,.80,1.00])
    sig=np.array([.055,.045,.04,.035,.035,.038,.04,.045,.05,.055,.065,.08])
    c=299792.458
    Href=70.
    # 64 点 Gauss-Legendre 求积；每一行对应一个红移上限。
    x,w=np.polynomial.legendre.leggauss(64)
    def mu(zz,om):
        zz=np.asarray(zz)
        zp=zz[...,None]*(x+1)/2
        integral=zz/2*np.sum(w/np.sqrt(1+om*((1+zp)**3-1)),axis=-1)
        return 25+5*np.log10((1+zz)*c/Href*integral)
    test=quad(lambda u:1/np.sqrt(1+.3*((1+u)**3-1)),0.,1.)[0]
    assert abs(mu(1.,.3)-(25+5*np.log10(2*c/Href*test))) < 1e-10
    rng=np.random.default_rng(42)
    sigma0=.025
    m=np.round(mu(z,.30)-19.30+rng.normal(0,sig)+rng.normal(0,sigma0),4)
    np.savetxt(DATA/"supernova.csv",np.c_[z,m,sig],header="z,m_standardized,sigma_independent",
               delimiter=",",comments="",fmt=["%.3f","%.4f","%.3f"])
    C=np.diag(sig**2)+sigma0**2
    one=np.ones_like(m)
    L=np.linalg.cholesky(C)
    W=lambda v: np.linalg.solve(L,v)
    u=W(one)
    A=u@u
    def fit(om):
        r=W(m-mu(z,om))
        eta=(u@r)/A
        return eta, np.sum((r-u*eta)**2)
    def q(om):return fit(om)[1]
    opt=minimize_scalar(q,bounds=(.01,.85),method="bounded",options={"xatol":1e-12})
    om=opt.x
    eta,minimum=fit(om)
    def bounds(f,mid,low,high,h):
        return (brentq(lambda x:f(x)-h,low,mid),brentq(lambda x:f(x)-h,mid,high))
    oo=np.linspace(.01,.85,841)
    ee,qq=np.array([fit(i) for i in oo]).T
    dq=qq-minimum
    def profile_eta(y):
        return minimize_scalar(lambda x:q(x)-minimum+A*(y-fit(x)[0])**2,
                               bounds=(.01,.85),method="bounded").fun
    print("Om,eta,chi2,dof,p",om,eta,minimum,len(m)-2,chi2.sf(minimum,len(m)-2))
    print("A, fixed eta standard err, independent only",A,1/np.sqrt(A),1/np.sqrt(sum(1/sig**2)))
    print("trial Om",[(x,fit(x)) for x in [.15,.25,.28,.30,.35,.5]])
    print("at Om=.3",mu(z,.3),fit(.3))
    print("calibration data", m)
    print("H0 10% shift",5*np.log10(1.1))
    deriv=(mu(z,om+.00001)-mu(z,om-.00001))/.00002
    J=np.stack([W(deriv),u],axis=1)
    cov=np.linalg.inv(J.T@J)
    print("Fisher",J.T@J,"cov",cov,"std",np.sqrt(np.diag(cov)),"corr",cov[0,1]/np.sqrt(cov[0,0]*cov[1,1]))
    print("projected information",[np.sum(((deriv[:i]-np.average(deriv[:i],weights=sig[:i]**-2))/sig[:i])**2) for i in (4,12)])
    M,sM=-19.30,.04
    Hbest=Href*10**((M-eta)/5)
    def prof_H(H,cal_error=sM):
        return minimize_scalar(lambda om:q(om)-minimum+
            (fit(om)[0]+5*np.log10(H/Href)-M)**2/(cal_error**2+1/A),
            bounds=(.01,.85),method="bounded").fun
    print("H0",Hbest)
    for h in (1.,chi2.ppf(.95,1)):
        print("level",h,"Om",bounds(lambda x:q(x)-minimum,om,.01,.85,h),
              "eta",bounds(profile_eta,eta,-20,-18.5,h),"H",bounds(prof_H,Hbest,45,100,h))
    print("residuals",m-mu(z,om)-eta)
    print("distance checks",[(zz,10**((mu(zz,.3)-25)/5)) for zz in (.1,.5,1.)])
    # 实验 2 用同一数据的前四个红移箱。共同偏移在剖面化后严格抵消。
    def low_z(x):
        r=m[:4]-mu(z[:4],x)
        r-=np.average(r,weights=sig[:4]**-2)
        return np.sum((r/sig[:4])**2)
    low=minimize_scalar(low_z,bounds=(oo[0],oo[-1]),method="bounded")
    x4=min((low.x,oo[0],oo[-1]),key=low_z)
    min4=low_z(x4)
    q4=lambda x:low_z(x)-min4
    print("Lab 2: four bins, optimum (check boundaries)",x4,
          "q at search limits",q4(oo[0]),q4(oo[-1]))
    for t in (1.,chi2.ppf(.95,1)):
        print("q threshold",t,"endpoints (None if outside search)",
              [brentq(lambda x:q4(x)-t,*sorted([x4,edge])) if q4(edge)>=t else None
               for edge in (oo[0],oo[-1])])
    # 实验 3 保持同一份星等表，改变独立标定的精度。
    for error in (.04,.02):
        print("Lab 3: sigma_M, H0 interval, Omega_m interval (q=1)",
              error,bounds(lambda H:prof_H(H,error),Hbest,45,100,1.),
              bounds(lambda x:q(x)-minimum,om,.01,.85,1.))
    fig,ax=plt.subplots(figsize=(8,4.1),layout="constrained")
    ax.plot(oo,[q4(x) for x in oo],color=O,ls="--",label=tr("最低四个红移箱","Four lowest bins"))
    ax.plot(oo,dq,color=B,label=tr("全部红移箱","All bins"))
    for t in (1.,chi2.ppf(.95,1)):
        ax.axhline(t,color=G,ls=":",lw=1.2)
    ax.set(xlim=(.01,.85),ylim=(0,7),xlabel=r"$\Omega_m$",ylabel=r"$\Delta\chi_p^2$")
    ax.legend(loc="upper right")
    save(fig,"lab_redshift")
    fig,(a,b)=pair()
    zz=np.geomspace(.02,1.10,240)
    a.plot(zz,mu(zz,om)+eta,color=B)
    a.errorbar(z,m,sig,fmt="o",ms=4.8,capsize=2.5,color=O)
    a.set(xscale="log",xlabel="$z$",ylabel=tr("标准化视星等","Standardized magnitude")+"  $m$ (mag)")
    a.set_title(tr("（a）哈勃图","(a) Hubble diagram"))
    for x0,col,style in [(0.15,T,"--"),(om,B,"-"),(.5,O,"-.")]:
        b.plot(zz,mu(zz,x0)+fit(x0)[0]-mu(zz,om)-eta,color=col,ls=style,
               label=rf"$\Omega_m={x0:.2f}$")
    b.errorbar(z,m-mu(z,om)-eta,sig,fmt="o",ms=4.5,color=G,capsize=2)
    b.set(xlabel="$z$",ylabel=tr("相对最佳拟合的星等差","Residual")+" (mag)",xlim=(0,1.07),ylim=(-.27,.30))
    b.legend(ncol=3,loc="upper center",fontsize=9.3,handlelength=1.5,columnspacing=.9)
    b.set_title(tr("（b）重新拟合截距，再看曲线形状","(b) Residuals after refitting the intercept"))
    save(fig,"04_hubble")
    fig,(a,b)=pair()
    levels=[0,chi2.ppf(.683,2),chi2.ppf(.95,2)]
    def contour(ax,x,y,q):
        ax.contourf(x,y,q,levels,colors=["#aed4e7","#e3f1f7"])
        ax.contour(x,y,q,levels[1:],colors=[B,B],linewidths=[1.7,1.1])
    y=np.linspace(eta-.135,eta+.135,360)
    contour(a,oo,y,dq+A*(y[:,None]-ee)**2)
    a.plot(oo,ee,ls="--",color=O)
    a.plot(om,eta,"o",color=G)
    a.set(xlim=(om-.16,om+.18),ylim=(y[0],y[-1]),xlabel=r"$\Omega_m$",ylabel=r"$\mathcal{M}$ (mag)")
    a.set_title(tr("（a）物质密度与截距的联合约束","(a) Joint constraints"))
    b.plot(oo,dq,color=B,label=tr("每点重拟合截距","Profiled intercept"))
    b.plot(oo,dq+A*(eta-ee)**2,color=O,ls="--",label=tr("固定最佳截距","Fixed intercept"))
    for h in [1,chi2.ppf(.95,1)]:
        b.axhline(h,color=G,ls=":",lw=1)
    b.set(xlim=(om-.16,om+.18),ylim=(0,9),xlabel=r"$\Omega_m$",ylabel=r"$\Delta\chi^2$")
    b.legend(loc="upper center",fontsize=10)
    b.set_title(tr("（b）固定截距会低估多少误差？","(b) Fixed vs. profiled"))
    save(fig,"05_shape")
    fig,axes=pair()
    H=np.linspace(58,83,390)
    MM=np.linspace(-19.76,-18.86,360)
    target=MM[:,None]-5*np.log10(H[None,:]/Href)
    # 对每个可观测的截距先优化 Omega_m，再一维插值。
    grid=np.linspace(target.min(),target.max(),690)
    curve=np.array([profile_eta(y) for y in grid])
    SN=np.interp(target,grid,curve)
    for ax,cal in zip(axes,[False,True]):
        qmap=SN+((MM[:,None]-M)/sM)**2 if cal else SN
        contour(ax,H,MM,qmap)
        ax.plot(H,eta+5*np.log10(H/Href),color=O,ls="--",lw=1.4)
        if cal:
            ax.axhline(M,color=G,ls=":",lw=1.5)
            ax.plot(Hbest,M,"o",color=G)
        ax.set(xlim=(58,83),ylim=(MM.min(),MM.max()),xlabel=r"$H_0\ ({\rm km\,s^{-1}\,Mpc^{-1}})$",ylabel=r"$M_B$ (mag)")
    axes[0].set_title(tr("（a）仅用超新星，沿虚线等价","(a) Supernovae only"))
    axes[1].set_title(tr("（b）加入独立的绝对星等标定","(b) With independent calibration"))
    save(fig,"06_calibration")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).resolve().parents[2])
    root=parser.parse_args().out
    FIG=root/"figures"/"parameter_estimation"
    DATA=root/"code"/"parameter_estimation"
    for dest in (FIG,DATA):
        dest.mkdir(exist_ok=True,parents=True)
    foundations()
    on_off()
    coverage()
    supernova()

