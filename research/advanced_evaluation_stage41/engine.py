from .base import *
from research.advanced_evaluation_stage4.core import load,prepare,e,threadpool_limits
from research.advanced_evaluation_stage4.runner import compare,norm,dot,fair
from scipy.stats import spearmanr
import random,math,numpy as np

def retrieve(c,q,tick):
    space=e.knn.build_property_feature_space(candidates=c,preferences=q)
    tick('features')
    mat=space.candidate_vectors
    vec=space.tenant_vector
    cos=mat@vec/(np.linalg.norm(mat,axis=1)*np.linalg.norm(vec))
    tick('cosine')
    return {v.id:float(cos[i]) for i,v in enumerate(c)}
def values(c,q,policy):
    row=list(e.components(c,q).values()) if policy!='none' else [
        c.destination_access_score,e.wsm.calculate_budget_score(asking_rent_bdt=c.asking_rent_bdt,maximum_rent_bdt=q.maximum_rent_bdt),
        e.wsm.calculate_space_score(bedrooms=c.bedrooms,bathrooms=c.bathrooms,area_sqft=c.area_sqft,preferences=q),
        e.wsm.calculate_amenities_score(listing_amenities=c.amenities,preferred_amenities=q.nice_to_have_amenities),0.]
    if policy=='premium':row[-1]=fair(c.rent_assessment['difference_percent'],30,True)
    return row
def kernel(c,q,k,policy,w):
    parts={}
    start=last=time.perf_counter()
    def tick(key):
        nonlocal last
        t=time.perf_counter()
        parts[key]=(t-last)*1000
        last=t
    if k:
        sim=retrieve(c,q,tick)
        c=sorted(c,key=lambda r:(-round(sim[r.id],12),r.id))[:k]
    tick('selection')
    u=norm(w[:4]+[0] if policy=='none' else w)
    scores={v.id:[a*b for a,b in zip(u,values(v,q,policy))] for v in c}
    tick('score')
    ids=sorted(scores,key=lambda i:(-sum(scores[i]),i))[:10]
    tick('sort')
    json.dumps([(i,scores[i],sum(scores[i])) for i in ids])
    tick('output')
    return dict(ids=ids,ms=(last-start)*1000,**parts)
def price(r,p,m,w,t,premium):
    check(min(r,p,m,t)>0 and all(math.isfinite(i) for i in [r,p,m,t]))
    return w[1]*max(0,1-r/m)+w[4]*fair(round((r-p)/p*100,2),t,premium)
def simulate(data,q,w):
    out={}
    for pct in [-10,-5,-2,-1,-.5,.5,1,2,5,10]:
        counts=Counter()
        for a in data.values():
            r,p,m=a['rent'],a['pred'],q.maximum_rent_bdt
            b=round(r*(1+pct/100),2)
            valid=(q.minimum_rent_bdt or 0)<=b<=m*(1+q.over_budget_percent/100)
            counts['n']+=1
            counts['valid']+=int(valid)
            for prem,key in [(False,'sym'),(True,'premium')]:
                change=price(b,p,m,w,30,prem)-price(r,p,m,w,30,prem)
                violation=int(change*(1 if pct>0 else -1)>1e-12)
                counts[key]+=violation
                counts[key+'_valid']+=violation*valid
        check(not counts['premium'])
        out[str(pct)]=counts
    return out
