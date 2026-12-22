from .evaluate import *
from .bootstrap import Groups,batch
from .verify import rows,close
import unittest,io
from tempfile import TemporaryDirectory
class Audit(unittest.TestCase):
    def test_alignment_lineage(self):
        s=inputs()
        self.assertEqual([len(a) for a in s.values()],[10668,2289,2291])
        self.assertEqual(sum(map(len,s.values())),read(D/'SPLIT_INTEGRITY_REPORT.json')['processed'])
    def test_invalid(self):
        for y,p in [([1],[0]),([0],[1]),([2],[]),([1],[float('inf')]),([1],[np.nan]),([],[])]:
            with self.assertRaises(Exception):metrics(y,p)
    def test_duplicates(self):
        for ids in [['a','a'],['a','']]:
            with self.assertRaises(Exception):load(io.StringIO('record_id,value\n%s,1\n%s,2'%tuple(ids)))
    def test_loss(self):
        a=metrics([10,20],[12,16])
        self.assertEqual((a['MAE'],a['MSE'],a['MAPE'],a['bias']),(3,10,20,-1))
        self.assertIsNone(metrics([1],[2])['R2'])
        close(np.expm1(np.log1p(177)),177)
    def test_edges(self):
        self.assertEqual(bands(edges+[100001]).tolist(),list(range(1,9)))
        d,u=utility([90,100,115,130,155],[100]*5)
        np.testing.assert_allclose(u,[1,1,.5,0,0])
        close(d[3],30)
    def test_contributions(self):
        for r in rows('PAIRED_MODEL_COMPARISON'):
            v=[x for x in rows('MODEL_ADVANTAGE_DECOMPOSITION') if x['first']==r['first'] and x['second']==r['second'] and x['band'].isdigit()]
            close(sum(float(x['positive'])+float(x['negative']) for x in v),r['net'])
            close(sum(int(r[k]) for k in ('wins','ties','losses')),r['n'])
        self.assertTrue(all(x['holm']=='NA' for x in rows('PAIRWISE_STATISTICAL_TESTS')))
    def test_clusters(self):
        def run():return batch(np.ones(3),np.array([[1],[1],[4]]),Groups(pd.Series([1,1,2])),np.random.default_rng(7),30)
        np.testing.assert_array_equal(run(),run())
        self.assertEqual(set(run()[:,0]),{0,1,3})
    def test_recovery(self):
        rec=read(U/'recovery.json')
        self.assertEqual(rec['preserved'],sha(U/'bootstrap/validation/0.json'))
        self.assertEqual(rec['identical_replicates'],10000)
    def test_isolation(self):
        train=pd.DataFrame({Y:[100]*10,'area_sqft':[10]*10,'broad_area':['A']*10,'bedrooms':[1]*10})
        for _,result in refs(train,train.assign(base_rent_bdt=77777)):
            self.assertTrue((result==100).all())
    def test_distribution(self):
        for v in rows('TRAINING_BENCHMARK_COVERAGE'):self.assertTrue(0<=float(v['total_variation'])<=1)
    def test_handoff(self):
        data=read(D/'stage51_handoff/STAGE51_ERROR_PROPAGATION_INPUTS.json')['records']
        for s in rows('MODEL_PERFORMANCE_RECONSTRUCTION'):
            sub=[x for x in data if x['model']==s['model'] and x['split']==s['split']]
            self.assertTrue(all(0<=x['utility']<=1 and abs(np.expm1(x['log_residual']+np.log1p(x['actual']))-x['predicted'])<1e-6 for x in sub))
            for t in ['REGRESSION_CALIBRATION','PRACTICAL_ACCURACY_THRESHOLDS','GEOGRAPHIC_ERROR_ANALYSIS','PROPERTY_SUBGROUP_ANALYSIS','RENT_SEGMENT_PERFORMANCE']:
                q=[x for x in rows(t) if x['split']==s['split'] and x['model']==s['model']]
                if 'dimension' in q[0]:
                    for dim in set(x['dimension'] for x in q):
                        close(sum(float(x['sumAE']) for x in q if x['dimension']==dim),s['sumAE'])
                        close(sum(int(x['n']) for x in q if x['dimension']==dim),s['n'])
                elif 'bin' in q[0]:
                    for x in q:
                        z=[r for r in sub if r['bin']==int(x['bin'])]
                        close(len(z),x['n'])
                        close(np.mean([r['actual'] for r in z]),x['recorded'])
                        close(np.mean([r['predicted'] for r in z]),x['predicted'])
                else:
                    for unit in ['BDT','pct']:
                        v=[int(x['within']) for x in q if x['unit']==unit]
                        self.assertEqual(v,sorted(v))
    def test_protection(self):
        validate()
        self.assertEqual(sha(D/'ML_RESOURCE_INVENTORY.json'),read(F)['inventory'])
        self.assertEqual(sha(D/'MODEL_ARTIFACT_LINEAGE.json'),read(F)['models'])
if __name__=='__main__':
    with offline():
        names=[__name__]+['research.advanced_evaluation_stage4.tests.Metrics.test_'+k for k in ['price','priorities','freeze','rng']]
        out=io.StringIO()
        r=unittest.TextTestRunner(stream=out,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
        report=dict(n=r.testsRun,failed=len(r.errors+r.failures),skipped=len(r.skipped),log=out.getvalue())
        print(out.getvalue())
        atomic(D/'REGRESSION_TEST_REPORT.json' if r.wasSuccessful() else U/('failure%d.json'%time.time_ns()),report)
        check(r.wasSuccessful())
