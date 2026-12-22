from research.advanced_evaluation_stage41.base import atomic,guard,sha,read,check,offline,git
from pathlib import Path
import csv,sys,json,time,platform,os,hashlib,subprocess
from collections import Counter,defaultdict
from itertools import combinations
R=Path('research')
H=R/'advanced_ml_stage5'
U=R/'results/advanced_ml_stage5_v1'
D=R/'results/advanced_ml_stage5_delivery_v1'
F=D/'STAGE5_ANALYSIS_PROTOCOL.json'
L=Path('ml')
M=L/'evidence/metrics'
G=L/'evidence/manifests'
E=L/'exports/candidates'
B=Path('backend/app/ml/artifacts/dhakanest_xgboost_v1')
S=L/'data/splits'
Y='base_rent_bdt'
P='predicted_rent_bdt'
ID='record_id'
DG='duplicate_group_id'
models=['xgboost','catboost','random_forest']
pairs=list(combinations(models,2))
def pred(k):return M/(k+'_predictions.csv')
def csvrows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
def write(name,body):
    p=D/(name+'.md')
    with p.open('x',encoding='utf8') as f:f.write('# '+name.replace('_',' ').title()+'\n\n'+body.strip()+'\n')
def export(name,rows,folder=D):
    rows=list(rows)
    p=folder/(name+'.csv')
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.tmp'+str(time.time_ns()))
    with tmp.open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)
    tmp.rename(p)
def inventory():
    paths=set(read(R/'results/advanced_evaluation_stage41_v1/before.json'))
    for root in [L,R/'advanced_evaluation_stage41',R/'results',R/'protocols',R/'datasets',Path('backend/app'),Path('frontend/src')]:
        for p in root.rglob('*'):
            if U in p.parents or D in p.parents or set(p.parts)&{'__pycache__','cache','plotcache','.venv'} or p.name.startswith('.') or p.suffix in ['.pyc','.env'] or not p.is_file():continue
            if not any(x in p.name.lower() for x in ['secret','credential','token']):paths.add(p.as_posix())
    return {p:sha(Path(p)) for p in sorted(paths)}
def validate():
    check(sha(F)==read(U/'protocol_sha256.json'))
    check(sha(U/'protected.json')==read(F)['protected'])
    for p,h in read(U/'protected.json').items():
        if p.startswith(('ml/','backend/app/ml/','research/datasets/benchmark_v1_1/properties')):check(sha(Path(p))==h,p)
def freeze():
    from importlib.metadata import version
    check(not U.exists() and not D.exists())
    guard()
    before=inventory()
    atomic(U/'protected.json',before)
    assets=[]
    for name,h in before.items():
        if not (name.startswith(('ml/','backend/app/ml/')) or any(k in name for k in ['readable_drive/','drive_snapshots/','xgboost_frozen_evidence_audit','ML_input_checksums','ML_provenance','advanced_evaluation_stage41/engine.py','supervisor_documents_v2/documents/revised'])):continue
        p=Path(name)
        model=next((x for x in models if x in name.lower()),'shared')
        split=next((x for x in ['unseen','test','validation','train','raw','processed','production'] if x in name.lower()),'multiple/NA')
        role='prediction' if name.endswith('predictions.csv') else p.stem
        assets.append(dict(path=name,type=p.suffix,bytes=p.stat().st_size,sha256=h,model=model,split=split,role=role,n=sum(1 for _ in csvrows(p)) if p.suffix=='.csv' else None,scale='BDT' if role=='prediction' else 'see metadata',target='log1p selected' if model in models else 'mixed/NA',compatibility='join by verified split and ID' if role=='prediction' else 'supporting only',complete='present; no inference replay'))
    atomic(D/'ML_RESOURCE_INVENTORY.json',assets)
    data=read(G/'data_preparation_manifest.json')
    for k in ['train','validation','test']:check(data['checksums'][k]==sha(S/(k+'.csv')))
    check(data['checksums']['processed_dataset']==sha(next((L/'data/processed').glob('*.csv'))))
    check(read(G/'raw_dataset_manifest.json')['sha256']==sha(L/'data/raw/houserentdhaka.csv'))
    lineage={}
    for m in models:
        a=read(E/m/'model_manifest.json')
        lineage[m]={k:a.get(k) for k in ['created_at_utc','target_strategy','feature_columns','cross_validation','training_rows','test_rows_used','checksums','validation_metrics','early_stopping']}
        for h in a['checksums'].values():check(h in [v for p,v in before.items() if p.startswith((E/m).as_posix()+'/')],m)
    lineage['production']=read(G/'final_production_manifest.json')
    lineage['official']=read(G/'official_test_evaluation_manifest.json')
    lineage['selection']=read(G/'winner_selection_manifest.json')
    atomic(D/'MODEL_ARTIFACT_LINEAGE.json',lineage)
    atomic(F,dict(retrospective=True,initial='2ac995047662fd7d9bcc17894b5a276359ca1d77 clean main',protected=sha(U/'protected.json'),inventory=sha(D/'ML_RESOURCE_INVENTORY.json'),models=sha(D/'MODEL_ARTIFACT_LINEAGE.json'),requirements=read(H/'design.json'),
        decisions='Only matched validation triples; selected XGB official test separately. MAE primary; lower absolute loss wins, exact ties. Fail closed invalid, duplicate or unmatched rows; missing group metrics null. Right closed bands per brief, quartiles actual and prediction deciles (ties together); sqft <=500/1000/1500/2000/3000/above. Near overlap: same normalized micro, beds, baths, area within 5% of evaluation; compare validation/test to training; also exact model features. Train-only median baselines min 10 by broad area or broad+bed, global median fallback. Exclude ceil top fraction sorted actual then ID. Influence by absolute paired AE gap, remove top 1,5,10 and largest aggregate DG. 5% symmetric loss trimming. No retrospective tuning. Percentile 95% sensitivity 10000 paired duplicate-group bootstrap draws per split; listing weighted, IDs sorted, PCG64 seeds 42 validation 43 test, paired groups sampled equally with replacement. No defensible independence/exchangeability; no tests, Holm not applicable. No training or prediction execution. One worker one numerical thread, nominal 200ms sampling, 600 MiB worker, 1GiB tree, 384MiB available stop.',
        system=[platform.platform(),sys.version,guard()],versions={p:version(p) for p in ['numpy','scipy','pandas','threadpoolctl']}))
    atomic(U/'protocol_sha256.json',sha(F))
    print(len(before),len(assets),sha(F))
if __name__=='__main__':freeze()
