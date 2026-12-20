from .common import *
from collections import defaultdict,Counter
def stats(vals):
    data=sorted(x for x in vals if x is not None)
    n=len(data)
    if not n:return dict(n=0,missing=len(vals),mean=None)
    def pct(f):
        t=(n-1)*f
        i=int(t)
        return data[i]+(t-i)*(data[min(i+1,n-1)]-data[i])
    return dict(n=n,missing=len(vals)-n,mean=st.mean(data),median=st.median(data),low=data[0],high=data[-1],sd=st.stdev(data) if n>1 else None,iqr=pct(.75)-pct(.25),p90=pct(.90),p95=pct(.95))
def summary():
    rows=defaultdict(list)
    cases={}
    g=Counter()
    resources=[]
    families=set()
    profile_summary={}
    profiles={p['id']:p for p in read(S/'tenant_profiles.json') if p['partition']=='development'}
    for name in sorted(profiles):
        p=profiles[name]
        ds=p['request']['important_destinations']
        for key,include in [('single',len(ds)==1),('multiple',len(ds)>1),('unequal',len(set(d['preference'] for d in ds))>1),('D03',any(d['id']=='destination-03' for d in ds))]:
            if include:cases.setdefault(key,name)
    cases['restrictive']=min(profiles,key=lambda n:(min(d['max_commute_minutes'] or 1e9 for d in profiles[n]['request']['important_destinations']),n))
    for name,f in read(P)['profiles'].items():
        guard()
        families.add(f)
        a,z=[read(O/k/(name+'.json')) for k in ['timing','profiles']]
        resources.extend([dict(**r['memory'],seconds=r['seconds']) for r in (a,z)])
        g.update(a['audit']['states'].values())
        g.update(a['audit']['failed'])
        g['precedence']+=len(a['audit']['precedence_changes'])
        g['tie_difference']+=int(set(a['original']['KNN_ID_TIE']['ids'])!=set(a['original']['HYBRID_V4']['ids']))
        for j,k in enumerate(['price','half','double','premium']):
            g[k]+=sum(v[j] for v in z['prices'].values())
        g['price_n']+=len(z['prices'])
        for k in ['constant','tied_high','tied_low']:g[k]+=int(z[k])
        g['single']+=int(len(z['destinations'])==1)
        g['unequal']+=int(len(set(z['destinations']))>1)
        def add(key,r):rows[key].append((f,{k:v for k,v in r.items() if v is None or isinstance(v,(int,float))}))
        grouped=defaultdict(list)
        for k,r in z['rows'].items():
            if k.startswith('random_'):grouped['global'].append(r)
            else:add(k,r)
            if k.startswith('local') and r['active']:grouped['local'].append(r)
            if not k.startswith('random_') and r.get('active'):add('active_'+k,r)
            if k.startswith('D'):
                add(('single_' if len(z['destinations'])==1 else 'multi_')+k,r)
                if len(set(z['destinations']))>1:add('unequal_'+k,r)
        profile_summary[name]={}
        for k,rr in grouped.items():
            avg={v:st.mean(r[v] for r in rr) for v in ('top1','top3','overlap3','overlap5','tau','rho','mad')}
            profile_summary[name][k]=dict(n=len(rr),**avg)
            add(k,avg)
        for k,r in z['masks'].items():
            add(k,dict(**r,empty=int(not r['conservative_feasible']),ten=int(r['conservative_feasible']>=10)))
        for r in a['timing']:add('time_'+r['method'],dict(ms=r['ms'],cpu=r['cpu_ms'],rss=r['rss'],**r['parts']))
    out={}
    for k,rr in rows.items():
        out[k]={}
        for field in rr[0][1]:
            seq=[v[field] for _,v in rr]
            ss=stats(seq)
            family={f:stats([v[field] for a,v in rr if a==f]) for f in sorted(families)}
            means=[v['mean'] for v in family.values() if v['n']]
            ss['families']=family
            ss['balanced']=st.mean(means) if len(means)==3 else None
            ss['leave_out']={f:st.mean([v['mean'] for a,v in family.items() if a!=f]) for f in family} if len(means)==3 else {}
            out[k][field]=ss
    save(O/'statistics.json',out)
    save(O/'audit.json',dict(counts=g,scenarios=cases,resources=resources,profiles=profile_summary))
    print(g,cases)
if __name__=='__main__':summary()
