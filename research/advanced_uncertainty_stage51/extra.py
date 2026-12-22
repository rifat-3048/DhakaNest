from .base import *
from .summary import blocks
from .verify import score,close
from . import worlds as w
import numpy as np
import math
def run():
    w.setup()
    cache=read(U/'cache.json')['profiles']
    patches=read(V/'roundoff.json')['conflicts']
    corrections=defaultdict(list)
    for k,mode,key,name,j,correct,old in patches:corrections[k,mode].append((key,name,j,correct))
    counts=Counter()
    empty=[]
    selected=[]
    for k,mode,res,A,P in blocks():
        safe()
        for key,name,j,correct in corrections[k,mode]:
            check(list(res[key]['ids'][list(cache).index(name),j,:len(correct)])==correct)
            counts['corrected']+=1
        for key,r in res.items():
            if mode=='original':
                if key.startswith('W0_') or key=='base_9':check(not r['change'].any() and np.all(r['keep10']==1))
                if key in ['base_1','base_2']:check(np.all(r['keep10']==1))
            counts['lists']+=r['ids'].shape[0]*r['ids'].shape[1]
            if 'dest_change' in r:
                for j,h in enumerate(cache.values()):
                    if len(h['req']['important_destinations'])==1:check(not r['dest_change'][j].any())
        if mode=='dynamic':
            for j,(name,h) in enumerate(cache.items()):
                q=h['req'];ds=q['important_destinations'];mx=q['maximum_rent_bdt']
                for rep in range(len(A)):
                    def ok(a):return (q['minimum_rent_bdt'] or 0)<=a<=mx*(100+q['over_budget_percent'])/100
                    c=[(i,h['tt'][l],h['parts'][l]) for l,i in enumerate(h['ix']) if ok(A[rep,i])]
                    if not c:empty.append([k,name,rep]);continue
                    if rep!=0:continue
                    for tt,d in zip(zip(*(a[1] for a in c)),ds):
                        if d['max_commute_minutes']:check(max(tt)<=60*d['max_commute_minutes'])
                    limits=[(min(x),max(x)) for x in zip(*(a[1] for a in c))]
                    for key,r in res.items():
                        dest,m=key.split('_');m=int(m)
                        if m<7:continue
                        pr=[d['preference'] for d in ds]
                        if dest=='equal':pr=[1]*len(ds)
                        if dest=='reverse':pr=[6-v for v in pr]
                        if dest in ['high','low']:
                            index=pr.index((max if dest=='high' else min)(pr))
                            pr=[int(a==index) for a in range(len(pr))]
                        def sc(row):
                            i,tt,parts=row
                            loc=sum(v*(1-(t-l)/(u-l) if u!=l else 1) for t,v,(l,u) in zip(tt,pr,limits))/sum(pr)
                            return score([round(loc,4),0,*parts],h['w'],float(A[rep,i]),float(P[rep,i]),mx,methods['M'+str(m)][1])
                        ranked=sorted(c,key=lambda a:(-sc(a),a[0]))[:10]
                        check([a[0] for a in ranked]==list(r['ids'][j,rep,:len(ranked)]),str((k,name,key)))
                        counts['dynamic_scalar']+=1
        if mode=='original' and k in ['test','uniform1','uniform2','uniform5','uniform10','uniform15','uniform20','uniform30']:
            for x in readcsv(V/'bounds_v2.csv'):
                if x['t']!='30':continue
                j=list(cache).index(x['profile'])
                if k=='test':continue
                if int(x['cert'+k[7:]]) and 'base_'+x['m'] in res:
                    check(not res['base_'+x['m']]['change'][j].any())
                    counts['bounded_world_checks']+=len(A)
        if mode=='original' and k in ['test','A0']:
            for key in ['base_1','base_7','base_8','base_9']:
                for j,name in enumerate(cache):
                    ranked=res[key]['ids'][j,0]
                    selected.append(dict(k=k,key=key,profile=name,ids=[w.homes[i]['id'] for i in ranked]))
    atomic(V/'supplementary_checks.json',dict(counts=counts,empty=empty))
    atomic(V/'sample_rankings.json',selected)
if __name__=='__main__':run()
