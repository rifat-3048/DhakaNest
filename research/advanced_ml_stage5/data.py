from .base import *
import numpy as np,pandas as pd
def load(p):
    a=pd.read_csv(p,float_precision='round_trip',keep_default_na=False)
    check(a[ID].is_unique and (a[ID]!='').all(),str(p))
    return a.set_index(ID).sort_index()
def inputs():
    splits={k:load(S/(k+'.csv')) for k in ['train','validation','test']}
    allrows=pd.concat(splits.values()).sort_index()
    check(allrows.index.is_unique and allrows.equals(load(next((L/'data/processed').glob('*.csv')))))
    for a,b in combinations(splits.values(),2):check(set(a[DG]).isdisjoint(b[DG]))
    for k,a in splits.items():
        if k=='train':continue
        for m in models if k=='validation' else models[:1]:
            b=load(pred(m+('_validation' if k=='validation' else '_official_test')))
            check(b.index.equals(a.index) and b[allrows.columns.drop(DG)].equals(a[allrows.columns.drop(DG)]))
            check(np.isfinite(b[P]).all() and (b[P]>0).all() and (b[Y]>0).all())
            check(np.allclose(b[Y]-b[P],b.residual_bdt,rtol=0,atol=1e-7))
            a[m]=b[P]
    return splits
def safe():
    guard()
    check(not (U/'STOP').exists())