def experiment(x,idx,archive,prev,drill):
    q=x['request']
    name=x['profile']['id']
    ds=q.important_destinations
    pr=[d.preference for d in ds]
    hi=pr.index(max(pr))
    lo=pr.index(min(pr))
    w=[getattr(q.priorities,k) for k in e.CRITERIA]
    c=x['scored'].candidates
    check(set(archive['sim'])=={v.id for v in c})
    check(e.evaluate(x,'HYBRID_V4')==archive['original']['HYBRID_V4'])
    times=[]
    keys=list(methods)
    rng=random.Random('42'+name)
    rng.shuffle(keys)
    if not drill:
        for rep in range(6):
            guard()
            for method in keys[rep:]+keys[:rep]:
                times.append(dict(rep=rep,method=method,**kernel(c,q,*methods[method],w)))
    start=time.perf_counter()
    sim=retrieve(c,q,lambda _:None)
    diagnostic=time.perf_counter()-start
    order=sorted(sim,key=lambda i:(-round(sim[i],12),i))
    ranges=x['access_check']['ranges_seconds']
    data={}
    for v in c:
        i=v.id
        raw=x['raw_by_id'][i]
        tt=[idx[i,d.id]['duration_seconds'] for d in ds]
        acc=[]
        for d,t in zip(ds,tt):
            l,h=ranges[d.id]
            acc.append(1-(t-l)/(h-l) if h!=l else 1)
        slack=[d.max_commute_minutes-t/60 for d,t in zip(ds,tt) if d.max_commute_minutes!=None]
        util=[t/(60*d.max_commute_minutes) for d,t in zip(ds,tt) if d.max_commute_minutes]
        a=raw['rent_assessment']
        delta=a['difference_percent']
        rent=v.asking_rent_bdt
        parts=values(v,q,'sym')
        data[i]=dict(rent=rent,pred=a['predicted_rent_bdt'],usage=rent/q.maximum_rent_bdt,delta=delta,above=int(delta>0),below=int(delta<0),
            premium=max(0,delta),discount=max(0,-delta),cos=sim[i],bed=v.bedrooms-q.minimum_bedrooms,bath=v.bathrooms-q.minimum_bathrooms,
            sqft=abs(v.area_sqft-q.preferred_area_sqft) if q.preferred_area_sqft else None,
            furnishing=int(v.furnishing_status not in q.furnishing_statuses) if q.furnishing_statuses else None,type=int(v.property_type not in q.property_types),
            minutes=dot(tt,pr)/sum(pr)/60,high=tt[hi]/60,worst=max(tt)/60,slack=min(slack,default=None),limit=max(util,default=None),
            location=parts[0],space=parts[2],amenities=parts[3] if q.nice_to_have_amenities else None,tt=tt,access=acc,parts=parts)
    def score(i,policy,v=w,t=30,dest=None):
        row=data[i]['parts'].copy()
        row[-1]=fair(data[i]['delta'],t,policy=='premium') if policy!='none' else 0
        if dest:row[0]=round(dot(data[i]['access'],dest)/sum(dest),4)
        return dot(norm(v[:4]+[0] if policy=='none' else v),row)
    objectives={p:{i:score(i,p) for i in order} for p in ('sym','premium','none')}
    def top(pool,fn):return sorted(pool,key=lambda i:(-fn(i),i))[:10]
    best={p:top(order,s.get) for p,s in objectives.items()}
    def avg(ids,k):
        return st.mean(data[i][k] for i in ids) if data[ids[0]][k]!=None else None
    def report(ids):
        return {prefix+k:avg(ids[:n],k) for prefix,n in [('first_',1),('five_',5),('',10)] for k in data[ids[0]] if k not in ['tt','access','parts']}
    records={}
    trials={}
    randoms=[ [random.Random('42'+name)] ][0][0]
    vectors={f'random{j}':[randoms.randint(1,5) for _ in w] for j in range(100)}
    for j,key in enumerate(e.CRITERIA):
        for sign in [-1,1]:
            u=w.copy()
            u[j]=min(max(w[j]+sign,1),5)
            vectors['local'+str(sign)+key]=u
    for m,(k,p) in methods.items():
        pool=order[:k]
        s=objectives[p]
        ids=top(pool,s.get)
        ref=best[p]
        original=prev['rows']['B'+str(k)]['ids'] if k and p=='sym' else None
        if not original:
            old=list(archive['sim'])[:k]
            original=sorted(old,key=lambda i:(-s[i],-archive['sim'][i]))[:10] if k else ids
        ties=Counter(s[i] for i in pool)
        r=records[m]=dict(ids=ids,trackA=original,ties=sum(v-1 for v in ties.values()),**report(ids),
            median_rent=st.median(data[i]['rent'] for i in ids),n=len(pool),eligible=len(order),reduction=1-len(pool)/len(order),
            excluded=[(i,s[i]) for i in ref if i not in pool],**compare(ref,ids))
        for depth in [1,3,5,10]:r['retain'+str(depth)]=len(set(ref[:depth])&set(pool))/depth
        for obj,sc in objectives.items():
            r[obj+'_first']=sc[ids[0]]
            r[obj+'_avg']=st.mean(sc[i] for i in ids)
            r[obj+'_regret']=sc[best[obj][0]]-sc[ids[0]]
            r[obj+'_gap']=st.mean(sc[i] for i in best[obj])-r[obj+'_avg']
            check(min(r[obj+'_gap'],r[obj+'_regret'])>=-1e-12)
        r['regret']=r[p+'_regret']
        r['gap']=r[p+'_gap']
        r.update({'tie_'+key:v for key,v in compare(original,ids).items()})
        r['retrieval_diff']=len(set(pool)-set(list(archive['sim'])[:k]))
        tr=trials[m]={}
        def trial(key,v=w,t=30,dest=None):
            active=norm(v[:4]+[0] if p=='none' else v)!=norm(w[:4]+[0] if p=='none' else w) or t!=30
            if dest:active=any(round(dot(data[i]['access'],dest)/sum(dest),4)!=data[i]['location'] for i in pool)
            chosen=top(pool,lambda i:score(i,p,v,t,dest)) if active else ids
            tr[key]=dict(ids=chosen,active=int(active),**compare(ids,chosen),first_minutes=data[chosen[0]]['minutes']-r['first_minutes'],
                **{metric:avg(chosen,metric)-r[metric] for metric in ['minutes','high','rent']},
                utility=st.mean(s[i] for i in chosen)-r[p+'_avg'])
        for key,v in vectors.items():trial(key,v)
        if p!='none':
            for t in (10,20,30,40,50):trial('threshold'+str(t),t=t)
            for factor in (0,.5,2):trial('weight'+str(factor),w[:4]+[factor*w[-1]])
        for key,v in [('equal',[1]*len(ds)),('reverse',[6-j for j in pr]),('high',[int(j==hi) for j in range(len(ds))]),('low',[int(j==lo) for j in range(len(ds))])]:
            trial(key,dest=v)
    for row in times:check(row['ids']==records[row['method']]['ids'])
    for j in range(100):check(norm(vectors['random'+str(j)])==prev['rows']['random_'+str(j)]['weights'])
    corr={}
    budget=[data[i]['parts'][1] for i in order]
    for p in ['sym','premium']:
        xx=[fair(data[i]['delta'],30,p=='premium') for i in order]
        corr[p+'_full']=xx.count(1)/len(xx)
        corr[p+'_floor']=xx.count(0)/len(xx)
        corr[p+'_pearson']=float(np.corrcoef(budget,xx)[0,1]) if min(len(set(xx)),len(set(budget)))>1 else None
        corr[p+'_rho']=float(spearmanr(budget,xx).statistic) if corr[p+'_pearson']!=None else None
    return dict(records=records,trials=trials,corr=corr,prices=simulate(data,q,norm(w)),data=data,weights=w,request=x['profile']['request']),times,diagnostic

