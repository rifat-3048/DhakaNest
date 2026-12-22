from .base import *
from . import worlds as w
import numpy as np
from types import SimpleNamespace
from scipy.stats import rankdata
primary=[1,7,8,9]
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def rounded(x,n):
    y=x.round(n)
    mask=abs((x*10**n)%1-.5)<1e-8
    y[mask]=[round(float(t),n) for t in x[mask]]
    return y
def context(h,a,dynamic):
    q=h['req']
    M=q['maximum_rent_bdt']
    def valid(x):return (x>=(q['minimum_rent_bdt'] or 0))&(x<=M*(100+q['over_budget_percent'])/100)
    ix=np.array(h['ix'])
    prev=valid(w.A[ix])
    keep=valid(a[ix]) if dynamic else prev
    i=ix[keep]
    b=SimpleNamespace(i=i,M=M,n=len(i),req=q,weights=np.array(h['w'],float),new=sum(keep&~prev),lost=sum(prev&~keep),unknown=valid(a[h['unknown']]).sum(),bad=valid(a[h['bad']]).sum(),valid=valid(a[i]))
    if not len(i):return b
    b.space,b.amen=np.array(h['parts'])[keep].T
    ds=q['important_destinations']
    pr=w.arr(ds,'preference')
    tt=np.array(h['tt'])[keep]
    lo=tt.min(0)
    span=tt.max(0)-lo
    ac=1-(tt-lo)/np.where(span,span,1)
    b.loc={}
    for key,v in zip(['orig','equal','reverse','high','low'],[pr,np.ones_like(pr),6-pr,np.eye(len(pr))[pr.argmax()],np.eye(len(pr))[pr.argmin()]]):
        b.loc[key]=rounded((ac*v).sum(1)/v.sum(),4)
    b.minutes=(tt*pr).sum(1)/sum(pr)/60
    b.high=tt[:,pr.argmax()]/60
    b.worst=tt.max(1)/60
    b.slack=np.min([(d['max_commute_minutes']-tt[:,j]/60) for j,d in enumerate(ds) if d['max_commute_minutes']],axis=0) if any(d['max_commute_minutes'] for d in ds) else np.full(len(i),np.nan)
    mat=np.array(h['mat'])[keep]
    vec=np.array(h['vec'])
    xyz=np.vstack((features[i],[q['minimum_bedrooms'],q['minimum_bathrooms'],q['preferred_area_sqft']]))
    span=np.ptp(xyz,0)
    scaled=unit(np.where(span,(xyz-xyz.min(0))/np.where(span,span,1),1))
    mat[:,7:10],vec[7:10]=scaled[:-1],scaled[-1]
    b.cos=mat@vec/(np.linalg.norm(mat,axis=1)*np.linalg.norm(vec))
    b.order=np.argsort(-rounded(b.cos,12),kind='stable')
    return b
def init():
    global features,profiles,static,baseline,ids,cert
    safe()
    check(sha(F)==read(U/'freeze.json') and sha(I)==read(F)['inputs'] and sha(U/'cache.json')==read(F)['cache'])
    w.setup()
    features=np.stack([w.arr(w.homes,k) for k in ['bedrooms','bathrooms','area_sqft']],axis=1)
    c=read(U/'cache.json')
    ids=np.array(c['home_ids'])
    check(np.array_equal(ids,w.arr(w.homes,'id')))
    profiles=c['profiles']
    static={};baseline={};cert={}
    for name,h in profiles.items():
        b=static[name]=context(h,w.A,False)
        baseline[name]={}
        for m in range(1,10):
            result=rank(b,w.A[None,:],w.P[None,:],m)
            chosen=b.i[result[0][0,:10]]
            check(list(ids[chosen])==h['original']['M'+str(m)],name+str(m))
            baseline[name][m]=result
    safe()
def policy(m):return methods['M'+str(m)]
def scores(b,a,p,m,t=30,f=1,dest='orig'):
    _,pol=policy(m)
    wt=b.weights.copy()
    wt[-1]*=0 if pol=='none' else f
    l,u,s,v,r=wt/wt.sum()
    d=rounded((a-p)/p*100,2)
    fair=np.maximum(0,1-(abs(d) if pol=='sym' else np.maximum(0,d))/t)
    fixed=l*b.loc[dest]+u*np.maximum(0,1-a/b.M)+s*b.space+v*b.amen
    return fixed+r*fair,d,fair,r
def rank(b,A,P,m,t=30,f=1,dest='orig'):
    k=policy(m)[0]
    pool=np.sort(b.order[:k]) if k else np.arange(b.n)
    z,d,fair,r=scores(b,A[:,b.i],P[:,b.i],m,t,f,dest)
    ix=pool[np.argsort(-z[:,pool],kind='stable')[:,:11]]
    return ix,z,d,fair,r
def compare(base,sel):
    eq=sel[:,:,None]==base[:,None,:]
    common=eq.sum((1,2))
    a,b=np.indices(eq.shape[1:])
    disp=(eq*abs(a-b)).sum((1,2))/np.maximum(1,common)
    pos=eq.argmax(2)
    ok=eq.any(2)
    i,j=np.triu_indices(sel.shape[1],1)
    inv=((pos[:,i]>pos[:,j])&ok[:,i]&ok[:,j]).sum(1)
    return dict(change=(base[:,0]!=sel[:,0]),**{'keep'+str(k):eq[:,:k,:k].sum((1,2))/k for k in (3,5,10)},jac=common/(sel.shape[1]+base.shape[1]-common),displacement=np.where(common,disp,np.nan),tau=np.where(common>=2,1-4*inv/np.maximum(common*(common-1),1),np.nan))
