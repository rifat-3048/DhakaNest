"""Independent scalar ranking on archival components and scenario worlds."""
from .summary import blocks
from .base import *
from . import worlds as w
import numpy as np,math
def close(x,y):
    check(math.isclose(float(x),float(y),abs_tol=1e-8,rel_tol=1e-10),str((x,y)))
def score(parts,weights,asking,pred,maximum,kind,t=30,f=1):
    check(pred>0 and asking>0 and maximum>0 and t>0)
    u=weights[:4]+[0 if kind=='none' else f*weights[-1]]
    d=round((asking-pred)/pred*100,2)
    val=[parts[0],max(0,1-asking/maximum),*parts[2:4],max(0,1-(abs(d) if kind=='sym' else max(0,d))/t)]
    return sum(a*(b/sum(u)) for a,b in zip(val,u))
def run():
    from research.advanced_evaluation_stage4.core import failures,state,load
    from research.nohuman_stage2.engine import request_schema
    w.setup()
    profiles,args=load()
    archives={}
    indexes={x['id']:i for i,x in enumerate(w.homes)}
    totals=Counter()
    valid={}
    for p in sorted(profiles,key=lambda p:p['id']):
        name=p['id']
        a=read(OLD/'primary'/(name+'.json'))['science']
        q=request_schema().model_validate(p['request'])
        eligible=[]
        for h in w.homes:
            if set(failures(h,q))-{'minimum','maximum'}:continue
            if state([args[1][h['id'],d.id] for d in q.important_destinations],q.important_destinations)=='COMMUTE_FEASIBLE':
                eligible.append(indexes[h['id']])
        valid[name]=(np.array(eligible),q.minimum_rent_bdt or 0,q.maximum_rent_bdt*(100+q.over_budget_percent)/100)
        c,lo,hi=valid[name]
        listing={indexes[i]:r for i,r in a['data'].items()}
        check(set(c[(w.A[c]>=lo)&(w.A[c]<=hi)])==set(listing))
        archives[name]=(a['weights'],q.maximum_rent_bdt,listing,sorted(listing,key=lambda i:(-round(listing[i]['cos'],12),i)))
    rows={(r['k'],r['mode'],r['opt']+'_'+r['m']):r for r in readcsv(V/'verified/results.csv')}
    bounds={(r['profile'],int(r['m']),int(r['t'])):r for r in readcsv(V/'bounds_v2.csv')}
    certs=0
    for (name,m,t),r in bounds.items():
        wt,M,data,order=archives[name]
        limit,kind=methods['M'+str(m)]
        pool=order[:limit]
        champion=int(r['winner'])
        def value(i,y):
            h=data[i]
            return score(h['parts'],wt,h['rent'],float(y),M,kind,t)
        def loses(level,what):
            def worst(i):
                P=data[i]['pred']
                if (what=='winner' and i!=champion) or (what=='rival' and i==champion):return value(i,P)
                lo=P*(1-level);hi=P*(1+level)
                vals=[value(i,lo),value(i,hi)]
                if lo<=data[i]['rent']<=hi:vals.append(value(i,data[i]['rent']))
                return min(vals) if i==champion else max(vals)
            return min(pool,key=lambda i:(-worst(i),i))!=champion
        for level in [1,2,5,10,15,20,30]:
            check(int(r['cert'+str(level)])==int(not loses(level/100,'both')));certs+=1
        for what in ['winner','rival','both']:
            v=float(r[what+'Bound'])
            check(loses(v,what)==(r[what+'Status']=='VERIFIED_NUMERICAL'))
            check(not loses(max(0,v-1e-6),what),str((r,what)))
    cases=[]
    for k,mode,res,A,P in blocks():
        safe()
        if k.startswith('A'):
            check(np.allclose(P,w.P*(100+int(k[1:]))/100))
        if k in ['test','xgb','cat','rf','alt','center']:
            s=w.sources.get(k,w.sources['test'])
            ratios=np.array([r['predicted']/r['actual'] for r in s])
            source='validation' if k in ['xgb','cat','rf'] else 'test' if k=='center' else k
            for j,p in enumerate(P):
                rng=np.random.default_rng([61000 if source=='alt' else 51000,int(hashlib.sha256(source.encode()).hexdigest()[:8],16),j])
                q=ratios[rng.integers(len(s),size=len(p))]
                check(np.allclose(p/w.P,q/(math.exp(np.log(ratios).mean()) if k=='center' else 1)))
        if k.startswith('K'):
            y=set(float(r['base_rent_bdt']) for r in w.train)
            if k[:2] in ['K3','K4','K5']:check(set(A.flat)<=y)
            if k=='K7':check(all(sorted(v)==sorted(w.A) for v in A))
            if k=='K2':check(all(abs(x-round(float(p*u),2))<1e-7 for x,p,u in zip(A[0],w.P,w.arr(w.sources['test'],'ratio')[w.rng('K2',0).integers(2291,size=2500)])))
        for key,r in res.items():
            opt,m=key.split('_');m=int(m)
            tag=rows[k,mode,key]
            flag=np.array([len(p['request']['important_destinations'])>1 or 'dest_change' not in r for p in sorted(profiles,key=lambda x:x['id'])])
            for col in ['change','keep10','minutes','cos','premium','rent','usage','amen','margin','loss','preLoss','symLoss','noneLoss','dest_change']:
                if col not in r:continue
                x=r[col][flag]
                ok=np.isfinite(x)
                n=ok.sum(1)
                if n.max():
                    per=np.nansum(x,1)[n>0]/n[n>0]
                    close(tag[col],st.mean(per.tolist()))
                    totals['aggregates']+=1
            check(int(tag['reps'])==r['ids'].shape[1])
            if opt!='base' and not opt.startswith(('W','T')):continue
            limit,kind=methods['M'+str(m)]
            for j,(name,(wt,M,data,order)) in enumerate(archives.items()):
                if mode=='dynamic':
                    c,lo,hi=valid[name]
                    valid_mask=(A[:,c]>=lo)&(A[:,c]<=hi)
                    check(np.array_equal(valid_mask.sum(1),r['n'][j]))
                    taken=r['ids'][j]
                    check(np.isin(taken[taken>=0],c).all())
                    asks=np.take_along_axis(A,taken,axis=1)
                    check(((taken<0)|((asks>=lo)&(asks<=hi))).all())
                    totals['dynamic_lists']+=len(A)
                    continue
                if not (k.startswith('A') and opt=='base') and j not in [0,20,40]:continue
                t=int(opt[1:]) if opt.startswith('T') else 30
                f=float(opt[1:]) if opt.startswith('W') else 1
                def sc(i):return score(data[i]['parts'],wt,float(A[0,i]),float(P[0,i]),M,kind,t,f)
                chosen=sorted(order[:limit],key=lambda i:(-sc(i),i))[:10]
                check(chosen==list(r['ids'][j,0]),str((k,key,name)))
                totals['scalar_rankings']+=1
                close(r['score'][j,0],sc(chosen[0]))
                if k=='A0' and opt=='base':
                    check(not r['change'][j,0])
                if k.startswith('A') and abs(int(k[1:])) in [1,2,5,10,15,20,30] and opt=='base':
                    if int(bounds[name,m,30]['cert'+str(abs(int(k[1:])))]):check(not r['change'][j,0])
        print(k,mode)
    totals['certificates']=certs
    totals['conditions']=len(rows)
    atomic(V/'INDEPENDENT_VERIFICATION.json',dict(counts=totals,scope='All original and A-grid base ranks. Other fixed-universe first-world scalar checks on first ID per family including weight/threshold. All dynamic base lists checked for constraints, not exhaustive scalar reranking. Selected aggregate metrics every condition. All bounds grid and local numerical brackets. Historical global direction and donor membership. Not full independent random replay.'))
if __name__=='__main__':
    with offline():run()
