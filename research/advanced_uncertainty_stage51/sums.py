"""Compare all retained orders with CPython compensated five-term addition."""
from .engine import *
from . import engine as e
from .summary import blocks
def run():
    init()
    checked=Counter()
    conflicts=[]
    for k,mode,res,A,P in blocks():
        safe()
        for j,(name,h) in enumerate(e.profiles.items()):
            for start in range(0,len(A),1 if mode=='dynamic' else 25):
                stop=start+(1 if mode=='dynamic' else 25)
                b=context(h,A[start],True) if mode=='dynamic' else e.static[name]
                if not b.n:continue
                a,p=A[start:stop,b.i],P[start:stop,b.i]
                d=rounded((a-p)/p*100,2)
                saved={}
                for key,r in res.items():
                    if start>=r['ids'].shape[1]:continue
                    opt,m=key.split('_')
                    limit,pol=policy(int(m))
                    t=int(opt[1:]) if opt.startswith('T') else 30
                    f=float(opt[1:]) if opt.startswith('W') else 1
                    loc=opt if opt in b.loc else 'orig'
                    spec=pol,t,f,loc
                    if spec not in saved:
                        wt=b.weights.copy()
                        wt[-1]*=0 if pol=='none' else f
                        l,u,s,v,c=wt/wt.sum()
                        value=l*b.loc[loc]
                        err=0
                        for term in [u*np.maximum(0,1-a/b.M),s*b.space,v*b.amen,c*np.maximum(0,1-(abs(d) if pol=='sym' else np.maximum(0,d))/t)]:
                            y=value+term
                            err=err+np.where(value>=term,(value-y)+term,(term-y)+value)
                            value=y
                        saved[spec]=value+err
                    pool=np.sort(b.order[:limit]) if limit else np.arange(b.n)
                    expected=r['ids'][j,start:stop,:min(10,b.n)]
                    z=saved[spec][:len(expected),pool]
                    # Only candidates tied at machine precision need a second sort.
                    pos=np.searchsorted(b.i,expected)
                    listed=take(saved[spec][:len(expected)],pos)
                    issue=(np.diff(listed,axis=1)>=0).any(1)
                    z[np.arange(len(z))[:,None],np.searchsorted(pool,pos)]=-1
                    issue|=z.max(1)>=listed[:,-1]
                    for ix in np.where(issue)[0]:
                        order=b.i[pool[np.argsort(-saved[spec][ix,pool],kind='stable')[:10]]]
                        if not np.array_equal(order,expected[ix]):conflicts.append([k,mode,key,name,int(ix+start),order.tolist(),expected[ix].tolist()])
                    checked['lists']+=len(expected)
                    checked['near']+=int(issue.sum())
        print(k,mode,len(conflicts))
    atomic(V/'roundoff.json',dict(checked=checked,conflicts=conflicts))
if __name__=='__main__':run()