def restore(path,lock):
    a=read(path)
    check(a['lock']==lock and a['digest']==hashlib.sha256(json.dumps(a['science'],separators=(',',':')).encode()).hexdigest())
    return a
def run(folder,drill=False):
    start=time.monotonic()
    check(read(U/'freeze.json')==sha(F) and sha(U/'before.json')==read(F)['inventory'])
    for p,h in read(U/'before.json').items():
        if p.startswith(('research/results/advanced_evaluation_stage4_v1/profiles/','research/results/advanced_evaluation_stage4_v1/timing/','research/advanced_evaluation_stage4/','backend/app/','research/nohuman_stage21/')):check(sha(Path(p))==h,p)
    profiles,args=load()
    check({p['id']:p['family'] for p in profiles}==read(F)['profiles'])
    print('load',time.monotonic()-start)
    for p in profiles[:2 if drill else None]:
        guard()
        check(not (U/'STOP').exists())
        name=p['id']
        path=U/folder/(name+'.json')
        lock=[sha(F),sha(Path(__file__)),sha(H/'base.py'),name,drill]
        if path.exists():
            restore(path,lock)
            continue
        t=time.perf_counter()
        x=prepare(p,*args)
        prep=time.perf_counter()-t
        result,times,diagnostic=experiment(x,args[1],read(O/'timing'/path.name),read(O/'profiles'/path.name),drill)
        digest=hashlib.sha256(json.dumps(result,separators=(',',':')).encode()).hexdigest()
        atomic(path,dict(lock=lock,science=result,digest=digest,times=times,diagnostic=diagnostic,prep=prep))
        print(name,time.monotonic()-start)
        if 'interrupt' in sys.argv:sys.exit(73)
if __name__=='__main__':
    with offline(),threadpool_limits(1):run(sys.argv[1] if len(sys.argv)>1 else 'primary',len(sys.argv)>1)
