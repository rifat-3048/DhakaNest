from .base import *
from research.advanced_evaluation_stage41.engine import load,prepare,restore,values,retrieve,fair,dot,norm,e,threadpool_limits
from research.advanced_evaluation_stage4.core import failures,state
import numpy as np
def freeze():
    if not I.exists():
        atomic(I,files())
        atomic(U/'initial.json',prior())
    check(read(I)==files())
    for k,v in read(HAND/'STAGE51_HANDOFF_CHECKSUMS.json').items():check(sha(HAND/k)==v)
    check(sha(next(ML.glob('*.zip')))==read(ML/'receipt.json')['sha256'])
    h=read(HAND/'STAGE51_ERROR_PROPAGATION_INPUTS.json')['records']
    counts=Counter(x['model']+'_'+x['split'] for x in h)
    check(sorted(counts.values())==[2289]*3+[2291])
    profiles,args=load()
    homes,idx,keys,anchors,_=args
    homes.sort(key=lambda x:x['id'])
    check(len(profiles)==60 and len(homes)==2500 and len(anchors)==12)
    quality=Counter(x['quality_status'] for x in idx.values())
    check(sorted(quality.values())==[236,2481,27283])
    cache={}
    results=[]
    cases={}
    totals=Counter()
    for profile in sorted(profiles,key=lambda x:x['id']):
        safe()
        name=profile['id']
        src=OLD/'primary'/(name+'.json')
        saved=restore(src,read(src)['lock'])['science']
        req=profile['request']
        check(saved['request']==req and name in keys)
        x=prepare(profile,*args,request_override=dict(req,minimum_rent_bdt=None,maximum_rent_bdt=10000000))
        q=x['request']
        ds=q.important_destinations
        w=[getattr(q.priorities,k) for k in e.CRITERIA]
        check(w==saved['weights'])
        c=x['scored'].candidates
        by={v.id:v for v in c}
        maximum=req['maximum_rent_bdt']
        filt=[]
        unknown=[]
        bad=[]
        for j,r in enumerate(homes):
            if failures(r,q):continue
            status=state([idx[r['id'],d.id] for d in ds],ds)
            check((status=='COMMUTE_FEASIBLE')==(r['id'] in by))
            ok=(req['minimum_rent_bdt'] or 0)<=r['asking_rent_bdt']<=maximum*(100+q.over_budget_percent)/100
            if ok:totals[status]+=1
            if status=='REVIEW_REQUIRED':unknown.append(j)
            elif status=='COMMUTE_VIOLATION':bad.append(j)
            else:filt.append(j)
        original=[v for v in c if (req['minimum_rent_bdt'] or 0)<=v.asking_rent_bdt<=maximum*(100+q.over_budget_percent)/100]
        sim=retrieve(original,q,lambda _:None)
        check(sim.keys()==saved['data'].keys())
        for v in original:
            a=saved['data'][v.id]
            parts=values(v,q,'sym')
            check(abs(sim[v.id]-a['cos'])<1e-10 and parts[2:]==a['parts'][2:])
        for m,(k,policy) in methods.items():
            pool=sorted(sim,key=lambda i:(-round(sim[i],12),i))[:k]
            def score(i):
                a=saved['data'][i]
                return dot(norm(w if policy!='none' else w[:4]+[0]),a['parts'][:4]+[fair(a['delta'],30,policy=='premium')])
            ids=sorted(pool,key=lambda i:(-score(i),i))[:10]
            row=saved['records'][m]
            check(row['ids']==ids,name+m)
            metrics={t:st.mean(saved['data'][i][t] for i in ids) for t in ['rent','minutes','above','cos']}
            check(all(abs(row[t]-v)<1e-9 for t,v in metrics.items()))
            results.append(dict(profile=name,method=m,**metrics))
        def vectors(v):
            mat=e.knn.build_property_feature_space(candidates=v,preferences=q)
            return mat.candidate_vectors.tolist(),mat.tenant_vector.tolist()
        objects=[by[homes[j]['id']] for j in filt]
        mat,vec=vectors(objects)
        cache[name]=dict(req=req,family=profile['family'],w=w,ix=filt,unknown=unknown,bad=bad,mat=mat,vec=vec,
            tt=[[idx[v.id,d.id]['duration_seconds'] for d in ds] for v in objects],parts=[values(v,q,'sym')[2:4] for v in objects],
            original={m:r['ids'] for m,r in saved['records'].items()})
        cases.setdefault(profile['family'],name)
        if len(ds)>1:cases.setdefault('multi',name)
        print(name,len(filt))
    check(sorted(totals.values())==[223,2560,28545])
    for k,fn in [('low',lambda a:-a['req']['maximum_rent_bdt']),('high',lambda a:a['req']['maximum_rent_bdt']),('location',lambda a:a['w'][0]),('rent',lambda a:a['w'][4]),('structure',lambda a:a['w'][2])]:
        cases[k]=max(cache,key=lambda i:fn(cache[i]))
    table('baseline',results)
    atomic(U/'cache.json',dict(profiles=cache,home_ids=[r['id'] for r in homes]))
    atomic(F,dict(requirements=read(H/'design.json'),inputs=sha(I),cache=sha(U/'cache.json'),cases=cases,methods=methods,counts=counts,quality=quality,states=totals,platform=[platform.platform(),sys.version,np.__version__,safe()],
        design="""Retrospective development only. Policy B. Exact Stage41 Appendix B ID order after 12-place cosine; raw WSM then ID. Delta Python round 2, alternative asks cents; no invalid replacements. PCG64 seed 51000 plus deterministic stream and repetition; seed 61000 alternate. One world across profiles; same row identities for validation. A all nine; B all listed magnitudes 100 worlds each; C test global 200, validation triple 100, test area/decile/band/centered 100, alternate test 100. Sample historical rows uniformly, preserve vector not building dependence, z natural log p/y; strata min30 else global. E log SD .2 median centered, all rho and groups 100. H/I M8 all specified thresholds/weights with baseline +/-10/20 and first 30 test and uniform20 worlds; within own and common objectives. K1 uniform20 K2 reverse test ratio K3 global K4 broad K5 broad+bed+500 sqft floor K6 same rate K7 permute broad+bed K8 broad median. Min10 then broad then global for training donors. K1-7 fixed/dynamic 20 worlds K8 once, joint dynamic K3 independent uniform20 and -20 systematic, K5 area and K1 shared uniform20. Destination transformations all primary at zero and +/-20 plus 20 uniform20/test/K3 dynamic. All profile means, empty null with coverage, overlap /K, ties exact. Common reference all-feasible original policies within same universe; no cross-normalization regret. G independent boxes bisection to .000001 relative, global sampled grid upper bounds, limit 50%; boundary .001 score, 1pp premium. Subgroups exact priorities, family, destinations, budget 10k bins, pool hundreds, margin .01, original first property band (Stage5), area/type/premium sign. World MCSE at half/full. Small secondary subsets for resources, not tuned. No inferential claims. 1 worker/thread, guard 600MiB, tree 1GiB, free384MiB. Check arithmetic 1e-8, ranks exact."""))
    atomic(U/'freeze.json',sha(F))
    print(totals,sha(F))
if __name__=='__main__':
    with offline(),threadpool_limits(1):freeze()
