"""neQxtclone V2.18 — reduced secular-motion digital twin, NOT Gen1 CAD.
SI physical constants; all geometric and drive parameters are hypothetical.
Coordinates x=axial, y/z=radial. Numerical coordinates scaled by Coulomb length.
38 DC influence functions (external point-source proxies), ideal RF quadrupole.
"""
from dataclasses import dataclass, asdict
import numpy as np
from scipy.constants import elementary_charge as E, atomic_mass, epsilon_0, hbar
from scipy.optimize import root
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline

M=39.962590863*atomic_mass - 9.1093837139e-31 # approx isotope Ca-40 ion mass
K=E**2/(4*np.pi*epsilon_0)

@dataclass(frozen=True)
class Parameters:
    ions: int=12
    segments_per_row: int=19
    pitch_um: float=200.0       # hypothesis
    half_gap_um: float=150.0    # effective distance to DC proxy / RF r0
    influence: float=0.20       # dimensionless, UNCALIBRATED DC efficiency
    axial_MHz: float=0.35
    rf_MHz: float=34.0
    mathieu_q: float=0.25
    distance_um: float=200.0
    frames: int=201

class Twin:
    def __init__(self,p=Parameters()):
        self.p=p
        if not (2<=p.ions<=12 and p.segments_per_row==19 and p.pitch_um>0 and p.half_gap_um>0
                and 0<p.influence<=1 and p.axial_MHz>0 and p.rf_MHz>0 and 0<p.mathieu_q<=0.3
                and p.frames>=31 and abs(p.distance_um)<=p.pitch_um*4):
            raise ValueError("outside reduced-model scope")
        self.wx=2*np.pi*p.axial_MHz*1e6
        self.Omega=2*np.pi*p.rf_MHz*1e6
        self.wrf=p.mathieu_q*self.Omega/(2*np.sqrt(2))
        self.ell=(K/(M*self.wx**2))**(1/3)
        self.u0=M*self.wx**2*self.ell**2
        self.d=p.half_gap_um*1e-6/self.ell
        self.rf_ratio2=(self.wrf/self.wx)**2
        self.rf_peak=p.mathieu_q*M*(p.half_gap_um*1e-6)**2*self.Omega**2/(2*E)
        x=np.arange(-(p.segments_per_row//2),p.segments_per_row//2+1)*p.pitch_um*1e-6/self.ell
        self.centers=np.vstack([np.column_stack([x,np.full_like(x,y),np.zeros_like(x)]) for y in (-self.d,self.d)])
        self.gain=p.influence*self.d*E/self.u0
        # Penalize large and rough voltages on each row.
        D=np.diff(np.eye(p.segments_per_row),n=2,axis=0)
        self.reg_inv=np.linalg.inv(np.eye(p.segments_per_row)+0.4*D.T@D)

    def dc_profile(self,x_um):
        """38 effective coefficients (V); equal rows = mirror symmetry.
        Fit gradient=0, local axial curvature=1, axial cubic=0, radial
        curvature difference=0. All constraints in scaled energy units.
        Smooth minimum-norm solution; not actual electrode potentials.
        """
        x=x_um*1e-6/self.ell
        r=np.array([x,0,0])-self.centers
        dx,dy,dz=r.T
        s=np.linalg.norm(r,axis=1)
        A=self.gain*np.vstack([-dx/s**3,3*dx**2/s**5-1/s**3,
                               9*dx/s**5-15*dx**3/s**7,3*(dy**2-dz**2)/s**5])
        # columns combined because the two rows share coefficients in model
        n=self.p.segments_per_row
        A=A[:,:n]+A[:,n:]
        # Row normalization prevents derivative units/scale from conditioning solve.
        norms=np.linalg.norm(A,axis=1)
        B=A/norms[:,None]
        rhs=np.array([0,1,0,0])/norms
        W=self.reg_inv
        u=W@B.T@np.linalg.solve(B@W@B.T,rhs)
        residual=np.max(np.abs(A@u-np.array([0,1,0,0])))
        if residual>1e-7: raise RuntimeError("DC fit residual")
        return np.tile(u,2)

    def field(self,positions,dc,with_hessian=False):
        """Potential energy / u0, gradient wrt position / ell, optional Hessian."""
        p=np.atleast_2d(positions)
        r=p[:,None,:]-self.centers[None,:,:]
        s=np.linalg.norm(r,axis=2)
        if np.min(s)<0.05*self.d: raise ValueError("outside secular proxy region")
        a=self.gain*np.asarray(dc)
        U=np.sum(a[None,:]/s,axis=1)+.5*self.rf_ratio2*np.sum(p[:,1:]**2,axis=1)
        g=np.sum(-a[None,:,None]*r/s[:,:,None]**3,axis=1)
        g[:,1:]+=self.rf_ratio2*p[:,1:]
        if not with_hessian: return U,g
        H=np.sum(a[None,:,None,None]*(3*r[:,:,:,None]*r[:,:,None,:]/s[:,:,None,None]**5-
                     np.eye(3)[None,None,:,:]/s[:,:,None,None]**3),axis=1)
        H+=np.diag([0,self.rf_ratio2,self.rf_ratio2])[None,:,:]
        return U,g,H

    def axial_gradient(self,x,dc):
        # Vectorized, avoids diagonal self interactions.
        dx=x[:,None]-self.centers[None,:,0]
        s=(dx**2+self.d**2)**.5
        g=np.sum(-self.gain*dc[None,:]*dx/s**3,axis=1)
        diff=x[:,None]-x[None,:]
        d=np.abs(diff)
        np.fill_diagonal(d,np.inf)
        return g-np.sum(diff/d**3,axis=1)

    def equilibrium(self,x_um,dc=None,initial=None):
        dc=self.dc_profile(x_um) if dc is None else dc
        center=x_um*1e-6/self.ell
        n=self.p.ions
        init=center+np.linspace(-2.8,2.8,n) if initial is None else initial
        sol=root(lambda x:self.axial_gradient(x,dc),init,tol=1e-11)
        err=np.max(np.abs(self.axial_gradient(sol.x,dc)))
        if err>1e-8 or not np.all(np.diff(sol.x)>0):
            raise RuntimeError(f"equilibrium failed: residual {err}")
        return sol.x,err

    def hessian(self,x,dc):
        """Full 3N Hessian from analytic trap and Coulomb derivatives."""
        p=np.column_stack([x,np.zeros_like(x),np.zeros_like(x)])
        _,_,h=self.field(p,dc,True)
        n=len(x); H=np.zeros((3*n,3*n))
        for i in range(n):
            a=slice(3*i,3*i+3); H[a,a]=h[i]
            for j in range(i):
                b=slice(3*j,3*j+3); r=p[i]-p[j]; d=np.linalg.norm(r)
                C=3*np.outer(r,r)/d**5-np.eye(3)/d**3
                H[a,a]+=C; H[b,b]+=C; H[a,b]-=C; H[b,a]-=C
        return H

    def modes(self,x,dc):
        H=self.hessian(x,dc)
        n=len(x); out={}
        for i,axis in enumerate("xyz"):
            ids=np.arange(i,3*n,3)
            vals,vecs=np.linalg.eigh(H[np.ix_(ids,ids)])
            # Negative eigenvalues denote instability, not imaginary data silently hidden.
            f=np.sign(vals)*np.sqrt(np.abs(vals))*self.wx/(2*np.pi*1e6)
            out[axis]=(f,vecs,vals)
        return out

    def total_energy(self,p,dc):
        U,g=self.field(p,dc)
        r=p[:,None,:]-p[None,:,:];d=np.linalg.norm(r,axis=2)
        np.fill_diagonal(d,np.inf)
        return float(np.sum(U)+.5*np.sum(1/d))

    def shuttling(self,duration_us=50,distance_um=None):
        if not 1<=duration_us<=1000: raise ValueError("transport duration 1..1000 us")
        distance=self.p.distance_um if distance_um is None else distance_um
        if abs(distance)>self.p.pitch_um*4:raise ValueError("distance outside modeled zone")
        t=np.linspace(0,1,self.p.frames)
        xref=distance*(10*t**3-15*t**4+6*t**5)
        V=np.array([self.dc_profile(v) for v in xref])
        # In a real controller, each frame needs a DAC update and filtering.
        interp=CubicSpline(t,V,axis=0,bc_type="clamped")
        x0,_=self.equilibrium(0,V[0])
        xend,_=self.equilibrium(distance,V[-1],x0+distance*1e-6/self.ell)
        n=len(x0); T=duration_us*1e-6*self.wx
        def rhs(tau,u):
            return np.r_[u[n:],-self.axial_gradient(u[:n],interp(np.clip(tau/T,0,1)))]
        s=solve_ivp(rhs,(0,T),np.r_[x0,np.zeros(n)],t_eval=t*T,method="DOP853",
                    rtol=2e-10,atol=2e-11,max_step=0.5)
        if not s.success:raise RuntimeError(s.message)
        final=s.y[:n,-1]; vel=s.y[n:,-1]
        f,Q,l=self.modes(xend,V[-1])["x"]
        if np.min(l)<=0:raise RuntimeError("unstable final well")
        a=Q.T@(final-xend); b=Q.T@vel
        Em=.5*self.u0*(b*b+l*a*a)
        n_equiv=Em/(hbar*2*np.pi*f*1e6)
        return dict(duration_us=duration_us,time_us=t*duration_us,target_um=xref,
                    positions_um=s.y[:n].T*self.ell*1e6, voltages=V,
                    com_um=np.mean(s.y[:n],axis=0)*self.ell*1e6,
                    end_equilibrium_um=xend*self.ell*1e6,
                    residual_com_nm=(np.mean(final-xend))*self.ell*1e9,
                    residual_velocity_ms=np.mean(vel)*self.ell*self.wx,
                    residual_energy_J=float(np.sum(Em)),
                    equivalent_quanta=n_equiv, min_spacing_um=float(np.min(np.diff(s.y[:n].T,axis=1))*self.ell*1e6))
