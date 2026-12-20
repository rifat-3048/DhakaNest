"""Development scenarios only. All comparisons use original utility for outcomes."""
from .core import *
from itertools import combinations

def compare(a,b):
    common=[i for i in a if i in b]
    other=[i for i in b if i in a]
    n=len(common)
    inv=sum(b.index(i)>b.index(j) for i,j in combinations(common,2))
    dist=[abs(a.index(i)-b.index(i)) for i in common]
    result=dict(common=n,entries=len(b)-n,exits=len(a)-n,first=b.index(a[0])+1 if a and a[0] in b else None,
        top1=int(a[0]!=b[0]) if a and b else None,top3=int(a[:3]!=b[:3]) if a or b else None,
        changed=int(a!=b),inversions=inv,reordered=2*inv/n/(n-1) if n>1 else None,
        tau=1-4*inv/(n*(n-1)) if n>1 else None,
        rho=1-6*sum((j-other.index(i))**2 for j,i in enumerate(common))/(n**3-n) if n>1 else None,
        mad=st.mean(dist) if n else None,median_shift=st.median(dist) if n else None,max_shift=max(dist,default=None))
    for k in (3,5,10):
        u,v=set(a[:k]),set(b[:k])
        result['overlap'+str(k)]=len(u&v)/len(u) if u else None
        result['j'+str(k)]=len(u&v)/len(u|v) if u|v else None
    return result
def norm(w):
    check(min(w)>=0 and sum(w)>0)
    return [v/sum(w) for v in w]
def fair(d,t=30,premium=False):
    return max(0.,1-(max(d,0) if premium else abs(d))/t)
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def fixture():
    return [dict(delta=d,rent=20000+200*d,feasible=d<=25,
        symmetric=(3+max(0,1-(20000+200*d)/25000)+fair(d))/5,
        premium=(3+max(0,1-(20000+200*d)/25000)+fair(d,30,True))/5)
        for d in (-50,-30,-20,-10,0,10,20,30,50)]
def anchors(idx):
    out={}
    for (_,d),r in idx.items():
        snap=r['destination_snap']
        x,y=snap['location']
        reported=snap.get('snapped_distance')
        if d not in out:
            point=dict(latitude=y,longitude=x)
            derived=inverse(r['target'],point)
            check(abs(short_line_ode(r['target'],point)-derived)<.001)
            err=abs(reported-derived) if reported!=None else None
            check(err is None or err<=max(1,reported*.01))
            out[d]=dict(target=r['target'],snap=[x,y],reported=reported,derived=derived,error=err,n=0)
        a=out[d]
        check(a['target']==r['target'] and a['snap']==[x,y] and a['reported']==reported)
        a['n']+=1
        valid=reported is not None and reported<=150 or reported is None and a['derived']+1<=150
        check((valid and r['source_snap']['snapped_distance']<=150 and min(r['duration_seconds'],r['distance_meters'])>0)==(r['quality_status']!='REVIEW_REQUIRED'))
    return out
def masks(x,idx,b,geo):
    ds={d.id for d in x['request'].important_destinations}
    ids=sorted(geo)
    ans={}
    for mask in [[i] for i in ids]+[ids[j:j+2] for j in range(0,len(ids),2)]:
        touch=ds.intersection(mask)
        n=len(x['states'])
        f=len(b['sim'])
        check(all(geo[d]['derived']+1<=150 for d in mask))
        # A destination is mandatory for every survivor. Masked provider value
        # is never used to decide recovery; keep zero and origin holds intact.
        if touch:
            for i in x['states']:
                for d in touch:
                    row=idx[i,d]
                    valid=row['source_snap']['snapped_distance']<=150 and min(row['distance_meters'],row['duration_seconds'])>0 and geo[d]['derived']+1<=150
                    check(valid==(row['quality_status']!='REVIEW_REQUIRED'))
        unknown=list(b['audit']['states'].values()).count('REVIEW_REQUIRED')
        ans['+'.join(mask)]=dict(physical=sum(geo[d]['n'] for d in mask),touch=int(bool(touch)),affected=n-unknown if touch else 0,
            conservative_unknown=n if touch else unknown,conservative_feasible=0 if touch else f,
            restored_feasible=f,restored_unknown=unknown,recovered=f if touch else 0,recovery=1 if touch and f else None,
            same_order_by_identity=1,restored_ids=b['original']['HYBRID_V4']['ids'])
    return ans

