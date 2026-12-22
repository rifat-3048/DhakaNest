from .base import *
from research.advanced_evaluation_stage4.statistics4 import stats
from research.advanced_evaluation_stage4.runner import compare
def describe(seq):
    a=stats(seq)
    a.update(positive=sum(x!=None and x>1e-10 for x in seq),negative=sum(x!=None and x< -1e-10 for x in seq))
    a['ties']=a['n']-a['positive']-a['negative']
    return a
def mean(rr):
    return {k:st.mean(v) if (v:=[r[k] for r in rr if r[k]!=None]) else None for k in rr[0] if k!='ids'}
def run():
    profiles=read(F)['profiles']
    fam=sorted(set(profiles.values()))
    by=defaultdict(dict)
    runtime=defaultdict(list)
    cases={}
    for n,f in profiles.items():
        guard()
        x=read(U/'primary'/(n+'.json'))
        z=x['science']
        r=z['records']
        data=z['data']
        for m,(k,p) in methods.items():
            rec=r[m]
            timed=[t for t in x['times'] if t['method']==m]
            warm=[t for t in timed if t['rep']]
            runtime[m].extend(t['ms'] for t in warm)
            row={j:v for j,v in rec.items() if type(v) in (int,float) or v==None}
            row.update(tie5=int(rec['tie_overlap5']<1),tie10=int(rec['tie_overlap10']<1),first_call=timed[0]['ms'],prep=x['prep']*1000,
                median_ms=st.median(t['ms'] for t in warm),diagnostic_ms=x['diagnostic']*1000,
                complete_ms=x['prep']*1000+st.mean(t['ms'] for t in warm))
            for part in ['features','cosine','selection','score','sort','output','ms']:row[part+'_ms']=st.mean(t.get(part,0) for t in warm)
            by[m][n]=row
            trials=z['trials'][m]
            for key in ['random','local','equal','reverse','high','low']+[j for j in trials if j.startswith(('weight','threshold','local'))]:
                rr=[v for j,v in trials.items() if (j.startswith(key) if key in ['random','local'] else j==key)]
                if key in ['equal','reverse','high','low'] and len(z['request']['important_destinations'])==1:continue
                active=[a for a in rr if a['active']]
                by[m+'_'+key][n]=dict(**mean(rr),attempts=len(rr),applicable=len(active),active_change=st.mean(a['top1'] for a in active) if active else None)
        by['correlation'][n]=z['corr']
        for key,v in z['prices'].items():by['price'+key][n]=v
        for i,j in [(1,2),(3,4),(5,6),(7,8),(8,9),(7,9),(1,7),(2,8),(3,7),(4,8),(5,7),(6,8)]:
            a,b=r['M'+str(i)],r['M'+str(j)]
            diff=compare(a['ids'],b['ids'])
            for field in 'rent first_rent usage first_usage minutes first_minutes above below premium discount amenities space cos first_cos'.split():
                diff[field]=b[field]-a[field] if a[field]!=None else None
            diff['latency']=by['M'+str(j)][n]['median_ms']-by['M'+str(i)][n]['median_ms']
            by[str(j)+'-'+str(i)][n]=diff
        for key in ['4-3','6-5','8-7']:
            by['interaction'+key][n]={m:by[key][n][m]-by['2-1'][n][m] for m in 'rent first_rent usage minutes cos above space amenities top1'.split() if by[key][n][m]!=None}
        if n in read(F)['cases'].values():
            case=cases[n]=dict(request=z['request'],eligible=len(data))
            for m in ['M1','M7','M8']:
                case[m]=[]
                for i in r[m]['ids']:
                    a=data[i]
                    v=a['parts'].copy()
                    if m=='M8' and a['delta']<0:v[-1]=1
                    contributions=[j/sum(z['weights'])*b for j,b in zip(z['weights'],v)]
                    case[m].append(dict(id=i,**a,contributions=contributions,total=sum(contributions),in_M1=i in r['M1']['ids'],rank_M7=r['M7']['ids'].index(i)+1 if i in r['M7']['ids'] else None))
    stats4={}
    for key,rows in by.items():
        stats4[key]={}
        for field in sorted(set().union(*(r.keys() for r in rows.values()))):
            groups={f:describe([r.get(field) for i,r in rows.items() if profiles[i]==f]) for f in fam}
            means=[g['mean'] for g in groups.values()]
            valid=None not in means
            stats4[key][field]=dict(**describe([r.get(field) for r in rows.values()]),family=groups,balanced=st.mean(means) if valid else None,
                omit={f:st.mean([groups[j]['mean'] for j in fam if j!=f]) for f in fam} if valid else {})
    for m,v in runtime.items():stats4[m]['warm']=describe(v)
    points={m:[stats4[m][k]['mean'] for k in ['rent','minutes','above']]+[-stats4[m]['cos']['mean'],stats4[m]['warm']['median']] for m in methods}
    pareto={m:[j for j,y in points.items() if all(b<=a for a,b in zip(x,y)) and x!=y] for m,x in points.items()}
    extreme={field:max(profiles,key=lambda n:abs(by[k][n][v])) for field,k,v in [('loss','M1','gap'),('rent','8-7','rent'),('minutes','8-7','minutes'),('cos','7-1','cos')]}
    extreme['unchanged']=[n for n in profiles if not by['8-7'][n]['changed']]
    extreme['unchanged_members']=[n for n in profiles if by['8-7'][n]['overlap10']==1]
    atomic(U/'diagnostics.json',dict(extrema=extreme,dominated_by=pareto,points=points,structural=sorted(profiles,key=lambda n:by['7-1'][n]['cos']),small_gap_with_gain=[n for n in profiles if by['7-1'][n]['cos']<0 and by['M1'][n]['gap']<=st.median(v['gap'] for v in by['M1'].values())]))
    atomic(U/'cases.json',cases)
    atomic(U/'paired.json',by)
    atomic(U/'statistics.json',stats4)
if __name__=='__main__':run()
