"""第 3.6—3.8 节与第 4 节。Python 3 + NumPy、SciPy、Matplotlib。
与 fit_examples.py 放在一起。用 --out 指定输出根目录，--scale 调节测长提议尺度。
"""
import argparse
from pathlib import Path
import numpy as np
from scipy.stats import chi2, norm, rankdata
from scipy.special import xlogy
from fit_examples import B, O, G, T, plt, tr, pair

def sample(logp, starts, proposal, seed, warm=3000, steps=40000):
    """每一行是一条独立的链，行向量右乘 proposal.T。拒绝时保留旧状态。"""
    rng=np.random.default_rng(seed)
    x=np.array(starts,dtype=float)
    score=logp(x)
    chain=np.empty((warm+steps,*x.shape))
    accept=0
    for i in range(warm+steps):
        y=x+rng.standard_normal(x.shape)@proposal.T
        sy=logp(y)
        take=np.log(rng.random(len(x))) < sy-score
        score[take]=sy[take]
        x[take]=y[take]
        chain[i]=x
        if i>=warm:
            accept+=take.sum()
    return chain[warm:].transpose(1,0,2),accept/(steps*len(x))

def rhat(x):
    """秩归一化分裂 R-hat，取原变量与折叠变量的较大值。"""
    split=np.concatenate(np.split(x,2,axis=1))
    def calc(y):
        z=norm.ppf((rankdata(y).reshape(y.shape)-.375)/(y.size+.25))
        within=z.var(axis=1,ddof=1).mean()
        return np.sqrt(1-1/z.shape[1]+z.mean(axis=1).var(ddof=1)/within)
    return max(calc(split),calc(abs(split-np.median(split))))

def summary(name,chain,rate):
    print(name,'acceptance',rate)
    for i in range(2):
        x=chain[:,:,i]
        # 分批均值法估计均值的 MCSE。批长应远超相关时间。
        batches=x.reshape(-1,500).mean(axis=1)
        se=batches.std(ddof=1)/np.sqrt(len(batches))
        print(i,'mean, Rhat, MCSE, ESS(mean)',x.mean(),rhat(x),se,x.var(ddof=1)/se**2)
        for p in [.67,.682689492,.95]:
            print(p,np.quantile(x,[(1-p)/2,(1+p)/2]))
    return chain.reshape(-1,2)

def length(x):
    t,d=x.T
    return -.5*(((t+d-10.1)/.1)**2+(d/.1)**2)

def counts(x):
    s,b=x.T
    ok=(s>=0)&(b>0)
    out=np.full(len(s),-np.inf)
    u=s[ok]+b[ok]
    out[ok]=xlogy(60,u)-u+xlogy(160,4*b[ok])-4*b[ok]
    return out

def main(root,scale):
    figdir=root/'figures'/'parameter_estimation'
    figdir.mkdir(parents=True,exist_ok=True)
    for p in [.67,.682689492,.90,.95,.954499736,.99]:
        print('thresholds',p,chi2.ppf(p,[1,2,3,4]))
    chain,rate=sample(length,[[9.6,.3],[10.6,-.4],[10,.25],[10.2,-.2]],
                      scale*np.array([[.1,-.1],[0,.1]]),2718)
    pts=summary('length',chain,rate)
    theta=pts[:,0]
    sig=np.sqrt(.02)
    q=-2*length(pts)
    print('joint q quantiles',np.quantile(q,[.67,.682689492,.95]))
    print('joint proportions',[(p,np.mean(q<=chi2.ppf(p,2))) for p in [.67,.682689492,.95]])
    fig,(a,b)=pair()
    for k,c in enumerate([B,O,T,'#815397']):
        a.plot(chain[k,:220,0],color=c,lw=1,alpha=.82,label=str(k+1))
    a.set(xlabel=tr('预热后的步数','Step after warmup'),ylabel=r'$\theta$ (cm)',xlim=(0,220))
    a.set_title(tr('（a）四条链的前 220 步','(a) Four chains after warmup'))
    a.axhline(10.1,color=G,lw=1,ls='--')
    b.hist(theta,bins=68,density=True,color='#bbdbe7',label=tr('链样本','Samples'))
    xx=np.linspace(9.5,10.7,501)
    b.plot(xx,norm.pdf(xx,10.1,sig),color=B,label=tr('解析解','Exact'))
    for y in np.quantile(theta,[.025,.975]):
        b.axvline(y,ls='--',lw=1.6,color=O)
    b.set(xlabel=r'$\theta$ (cm)',ylabel=tr('边缘概率密度','Marginal density')+r' ($\mathrm{cm}^{-1}$)',xlim=(9.5,10.7))
    b.set_title(tr('（b）杆长的边缘后验与 95% 区间','(b) Marginal posterior and 95% interval'))
    b.legend(loc='upper left',fontsize=9)
    fig.savefig(figdir/'mcmc_trace.png',dpi=178)
    plt.close(fig)
    fig,(a,b)=pair()
    a.scatter(*pts[::50].T,s=5,alpha=.14,color=G,edgecolors='none')
    angle=np.linspace(0,2*np.pi,500)
    for p,c,style in [(.67,T,'-'),(.95,B,'--')]:
        r=.1*np.sqrt(chi2.ppf(p,2))
        a.plot(10.1+r*(np.cos(angle)-np.sin(angle)),r*np.sin(angle),color=c,ls=style,label=f'{p:.0%}')
    a.set(xlim=(9.60,10.60),ylim=(-.35,.35),xlabel=r'$\theta$ (cm)',ylabel=r'$\delta$ (cm)')
    a.set_title(tr('（a）杆长与零点的联合区域','(a) Joint regions'))
    a.legend(ncol=2,loc='upper right')
    dx=xx-10.1
    for h,width,c,lab in [(1,.1*norm.ppf(.975),O,tr('已知零点','Known offset')),
                            (2,sig*norm.ppf(.975),T,tr('单参数区间','One parameter')),
                            (3,sig*np.sqrt(chi2.ppf(.95,2)),B,tr('联合区域投影','Projection'))]:
        b.errorbar(10.1,h,xerr=width,color=c,fmt='o',capsize=6,lw=3)
        for sign in [-1,1]:
            y=10.1+sign*width
            b.text(y,h+.21,f'{y:.3f}',ha='center',color=c,fontsize=10)
        b.text(10.1,h-.32,lab,ha='center',fontsize=11)
    b.set(xlim=(9.65,10.55),ylim=(.42,3.55),yticks=[],xlabel=r'$\theta$ (cm)')
    b.set_title(tr('（b）三种 95% 范围为何不同？','(b) Three different 95% ranges'))
    fig.savefig(figdir/'joint_regions.png',dpi=178)
    plt.close(fig)
    dip,rate=sample(counts,[[1,55],[40,28],[5,30],[32,48]],
                    np.array([[11.,-4.],[0.,4.8]]),31415)
    s=summary('diphoton',dip,rate)[:,0]
    print('Exact reference 95% for s: 5.4802, 38.0616; empirical coverage of posterior mass',
          np.mean((s>=5.4802)&(s<=38.0616)))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument('--scale',type=float,default=1.65)
    args=parser.parse_args()
    if args.scale<=0:
        parser.error('scale must be positive')
    main(args.out,args.scale)

