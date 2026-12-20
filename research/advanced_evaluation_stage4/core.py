from .common import *
from collections import Counter
import math,random
from research.nohuman_stage21.adapter import prepare
from research.nohuman_stage21.contract import population
from research.ors_integration.verify import independently_verify
from research.nohuman_stage2 import engine as e
from research.benchmark.common import digest
from research.ors_qc_resolution.geodesic import inverse,short_line_ode
from sklearn.neighbors import NearestNeighbors
from threadpoolctl import threadpool_limits
K=['10','20','30','50','100','all']
def load():
    check(sha(P)==read(O/'protocol/hash.json') and sha(O/'protected.json')==read(P)['inputs_sha256'])
    for path,h in read(O/'protected.json').items():
        if path.startswith(('research/datasets/benchmark_v1_1/','backend/app/services/','research/nohuman','research/ors_','research/results/nohuman_stage2','research/results/ors_qc_resolution_v1/quality_overlays/B_')):
            check(sha(Path(path))==h,path)
    homes,profiles,anchors,splits=[read(S/(x+'.json')) for x in ('properties','tenant_profiles','destinations','profile_splits')]
    population(homes,profiles,anchors,splits,sha(MODEL))
    idx,proof=independently_verify()
    seen=set()
    with (Q/'quality_overlays/B_METADATA_AWARE.jsonl').open() as f:
        for line in f:
            r=json.loads(line)
            key=r['listing_id'],r['destination_id']
            check(key not in seen)
            seen.add(key)
            idx[key]['quality_status']=r['quality_status']
    check(seen==idx.keys() and len(idx)==30000)
    return [p for p in profiles if p['partition']=='development'],(homes,idx,set(splits['development']),anchors,sha(MODEL))
def failures(h,q):
    r,a=h['asking_rent_bdt'],h['area_sqft']
    tests=dict(identity=bool(h['id']),active=h['status']=='approved' and h['is_available'] is True,
        finite=0<r<math.inf and 0<a<math.inf,type=h['property_type'] in q.property_types,
        furnishing=not q.furnishing_statuses or h['furnishing_status'] in q.furnishing_statuses,
        minimum=r>=(q.minimum_rent_bdt or 0),maximum=r<=q.maximum_rent_bdt*(100+q.over_budget_percent)/100,
        bedrooms=h['bedrooms']>=q.minimum_bedrooms,bathrooms=h['bathrooms']>=q.minimum_bathrooms,
        size=(q.minimum_area_sqft or 0)<=a<=(q.maximum_area_sqft or math.inf),
        amenities=set(q.must_have_amenities)<=set(h['amenities']),
        date=not q.desired_move_in_date or h['available_from'][:10]<=q.desired_move_in_date.isoformat())
    return [k for k,v in tests.items() if not v]
def state(routes,ds,violation_first=False):
    unknown=bad=False
    for r,d in zip(routes,ds,strict=True):
        if r is None or r['quality_status'] not in ('ACCEPTED','ACCEPTED_WITH_CAVEAT'):unknown=True
        elif d.max_commute_minutes is not None and r['duration_seconds']>60*d.max_commute_minutes:bad=True
    if unknown and not (bad and violation_first):return 'REVIEW_REQUIRED'
    return 'COMMUTE_VIOLATION' if bad else 'COMMUTE_FEASIBLE'
def audit(x,idx):
    counts=Counter()
    changes=[]
    ds=x['request'].important_destinations
    accepted=set()
    for i,h in x['raw_by_id'].items():
        fail=failures(h,x['request'])
        counts.update(fail)
        check((not fail)==(i in x['states']),i)
        if fail:continue
        rr=[idx[i,d.id] for d in ds]
        s=state(rr,ds)
        check(s==x['states'][i]['status'])
        if state(rr,ds,True)!=s:changes.append(i)
        if s=='COMMUTE_FEASIBLE':accepted.add(i)
    check(accepted=={c.id for c in x['scored'].candidates})
    return dict(failed=counts,precedence_changes=changes,states={i:v['status'] for i,v in x['states'].items()})
def nearest(c,q,mark):
    f=e.knn.build_property_feature_space(candidates=c,preferences=q)
    check(len(f.tenant_vector)==20)
    mark('features')
    d,j=NearestNeighbors(n_neighbors=len(c),metric='cosine',algorithm='brute').fit(f.candidate_vectors).kneighbors(f.tenant_vector.reshape(1,-1))
    mark('cosine_and_all_neighbors')
    order=sorted(zip(d[0],j[0]),key=lambda t:(float(t[0]),int(t[1])))
    sim={c[i].id:round(min(1.,max(0.,1-float(v))),4) for v,i in order}
    mark('stable_selection')
    return sim
def rank(ids,scores,sim=None):
    return sorted(ids,key=(lambda i:(-scores[i],-sim[i])) if sim else lambda i:(-scores[i],i))[:10]
