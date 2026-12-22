from .base import *
import numpy as np
edges=[10000,15000,20000,30000,40000,60000,100000]
def band(x):return np.searchsorted(edges,x)
def arr(a,k):return np.array([x[k] for x in a])
def setup():
    global homes,A,P,area,typ,size,train,sources,groups,donors
    homes=sorted(read(S/'properties.json'),key=lambda x:x['id'])
    A=arr(homes,'asking_rent_bdt').astype(float)
    P=np.array([h['rent_assessment']['predicted_rent_bdt'] for h in homes])
    size=arr(homes,'area_sqft')
    area=np.unique(arr(homes,'broad_area'),return_inverse=True)[1]
    typ=np.unique(arr(homes,'property_type'),return_inverse=True)[1]
    groups=dict(area=area,type=typ,band=band(P),global_=np.zeros(len(A),int))
    train=readcsv(Path('ml/data/splits/train.csv'))
    hand=read(HAND/'STAGE51_ERROR_PROPAGATION_INPUTS.json')['records']
    sources={m:sorted([x for x in hand if x['model']==model and x['split']==split],key=lambda x:x['id']) for m,model,split in [('test','xgboost','test'),('xgb','xgboost','validation'),('cat','catboost','validation'),('rf','random_forest','validation')]}
    check(all(np.array_equal(arr(sources[m],'id'),arr(sources['xgb'],'id')) for m in ['cat','rf']))
    donors={}
    def build(name,src,sk,tk,minimum,back=False):
        pools=defaultdict(list)
        local=defaultdict(list)
        for j,k in enumerate(sk):
            pools[k].append(j)
            local[src[j].get('broad_area')].append(j)
        d=[]
        for k in sorted(set(tk)):
            ix=np.where(np.array([t==k for t in tk]))[0]
            pool=pools[k]
            flag='direct'
            if len(pool)<minimum:
                pool=local[homes[ix[0]]['broad_area']] if back else []
                flag='area'
            if len(pool)<minimum:pool=range(len(src));flag='global'
            d.append((ix,np.array(pool),str(k),flag))
        donors[name]=d
    test=sources['test']
    cuts=[max(x['predicted'] for x in test if x['bin']==i) for i in range(1,10)]
    build('decile',test,arr(test,'bin'),np.searchsorted(cuts,P)+1,30)
    build('band',test,band(arr(test,'predicted')),band(P),30)
    build('geo',test,arr(test,'area'),arr(homes,'broad_area'),30)
    build('K4',train,arr(train,'broad_area'),arr(homes,'broad_area'),10)
    def key(h):return h['broad_area'],int(float(h['bedrooms'])),int(float(h['area_sqft'])//500)
    build('K5',train,list(map(key,train)),list(map(key,homes)),10,True)
    build('K7',homes,[key(h)[:2] for h in homes],[key(h)[:2] for h in homes],1)
def schedule():
    for d in [0,-50,-40,-30,-25,-20,-15,-10,-5,-2,-1,1,2,5,10,15,20,25,30,40,50]:yield 'A'+str(d),1
    for b in ['uniform','mean','median']:
        for d in [1,2,5,10,15,20,25,30,40,50]:yield b+str(d),100
    for b in ['test','alt','center','decile','band','geo','xgb','cat','rf','area0','area25','area50','area75','area100','type100','band100','global_100']:yield b,200 if b=='test' else 100
    for k in range(1,9):yield 'K'+str(k),1 if k==8 else 20
    for k in ['K3ind','K3bias','K5area','K1shared']:yield k,20
def rng(key,j):
    return np.random.default_rng([61000 if key=='alt' else 51000,int(hashlib.sha256(key.encode()).hexdigest()[:8],16),j])
def draw(k,j):
    n=len(P)
    g=rng(k,j)
    def sample(key):
        ids=np.empty(n,int)
        for ix,pool,_,_ in donors[key]:ids[ix]=g.choice(pool,len(ix),replace=key!='K7')
        return ids
    a,p=A,P
    if k.startswith('A'):p=P*(1+int(k[1:])/100)
    elif k.startswith('K'):
        base=k[:2]
        g=rng(base,j)
        if base=='K1':
            u=g.uniform(-.2,.2,n)
            a=A*(1+u)
        elif base=='K2':
            s=sources['test']
            a=P*arr(s,'ratio')[g.integers(len(s),size=n)]
        elif base=='K7':a=A[sample(base)]
        else:
            y=arr(train,'base_rent_bdt').astype(float)
            if base=='K8':
                a=np.empty(n)
                for ix,pool,_,_ in donors['K4']:a[ix]=np.median(y[pool])
            else:
                ids=g.integers(len(y),size=n) if base=='K3' else sample('K4' if base=='K4' else 'K5')
                a=y[ids]
                if base=='K6':a=a*size/arr(train,'area_sqft').astype(float)[ids]
        a=np.array([round(float(v),2) for v in a])
        if k=='K3ind':p=P*(1+rng('uniform20',j).uniform(-.2,.2,n))
        if k=='K3bias':p=P*.8
        if k=='K1shared':p=P*(1+u)
        if k=='K5area':p=P*np.exp(.2*rng('area100',j).normal(size=max(area)+1)[area])
    elif k in sources or k in ['alt','center','decile','band','geo']:
        s=sources.get(k,sources['test'])
        z=np.log(arr(s,'predicted')/arr(s,'actual'))
        if k=='center':z-=z.mean()
        if k in donors:ids=sample(k)
        else:ids=rng('validation' if k in ['xgb','cat','rf'] else 'test' if k=='center' else k,j).integers(len(s),size=n)
        p=P*np.exp(z[ids])
    else:
        name=k.rstrip('0123456789')
        t=int(k[len(name):])/100
        if name in groups:
            codes=groups[name]
            z=np.sqrt(t)*g.normal(size=max(codes)+1)[codes]+np.sqrt(1-t)*g.normal(size=n)
            p=P*np.exp(.2*z)
        elif name=='uniform':p=P*(1+g.uniform(-t,t,n))
        else:p=P*np.exp(t*g.normal(size=n)-(.5*t*t if name=='mean' else 0))
    check(np.all(np.isfinite(a+p)&(a>0)&(p>0)))
    return a,p
