from .engine import *
from . import engine as e
def bounds(b,m,t=30):
    k,pol=policy(m)
    pool=np.sort(b.order[:k]) if k else np.arange(b.n)
    i=b.i[pool]
    a,p=w.A[i],w.P[i]
    l,u,s,v,r=b.weights/b.weights.sum()
    if m==9:l,u,s,v,r=np.r_[b.weights[:4],0]/b.weights[:4].sum()
    # Python 3.12 sum uses Neumaier compensation for float products.
    base=l*b.loc['orig'][pool]
    err=np.zeros_like(base)
    for term in [u*np.maximum(0,1-a/b.M),s*b.space[pool],v*b.amen[pool]]:
        y=base+term
        err+=np.where(base>=term,(base-y)+term,(term-y)+base)
        base=y
    def calc(y):
        d=rounded((a-y)/y*100,2)
        term=r*np.maximum(0,1-(abs(d) if pol=='sym' else np.maximum(d,0))/t)
        y=base+term
        return y+(err+np.where(base>=term,(base-y)+term,(term-y)+base))
    z=calc(p)
    order=np.argsort(-z,kind='stable')
    first=order[0]
    def reverse(x,mode):
        low,high=p*(1-x),p*(1+x)
        a1,a2=calc(low),calc(high)
        upper=calc(np.clip(a,low,high)) if pol=='sym' else a2
        c=z.copy() if mode=='winner' else upper.copy()
        c[first]=z[first] if mode=='rival' else min(a1[first],a2[first])
        return c.argmax()!=first
    row=dict(m=m,t=t,n=len(z),winner=int(i[first]),gap=z[first]-z[order[1]],gap5=z[first]-z[order[4]],cut=z[order[9]]-z[order[10]] if len(z)>10 else None,ties=int((z==z.max()).sum()-1),near=int((z>=z.max()-.001).sum()-1))
    for level in [1,2,5,10,15,20,30]:
        row['cert'+str(level)]=int(not reverse(level/100,'both'))
    for mode in ['winner','rival','both']:
        lo,hi=0.,.5
        if reverse(hi,mode):
            for _ in range(21):
                mid=(hi+lo)/2
                if reverse(mid,mode):hi=mid
                else:lo=mid
            row[mode+'Bound']=hi
            row[mode+'Status']='VERIFIED_NUMERICAL'
        else:row[mode+'Bound']=.5;row[mode+'Status']='LOWER_BOUND'
    for d in [1,2,5,10,15,20,25,30,40,50]:
        if any(calc(p*(1+sign*d/100)).argmax()!=first for sign in [-1,1]):
            row.update(globalBound=d/100,globalStatus='UPPER_BOUND')
            break
    else:row.update(globalBound=None,globalStatus='UNRESOLVED' if m!=9 else 'EXACT invariant')
    return row
def run():
    init()
    allrows=[]
    exposure=[]
    for name,b in e.static.items():
        safe()
        for m in range(1,10):
            for t in ([10,15,20,25,30,35,40,50] if m==8 else [30]):
                allrows.append(dict(profile=name,**bounds(b,m,t)))
        ratio=w.A[b.i]/w.P[b.i]
        z=100*(ratio-1)
        for m in [7,8]:
            floor=(abs(z)>=30 if m==7 else z>=30)
            full=(z==0 if m==7 else z<=0)
            dy=np.where(floor|full,0,np.sign(z)*ratio/.3)*b.weights[-1]/b.weights.sum()
            exposure.append(dict(profile=name,m=m,n=b.n,full=int(full.sum()),floor=int(floor.sum()),active=int((~(floor|full)).sum()),nearFull=int((abs(z)<=1).sum()),nearClip=int((abs((abs(z) if m==7 else z)-30)<=1).sum()),sensitivity=abs(dy).mean(),p95=np.quantile(abs(dy),.95)))
    table('bounds_v2',allrows)
    if (V/'exposure.csv').exists():return
    table('exposure',exposure)
    data=[]
    for k,s in w.sources.items():
        z=np.log(w.arr(s,'predicted')/w.arr(s,'actual'))
        data.append(dict(source=k,n=len(z),groups=len(set(w.arr(s,'group'))),mean=z.mean(),sd=z.std(),p05=np.quantile(z,.05),p50=np.median(z),p95=np.quantile(z,.95),ratio=np.exp(-z).mean()))
    table('sources',data)
    table('donors',[dict(scenario=key,stratum=k,status=f,n=len(ix),pool=len(pool),groups=len({w.sources['test'][i]['group'] for i in pool}) if key in ['decile','band','geo'] else None) for key,items in w.donors.items() for ix,pool,k,f in items])
    masks=np.array([np.maximum(1000,np.round(w.P*v/500)*500)==w.A for v in [.68,.82,1,1.2,1.35]])
    check(masks.any(0).all())
    atomic(V/'generation.json',dict(matches=masks.sum(1).tolist(),ambiguous=int((masks.sum(0)>1).sum()),floor=int((w.A==1000).sum()),equal=int((w.A==w.P).sum()),pearson=np.corrcoef(w.A,w.P)[0,1],spearman=np.corrcoef(rankdata(w.A),rankdata(w.P))[0,1],ratio=np.quantile(w.A/w.P,[0,.05,.5,.95,1]).tolist()))
    table('ratio_bands',[dict(band=int(g)+1,n=len(x),mean=x.mean(),sd=x.std(),median=np.median(x)) for g in np.unique(w.band(w.P)) for x in [(w.A/w.P)[w.band(w.P)==g]]])
if __name__=='__main__':run()
