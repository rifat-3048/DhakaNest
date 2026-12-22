from .data import *
from scipy.stats import skew,kurtosis,trim_mean
edges=[10000,15000,20000,30000,40000,60000,100000]
def bands(y):return np.searchsorted(edges,y,side='left')+1
def metrics(y,p):
    y,p=np.asarray(y,float),np.asarray(p,float)
    check(len(y)>0 and y.shape==p.shape and np.all(np.isfinite(y+p)&(y>0)&(p>0)))
    r=p-y
    a=abs(r)
    pct=a/y*100
    return dict(n=len(y),MAE=a.mean(),MSE=(a*a).mean(),RMSE=np.sqrt((a*a).mean()),R2=1-(a*a).sum()/((y-y.mean())**2).sum() if np.ptp(y)>0 else None,
        MedAE=np.median(a),MAPE=pct.mean(),sMAPE=(200*a/(y+p)).mean(),WAPE=100*a.sum()/y.sum(),bias=r.mean(),med_bias=np.median(r),RMSLE=np.sqrt(((np.log1p(p)-np.log1p(y))**2).mean()),MedAPE=np.median(pct),
        **{'P'+str(i):np.percentile(a,i) for i in [75,90,95,99]},maximum=a.max(),under=100*(r<0).mean(),over=100*(r>0).mean(),within10=100*(pct<=10).mean(),within20=100*(pct<=20).mean(),sumAE=a.sum(),sumSE=(a*a).sum(),trim5=trim_mean(a,.05))
def utility(y,p):
    d=np.array([round((float(a)-float(b))/float(b)*100,2) for a,b in zip(y,p)])
    return d,np.clip(1-np.maximum(d,0)/30,0,1)
def scalar(d):return {k:v.item() if isinstance(v,np.generic) else v for k,v in d.items()}
def pairs_eval(df,out):
    y=df[Y].to_numpy()
    for m,b in pairs:
        key=dict(first=m,second=b)
        e1=df[m].to_numpy()-y
        e2=df[b].to_numpy()-y
        gain=abs(e2)-abs(e1)
        sq=e2**2-e1**2
        u,v=metrics(y,df[m]),metrics(y,df[b])
        out['PAIRED_MODEL_COMPARISON'].append(dict(**key,n=len(y),wins=sum(gain>0),ties=sum(gain==0),losses=sum(gain<0),win_pct=100*(gain>0).mean(),net=gain.sum(),relative_pct=100*gain.sum()/abs(e2).sum(),corr=np.corrcoef(e1,e2)[0,1],abs_corr=np.corrcoef(abs(e1),abs(e2))[0,1],**{j:v[j]-u[j] for j in ['MAE','RMSE','MedAE','P90','P95']},R2_gain=u['R2']-v['R2']))
        ix=np.argsort(-abs(gain),kind='stable')
        cum=gain[ix].cumsum()
        for rank,i in enumerate(ix):
            row=dict(**key,id=df.index[i],group=df[DG].iloc[i],actual=y[i],ae_gain=gain[i],se_gain=sq[i],cumulative=cum[rank],influence_rank=rank+1)
            out['OBSERVATION_LEVEL_MODEL_COMPARISON'].append(row)
            if rank<20:out['INFLUENTIAL_OBSERVATIONS'].append(row)
        for label,mask in [(str(j),bands(y)==j) for j in range(1,9)]+[('above60000',y>60000)]:
            z=gain[mask]
            out['MODEL_ADVANTAGE_DECOMPOSITION'].append(dict(**key,band=label,n=len(z),positive=z[z>0].sum(),negative=z[z<0].sum(),net=z.sum(),total=gain.sum(),pct=z.sum()/gain.sum()*100 if gain.sum() else None,se_gain=sq[mask].sum()))
        grp=pd.Series(gain).groupby(df[DG].values).sum().abs().idxmax()
        for label,mask in [('exclude_topAEgain_'+str(i),ix[i:]) for i in [1,5,10]]+[('exclude_group_'+grp,np.where(df[DG]!=grp)[0])]:
            out['INFLUENCE_REMOVAL'].append(dict(**key,scenario=label,n=len(mask),MAE_gain=gain[mask].mean(),median_gain=np.median(gain[mask]),trimmed_gain=trim_mean(gain[mask],.05)))
    for label,ix in [('all',np.arange(len(y)))]+[(str(i),np.where(y<=i)[0]) for i in [100000,80000,60000,50000,40000,30000,20000]]+[('exclude_top_'+str(i),np.argsort(-y,kind='stable')[int(np.ceil(len(y)*i/100)):]) for i in [1,5,10]]:
        for m in models:out['PRICE_THRESHOLD_SENSITIVITY'].append(dict(population=label,model=m,**metrics(y[ix],df[m].values[ix])))
def refs(train,df):
    t=train[Y]
    med=t.median()
    yield 'mean',np.full(len(df),t.mean())
    yield 'median',np.full(len(df),med)
    yield 'median_rate',df.area_sqft*(t/train.area_sqft).median()
    for keys in [['broad_area'],['broad_area','bedrooms']]:
        g=train.groupby(keys)[Y].agg(['size','median'])
        yield '_'.join(keys),df[keys].join(g[g['size']>=10],on=keys)['median'].fillna(med)
