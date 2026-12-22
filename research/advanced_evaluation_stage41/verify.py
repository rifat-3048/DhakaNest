"""Independent scalar oracle, with no imports from the ranking worker."""
from .base import *
from research.ors_integration.verify import independently_verify
import math
def verify():
    idx,_=independently_verify()
    homes=read(S/'properties.json')
    counts=Counter()
    quality=Counter()
    for row in idx.values():
        if row['source_snap']['snapped_distance']>150 or min(row['distance_meters'],row['duration_seconds'])==0:quality['review']+=1
        elif row['destination_snap'].get('snapped_distance')==None:quality['caveat']+=1
        else:quality['accepted']+=1
    profiles=read(F)['profiles']
    seen=set()
    for profile in read(S/'tenant_profiles.json'):
        if profile['partition']!='development':continue
        guard()
        n=profile['id']
        check(n in profiles and n not in seen and profiles[n]==profile['family'])
        seen.add(n)
        x=read(U/'primary'/(n+'.json'))
        z=x['science']
        check(hashlib.sha256(json.dumps(z,separators=(',',':')).encode()).hexdigest()==x['digest'])
        q=profile['request']
        ds=q['important_destinations']
        pr=[d['preference'] for d in ds]
        eligible={}
        for h in homes:
            i=h['id']
            if not (h['is_available'] and h['status']=='approved' and h['property_type'] in q['property_types'] and
                (not q['furnishing_statuses'] or h['furnishing_status'] in q['furnishing_statuses']) and
                h['available_from']<=(q['desired_move_in_date'] or '9999-12-31') and
                (q['minimum_rent_bdt'] or 0)<=h['asking_rent_bdt']<=q['maximum_rent_bdt']*(1+q['over_budget_percent']/100) and
                (q['minimum_area_sqft'] or 0)<=h['area_sqft']<=(q['maximum_area_sqft'] or math.inf) and
                set(q['must_have_amenities'])<=set(h['amenities']) and all(h[j]>=q['minimum_'+j] for j in ['bedrooms','bathrooms'])):
                counts['rejected']+=1
                continue
            rr=[idx[i,d['id']] for d in ds]
            if any(r['source_snap']['snapped_distance']>150 or not r['distance_meters'] or not r['duration_seconds'] or (r['destination_snap'].get('snapped_distance') or 0)>150 for r in rr):
                counts['uncertain']+=1
                continue
            if any(r['duration_seconds']>60*(d['max_commute_minutes'] or math.inf) for d,r in zip(ds,rr)):
                counts['violation']+=1
                continue
            eligible[i]=h
        data=z['data']
        check(eligible.keys()==data.keys())
        counts['feasible']+=len(data)
        targets=[q['minimum_bedrooms'],q['minimum_bathrooms'],q['preferred_area_sqft']]
        features=['bedrooms','bathrooms','area_sqft']
        bounds=[[h[k] for h in eligible.values()]+[t] for k,t in zip(features,targets)]
        ranges=[(min(v),max(v)) for v in bounds]
        def scale(v):return [(x-a)/(b-a) if b>a else 1 for x,(a,b) in zip(v,ranges)]
        query=scale(targets)
        nice=set(q['nice_to_have_amenities'])
        times={i:[idx[i,d['id']]['duration_seconds'] for d in ds] for i in data}
        spans=[(min(v),max(v)) for v in zip(*times.values())]
        sim={}
        values={}
        for i,h in eligible.items():
            v=scale([h[k] for k in features])
            am=set(h['amenities']) if nice else set()
            dot=1/math.sqrt(len(q['property_types']))+1/math.sqrt(len(q['furnishing_statuses']) or 3)
            if any(query) and any(v):dot+=sum(a*b for a,b in zip(v,query))/(math.hypot(*v)*math.hypot(*query))
            if am:dot+=len(nice&am)/math.sqrt(len(nice)*len(am))
            sim[i]=dot/math.sqrt((2+any(query)+bool(nice))*(2+any(v)+bool(am)))
            check(abs(sim[i]-data[i]['cos'])<1e-12,i)
            a=h['rent_assessment']
            d=a['difference_percent']
            check(data[i]['delta']==d and data[i]['pred']==a['predicted_rent_bdt'] and data[i]['rent']==h['asking_rent_bdt'])
            check(times[i]==data[i]['tt'] and abs(data[i]['minutes']-sum(t*p for t,p in zip(times[i],pr))/60/sum(pr))<1e-10)
            loc=round(sum(p*(1-(t-l)/(u-l) if u!=l else 1) for p,t,(l,u) in zip(pr,times[i],spans))/sum(pr),4)
            space=(1/(1+h['bedrooms']-targets[0])+1/(1+h['bathrooms']-targets[1])+max(0,1-abs(h['area_sqft']-targets[2])/(.4*targets[2])))/3
            values[i]=[loc,max(0,1-h['asking_rent_bdt']/q['maximum_rent_bdt']),space,len(nice&am)/len(nice) if nice else 1,max(0,1-abs(d)/30)]
            check(all(abs(a-b)<1e-12 for a,b in zip(values[i],data[i]['parts'])))
        order=sorted(data,key=lambda i:(-round(sim[i],12),i))
        w=[q['priorities'][k] for k in ['location','budget','space','amenities','rent_fairness']]
        check(w==z['weights'])
        for m,(k,p) in methods.items():
            r=z['records'][m]
            weights=w if p!='none' else w[:4]+[0]
            scores={}
            for i,v in values.items():
                tail=1 if p=='premium' and data[i]['delta']<0 else v[-1]
                scores[i]=sum(a/sum(weights)*b for a,b in zip(weights,v[:4]+[tail]))
            full=sorted(scores,key=lambda i:(-scores[i],i))
            pool=set(order[:k])
            ids=[i for i in full if i in pool][:10]
            check(ids==r['ids'],n+m)
            check(abs(scores[full[0]]-scores[ids[0]]-r['regret'])<1e-12 and abs(r['gap']-sum(scores[i]-scores[j] for i,j in zip(full,ids))/10)<1e-12)
            for j in [1,3,5,10]:check(r['retain'+str(j)]==len(pool.intersection(full[:j]))/j)
            for j in [3,5,10]:check(r['overlap'+str(j)]==len(set(ids[:j])&set(full[:j]))/j)
            for field in ['rent','cos','minutes','above','usage']:
                check(abs(r[field]-sum(data[i][field] for i in ids)/10)<1e-8)
            tr=z['trials'][m]
            check(len(tr)==(114 if m=='M9' else 122))
            for key,t in tr.items():
                chosen=t['ids']
                check(len(set(chosen))==10 and set(chosen)<=pool)
                if k==10:check(set(chosen)==set(ids))
                if len(ds)==1 and key in ['high','low','equal','reverse']:check(not t['active'])
                shared=set(ids)&set(chosen)
                if shared:check(t['mad']==sum(abs(ids.index(i)-chosen.index(i)) for i in shared)/len(shared))
                for field in ['rent','minutes']:
                    check(abs(sum(data[j][field]-data[i][field] for i,j in zip(ids,chosen))/10-t[field])<1e-8)
                counts['trials']+=1
            counts['primary']+=1
        check(z['records']['M1']['trackA']==read(O/'profiles'/(n+'.json'))['rows']['B10']['ids'])
        check(sum(read(O/'profiles'/(n+'.json'))['prices'][i][0] for i in data)==z['prices']['-1']['sym'])
        check(len(x['times'])==54 and all(t['ids']==z['records'][t['method']]['ids'] for t in x['times']))
    check(seen==profiles.keys())
    print(counts,quality)
    save(V/'INDEPENDENT_VERIFICATION.json',dict(counts=counts,quality=quality,scope='All primary records; auxiliary membership, displacement and rent/time differences, not all secondary scores independently reranked. D03 geometric threshold via sealed Stage4 verification.'))
if __name__=='__main__':
    with offline():verify()
