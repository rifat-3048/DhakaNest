"""Recalculate from archived scalar rows, not the experiment's metric helpers."""
from .common import *
from collections import Counter
from itertools import combinations
def verify():
    from scipy.stats import kendalltau,spearmanr
    totals=Counter()
    homes={h['id']:h for h in read(S/'properties.json')}
    profiles={p['id']:p for p in read(S/'tenant_profiles.json') if p['partition']=='development'}
    for name,family in read(P)['profiles'].items():
        guard()
        for group in ('profiles','timing'):
            path=O/group/(name+'.json')
            seal,h=read(path.with_suffix('.seal'))
            check(h==sha(path) and seal['protocol']==sha(P) and all(sha(C/k)==v for k,v in seal.items() if k!='protocol'))
        a=read(path)
        z=read(O/'profiles'/path.name)
        q=profiles[name]['request']
        check(a['family']==z['family']==family==profiles[name]['family'])
        archive=read(A/'per_profile'/path.name)
        check(archive['baseline_results']==a['original'])
        with (A/'WSM_components'/(name+'.jsonl')).open() as f:
            c={r['listing_id']:r for r in map(json.loads,f)}
        w=archive['WSM']['normalized_weights']
        score={i:sum(v[k]*w[k] for k in ('location','budget','space','amenities','rent_fairness')) for i,v in c.items()}
        check(set(c)==set(a['sim'])=={i for i,s in a['audit']['states'].items() if s=='COMMUTE_FEASIBLE'})
        rows=z['rows']
        ex=sorted(c,key=lambda i:(-score[i],i))[:10]
        check(ex==rows['BWSM_ALL_V4']['ids'])
        ref=a['original']['HYBRID_V4']['ids']
        prev=set()
        for k in ('10','20','30','50','100','all'):
            r=rows['B'+k]
            bag=list(a['sim'])[:r['retrieved']]
            check(prev<=set(bag))
            prev=set(bag)
            full=sorted(bag,key=lambda i:(-score[i],-a['sim'][i]))[:10]
            check(full==r['ids'] and r['retention']==sum(i in bag for i in ex)/len(ex))
            check(abs(r['loss']-sum(score[i]-score[j] for i,j in zip(ex,full))/len(ex))<1e-12)
        check(rows['B10']['ids']==ref and prev==c.keys())
        for key,r in rows.items():
            ids=r['ids']
            check(len(ids)==len(set(ids))==10 and set(ids)<=set(c))
            base=ex if key.startswith('B') else rows['B'+key[1:].split('_')[0]]['ids'] if key.startswith('E') else ref
            if key.startswith('Eall'):base=ex
            shared=sorted(set(ids)&set(base))
            check(r['top1']==(ids[0]!=base[0]) and r['overlap5']==len(set(ids[:5])&set(base[:5]))/5)
            if shared:
                check(r['mad']==sum(abs(ids.index(i)-base.index(i)) for i in shared)/len(shared))
            if len(shared)>1 and not key.startswith('random_'):
                xx=[ids.index(i) for i in shared]
                yy=[base.index(i) for i in shared]
                check(abs(kendalltau(xx,yy).statistic-r['tau'])<1e-10 and abs(spearmanr(xx,yy).statistic-r['rho'])<1e-10)
            if 'utility' in r:
                check(abs(sum(score[i] for i in ids)/10-r['utility'])<1e-12)
                check(abs(sum(homes[i]['asking_rent_bdt'] for i in ids)/10-r['rent'])<1e-7)
            totals['returned']+=len(ids)
            totals['conditions']+=1
        for i,flags in z['prices'].items():
            h=homes[i]
            p=h['rent_assessment']['predicted_rent_bdt']
            m=q['maximum_rent_bdt']
            def price(r):
                return w['budget']*max(0,(m-r)/m)+w['rent_fairness']*max(0,30-abs(round((r-p)/p*100,2)))/30
            rent=h['asking_rent_bdt']
            check(flags[0]==(price(round(.99*rent,2))<price(rent)-1e-12) and not flags[-1])
        check(len(a['timing'])==140)
        totals.update(a['audit']['states'].values())
        totals['profiles']+=1
    print(totals)
    save(O/'verification/independent.json',dict(totals))
if __name__=='__main__':verify()
