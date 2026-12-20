import unittest,io,socket
from types import SimpleNamespace
from .runner import *

class Metrics(unittest.TestCase):
    def test_identity(self):
        a=compare('abc','abc')
        self.assertEqual((a['tau'],a['rho'],a['mad'],a['j10']),(1,1,0,1))
    def test_reverse(self):
        a=compare('abc','cba')
        self.assertEqual((a['tau'],a['rho'],a['inversions'],a['mad']),(-1,-1,3,4/3))
    def test_partial(self):
        a=compare('abc','bda')
        self.assertEqual((a['common'],a['tau'],a['overlap3'],a['j5'],a['first']),(2,-1,2/3,.5,3))
    def test_missing(self):
        for b in ('','z','ab'):
            self.assertIsNone(compare('a',b)['rho'])
        self.assertIsNone(compare([],[])['top1'])
    def test_ties(self):
        self.assertEqual(rank('ba',dict(a=1,b=1),dict(a=.4,b=.4)),['b','a'])
        self.assertEqual(rank('ba',dict(a=1,b=1)),['a','b'])
    def test_price(self):
        a,b=fixture()[2:5:2]
        self.assertAlmostEqual(a['symmetric'],(3+.36+1/3)/5)
        self.assertLess(a['symmetric'],b['symmetric'])
        self.assertGreater(a['premium'],b['premium'])
        self.assertEqual(fair(-30),0)
        self.assertEqual(fair(-30,30,True),1)
        self.assertEqual(fair(30,30,True),0)
    def test_priorities(self):
        self.assertEqual(norm([0,2,3]),[0,.4,.6])
        self.assertEqual(norm([4]),norm([1]))
        with self.assertRaises(ValueError):norm([0])
    def test_knn(self):
        a=list(range(14))
        for n in (0,5,10,12,14):
            ids=rank(a[:n],dict(enumerate(a)))
            self.assertEqual(len(ids),min(n,10))
        self.assertEqual(rank(a,dict(enumerate(a))),list(range(13,3,-1)))
    def test_tri(self):
        d=SimpleNamespace(max_commute_minutes=1)
        u=SimpleNamespace(max_commute_minutes=None)
        a=dict(duration_seconds=60,quality_status='ACCEPTED')
        b=dict(a,duration_seconds=60.01)
        for routes,ds,v in [([a],[d],'FEASIBLE'),([b],[d],'VIOLATION'),([b,b],[d,d],'VIOLATION'),([b],[u],'FEASIBLE')]:
            self.assertEqual(state(routes,ds),'COMMUTE_'+v)
        for routes,ds in [([None],[u]),([None],[d]),([None,b],[d,d])]:
            self.assertEqual(state(routes,ds),'REVIEW_REQUIRED')
        self.assertEqual(state([b,None],[d,d],True),'COMMUTE_VIOLATION')
    def test_lock(self):
        with self.assertRaises(Exception):prepare(dict(id='x',partition='held_out'),[],{},set(),[],'')
        with offline(),self.assertRaises(RuntimeError):socket.create_connection(('127.0.0.1',8000))
    def test_freeze(self):
        self.assertEqual(sha(P),read(O/'protocol/hash.json'))
        self.assertEqual(len(read(P)['profiles']),60)
    def test_rng(self):
        self.assertEqual(random.Random(42).randint(1,5),1)

if __name__=='__main__':
    with offline(),threadpool_limits(1):
        guard()
        groups=[['research.advanced_evaluation_stage4.tests'],['research.'+k+'.tests' for k in ('nohuman_stage21','nohuman_stage2','ors_integration','ors_qc_resolution')]+['research.ors_integration.comparator_tests'],['tests.test_recommendation_part'+str(i) for i in (1,2,3,4,5,7)]]
        from contextlib import chdir,nullcontext
        for g in groups[-1:] if 'backend' in sys.argv else groups:
            stream=io.StringIO()
            with chdir('backend') if g==groups[-1] else nullcontext():
                result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(g))
            save(O/'verification'/('tests_'+str(time.time_ns())+'.json'),dict(modules=g,n=result.testsRun,failed=len(result.errors+result.failures),skipped=len(result.skipped),log=stream.getvalue(),memory=guard()))
            print(stream.getvalue()[-550:])
