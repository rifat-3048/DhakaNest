from research.advanced_evaluation_stage4.common import *
import zipfile,subprocess
from collections import Counter,defaultdict
H=R/'advanced_evaluation_stage41'
U=T/'advanced_evaluation_stage41_v1'
V=T/'advanced_evaluation_stage41_delivery_v1'
F=V/'STAGE41_EXPERIMENT_PROTOCOL.json'
methods={f'M{i+1}':(k,p) for i,(k,p) in enumerate([(k,p) for k in [10,50,100,None] for p in ['sym','premium']]+[(None,'none')])}
def git():
    return subprocess.check_output(['git','-c','safe.directory=D:/DhakaNest','status','--short','--branch','-uall'],text=True).splitlines()
def inventory():
    paths=set(read(O/'protected.json'))|set(read(D/'file_inventory_sha256.json'))
    for root in [C,O,D,R/'protocols',R/'tests',Path('backend/tests'),Path('backend/app/ml/artifacts')]:
        for p in root.rglob('*'):
            if p.is_file() and p.suffix!='.pyc' and not p.name.startswith('.') and 'plotcache' not in p.parts:paths.add(p.as_posix())
    return {p:sha(Path(p)) for p in sorted(paths)}
def atomic(p,v):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.'+str(time.time_ns())+'.part')
    tmp.write_text(json.dumps(v,allow_nan=False,separators=(',',':')),encoding='utf8')
    check(not p.exists())
    tmp.rename(p)
def freeze():
    import importlib.metadata as md
    check(not U.exists() and not V.exists())
    before=inventory()
    for file in [O/'protected.json',D/'file_inventory_sha256.json']:
        for k,h in read(file).items():check(before[k]==h,k)
    archive=next(D.glob('*.zip'))
    check(sha(archive)=='d6a0777c5ce2fae1d1042ede0206a12ca29a0c14a0888d17b707ce7e1f55b5eb')
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():check(hashlib.sha256(z.read(name)).hexdigest()==before[name])
    for p in (B/'freezes').glob('*.json'):check(sha(p) in read(P)['references'].values())
    check(sha(T/'ors_commute_acquisition_v2/checksums.json')=='17b9992a3d3255107659e753785f2f5ebeac50f4b7ef370014f1221d4fd80a04')
    profiles={p['id']:p for p in read(S/'tenant_profiles.json') if p['partition']=='development'}
    check({i:p['family'] for i,p in profiles.items()}==read(P)['profiles'])
    for i in profiles:
        rows=read(O/'profiles'/(i+'.json'))['rows']
        c=[k for k in rows if k.startswith('C')]
        check(len(rows)==188 and len(c)==12 and all(rows[k]['ids']==rows['B'+k[1:]]['ids'] for k in c))
    cases={}
    for i,p in sorted(profiles.items()):
        cases.setdefault(p['family'],i)
        cases.setdefault('single' if len(p['request']['important_destinations'])==1 else 'multi',i)
    for k in ['budget','location','space','amenities']:
        cases[k]=max(sorted(profiles),key=lambda i:profiles[i]['request']['priorities'][k])
    atomic(U/'before.json',before)
    save(F,dict(stage='Exploratory development only; Policy B provisional, no tuning or inference',initial_git='816f4328e34e6b22d2d5cca5f757a82d32cfe122 main clean',inventory=sha(U/'before.json'),host=[platform.platform(),platform.processor(),sys.version,memory()],packages={k:md.version(k) for k in ['numpy','scipy','scikit-learn','threadpoolctl','pydantic']},
      profiles=read(P)['profiles'],cases=cases,methods=methods,requirements=read(H/'plan.json'),prior=read(P)['rules'],
      decisions='A archived production order. B cosine descending then ID using 12 decimals for numerical ties, raw utility then ID. All normalize before retrieval. Cross-evaluate first regret and top10 gap separately under each policy. Diagnostic cosine independent full precision. Stage4 random vectors seed string 42+ID, local bounds unchanged inactive; extrema first input, reversed 6-p. Threshold 30, original weights primary. Cuts and increases rounded to paisa, recompute delta to .01 both ends. Matched timing rotated from seeded shuffle, first call separate then 5 measured; 1 worker thread, 600MiB worker, 384MiB free, 1GiB tree. Null undefined, fail closed. Profile means then family means; descriptive Pareto maximize cosine, minimize top10 rent, minutes, premium incidence and latency. Cases first ID per family, multiplicity and max priority. Diagnostics extrema separately.'))
    save(U/'freeze.json',sha(F))
    print(len(before),sha(F),cases)
if __name__=='__main__':freeze()