def analyze(x,idx,b):
    guard()
    q=x['request']
    ds=q.important_destinations
    pr=[d.preference for d in ds]
    hi,lo=pr.index(max(pr)),pr.index(min(pr))
    sim=b['sim']
    order=list(sim)
    check(order[:10]==b['original']['KNN_MATCHED_SHORTLIST']['ids'])
    times={i:[idx[i,d.id]['duration_seconds'] for d in ds] for i in order}
    ranges=[(min(t),max(t)) for t in zip(*times.values())]
    access={i:[1-(t-l)/(h-l) if h!=l else 1 for t,(l,h) in zip(tt,ranges)] for i,tt in times.items()}
    w=[getattr(q.priorities,k) for k in e.CRITERIA]
    comp={c.id:list(e.components(c,q).values()) for c in x['scored'].candidates}
    check(all(round(dot(pr,access[i])/sum(pr),4)==v[0] for i,v in comp.items()))
    scores={i:dot(norm(w),v) for i,v in comp.items()}
    raw=x['raw_by_id']
    rent={i:raw[i]['asking_rent_bdt'] for i in order}
    delta={i:raw[i]['rent_assessment']['difference_percent'] for i in order}
    m=q.maximum_rent_bdt
    ref=b['original']['HYBRID_V4']['ids']
    ex=b['original']['WSM_ALL_V4']['ids']
    check(rank(order[:10],scores,sim)==ref and rank(order,scores)==ex)
    rows={}
    def record(key,ids,base=ref,**extra):
        check(len(set(ids))==len(ids) and set(ids)<=set(scores))
        rows[key]=dict(ids=ids,**compare(base,ids),violations=0,**extra)
        if key.startswith('random_'):return
        def avg(f):return st.mean(f(i) for i in ids)
        for j,k in enumerate(e.CRITERIA):
            vals=[comp[i][j] for i in ids]
            rows[key].update({k:st.mean(vals),'med_'+k:st.median(vals)})
        rows[key].update(utility=avg(scores.get),cosine=avg(sim.get),median_cosine=st.median(sim[i] for i in ids),
            rent=avg(rent.get),median_rent=st.median(rent[i] for i in ids),utilization=avg(rent.get)/m,headroom=m-avg(rent.get),
            delta=avg(delta.get),abs_delta=avg(lambda i:abs(delta[i])),gap_bdt=avg(lambda i:raw[i]['rent_assessment']['difference_bdt']),
            below=avg(lambda i:int(delta[i]<0)),above=avg(lambda i:int(delta[i]>0)),within10=avg(lambda i:int(abs(delta[i])<=10)),
            nonprice=avg(lambda i:st.mean(comp[i][j] for j in (0,2,3))),
            weighted_min=avg(lambda i:dot(times[i],pr)/sum(pr))/60,worst_min=max(max(times[i]) for i in ids)/60,
            high_min=avg(lambda i:times[i][hi])/60,low_min=avg(lambda i:times[i][lo])/60)
    n=len(order)
    last=-1
    for k in K+['FILTER','AREA_FIRST','RANDOM_TRIAL0','KNN_MATCHED_SHORTLIST','KNN_ID_TIE','WSM_ALL_V4']:
        if k in K:
            pool=order[:int(k)] if k.isdigit() else order
            ids=rank(pool,scores,sim)
        else:
            ids=b['original'][k]['ids']
            pool=ids if k.startswith('KNN') else order
        total=st.mean(scores[i] for i in ids)
        best=st.mean(scores[i] for i in ex)
        loss=best-total
        check(loss>=-1e-12 and (k!='all' or abs(loss)<1e-12))
        if k in K:
            check(total>=last-1e-12)
            last=total
        missed=set(order)-set(pool)
        record('B'+k,ids,ex,eligible=n,retrieved=len(pool),reduction=100*(1-len(pool)/n),
            retention=len(set(pool)&set(ex))/len(ex),loss=loss,relative=loss/best if best else None,
            missed=max((scores[i] for i in missed),default=None))
        record('C'+k,ids)
    short=order[:10]
    def change(name,v,**kw):
        u=norm(v)
        sc={i:dot(u,comp[i]) for i in short}
        record(name,rank(short,sc,sim),weights=u,active=int(u!=norm(w)),**kw)
    for j,k in enumerate(e.CRITERIA):
        for a in (-1,1,0):
            v=w.copy()
            v[j]=max(1,min(5,v[j]+a)) if a else 0
            change(('drop_' if not a else f'local{a}_')+k,v)
        if j<2:
            for factor in (.5,2):
                v=w.copy()
                v[j]*=factor
                change(f'math{factor}_'+k,v)
    change('equal_W',[1]*5)
    change('location_only',[1,0,0,0,0])
    rng=random.Random('42'+x['profile']['id'])
    for j in range(100):change('random_'+str(j),[rng.randint(1,5) for _ in w])
    for mode,v in [('equal',[1]*len(ds)),('reverse',[6-a for a in pr]),('high',[int(j==hi) for j in range(len(ds))]),('low',[int(j==lo) for j in range(len(ds))])]:
        loc={i:round(dot(access[i],v)/sum(v),4) for i in short}
        sc={i:dot(norm(w),[loc[i]]+comp[i][1:]) for i in short}
        record('D'+mode,rank(short,sc,sim),active=int(any(loc[i]!=comp[i][0] for i in short)),weights=norm(v),location_variant=loc)
    for k,pool in [('10',short),('50',order[:50]),('all',order)]:
        tie=None if k=='all' else sim
        base=rank(pool,scores,tie)
        other={i:dot(norm(w)[:4],comp[i][:4]) for i in pool}
        for name,factor in [('removed',0),('half_sym',.5),('half_prem',.5)]+[(a+str(t),1) for a in ('sym','prem') for t in range(10,51,10)]:
            t=int(name[-2:]) if name[-1].isdigit() else 30
            weights=norm(w[:4]+[w[4]*factor])
            sc={i:dot(weights,comp[i][:4]+[fair(delta[i],t,'prem' in name)]) for i in pool}
            ids=rank(pool,sc,tie)
            # Count pairs involving a selected more expensive home.
            flips=sum(rent[i]<rent[j] and other[i]>other[j] and sc[i]<sc[j] for j in ids for i in pool)
            record('E'+k+'_'+name,ids,base,flips=flips,rent_change=st.mean(rent[i] for i in ids)-st.mean(rent[i] for i in base))
    counter={}
    for i,r in rent.items():
        p=raw[i]['rent_assessment']['predicted_rent_bdt']
        low=round(.99*r,2)
        if low<(q.minimum_rent_bdt or 0):continue
        def gap(a,premium=False,factor=1):
            return w[1]*max(0,1-a/m)+factor*w[-1]*fair(round((a-p)/p*100,2),30,premium)
        counter[i]=[gap(low,False,f)<gap(r,False,f)-1e-12 for f in (1,.5,2)]+[gap(low,True)<gap(r,True)-1e-12]
    for row in b['timing']:
        k=row['method']
        if k in K:check(row['ids']==rows['B'+k]['ids'])
    return dict(rows=rows,prices=counter,masks=masks(x,idx,b,analyze.geo),destinations=pr,
        tied_high=pr.count(max(pr))>1,tied_low=pr.count(min(pr))>1,constant=sum(a==b for a,b in ranges),
        example=dict(id=ref[0],times_s=times[ref[0]],ranges=ranges,normalized=access[ref[0]],weights=w,components=comp[ref[0]],utility=scores[ref[0]]))
def main(x,idx,b):
    if not hasattr(analyze,'geo'):
        analyze.geo=anchors(idx)
        path=O/'anchors.json'
        if path.exists():check(read(path)==analyze.geo)
        else:save(path,analyze.geo)
    return analyze(x,idx,b)
if __name__=='__main__':
    with offline(),threadpool_limits(1):execute('profiles',main)
