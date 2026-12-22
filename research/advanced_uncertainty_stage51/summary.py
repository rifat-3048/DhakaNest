from .base import *
import numpy as np
from . import worlds as w
from itertools import groupby
import warnings
def blocks():
    c=read(U/'complete.json')
    for k,n in w.schedule():
        for mode in (['fixed','dynamic'] if len(k)==2 else ['dynamic']) if k.startswith('K') else ['original']:
            temp=defaultdict(list)
            for task in c['tasks']:
                name,j,count,form=task
                if name!=k or mode!=form:continue
                path=U/'results'/('_'.join(map(str,task))+'.npz')
                check(read(path.with_suffix('.json'))==[c['lock'],sha(path)])
                if (U/'amended.json').exists():
                    amendment=read(U/'amended.json')
                    if path.stem in amendment['files']:
                        path=U/'repair'/path.name
                        check(read(path.with_suffix('.json'))==[amendment['lock'],sha(path)])
                with np.load(path) as z:
                    for key in z.files:temp[key].append(z[key])
            out={}
            for key in temp:
                if '_' not in key or key.endswith(('_names','_ids')):continue
                out[key]={str(x):v for x,v in zip(temp[key+'_names'][0],np.concatenate(temp[key],axis=2))}
                out[key]['ids']=np.concatenate(temp[key+'_ids'],axis=1)
            check(out['base_8']['change'].shape==(60,n))
            yield k,mode,out,np.vstack(temp['A']),np.vstack(temp['P'])
def stats(x):
    v=x[np.isfinite(x)]
    if not len(v):return {}
    p=np.percentile(v,[0,5,25,50,75,95,100])
    return dict(n=len(v),mean=v.mean(),sd=v.std(),iqr=p[4]-p[2],**dict(zip(['min','p5','p25','median','p75','p95','max'],p)))
def checkgroups(x):
    return np.nanmean(x,axis=1)
def run():
    warnings.filterwarnings('ignore',category=RuntimeWarning,message='Mean of empty slice')
    w.setup()
    profiles=read(U/'cache.json')['profiles']
    multi=np.array([len(h['req']['important_destinations'])>1 for h in profiles.values()])
    fam=w.arr(profiles.values(),'family')
    margins={(x['profile'],int(x['m'])):x for x in readcsv(V/'bounds.csv') if x['t']=='30'}
    summary=[];by=[];levels=[];mc=[];diff=[];market=[];sub=[];moments=[]
    variables=['change','keep10','rent','minutes','cos','premium','usage','amen','preLoss','symLoss','noneLoss','margin']
    for k,mode,results,A,P in blocks():
        safe()
        if k=='A0':original=results
        z=np.log(P/w.P)
        corr=lambda a,b:np.corrcoef(a,b)[0,1]
        group=k.rstrip('0123456789')
        g=w.groups.get(group,w.area)
        pairs=[ix[:len(ix)//2*2].reshape(-1,2) for a in np.unique(g) for ix in [np.where(g==a)[0]]]
        i,j=np.vstack(pairs).T
        market.append(dict(k=k,mode=mode,n=len(A),rent=A.mean(),sd=A.std(),p5=np.percentile(A,5),p95=np.percentile(A,95),unique=np.mean([len(np.unique(a)) for a in A]),pred=np.mean([corr(a,w.P) for a in A]),size=np.mean([corr(a,w.size) for a in A]),logMean=z.mean(),logSD=z.std(),q05=np.quantile(z,.05),q95=np.quantile(z,.95),withinCorr=corr(z[:,i].flatten(),z[:,j].flatten()) if len(A)>1 and z.std()>0 else None))
        for key,r in results.items():
            opt,m=key.split('_')
            tag=dict(k=k,mode=mode,opt=opt,m=int(m))
            base=original['base_'+m]
            mask=multi if 'dest_change' in r else np.ones(60,bool)
            n=r['change'].shape[1]
            for col in ['minutes','high','worst','rent','cos','usage','amen','premium']:
                r['delta_'+col]=r[col]-base[col]
                if 'dest_change' in r:r['effect_'+col]=r[col]-results['base_'+m][col][:,:n]
            r['cross']=np.where(r['returned']>0,r['first']!=base['first'],np.nan)
            prof={c:checkgroups(a) for c,a in r.items() if c not in ['ids','first']}
            summary.append(dict(**tag,reps=n,profiles=int(mask.sum()),empty=np.mean(r['returned'][mask]==0),short=np.mean(r['returned'][mask]<10),affected=int(np.sum(prof['change'][mask]>0)),**{c:np.nanmean(a[mask]) for c,a in prof.items()}))
            if opt=='base':
                for i,name in enumerate(profiles):by.append(dict(**tag,id=name,**{c:a[i] for c,a in prof.items()}))
                for family in sorted(set(fam)):
                    levels.append(dict(**tag,family=family,n=sum(fam==family),**{c:np.nanmean(prof[c][fam==family]) for c in variables},**{'omit_'+c:np.nanmean(prof[c][fam!=family]) for c in variables}))
                for c in variables:moments.append(dict(**tag,metric=c,**stats(prof[c])))
                if k in ['test','uniform20','A-20','K3'] and m in ['1','7','8','9']:
                    groups=defaultdict(list)
                    for i,(name,h) in enumerate(profiles.items()):
                        a=margins[name,int(m)]
                        ix=int(base['first'][i,0])
                        p=w.homes[ix]
                        dims=dict(family=h['family'],multi=multi[i],max10k=int(h['req']['maximum_rent_bdt']//10000),hundreds=int(base['n'][i,0]//100),gap01=int(float(a['gap'])*100),band=w.band(w.A[ix])+1,area=p['broad_area'],type=p['property_type'],premium=np.sign(w.A[ix]-w.P[ix]),**h['req']['priorities'])
                        for d,v in dims.items():groups[d,str(v)].append(i)
                    for (d,v),ix in groups.items():
                        sub.append(dict(**tag,dimension=d,value=v,n=len(ix),listings=len(set(base['first'][ix,0])),cert10=np.mean([int(margins[list(profiles)[i],int(m)]['cert10']) for i in ix]),sd=np.nanstd(prof['change'][ix]),**{c:np.nanmean(prof[c][ix]) for c in ['change','keep10','delta_rent','delta_minutes','delta_cos']}))
            if n>1:
                for col in ['change','keep10','rent','minutes']+(['dest_change'] if 'dest_change' in r else []):
                    v=np.nanmean(r[col][mask],axis=0)
                    mc.append(dict(**tag,metric=col,half=np.mean(v[:n//2]),mcse=v.std(ddof=1)/np.sqrt(n),**stats(v)))
        for a,b in [(8,1),(8,7),(8,9),(7,1)]:
            for col in variables:
                v=results['base_'+str(a)][col]-results['base_'+str(b)][col]
                z=checkgroups(v)
                world=np.nanmean(v,axis=0)
                diff.append(dict(k=k,mode=mode,pair=str(a)+'-'+str(b),metric=col,positive=sum(z>1e-10),negative=sum(z< -1e-10),ties=sum(abs(z)<=1e-10),mcse=world.std(ddof=1)/np.sqrt(len(world)) if len(world)>1 else None,**stats(z)))
    for k,x in zip(['results','profile','families','precision','contrasts','worlds','subgroups','distribution'],[summary,by,levels,mc,diff,market,sub,moments]):table(('verified/' if (U/'amended.json').exists() else '')+k,x)
if __name__=='__main__':run()