def evaluate(df,split,m,out,hand,diag):
    y=df[Y].to_numpy()
    p=df[m].to_numpy()
    tag=dict(split=split,model=m)
    r=p-y
    a=abs(r)
    base=metrics(y,p)
    out['MODEL_PERFORMANCE_RECONSTRUCTION'].append(dict(**tag,**base))
    d,u=utility(y,p)
    log=np.log1p(p)-np.log1p(y)
    out['LOG_SCALE_DIAGNOSTICS'].append(dict(**tag,n=len(y),mean_log=log.mean(),median_log=np.median(log),mean_ratio=np.mean(y/p),median_ratio=np.median(y/p),smear_diagnostic=np.exp(-log).mean() if split=='validation' else None))
    for unit,thresholds in [('BDT',[500,1000,2000,3000,5000,10000]),('pct',[5,10,15,20,25,30,40,50])]:
        for t in thresholds:
            e=r if unit=='BDT' else r/y*100
            out['PRACTICAL_ACCURACY_THRESHOLDS'].append(dict(**tag,unit=unit,threshold=t,n=len(e),within=(abs(e)<=t).sum(),pct=100*(abs(e)<=t).mean(),above=(e>t).sum(),below=(e< -t).sum()))
    bins=pd.qcut(p,10,labels=False,duplicates='drop')+1
    slope=np.cov(y,p,ddof=0)[0,1]/p.var()
    diag[m+'_'+split]=scalar(dict(skew=skew(r),excess=kurtosis(r),slope=slope,intercept=y.mean()-slope*p.mean(),quantiles=np.percentile(r,[0,1,5,25,50,75,95,99,100]).tolist(),mean_negative=r[r<0].mean(),mean_positive=r[r>0].mean()))
    for b in np.unique(bins):
        j=bins==b
        out['REGRESSION_CALIBRATION'].append(dict(**tag,bin=b,n=j.sum(),low=p[j].min(),high=p[j].max(),predicted=p[j].mean(),recorded=y[j].mean(),median_pred=np.median(p[j]),median_actual=np.median(y[j]),bias=r[j].mean(),gap=abs(r[j].mean()),sd=r[j].std()))
    for j,i in enumerate(df.index):
        hand.append(scalar(dict(**tag,id=i,group=df[DG].iloc[j],area=df.broad_area.iloc[j],band=bands(y[j]),bin=bins[j],actual=y[j],predicted=p[j],residual=r[j],ae=a[j],relative=r[j]/y[j],ratio=y[j]/p[j],log_residual=log[j],premium=d[j],utility=u[j])))
    for dim,groups in [('rent',bands(y)),('quartile',pd.qcut(y,4,labels=False,duplicates='drop')+1),('sqft',np.searchsorted([500,1000,1500,2000,3000],df.area_sqft)+1)]+[(k,df[k].values) for k in ['bedrooms','bathrooms','broad_area','micro_area','model_micro_area']]:
        for label in np.unique(groups):
            j=groups==label
            z=metrics(y[j],p[j])
            table='RENT_SEGMENT_PERFORMANCE' if dim=='rent' else 'GEOGRAPHIC_ERROR_ANALYSIS' if 'area' in dim else 'PROPERTY_SUBGROUP_ANALYSIS'
            out[table].append(dict(**tag,dimension=dim,level=label,groups=df[DG][j].nunique(),reliability='insufficient' if j.sum()<10 else 'exploratory' if j.sum()<30 else 'descriptive',mean_actual=y[j].mean(),**z,ae_share=100*z['sumAE']/base['sumAE'],se_share=100*z['sumSE']/base['sumSE']))
    for b in [0,*range(1,9)]:
        j=bands(y)==b if b else np.ones(len(y),bool)
        if not j.any():continue
        v=(y[j]-p[j])/p[j]*100
        out['PREMIUM_SCORE_DISTRIBUTION'].append(dict(**tag,band=b,n=j.sum(),above=sum(v>0),below=sum(v<0),gt10=sum(v>10),gt20=sum(v>20),gt30=sum(v>30),full=sum(u[j]==1),zero=sum(u[j]==0),partial=sum((u[j]>0)&(u[j]<1)),mean_utility=u[j].mean(),p10=np.percentile(v,10),median=np.median(v),p90=np.percentile(v,90)))
    for t in [10,20,30]:
        out['MODEL_ERROR_AND_PREMIUM_THRESHOLD_ANALYSIS'].append(dict(**tag,threshold=t,n=len(y),premium_ge=(d>=t).sum(),underprediction_ge=(-r/y*100>=t).sum(),equivalent_error_pct=100*t/(100+t),rounding_changes=sum((d>=t)!=((y-p)/p*100>=t))))
def main():
    validate()
    splits=inputs()
    out=defaultdict(list)
    hand=[]
    diag={}
    pairs_eval(splits['validation'],out)
    for k,ms in [('validation',models),('test',models[:1])]:
        a=splits[k]
        for m in ms:
            safe()
            evaluate(a,k,m,out,hand,diag)
        for label,p in refs(splits['train'],a):out['REFERENCE_BASELINE_COMPARISON'].append(dict(split=k,reference=label,**metrics(a[Y],p)))
    for key,rows in out.items():export(key,rows)
    atomic(D/'MODEL_PERFORMANCE_RECONSTRUCTION.json',[scalar(a) for a in out['MODEL_PERFORMANCE_RECONSTRUCTION']])
    atomic(D/'ERROR_DISTRIBUTION.json',diag)
    atomic(D/'stage51_handoff/STAGE51_ERROR_PROPAGATION_INPUTS.json',dict(records=hand,source={p.name:sha(p) for p in M.glob('*predictions.csv')},dictionary='Historical candidates only. BDT residual=predicted-actual; ae absolute BDT; relative=residual/actual fraction; ratio=actual/predicted; log residual uses log1p; premium percent rounded 2 decimals, utility clipped at 30. bin prediction decile within model/split; band T5-09; group duplicate, area broad. No transferable error law established.'))
if __name__=='__main__':
    with offline():main()
