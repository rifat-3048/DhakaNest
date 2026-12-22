"""Second implementation: CSV keys, scalar arithmetic, explicit resampling."""
from .base import *
import math,statistics as st,numpy as np
def close(a,b):check(math.isclose(float(a),float(b),abs_tol=1e-7,rel_tol=1e-10),str((a,b)))
def rows(k):return list(csvrows(D/(k+'.csv')))
def verify():
    validate()
    out={}
    total=0
    for split,ms,seed in [('validation',models,42),('test',models[:1],43)]:
        src=list(csvrows(S/(split+'.csv')))
        data={r[ID]:r for r in src}
        ids=sorted(data)
        check(len(src)==len(ids))
        y=[float(data[i][Y]) for i in ids]
        err={}
        for model in ms:
            records=list(csvrows(pred(model+('_validation' if split=='validation' else '_official_test'))))
            b={r[ID]:r for r in records}
            check(len(records)==len(ids) and b.keys()==data.keys())
            check(all(b[i][Y]==data[i][Y] for i in ids))
            p=[float(b[i][P]) for i in ids]
            r=[v-w for v,w in zip(p,y)]
            a=err[model]=list(map(abs,r))
            pct=[v/w*100 for v,w in zip(a,y)]
            def subset(k):return [row for row in rows(k) if row['split']==split and row['model']==model]
            result=subset('MODEL_PERFORMANCE_RECONSTRUCTION')[0]
            mse=st.mean(v*v for v in r)
            metrics=dict(MAE=st.mean(a),MSE=mse,RMSE=math.sqrt(mse),MedAE=st.median(a),R2=1-mse/st.pvariance(y),bias=st.mean(r),med_bias=st.median(r),MAPE=st.mean(pct),MedAPE=st.median(pct),WAPE=100*sum(a)/sum(y),sMAPE=st.mean(200*v/(h+j) for v,h,j in zip(a,y,p)),RMSLE=math.sqrt(st.mean(math.log((v+1)/(w+1))**2 for v,w in zip(p,y))),maximum=max(a))
            for j in (75,90,95,99):metrics['P'+str(j)]=st.quantiles(a,n=100,method='inclusive')[j-1]
            for k,v in metrics.items():close(v,result[k])
            check(metrics['MAE']<=metrics['RMSE'])
            original=next(t for t in csvrows(M/'final_model_validation_comparison.csv') if t['model'].lower().replace(' ','_')==model) if split=='validation' else read(B/'metadata/final_metrics.json')['official_test_evaluation']['metrics']
            for j,f in [('MAE','mae_bdt'),('RMSE','rmse_bdt'),('R2','r2'),('MAPE','mape_percent')]:close(metrics[j],original[('validation_' if split=='validation' else '')+f])
            seg=subset('RENT_SEGMENT_PERFORMANCE')
            check(sum(int(t['n']) for t in seg)==len(ids))
            close(sum(float(t['sumAE']) for t in seg),sum(a))
            for row in seg:
                idx=[j for j,v in enumerate(y) if 1+sum(v>t for t in (10000,15000,20000,30000,40000,60000,100000))==int(row['level'])]
                close(row['MAE'],st.mean(a[j] for j in idx))
            for row in subset('PRACTICAL_ACCURACY_THRESHOLDS'):
                check(sum(v<=float(row['threshold']) for v in (a if row['unit']=='BDT' else pct))==int(row['within']))
            delta=[round((v-w)/w*100,2) for v,w in zip(y,p)]
            row=subset('PREMIUM_SCORE_DISTRIBUTION')[0]
            check(sum(v>=30 for v in delta)==int(row['zero']) and sum(v<=0 for v in delta)==int(row['full']))
            for row in subset('REGRESSION_CALIBRATION'):
                j=[i for i,v in enumerate(p) if float(row['low'])<=v<=float(row['high'])]
                check(len(j)==int(row['n']))
                close(row['bias'],st.mean(r[i] for i in j))
            total+=len(ids)
        if split=='validation':
            for t in rows('PAIRED_MODEL_COMPARISON'):
                dif=[b-a for a,b in zip(err[t['first']],err[t['second']])]
                close(st.mean(dif),t['MAE'])
                check([sum(d>0 for d in dif),sum(d==0 for d in dif),sum(d<0 for d in dif)]==[int(t[k]) for k in ['wins','ties','losses']])
                high=next(v for v in rows('MODEL_ADVANTAGE_DECOMPOSITION') if v['first']==t['first'] and v['second']==t['second'] and v['band']=='above60000')
                close(high['net'],sum(d for v,d in zip(y,dif) if v>60000))
                close(high['total'],sum(dif))
        groups=defaultdict(list)
        for j,i in enumerate(ids):groups[data[i][DG]].append(j)
        blocks=[groups[i] for i in sorted(groups)]
        rng=np.random.default_rng(seed)
        mat=[]
        for k in range(40):
            saved=read(U/'bootstrap'/split/(str(k)+'.json'))
            mat.extend(saved['rows'])
            draws=rng.integers(0,len(blocks),size=(250,len(blocks)))
            j=[i for b in draws[0] for i in blocks[b]]
            for z,m in enumerate(ms):
                vals=[err[m][i] for i in j]
                for offset,v in enumerate([st.mean(vals),math.sqrt(st.mean(t*t for t in vals)),st.median(vals)]):close(v,saved['rows'][0][offset*len(ms)+z])
        for row in rows('BOOTSTRAP_INTERVALS'):
            if row['split']!=split:continue
            names=row['model'].split(' vs ')
            j=ms.index(names[0])
            metric=row['metric']
            if len(names)==1:values=[r[j+len(ms)*['MAE','RMSE','MedAE'].index(metric)] for r in mat]
            else:
                k=ms.index(names[1])
                t=3 if metric=='RMSE_gain' else 0
                values=[(r[k+t]-r[j+t])*(100/r[k] if metric.startswith('relative') else 1) for r in mat]
            q=st.quantiles(values,n=40,method='inclusive')
            close(row['lower'],q[0]);close(row['upper'],q[-1])
        out[split]=len(ids)
    atomic(D/'INDEPENDENT_VERIFICATION.json',dict(records=total,aligned=out,metric_reconstruction='scalar plus historical manifests',bootstrap='All endpoints checked; explicit group expansion on first draw of each 250-row block, 40/10000 each split',premium='full/zero counts',historical_differences='rounding only for primary metrics; residual sign reversed intentionally'))
if __name__=='__main__':verify()
