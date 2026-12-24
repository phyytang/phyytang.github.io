"""Generate data tables for the DFT lecture-note figures (atomic units)."""
import numpy as np

# 1) homogeneous electron gas: energies per electron vs density n (bohr^-3)
n = np.linspace(1e-4, 0.1, 300)
kF = (3*np.pi**2*n)**(1/3)
ekin = 0.3*kF**2                                   # 3/5 eF
ex = -0.75*(3/np.pi)**(1/3)*n**(1/3)               # exchange per electron
rs = (3/(4*np.pi*n))**(1/3)
ec = np.where(rs < 1,
              0.0311*np.log(rs) - 0.0480 + 0.002*rs*np.log(rs) - 0.0116*rs,
              -0.1423/(1 + 1.0529*np.sqrt(rs) + 0.3334*rs))   # Perdew-Zunger
np.savetxt("heg.dat", np.c_[n, ekin, ex, ex+ec], header="n kin x xc", comments="", fmt="%.6f")

# 2) H2+ LCAO total energy vs d (bohr)
d = np.linspace(0.8, 10, 300)
S = np.exp(-d)*(1 + d + d**2/3)
h = -np.exp(-d)*(1 + d)
g = -1/d + np.exp(-2*d)*(1 + 1/d)
E = -0.5 + (h + g)/(1 + S) + 1/d
np.savetxt("h2plus.dat", np.c_[d, E], header="d E", comments="", fmt="%.6f")
print("H2+ minimum:", d[E.argmin()], E.min())

# 3) nucleus vs electron ground-state probability densities |psi|^2 in V = C x^2 (C chosen so the electron sigma ~ 1 bohr)
C = 0.5; M_pb = 207.2*1822.888
x = np.linspace(-3, 3, 1201)
def psi(M):
    s = (2*C*M)**(-0.25)
    return (np.pi*s**2)**(-0.25)*np.exp(-x**2/(2*s**2))
np.savetxt("wavefunctions.dat", np.c_[x, 10*psi(1.0)**2, psi(M_pb)**2, 2*C*x**2], header="x e10 pb V", comments="", fmt="%.6f")

# 4) sparsity of the finite-difference Hamiltonian with periodic BCs
for Np in (5, 10):
    N = Np**3
    idx = lambda p, q, r: (p % Np) + (q % Np)*Np + (r % Np)*Np*Np
    rows = []
    for r in range(Np):
        for q in range(Np):
            for p in range(Np):
                i = idx(p, q, r)
                for dp, dq, dr in [(0,0,0),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]:
                    rows.append((idx(p+dp, q+dq, r+dr), N-1-i))
    np.savetxt(f"sparsity_Np{Np}.dat", np.array(sorted(set(rows))), header="col row", comments="", fmt="%d")
