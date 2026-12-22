from .verify import *
from .base import *
def append(name,body):
    with (D/(name+'.md')).open('a',encoding='utf8') as f:f.write('\n\n'+body+'\n')
def audit():
    props=read(R/'datasets/benchmark_v1_1/properties.json')
    hits=sum(any(max(1000,round(v*r['rent_assessment']['predicted_rent_bdt']/500)*500)==r['asking_rent_bdt'] for v in [.68,.82,1,1.2,1.35]) for r in props)
    missing={k:sum(r.get(k) in (None,'') for r in props) for k in ['area_sqft','bedrooms','bathrooms','broad_area','model_micro_area','asking_rent_bdt']}
    memo=f"""### Circularity check
research/benchmark/phase3b/inventory.py calls backend/app/services/academic_inventory_service.py:236-244. The generator scales a preliminary estimate by 0.68, 0.82, 1, 1.20 or 1.35, rounds to BDT 500 with a BDT 1,000 floor, then reassesses. {hits}/{len(props)} archived asks match at least one such transformation of the stored prediction. Thus even exact apparent agreement would be circular. Missing synthetic fields: {missing}. No compatible historical property type or furnishing labels; synthetic counts alone: {dict(Counter(r['property_type'] for r in props))}; {dict(Counter(r['furnishing_status'] for r in props))}."""
    print(hits)
    append('MODEL_APPLICABILITY_REPORT',memo)
    append('STAGE5_SCIENTIFIC_FINDINGS',memo)
    appendix=[]
    for found in rows('PREMIUM_SCORE_DISTRIBUTION'):
        appendix.append({**{k:found[k] for k in ['split','model','band','n']},**{k+'_pct':100*int(found[k])/int(found['n']) for k in ['above','below','gt10','gt20','gt30','full','partial','zero']}})
    export('PREMIUM_PERCENTAGES',appendix)
    append('RENT_PREMIUM_RELIABILITY','See PREMIUM_PERCENTAGES.csv for every rate. On test 103/2291 (4.50%) hit zero versus only 38/2291 with underprediction of 30% of recorded rent. No test threshold classifications changed through rounding. In the 60-100k band zero incidence was 27.91%, versus 0.93% for 10-15k.')
    append('RENT_SEGMENT_COMPARISON','Validation XGBoost MAPE is 18.7% up to 10k versus 10.0% in the next band and 30.2% at 60-100k. Mean signed error goes from +1716 in the lowest band to -36566 in the highest. Conditioning on the outcome can create this pattern mechanically; use predicted bins for calibration.')
    perf=rows('MODEL_PERFORMANCE_RECONSTRUCTION')
    archive=read(B/'metadata/final_metrics.json')
    for k in ['MAE','RMSE','R2','MAPE','MedAE','P90']:
        close(perf[-1][k],archive['official_test_evaluation']['metrics'][dict(MAE='mae_bdt',RMSE='rmse_bdt',R2='r2',MAPE='mape_percent',MedAE='median_absolute_error_bdt',P90='p90_absolute_error_bdt')[k]])
    hand=read(D/'stage51_handoff/STAGE51_ERROR_PROPAGATION_INPUTS.json')['records']
    for r in perf:
        subset=[v for v in hand if (v['model'],v['split'])==(r['model'],r['split'])]
        raw=sorted(csvrows(pred(r['model']+('_validation' if r['split']=='validation' else '_official_test'))),key=lambda x:x[ID])
        check(len(raw)==len(subset))
        for v,x in zip(subset,raw):
            check(v['id']==x[ID])
            close(v['predicted'],x[P]);close(v['actual'],x[Y])
            close(v['utility'],max(0,1-max(0,round((v['ratio']-1)*100,2))/30))
            close(v['ae'],abs(v['predicted']-v['actual']))
        for b in rows('RENT_SEGMENT_PERFORMANCE'):
            if (r['split'],r['model'])!=(b['split'],b['model']):continue
            z=[x for x in subset if x['band']==int(b['level'])]
            close(st.mean(v['ae'] for v in z),b['MAE'])
            close(100*sum(abs(v['relative'])<=.2 for v in z)/len(z),b['within20'])
    for m in models:
        close(sum(float(r['fraction']) for r in rows('FEATURE_EXPLANATION_SUMMARY') if r['model']==m),1)
    for p in (D/'tables').glob('*.json'):check(read(p)==list(csvrows(p.with_suffix('.csv'))))
    for p,h in read(D/'stage51_handoff/STAGE51_HANDOFF_CHECKSUMS.json').items():check(sha(D/'stage51_handoff'/p)==h)
    atomic(D/'PUBLICATION_CHECKS.json',dict(circular_matches=hits,missing=missing,figures='Visual contact review; underlying scatter records, utilities, segment MAEs, accuracy and importance sums checked. Not optical numeric extraction.',tables='CSV/JSON round trip; supplementary presentation from same sources',claims='Manual source review, not independent replication of training or recommendation experiments',historical='six official metrics reconciled in deployed metadata',correction='Draft 14.33 based on rounded subtotals corrected to 14.32 from unrounded values'))
if __name__=='__main__':audit()
