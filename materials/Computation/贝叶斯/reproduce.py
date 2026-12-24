"""运行 python reproduce.py。仅需 NumPy、SciPy 和 Matplotlib。"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from scipy.stats import norm,chi2
from scipy.integrate import cumulative_trapezoid, trapezoid
from scipy.signal import correlate
out=Path(__file__).resolve().parent/'fig_bayes_course'
out.mkdir(exist_ok=True)
fonts={f.name for f in fm.fontManager.ttflist}
cn=next((f for f in ['Heiti TC','Heiti SC','PingFang SC','Noto Sans CJK SC','Microsoft YaHei','SimHei','Source Han Sans SC'] if f in fonts),'DejaVu Sans')
print(cn)
blue,red,green='#22588B','#C45128','#008478'
plt.rcParams.update({'font.family':[cn,'DejaVu Sans'],'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9baebb','axes.labelcolor':'#233b50','axes.titlecolor':'#173958','axes.titlepad':11,'axes.grid':True,'grid.alpha':.16,'legend.frameon':False,'legend.fontsize':10,'font.size':11,'lines.linewidth':2.1,'axes.prop_cycle':plt.cycler(color=[blue,red,green])})
def panels():
    return plt.subplots(1,2,figsize=(10.8,3.7),layout='constrained')[1]
def save(name):
    plt.savefig(out/(name+'.png'),dpi=180)
    plt.close()
a,b=panels()
s=np.array([1,1,-1,-1])
d=np.array([1.4,.6,-.2,-1.8])
y=d@s/(s@s)
u=1/np.linalg.norm(s)
m,v=y/(1+u*u),1/(1+u**-2)
assert np.isclose(y,1) and np.isclose(v,.2)
x=np.linspace(-3,4,800)
for z,t,l in [(0,1,'先验'),(y,u,'归一化似然'),(m,np.sqrt(v),'后验')]:
    a.plot(x,norm.pdf(x,z,t),label=l)
a.legend(loc='upper left')
a.set(title='同一组数据如何改变判断？',xlabel='带符号振幅 A',ylabel='概率密度')
for t,l in [(np.sqrt(v),'振幅'),(np.sqrt(1+v),'新读数')]:
    p=norm.pdf(x,m,t)
    b.plot(x,p,label=l)
    b.fill_between(x,0,p,where=abs(x-m)<1.645*t,alpha=.16)
b.legend()
b.set(title='各自的中央 90% 区间',xlabel='振幅或下一次读数',ylabel='概率密度')
save('01_update')
a,b=panels()
x=np.linspace(100,1000,4001)
for w,l in [(np.ones_like(x),'距离均匀'),(x**2,'体积均匀')]:
    a.plot(x,w/trapezoid(w,x),label=l)
    p=w*norm.pdf(400,x,.2*x)
    p/=trapezoid(p,x)
    q=np.interp([.05,.5,.95],cumulative_trapezoid(p,x,initial=0),x)
    print(l,q)
    b.plot(x,p,label=l)
    b.axvline(q[1],color=b.lines[-1].get_color(),ls=':',lw=1.6)
for ax,t in [(a,'观测前的距离分布'),(b,'观测值为 400 Mpc 时的后验')]:
    ax.legend(loc='upper left' if ax==a else 'upper right')
    ax.set(title=t,xlabel='光度距离 (Mpc)',ylabel=r'概率密度 ($\mathrm{Mpc}^{-1}$)',xlim=(100,1000),ylim=(0,None))
save('02_distance')
a,b=panels()
f=np.geomspace(10,1000,1500)
ps=(70/f)**4+1+(f/200)**2
a.loglog(f,ps,label='相对噪声功率谱')
a.loglog(f,(f/70)**(-7/3),label='相对信号功率谱形状')
a.legend()
a.set(title='教学模型中的两个频谱',xlabel='频率 (Hz)',ylabel='相对量（独立标度）')
w=f**(-4/3)/ps
c=cumulative_trapezoid(w,np.log(f),initial=0)
print('frequency',f[w.argmax()],np.interp(.5*c[-1],c,f))
b.semilogx(f,w/w.max(),label='每单位对数频率贡献（峰值归一）')
b.semilogx(f,c/c[-1],label='累计占比')
b.legend(loc='upper left',bbox_to_anchor=(0,1.02))
b.set(title=r'哪些频率贡献了 $\rho^2$？',xlabel='频率 (Hz)',ylabel='归一化贡献或占比',ylim=(0,1.36))
save('03_psd')
a,b=panels()
x=np.linspace(-7.5,7.5,501)
X,Y=np.meshgrid(x,x)
for ax,r in [(a,0),(b,.95)]:
    h=X**2+Y**2+2*r*X*Y
    levels=chi2.ppf([.5,.9],2)
    ax.contourf(X,Y,h,levels=[0,*levels],colors=['#72b8bb','#d9edee'])
    ax.contour(X,Y,h,levels=levels,colors=[green,blue])
    ax.axhline(0,color=red,ls='--',lw=1)
    ax.set(title=rf'模板重叠 $r={r}$',xlabel=r'$\Delta A_1$',ylabel=r'$\Delta A_2$',aspect='equal')
save('04_overlap')
a,b=panels()
def mh(step):
    rng=np.random.default_rng(2412)
    z=0.
    chain=[]
    for j in range(31000):
        t=z+step*rng.normal()
        if np.log(rng.random())<(z*z-t*t)/2:
            z=t
        chain.append(z)
    return np.array(chain[1000:])
for step in [.15,2.4,15]:
    z=mh(step)
    p=np.mean(np.diff(z)!=0)
    ac=correlate(z-z.mean(),z-z.mean(),method='fft')[len(z)-1:]
    ac/=ac[0]
    print(step,p,z.mean(),z.std(),ac[1])
    a.plot(z[:160],lw=1.25,label=f'{step:g}  ({p:.0%})')
    b.plot(ac[:81],label=f'{step:g}')
a.set(title='步长与接受率',xlabel='采样步',ylabel='标准化振幅',ylim=(-4,5))
a.legend(ncol=3,loc='upper center')
b.set(title='链多久才忘记当前位置？',xlabel='滞后步数',ylabel='样本自相关')
b.legend(title='提议步长')
save('05_mh')
a,b=panels()
t=np.linspace(.001,12,1500)
B=np.exp((y/u)**2/2*t*t/(1+t*t))/np.sqrt(1+t*t)
a.plot(t,B)
a.axhline(1,ls='--',color=red)
a.scatter(2,np.exp(1.6)/np.sqrt(5),color=green,zorder=5)
a.set(title='保持观测信噪比为 2',xlabel=r'先验宽度比 $\tau/\sigma_A$',ylabel=r'贝叶斯因子 $B_{10}$')
z=np.linspace(0,9,1500)
L=np.exp(-.5*(np.exp(-z)/.05)**2)
b.plot(z,L,label='似然')
b.plot(z,L*np.exp(-z)/(.05*np.sqrt(np.pi/2)),label='归一化证据贡献')
b.set(title='越接近峰顶，剩余体积越小',xlabel=r'$-\ln X$',ylabel='似然或贡献密度')
b.legend(loc='center right')
save('06_evidence')
a,b=panels()
c=np.linspace(-1,1,401)
D=np.linspace(120,740,400)
C,R=np.meshgrid(c,D)
p=(1+C*C)*200/R
q=400*C/R
for ax,h,label in [(a,(p-.68)**2,'只测量加偏振'),(b,(p-.68)**2+(q-.6)**2,'同时测量两个偏振')]:
    ax.contourf(C,R,h/.04**2,[0,1,4,9],colors=['#165782','#5ca9ac','#d3e9e6'])
    ax.scatter(.6,400,marker='*',s=115,color=red,zorder=4)
    ax.set(title=label,xlabel=r'$\cos\iota$',ylabel='光度距离 (Mpc)')
save('07_polarization')
a,b=panels()
t=np.linspace(0,1,1500)
a.plot(t,np.cos(20*np.pi*t),label='10 Hz')
a.plot(t,np.cos(20.4*np.pi*t),label='10.2 Hz',lw=1.5)
a.set(title='观测 1 秒的两个同初相模板',xlabel='时间 (s)',ylabel='相对振幅',ylim=(-1.2,1.6))
a.legend(ncol=2,loc='upper right')
x=np.linspace(0,3,600)
b.plot(x,abs(np.sinc(x)))
b.scatter([.2,1],[np.sinc(.2),0],color=red,zorder=4)
b.set(title='矩形观测窗下的复模板重叠',xlabel=r'$\Delta f\,T$',ylabel='重叠的模')
save('08_time')
