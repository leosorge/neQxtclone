"""Numerical invariants, not physical hardware validation."""
import unittest
import numpy as np
from twin import Twin, Parameters

class TestTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=Twin()
        cls.dc=cls.t.dc_profile(0)
        cls.x,cls.err=cls.t.equilibrium(0,cls.dc)
    def test_dc_mirror_and_laplace(self):
        t=self.t
        for pos in (-200,-97,0,82,200):
            dc=t.dc_profile(pos)
            self.assertEqual(len(dc),38)
            np.testing.assert_allclose(dc[:19],dc[19:],atol=1e-13)
            _,g,h=t.field([[pos*1e-6/t.ell,0,0]],dc,True)
            np.testing.assert_allclose(g,0,atol=1e-8)
            self.assertAlmostEqual(h[0,0,0],1,places=8)
            self.assertAlmostEqual(h[0,1,1],h[0,2,2],places=8)
            self.assertAlmostEqual(np.trace(h[0])-2*t.rf_ratio2,0,places=8)
    def test_field_derivatives(self):
        t=self.t;p=np.array([[.4,.15,-.2]])
        _,g,H=t.field(p,self.dc,True);eps=1e-4
        for j in range(3):
            v=np.zeros(3);v[j]=eps
            u1,g1=t.field(p+v,self.dc);u0,g0=t.field(p-v,self.dc)
            np.testing.assert_allclose((u1-u0)/(2*eps),g[:,j],rtol=1e-5,atol=1e-7)
            np.testing.assert_allclose((g1-g0)/(2*eps),H[:,:,j],rtol=1e-5,atol=1e-7)
    def test_equilibrium_and_modes(self):
        t=self.t;x=self.x
        self.assertLess(self.err,1e-8)
        np.testing.assert_allclose(x,-x[::-1],atol=1e-9)
        self.assertGreater(np.min(np.diff(x)),0)
        H=t.hessian(x,self.dc)
        np.testing.assert_allclose(H,H.T,atol=1e-12)
        self.assertGreater(np.linalg.eigvalsh(H).min(),0)
        modes=t.modes(x,self.dc)
        self.assertEqual(sum(len(f) for f,_,_ in modes.values()),36)
        for f,Q,l in modes.values():
            np.testing.assert_allclose(Q.T@Q,np.eye(12),atol=1e-10)
            self.assertGreater(f.min(),0)
    def test_full_hessian_finite_difference(self):
        t=self.t;p=np.column_stack([self.x,np.zeros((12,2))])
        H=t.hessian(self.x,self.dc)
        # Compare analytical full Hessian against second energy differences
        v=np.random.default_rng(217).normal(size=(12,3));v/=np.linalg.norm(v)
        eps=1e-3
        deriv=(t.total_energy(p+eps*v,self.dc)-2*t.total_energy(p,self.dc)+t.total_energy(p-eps*v,self.dc))/eps**2
        self.assertAlmostEqual(deriv,v.ravel()@H@v.ravel(),places=3)
    def test_stability_along_path(self):
        t=self.t
        for pos in np.linspace(0,200,21):
            dc=t.dc_profile(pos);x,err=t.equilibrium(pos,dc,self.x+pos*1e-6/t.ell)
            self.assertLess(err,1e-8)
            self.assertGreater(np.linalg.eigvalsh(t.hessian(x,dc)).min(),0)
    def test_shuttle_no_motion_and_long_transport(self):
        t=self.t
        r=t.shuttling(20,0)
        np.testing.assert_allclose(r["positions_um"],np.tile(self.x*t.ell*1e6,(201,1)),atol=1e-7)
        a=t.shuttling(10);b=t.shuttling(100)
        self.assertLess(abs(b["residual_com_nm"]),abs(a["residual_com_nm"]))
        self.assertLess(sum(b["equivalent_quanta"]),sum(a["equivalent_quanta"]))
        self.assertGreater(b["min_spacing_um"],0)
        self.assertLess(abs(b["com_um"][-1]-200),.02)
    def test_interpolation_convergence(self):
        a=self.t.shuttling(100)
        b=Twin(Parameters(frames=401)).shuttling(100)
        self.assertLess(abs(a["residual_com_nm"]-b["residual_com_nm"]),.005)
        self.assertLess(abs(sum(a["equivalent_quanta"])-sum(b["equivalent_quanta"])),.00002)
if __name__=="__main__":unittest.main(verbosity=2)
