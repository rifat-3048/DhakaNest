from .engine import *
from . import engine as e
def run():
    init()
    cases=[]
    detail={}
    for name in sorted(set(read(F)['cases'].values())):
        h=e.profiles[name]
        detail[name]=h['req']
        for k,d in [('A0','orig'),('A-10','orig'),('test','orig'),('K3','orig'),('A0','reverse')]:
            a,p=w.draw(k,0)
            b=context(h,a,True) if k=='K3' else e.static[name]
            old=int(e.static[name].i[e.baseline[name][8][0][0,0]])
            ix,z,delta,u,r=rank(b,a[None],p[None],8,dest=d)
            j=ix[0,0];i=b.i[j]
            parts=[b.loc[d][j],max(0,1-a[i]/b.M),b.space[j],b.amen[j],u[0,j]]
            prior=np.where(b.i==old)[0]
            cases.append(dict(name=name,k=k,dest=d,n=b.n,top5=';'.join(e.ids[b.i[ix[0,:5]]]),first=e.ids[i],rent=a[i],pred=p[i],premium=delta[0,j],minutes=b.minutes[j],parts=';'.join(map(str,parts)),score=z[0,j],advantage=z[0,j]-z[0,prior[0]] if len(prior) else 'former winner excluded'))
    table('cases',cases)
    atomic(V/'case_inputs.json',detail)
    z=[r for r in readcsv(V/'profile.csv') if r['m']=='8' and r['k']=='test']
    table('outcome_selected',[dict(diagnostic=key,**fn(z,key=lambda x:op(float(x[col])))) for key,fn,op,col in [('sensitive',max,float,'change'),('robust',min,float,'change'),('rent',max,abs,'delta_rent'),('commute',max,float,'delta_minutes'),('cosine',min,float,'delta_cos'),('winner_loss',max,float,'loss')]])
    with np.load(U/'results/A50_0_1_original.npz') as data:
        for m in [8,7,1,9]:
            for j,name in enumerate(e.profiles):
                if np.array_equal(data['base_'+str(m)+'_ids'][j,0],e.static[name].i[e.baseline[name][m][0][0,:10]]):
                    atomic(V/'unchanged.json',dict(method=m,name=name,delta=50));return
if __name__=='__main__':run()
