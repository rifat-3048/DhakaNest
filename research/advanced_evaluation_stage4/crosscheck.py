"""Independent frozen-record checks without calling the production ranker."""
from .common import *
from collections import Counter
def main():
    from research.ors_integration.verify import independently_verify
    idx,_=independently_verify()
    homes=read(S/'properties.json')
    counts=Counter()
    masks=Counter()
    for p in read(S/'tenant_profiles.json'):
        if p['partition']!='development':continue
        name=p['id']
        check(name in read(P)['profiles'])
        a=read(O/'timing'/(name+'.json'))
        z=read(O/'profiles'/(name+'.json'))
        q=p['request']
        dd=q['important_destinations']
        guard()
        for h in homes:
            i=h['id']
            r=h['asking_rent_bdt']
            ok=(h['status']=='approved' and h['is_available'] and h['property_type'] in q['property_types'] and
                h['furnishing_status'] in (q['furnishing_statuses'] or [h['furnishing_status']]) and
                (q['minimum_rent_bdt'] or 0)<=r<=q['maximum_rent_bdt']*(1+q['over_budget_percent']/100)
                and all(h[k]>=q['minimum_'+k] for k in ('bathrooms','bedrooms')) and
                (q['minimum_area_sqft'] or 0)<=h['area_sqft']<=(q['maximum_area_sqft'] or float('inf')) and
                not set(q['must_have_amenities']).difference(h['amenities']) and
                (not q['desired_move_in_date'] or h['available_from']<=q['desired_move_in_date']))
            expected='reject'
            if ok:
                expected='COMMUTE_FEASIBLE'
                for d in dd:
                    row=idx[i,d['id']]
                    if row['source_snap']['snapped_distance']>150 or not row['distance_meters'] or not row['duration_seconds']:
                        expected='REVIEW_REQUIRED'
                        break
                    if d['max_commute_minutes']!=None and row['duration_seconds']/60>d['max_commute_minutes']:expected='COMMUTE_VIOLATION'
            check(expected==a['audit']['states'].get(i,'reject'))
            counts[expected]+=1
        for k,v in z['masks'].items():
            touched=any(d['id'] in k.split('+') for d in dd)
            check(v['recovered']==(len(a['sim']) if touched else 0))
            check(v['restored_ids']==a['original']['HYBRID_V4']['ids'])
            masks[k]+=v['recovered']
    print(counts,masks)
    save(O/'verification/eligibility.json',dict(counts=counts,recovered=masks))
if __name__=='__main__':
    with offline():main()
