from pathlib import Path
import os,json,hashlib,sys,platform,time,statistics as st
for name in ('OMP','MKL','OPENBLAS','NUMEXPR','BLIS'):
    os.environ[name+'_NUM_THREADS']='1'
from research.routing.windows_native.safety import memory
from research.nohuman_stage21.offline import offline
R=Path('research')
S=R/'datasets/benchmark_v1_1'
C=R/'advanced_evaluation_stage4'
T=R/'results'
O=T/'advanced_evaluation_stage4_v1'
D=T/'advanced_evaluation_stage4_delivery_v1'
A=T/'nohuman_stage2_development_v1'
B=T/'nohuman_stage21_contract_v2'
Q=T/'ors_qc_resolution_v1'
P=O/'protocol/stage4_experimental_protocol_v1.json'
MODEL=Path('backend/app/ml/artifacts/dhakanest_xgboost_v1/metadata/production_manifest.json')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,allow_nan=False,indent=1)
def check(v,msg='validation'):
    if not v:raise ValueError(msg)
def guard():
    m=memory()
    check(m['working_bytes']<600*2**20 and m['available_bytes']>384*2**20,str(m))
    return m
def protected():
    paths=set()
    for d in [Path('backend/app'),Path('frontend/src'),R/'datasets',T,R/'nohuman_stage21',R/'nohuman_stage2',R/'ors_integration',R/'ors_qc_resolution',R/'benchmark',R/'noncommute',R/'preassessment',Path('ml/exports')]:
        for p in d.rglob('*'):
            if O in p.parents or D in p.parents or not p.is_file() or p.name.startswith('.') or p.suffix in ['.pyc','.env']:continue
            if p.suffix in ['.py','.tsx','.ts','.css','.joblib','.ubj','.model','.pkl','.cbm','.json','.jsonl','.md','.csv','.zip','.pdf','.docx'] and not any(x in p.name.lower() for x in ['credential','secret','token']):paths.add(p)
    return {p.as_posix():sha(p) for p in sorted(paths)}
def freeze():
    from research.ors_integration.verify import verify_manifest
    from importlib.metadata import version
    check(not O.exists() and not D.exists())
    before=protected()
    hashes={p.name:sha(p) for p in (B/'freezes').glob('*.json')}
    check(set(hashes.values())==set('8d13d2a7bc1553910b1865c373442f805d6f7145e3d8fb3a7f18bb50ee6101aa a989a04526ec1083ddb6fe35a57d7bf9cfd806fd89395b98c562bea387c43e6c 807ddec29d9bd66f672ad94ed000e6b4955bf55a9057b235f36f0c00652e6e0a'.split()),str(hashes))
    ac=T/'ors_commute_acquisition_v2'
    check(sha(ac/'checksums.json')=='17b9992a3d3255107659e753785f2f5ebeac50f4b7ef370014f1221d4fd80a04')
    seals={d.name:verify_manifest(d) for d in [A,B,Q,ac,T/'nohuman_stage1_audit_v1']}
    profiles={p['id']:p['family'] for p in read(S/'tenant_profiles.json') if p['partition']=='development'}
    check(len(profiles)==60 and set(profiles)==set(read(S/'profile_splits.json')['development']))
    save(O/'protected.json',before)
    save(P,dict(root='D:/DhakaNest',git='edeb71f7a296c3ac8a1717e971d953075e80ca06 main...origin/main clean',inputs_sha256=sha(O/'protected.json'),references=hashes,verified=seals,profiles=profiles,
      scope='Exploratory only; unapproved Policy B; no held-out ranking, inference or automatic winner. Historical K10 slower and 97.64% reduction; destination equal/reverse reordered 29/34 and Location removal 60. Not independent confirmation.',
      design=read(C/'design.json'),seed=42,resources='single worker/thread, stop 600 MiB RSS or available <=384 MiB; immutable checkpoints, fail closed missing data, null undefined; per-profile complete cases; no imputation',
      host=[platform.platform(),platform.processor(),sys.version,guard()],packages={n:version(n) for n in ['scikit-learn','numpy','scipy','pydantic','threadpoolctl']},
      rules='Exact Stage21 preflight, all seven archived results and components reproduce before alternatives per profile. Nested full brute cosine distance/input index; raw WSM then rounded similarity then shortlist order; exhaustive ID ties. Reverse=6-p; extrema first in input order. Reference hybrid except E within universe and B vs exhaustive. Missing rank excluded; correlations reindex intersection; displacement absolute original positions. Means over returned homes, original utility. Price reversal count strict cheaper pair overtaken vs no agreement; fixed estimate -1% feasible simulation stored percent precision. Uniform random 1..5 independent seeded 42+profile id string. H shuffled 3+10; shared preparation once per repetition. I singles plus consecutive pairs ordered IDs; conservative uncertainty vs guarded derived <=149m, preserve review. J first ID single/multiple/unequal/D03, tightest bounded limit. Pooled, family and equal family means, leave-one-family-out.'))
    save(O/'protocol/hash.json',sha(P))
    print(len(before),seals,sha(P))
if __name__=='__main__':
    with offline():freeze()
