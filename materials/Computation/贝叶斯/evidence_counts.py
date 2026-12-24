"""第 5.1.2 节。比较有限和与原始联合概率的数值积分，模型参数见正文。"""
import numpy as np
from scipy.special import gammaln, logsumexp, xlogy
from scipy.integrate import quad

n,m,tau,lam = 60,160,4.,.01

def finite_sum(S):
    j = np.arange(n+1)
    a = 1+tau+lam
    terms = (gammaln(n+1)-gammaln(n-j+1)
             +gammaln(m+n-j+1)-gammaln(m+n+1)
             +j*np.log(a)-np.log(S)-(j+1)*np.log1p(1/S))
    return np.exp(logsumexp(terms))

def ratio_by_integration(S):
    # 同时除以两区泊松似然的共同最大值，避免数值下溢。
    def relative(s,b):
        return np.exp(xlogy(n,(s+b)/n)+n-s-b+xlogy(m,tau*b/m)+m-tau*b-lam*b)
    def integrate(fun, cuts):
        edges = [0.,*cuts,np.inf]
        return sum(quad(fun,x,y,epsabs=1e-12,epsrel=1e-10)[0]
                   for x,y in zip(edges,edges[1:]))
    def inner(b):
        return integrate(lambda s: relative(s,b)*np.exp(-s/S)/S,[20,80])
    return integrate(inner,[40,80])/integrate(lambda b:relative(0,b),[40,80])

if __name__ == '__main__':
    print("S    B10(sum)     B10(integral)")
    for S in (5,20,100,1000):
        x,y=finite_sum(S),ratio_by_integration(S)
        print(f'{S:4} {x:12.8f} {y:12.8f}')
        np.testing.assert_allclose(x,y,rtol=1e-8)