def take(a,ix):return np.take_along_axis(a,ix,axis=1)
def measure(name,b,A,P,m,ref,res,orig):
    ix,z,d,fair,r=res
    ix=ix[:,:10]
    sel=b.i[ix]
    base=orig.i[ref[0][:,:10]]
    out=compare(base,sel)
    def avg(x):return x.mean(1)
    rent=take(A,sel)
    prem=take(d,ix)
    sc=take(z,ix)
    ab=w.area[sel]
    valid=b.valid[ix] if A.shape[0]==1 else np.ones_like(ix,bool)
    if A.shape[0]==1:
        q=b.req
        valid=(rent>=(q['minimum_rent_bdt'] or 0))&(rent<=b.M*(100+q['over_budget_percent'])/100)
    out.update(n=b.n,new=b.new,lost=b.lost,uncertain=b.unknown,violation=b.bad,returned=ix.shape[1],invalid=(~valid).sum(1),
        first=sel[:,0],rent=avg(rent),first_rent=rent[:,0],median=np.median(rent,axis=1),usage=avg(rent)/b.M,
        cos=avg(b.cos[ix]),space=avg(b.space[ix]),amen=avg(b.amen[ix]),minutes=avg(b.minutes[ix]),high=avg(b.high[ix]),worst=avg(b.worst[ix]),slack=avg(b.slack[ix]),
        premium=avg(prem>0),stored=avg(rounded((rent-w.P[sel])/w.P[sel]*100,2)>0),full=avg(fair==1) if r else np.nan,zero=avg(fair==0) if r else np.nan,
        contribution=r*avg(take(fair,ix)),score=sc[:,0],margin=sc[:,0]-sc[:,1] if b.n>1 else np.nan,
        hhi=(ab[:,:,None]==ab[:,None,:]).mean((1,2)),areas=1+(np.diff(np.sort(ab),axis=1)>0).sum(1),winner_out=~np.isin(base[:,0],b.i))
    for key,method in [('sym',7),('pre',8),('none',9)]:
        zz=baseline[name][method][1] if b is orig else scores(b,w.A[None,b.i],w.P[None,b.i],method)[0]
        out[key]=avg(take(zz,ix))
        out[key+'Loss']=zz.max()-zz[0,ix[:,0]]
    out['loss']=ref[1][0,ref[0][0,0]]-ref[1][0,ix[:,0]] if b is orig else np.nan
    if b is not orig:
        common=np.intersect1d(b.i,orig.i)
        old=ref[1][0]
        mask=np.isin(sel,common)
        j=np.searchsorted(orig.i,sel[np.arange(len(sel)),mask.argmax(1)])
        out['matchedLoss']=np.where(mask.any(1),old[np.isin(orig.i,common)].max()-old[np.minimum(j,len(old)-1)],np.nan) if len(common) else np.nan
    return out,sel
def config(k,j):
    switch=k in ['A0','A-10','A10','A-20','A20','uniform20','test']
    opts=[('base',30,1,'orig',range(1,10) if k.startswith('A') or k in ['test','uniform20'] else primary)]
    if switch and j<30:
        opts+=[('T'+str(t),t,1,'orig',[8]) for t in [10,15,20,25,30,35,40,50]]
        opts+=[('W'+str(f),30,f,'orig',[8]) for f in [0,.25,.5,.75,1,1.25,1.5,2]]
    if k in ['A0','A-20','A20','uniform20','test','K3'] and j<20:
        opts+=[(d,30,1,d,primary) for d in ['equal','reverse','high','low']]
    return opts
def block(k,start,count,mode):
    worlds=[w.draw(k,j) for j in range(start,start+count)]
    A,P=map(np.stack,zip(*worlds))
    store=defaultdict(list)
    for name,h in profiles.items():
        orig=static[name]
        b=context(h,A[0],True) if mode=='dynamic' else orig
        for opt,t,f,d,ms in config(k,start):
            for m in ms:
                key=opt+'_'+str(m)
                if not b.n:
                    store[key].append((dict(n=0,returned=0,new=0,lost=b.lost,uncertain=b.unknown,violation=b.bad),np.empty((count,0),int)))
                    continue
                ref=baseline[name][m] if opt=='base' else rank(orig,w.A[None],w.P[None],m,t,f,d)
                res=rank(b,A,P,m,t,f,d)
                out,sel=measure(name,b,A,P,m,ref,res,orig)
                if d!='orig':
                    partner=store['base_'+str(m)][-1][1]
                    out.update({'dest_'+a:v for a,v in compare(partner,sel).items()})
                    if len(h['req']['important_destinations'])==1:check(np.array_equal(sel,partner))
                if not k.startswith('K'):
                    check(out['loss'].min()>=-1e-10)
                    if m==9 or not f or k=='A0':check(not out['change'].any() and np.all(out['keep10']==1))
                    if m<=2:check(np.all(out['keep10']==1))
                if mode!='fixed':check(not out['invalid'].any())
                store[key].append((out,sel))
    return store,A,P
if __name__=='__main__':
    init()
    for k,n,mode in [('A0',1,'original'),('mean10',50,'original'),('test',10,'original'),('K3',1,'dynamic')]:
        t=time.monotonic()
        result=block(k,0,n,mode)
        print(k,len(result[0]),time.monotonic()-t,safe())
