from research.advanced_evaluation_stage41.base import *
import csv
OLD=U
ML=T/'advanced_ml_stage5_delivery_v1'
HAND=ML/'stage51_handoff'
H=R/'advanced_uncertainty_stage51'
U=T/'advanced_uncertainty_stage51_v1'
V=T/'advanced_uncertainty_stage51_delivery_v1'
F=V/'STAGE51_EXPERIMENT_PROTOCOL.json'
I=V/'STAGE51_RESOURCE_INVENTORY.json'
def safe():
    guard()
    check(not (U/'STOP').exists())
def files():
    out=read(T/'advanced_ml_stage5_v1/protected.json')
    for root in [ML,T/'advanced_ml_stage5_v1',R/'advanced_ml_stage5']:
        for p in root.rglob('*'):
            if p.is_file() and not set(p.parts)&{'cache','__pycache__'}:out[p.as_posix()]=sha(p)
    for k,h in out.items():check(sha(Path(k))==h,k)
    return out
def prior():return [x for x in git() if not any(x.startswith('?? '+p.as_posix()+'/') for p in [U,H,V])]
def table(k,rows):
    rows=list(rows)
    p=V/(k+'.csv')
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('x',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(x for r in rows for x in r)))
        w.writeheader()
        w.writerows(rows)
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(k,s):
    with (V/(k+'.md')).open('x',encoding='utf8') as f:f.write('# '+k.replace('_',' ').title()+'\n\n'+s+'\n')
