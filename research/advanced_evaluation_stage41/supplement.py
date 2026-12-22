from .base import *
import random
def run():
    counts=Counter()
    detail={}
    for name in read(F)['profiles']:
        guard()
        z=read(U/'primary'/(name+'.json'))['science']
        q=z['request']
        data=z['data']
        w=z['weights']
        ds=q['important_destinations']
        pr=[d['preference'] for d in ds]
        m=q['maximum_rent_bdt']
        for pct,row in z['prices'].items():
            expected=Counter()
            for a in data.values():
                r=a['rent']
                p=a['pred']
                b=round(r*(1+float(pct)/100),2)
                ok=(q['minimum_rent_bdt'] or 0)<=b<=m*(1+q['over_budget_percent']/100)
                expected['valid']+=ok
                l,h=sorted((r,b))
                price_gain=w[1]*(max(m-l,0)-max(m-h,0))/m
                def reward(x):return max(0,30-abs(round((x-p)/p*100,2)))/30
                loss=w[-1]*(reward(h)-reward(l))
                flip=loss-price_gain>sum(w)*1e-12
                expected['sym']+=flip
                expected['sym_valid']+=flip and ok
                counts['price_pairs']+=1
            check(all(row[k]==v for k,v in expected.items()) and not row['premium'])
        order=sorted(data,key=lambda i:(-round(data[i]['cos'],12),i))
        detail[name]={}
        for method,(k,policy) in methods.items():
            rec=z['records'][method]
            pool=order[:k]
            rr=z['trials'][method]
            rng=random.Random('42'+name)
            counters=Counter()
            for key,t in rr.items():
                u=w.copy()
                threshold=30
                d=pr
                if key.startswith('random'):u=[rng.randint(1,5) for j in range(5)]
                elif key.startswith('local'):
                    for j,f in enumerate(['location','budget','space','amenities','rent_fairness']):
                        if key.endswith(f):u[j]=min(5,max(1,u[j]+int(key[5:-len(f)])))
                elif key.startswith('weight'):u[-1]*=float(key[6:])
                elif key.startswith('threshold'):threshold=int(key[9:])
                elif key=='equal':d=[1]*len(pr)
                elif key=='reverse':d=[6-v for v in pr]
                else:d=[int(j==pr.index((min if key=='low' else max)(pr))) for j in range(len(pr))]
                if policy=='none':u[-1]=0
                coeff=[v/sum(u) for v in u]
                def score(i):
                    a=data[i]
                    parts=a['parts']
                    loc=parts[0] if d==pr else round(sum(v*j for v,j in zip(a['access'],d))/sum(d),4)
                    pen=abs(a['delta']) if policy=='sym' else max(0,a['delta'])
                    return sum(v*j for v,j in zip(coeff,[loc,*parts[1:4],max(0,1-pen/threshold)]))
                ids=sorted(pool,key=lambda i:(-score(i),i))[:10]
                check(ids==t['ids'],name+method+key)
                counts['reranked']+=1
                counters['active']+=t['active']
                counters['inactive']+=1-t['active']
            detail[name][method]=counters
    print(counts)
    atomic(U/'auxiliary_checks.json',dict(counts=counts,activity=detail))
if __name__=='__main__':run()
