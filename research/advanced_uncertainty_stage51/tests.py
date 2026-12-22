from .engine import *
from . import engine as e
from .bounds import bounds
from .verify import score
import unittest,io,math
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init()
        cls.b=next(iter(e.static.values()))
    def test_lock(self):
        self.assertEqual(len(e.profiles),60)
        self.assertEqual(set(e.profiles),set(read(S/'profile_splits.json')['development']))
    def test_baseline(self):
        self.assertEqual(sum(b.n for b in e.static.values()),28545)
        self.assertEqual(len(e.baseline),60)
    def test_stream(self):
        for k in ['test','geo','decile','K5','band','uniform20']:
            a,p=w.draw(k,1)
            self.assertTrue(np.array_equal(p,w.draw(k,1)[1]))
            self.assertTrue(np.all(a*p>0))
    def test_alignment(self):
        self.assertEqual(len(w.sources['test']),2291)
        self.assertEqual(len(w.sources['rf']),2289)
        for i in [0,1000,2288]:
            r=w.sources['cat'][i]
            self.assertEqual(r['actual'],w.sources['rf'][i]['actual'])
            self.assertAlmostEqual(np.exp(np.log(r['predicted']/r['actual']))*r['ratio'],1)
    def test_groups(self):
        z=w.draw('area100',1)[1]/w.P
        for code in set(w.area):self.assertLess(np.ptp(z[w.area==code]),1e-10)
    def test_independent(self):
        for k in ['K3','K4','K5','K6','K7','K8']:
            original=w.draw(k,2)[0]
            from unittest.mock import patch
            with patch.object(w,'P',w.P*2):self.assertTrue(np.array_equal(original,w.draw(k,2)[0]))
    def test_prices(self):
        for v in [0,-1,float('nan')]:
            with self.assertRaises(ValueError):score([0]*5,[1]*5,10,v,10,'sym')
    def test_derivative(self):
        for p,pol,d in [(9,'premium',1),(11,'sym',-1),(9,'sym',1)]:
            def fn(x):return 1-abs(10/x-1)/.3
            self.assertAlmostEqual((fn(p+.00001)-fn(p-.00001))/.00002,d*10/(.3*p*p))
    def test_utility(self):
        for p,kind,expected in [(100,'premium',1),(100,'sym',1),(200,'premium',1),(200,'sym',0),(50,'premium',0)]:
            self.assertEqual(score([0]*5,[0,0,0,0,1],100,p,100,kind),expected)
    def test_round(self):
        a=[1.225,1.235,-1.245,90.055]
        np.testing.assert_array_equal(rounded(np.array(a),2),[round(v,2) for v in a])
    def test_monotone_cert(self):
        a=bounds(self.b,8)
        x=[a['cert'+str(i)] for i in [1,2,5,10,15,20,30]]
        self.assertEqual(x,sorted(x,reverse=True))
    def test_controls(self):
        b=self.b
        for m,f in [(9,1),(8,0)]:
            v=rank(b,w.A[None],w.P[None],m,f=f)
            z=rank(b,w.A[None],w.P[None]*.8,m,f=f)
            np.testing.assert_array_equal(v[0],z[0])
    def test_ties(self):
        self.assertEqual(np.argsort(-np.array([1,1,2]),kind='stable').tolist(),[2,0,1])
    def test_empty(self):
        h=next(iter(e.profiles.values()))
        self.assertEqual(context(h,w.A*1000,True).n,0)
        self.assertEqual(context(h,w.A*1000,False).n,self.b.n)
    def test_rank_metrics(self):
        x=compare(np.array([[1,2,3]]),np.array([[3,2,1]]))
        self.assertEqual(x['tau'][0],-1)
        self.assertEqual(x['keep10'][0],.3)
    def test_aggregate(self):
        from .summary import stats
        self.assertEqual(stats(np.array([1,0,np.nan]))['mean'],.5)
    def test_recovery(self):
        for t in read(V/'INTERRUPTION_RECOVERY_REPORT.json')['identical']:
            p='_'.join(map(str,t))+'.npz'
            self.assertEqual(sha(U/'drill'/p),sha(U/'results'/p))
if __name__=='__main__':
    with offline():
        mods=[__name__,'research.advanced_ml_stage5.tests']+['research.advanced_evaluation_stage41.tests.Focus.test_'+s for s in 'methods recovery prices clips invalid rank gate baseline guard policy'.split()]
        out=io.StringIO()
        r=unittest.TextTestRunner(stream=out,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(mods))
        print(out.getvalue())
        atomic(V/'REGRESSION_TEST_REPORT.json' if r.wasSuccessful() else U/('failed'+str(time.time_ns())+'.json'),dict(n=r.testsRun,failed=len(r.failures+r.errors),skipped=len(r.skipped),log=out.getvalue()))
        check(r.wasSuccessful())
