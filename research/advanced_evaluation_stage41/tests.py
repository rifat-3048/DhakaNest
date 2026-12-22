from .engine import *
import unittest,io,tempfile,contextlib,socket
from .analysis import describe
class Focus(unittest.TestCase):
    def test_methods(self):
        self.assertEqual(list(methods.values()),[(10,'sym'),(10,'premium'),(50,'sym'),(50,'premium'),(100,'sym'),(100,'premium'),(None,'sym'),(None,'premium'),(None,'none')])
    def test_recovery(self):
        for p in (U/'resumed').glob('*.json'):
            self.assertEqual(read(p)['digest'],read(U/'continuous'/p.name)['digest'])
    def test_corruption(self):
        with tempfile.TemporaryDirectory(dir=U) as tmp:
            p=Path(tmp)/'a.json'
            atomic(p,dict(lock=[1],digest='bad',science={}))
            with self.assertRaises(ValueError):restore(p,[1])
            with self.assertRaises(ValueError):restore(p,[2])
            with self.assertRaises(ValueError):atomic(p,{})
    def test_prices(self):
        w=[.2]*5
        self.assertAlmostEqual(price(16000,20000,25000,w,30,False),.072+.2/3)
        self.assertAlmostEqual(price(16000,20000,25000,w,30,True),.272)
        self.assertEqual(price(26000,20000,25000,w,30,True),0)
        self.assertEqual(price(14000,20000,25000,w,30,False),.2*(1-14000/25000))
    def test_clips(self):
        w=[.2]*5
        r=[a+j for a in (10000,14000,20000,25000,26000) for j in (-1.01,-.99,0,.99,1.01)]
        v=[price(a,20000,25000,w,30,True) for a in r]
        self.assertEqual(v,sorted(v,reverse=True))
        self.assertEqual([10000<=x<=25000 for x in [9999.99,10000,25000,25000.01]],[False,True,True,False])
        self.assertLess(v[12]-v[13],.00001)
        self.assertGreater(v[13]-v[14],.00005)
    def test_invalid(self):
        for p in (None,0,-1,math.nan):
            with self.assertRaises((ValueError,TypeError)):price(5,p,10,[.2]*5,30,True)
        with self.assertRaises(ValueError):norm([0,0])
        self.assertEqual(norm([1,1,1,1,0]),[.25]*4+[0])
    def test_rank(self):
        self.assertEqual(compare('abc','bac')['mad'],2/3)
        self.assertEqual(compare('abc','cba')['rho'],-1)
        self.assertEqual(compare('abc','bcd')['overlap3'],2/3)
        self.assertIsNone(compare('a','b')['tau'])
    def test_gate(self):
        with self.assertRaises(ValueError):prepare(dict(id='x',partition='held_out'),[],{},set(),[],'')
        with self.assertRaises(RuntimeError):socket.create_connection(('127.0.0.1',8000))
    def test_baseline(self):
        for p in (U/'primary').glob('*.json'):
            z=read(p)['science']
            self.assertEqual(z['records']['M1']['trackA'],read(O/'profiles'/p.name)['rows']['B10']['ids'])
            self.assertEqual(set(z['records']['M1']['ids']),set(z['records']['M2']['ids']))
            self.assertTrue(all(r['regret']>=0 for r in z['records'].values()))
            self.assertEqual(z['records']['M9']['none_gap'],0)
            self.assertEqual(z['records']['M7']['retain10'],1)
            self.assertEqual(sum(z['prices'][k]['premium'] for k in z['prices']),0)
    def test_guard(self):
        from unittest.mock import patch
        with patch('research.advanced_evaluation_stage4.common.memory',return_value=dict(working_bytes=0,available_bytes=1)):
            with self.assertRaises(ValueError):guard()
    def test_policy(self):
        self.assertEqual(norm([3]),[1])
        self.assertEqual(describe([-2,0,3])['ties'],1)
        self.assertEqual(random.Random(42).randint(1,5),1)
if __name__=='__main__':
    with offline(),threadpool_limits(1):
        out=[]
        for g in [['research.advanced_evaluation_stage41.tests','research.advanced_evaluation_stage4.tests'],['research.'+i+'.tests' for i in ['nohuman_stage21','nohuman_stage2','ors_integration','ors_qc_resolution']]+['research.ors_integration.comparator_tests'],['tests.test_recommendation_part'+str(i) for i in [1,2,3,4,5,7]]]:
            stream=io.StringIO()
            with contextlib.chdir('backend') if g[0].startswith('tests.') else contextlib.nullcontext():
                r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(g))
            out.append(dict(modules=g,n=r.testsRun,failed=len(r.errors+r.failures),skip=len(r.skipped),log=stream.getvalue()))
            print(stream.getvalue()[-600:])
        save(U/('tests'+str(time.time_ns())+'.json'),out)
        if not any(v['failed'] for v in out):save(V/'REGRESSION_TEST_REPORT.json',out)