def baseline(x,idx):
    p=x['profile']['id']
    old=read(A/'per_profile'/(p+'.json'))
    original={k:e.evaluate(x,k) for k in e.METHODS}
    check(original==old['baseline_results'],p+' methods')
    check(next(r for r in read(B/'stage2_impact.json')['results'] if r['profile_id']==p)['new_sha256']==digest(original['HYBRID_V4']))
    g=audit(x,idx)
    check([len(x['states']),len(x['scored'].candidates),list(g['states'].values()).count('REVIEW_REQUIRED')]==[old[k] for k in ('hard_candidates','feasible_candidates','uncertain_candidates')])
    w=e.validate_wsm(x)
    with (A/'WSM_components'/(p+'.jsonl')).open() as f:check(w['all_survivor_components']==[json.loads(l) for l in f],p+' components')
    sim=nearest(x['scored'].candidates,x['request'],lambda k:None)
    check(list(sim)[:10]==original['KNN_MATCHED_SHORTLIST']['ids'])
    return dict(original=original,sim=sim,audit=g,access=x['access_check'])
def timing(x,homes,idx,b):
    q=x['request']
    ds=q.important_destinations
    rng=random.Random('42'+x['profile']['id'])
    rows=[]
    for rep in range(-3,10):
        guard()
        methods=['HYBRID_V4','WSM_ALL_V4','KNN_MATCHED_SHORTLIST','FILTER','AREA_FIRST','RANDOM_TRIAL0','exhaustive']+K
        rng.shuffle(methods)
        for k in ['shared']+methods:
            parts={}
            def mark(label):
                nonlocal prev
                t=time.perf_counter()
                parts[label]=(t-prev)*1000
                prev=t
            cpu=time.process_time()
            start=prev=time.perf_counter()
            if k=='shared':
                hard=e.service.filter_recommendation_candidates(homes,q)
                mark('filter')
                routes=[[idx[c.id,d.id] for d in ds] for c in hard.candidates]
                mark('lookup')
                states=[state(rr,ds) for rr in routes]
                mark('feasibility_oracle')
                scored=e.service.score_destination_access(commute_response=x['commute'],preferences=q)
                mark('normalize')
                ids=[c.id for c in scored.candidates]
            elif k in e.METHODS:
                ids=e.evaluate(x,k)['ids']
            else:
                c=x['scored'].candidates
                sim=None if k=='exhaustive' else nearest(c,q,mark)
                pool=list(sim) if sim else [v.id for v in c]
                if k.isdigit():pool=pool[:int(k)]
                weights=e.wsm.normalize_priority_weights(q.priorities)
                comp={i:e.components(byid[i],q) for i in pool}
                scores={i:sum(weights[j]*v for j,v in z.items()) for i,z in comp.items()}
                mark('components')
                ids=rank(pool,scores,sim)
                mark('sort')
                out=[dict(id=i,score=scores[i],contributions={j:v*weights[j] for j,v in comp[i].items()}) for i in ids]
                mark('explanation')
                json.dumps(out)
                mark('serialize')
            ms=(time.perf_counter()-start)*1000
            cpu_ms=(time.process_time()-cpu)*1000
            if k=='shared':
                byid={v.id:v for v in x['scored'].candidates}
                check(ids==list(byid))
            elif k in e.METHODS:check(ids==b['original'][k]['ids'])
            elif k in ['10','exhaustive']:check(ids==b['original']['HYBRID_V4' if k=='10' else 'WSM_ALL_V4']['ids'])
            if rep>=0:rows.append(dict(rep=rep,method=k,ms=ms,cpu_ms=cpu_ms,parts=parts,rss=memory()['working_bytes'],ids=ids))
    return rows
def execute(group,fn):
    started=time.monotonic()
    profiles,args=load()
    protocol=read(P)
    check({p['id']:p['family'] for p in profiles}==protocol['profiles'])
    lock={k:sha(C/k) for k in ['common.py','core.py']+([] if group=='timing' else ['runner.py'])}
    lock['protocol']=sha(P)
    folder=O/group
    for p in profiles:
        guard()
        check(time.monotonic()-started<2700)
        name=p['id']
        path=folder/(name+'.json')
        seal=folder/(name+'.seal')
        if seal.exists():
            check(read(seal)==[lock,sha(path)])
            continue
        t=time.monotonic()
        x=prepare(p,*args)
        if group=='timing':
            b=baseline(x,args[1])
            result=dict(**b,timing=timing(x,*args[:2],b))
        else:
            old=O/'timing'/path.name
            check(sha(old)==read(old.with_suffix('.seal'))[1])
            result=fn(x,args[1],read(old))
        temp=folder/(name+str(time.time_ns())+'.part')
        save(temp,dict(profile=name,family=p['family'],seconds=time.monotonic()-t,memory=guard(),**result))
        temp.rename(path)
        save(seal,[lock,sha(path)])
        print(name,round(time.monotonic()-started,2),flush=True)
    print(memory())
if __name__=='__main__':
    with offline(),threadpool_limits(1):execute('timing',None)
