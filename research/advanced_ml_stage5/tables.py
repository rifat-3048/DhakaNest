from .base import *
from .verify import rows
dest=D/'tables'
dest.mkdir(exist_ok=True)
figs=read(D/'figures/index.json')
index=['Main paper: S5-03, 04, 10, 11 and 20; T5-05, 06, 07, 09 and 10. All others supplementary. Monthly BDT unless noted, percentage fields in points. Historical candidates only. See METRIC_DEFINITIONS for units, sign and denominators.','## Figures']+['- '+k+': '+v for k,v in sorted(figs.items())]+['## Tables']
def publish(i,title,source,cols='',**where):
    name='T5-%02d'%i
    raw=rows(source) if isinstance(source,str) else source
    data=[{k:str(r[k]) for k in (cols.split() or r.keys())} for r in raw if all(r[k]==v for k,v in where.items())]
    export(name,data,dest)
    atomic(dest/(name+'.json'),data)
    check(data==list(csvrows(dest/(name+'.csv')))==read(dest/(name+'.json')))
    index.append('- ['+name+'](tables/'+name+'.md): '+title+(' ('+source+')' if isinstance(source,str) else ''))
    def fmt(x):
        try:return f'{float(x):.4f}' if '.' in x else x
        except ValueError:return x
    cells=[list(data[0])]+[[fmt(x) for x in r.values()] for r in data]
    md=[' | '.join(r) for r in cells]
    md.insert(1,' | '.join(['---']*len(cells[0])))
    (dest/(name+'.md')).write_text('# '+name+': '+title+'\n\n'+'\n'.join(md)+'\n',encoding='utf8')
    if i<20:
        def esc(s):
            for c in '_&%#$':s=s.replace(c,'\\'+c)
            return s
        n=len(cells[0])
        lines=[' & '.join(map(esc,r))+r' \\' for r in cells]
        lines.insert(1,r'\hline\endhead')
        (dest/(name+'.tex')).write_text('% Requires longtable\n'+r'\begingroup\scriptsize\setlength{\tabcolsep}{2pt}\begin{longtable}{'+'l'*n+'}\n'+'\n'.join(lines)+'\n'+r'\end{longtable}\endgroup',encoding='utf8')
inv=read(D/'SPLIT_INTEGRITY_REPORT.json')
publish(1,'Raw to valid records, houserentdhaka.csv',[dict(stage=k,rows=v) for k,v in inv.items() if k!='splits'])
publish(2,'Partition and pooling sensitivity',[dict(split=k,**{j:v[j] for j in ['n','groups','missing','support_shift']}) for k,v in inv['splits'].items()])
publish(3,'Candidate features',[dict(feature=k,units=u,transform='median' if i<3 else 'mode + indicators / native Cat') for i,(k,u) in enumerate(zip(['area_sqft','bedrooms','bathrooms','broad_area','model_micro_area'],['sq ft','count','count','category','pooled category']))])
publish(4,'Historical tuning and selected parameters','HYPERPARAMETER_COMPARISON')
for i,k in enumerate(['validation','test'],5):publish(i,k.title()+' candidate performance','MODEL_PERFORMANCE_RECONSTRUCTION','model n MAE RMSE R2 MedAE MAPE WAPE P90 within10 within20',split=k)
publish(7,'Validation loss reduction, second minus first','PAIRED_MODEL_COMPARISON','first second wins ties losses MAE relative_pct RMSE MedAE')
publish(8,'Conditional percentile intervals','BOOTSTRAP_INTERVALS')
publish(9,'Rent bands from RENT_SEGMENT_COMPARISON, upper endpoints inclusive','RENT_SEGMENT_PERFORMANCE','split model level n MAE RMSE bias MAPE within20 ae_share')
publish(10,'Net contributions; above60000 overlaps bands 7 and 8','MODEL_ADVANTAGE_DECOMPOSITION','first second band n positive negative net pct')
for i,k in enumerate(['GEOGRAPHIC_ERROR_ANALYSIS','PROPERTY_SUBGROUP_ANALYSIS'],11):
    publish(i,k.replace('_',' ').title()+' (30+ rows; full CSV includes sparse groups)',[r for r in rows(k) if int(r['n'])>=30],'split model dimension level n groups MAE bias WAPE')
publish(13,'Calibration deciles, prediction minus recorded','REGRESSION_CALIBRATION','split model bin n predicted recorded bias sd')
for i,k in enumerate(['BDT','pct'],14):publish(i,'Tolerance: '+k,'PRACTICAL_ACCURACY_THRESHOLDS',unit=k)
publish(16,'Premium diagnostic, band 0 pools all','PREMIUM_SCORE_DISTRIBUTION','split model band n above below full partial zero mean_utility')
publish(17,'Importance grouped within estimator','FEATURE_EXPLANATION_SUMMARY')
publish(18,'Training-only reference methods','REFERENCE_BASELINE_COMPARISON','split reference n MAE RMSE MedAE MAPE')
publish(19,'Category overlap and total variation','TRAINING_BENCHMARK_COVERAGE')
publish(20,'Selection and leakage review',read(D/'review.json'))
publish(21,'Claims and evidence',read(D/'STAGE5_CLAIM_TO_EVIDENCE_MATRIX.json'))
write('FIGURE_AND_TABLE_INDEX','\n\n'.join(index))
