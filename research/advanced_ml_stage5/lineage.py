from .evaluate import *
def run():
    validate()
    split=inputs()
    train=split['train']
    raw=pd.read_csv(L/'data/raw/houserentdhaka.csv')
    processed=pd.concat(split.values())
    support=['broad_area','micro_area']
    keys=['broad_area','model_micro_area','area_sqft','bedrooms','bathrooms']
    check((processed.groupby(support)[ID if ID in processed else DG].transform('size')==processed.micro_area_support_count).all())
    inv=dict(raw=len(raw),distinct=len(raw.iloc[:,1:].drop_duplicates()),processed=len(processed),quarantined=len(raw.iloc[:,1:].drop_duplicates())-len(processed),splits={})
    results=[]
    for k,a in split.items():
        sizes=a.groupby(DG).size()
        counts=a.join(train.groupby(support).size().rename('count_train'),on=support).count_train.fillna(0)
        inv['splits'][k]=dict(n=len(a),groups=len(sizes),sizes=dict(Counter(sizes.tolist())),missing=int((a=='').sum().sum()),support_shift=int(((counts<30)&(a.micro_area_support_count>=30)).sum()))
    for first,second in combinations(split,2):
        a,b=split[first],split[second]
        near=defaultdict(list)
        def key(t):return t.broad_area,t.micro_area,t.bedrooms,t.bathrooms
        for t in a.itertuples():near[key(t)].append(t.area_sqft)
        flags=dict(near=np.array([any(abs(v-t.area_sqft)<=t.area_sqft*.05 for v in near[key(t)]) for t in b.itertuples()]))
        for kind,cols in [('same_features',keys),('same_features_rent',keys+[Y]),('normalized',support+keys[2:]+[Y]),('raw',['location_raw']+keys[2:]+[Y]),('same_group',[DG])]:
            flags[kind]=pd.MultiIndex.from_frame(b[cols]).isin(pd.MultiIndex.from_frame(a[cols]))
        for kind,f in flags.items():
            for m in models if second=='validation' else models[:1]:
                results.append(dict(reference=first,split=second,model=m,rule=kind,overlap=int(f.sum()),total=len(f),**metrics(b[Y][~f],b[m][~f])))
    export('DUPLICATE_AND_DEPENDENCE_ANALYSIS',results)
    atomic(D/'SPLIT_INTEGRITY_REPORT.json',inv)
    atomic(D/'COMPARABLE_EVALUATION_POPULATION.json',dict(**inv,alignment='Unique IDs; exact equality of target and nine metadata fields shared across prediction and split records, no invalid records',validation=models,test=models[:1],excluded=0))
    synth=pd.DataFrame(read(R/'datasets/benchmark_v1_1/properties.json')).rename(columns={'asking_rent_bdt':Y})
    check(all(v['model_manifest_sha256']==sha(B/'metadata/production_manifest.json') for v in synth.assessment_provenance))
    distribution=[]
    coverage=[]
    for k in [*keys,Y]:
        a,b=train[k],synth[k]
        if k in keys[:2]:
            freqs=pd.concat([a.value_counts(normalize=True),b.value_counts(normalize=True)],axis=1).fillna(0)
            coverage.append(dict(feature=k,training=a.nunique(),synthetic=b.nunique(),not_seen=sum(~b.isin(a)),total_variation=abs(freqs.iloc[:,0]-freqs.iloc[:,1]).sum()/2,missing_categories=';'.join(sorted(set(b)-set(a)))))
        else:
            for label,t in [('train',a),('synthetic',b)]:
                distribution.append(dict(feature=k,source=label,n=len(t),minimum=t.min(),p25=t.quantile(.25),median=t.median(),p75=t.quantile(.75),maximum=t.max(),mean=t.mean(),sd=t.std(),outside=sum((t<a.min())|(t>a.max())),smd=(t.mean()-a.mean())/np.sqrt((t.var()+a.var())/2)))
    export('TRAINING_BENCHMARK_COVERAGE',coverage)
    export('FEATURE_DISTRIBUTION_COMPARISON',distribution)
    importance=[]
    params=[]
    prov={}
    for m in models:
        t=pd.read_csv(M/(m+'_feature_importance.csv'))
        check(t.feature.is_unique)
        prov[m]=dict(source=sha(M/(m+'_feature_importance.csv')),features=t.to_dict('records'),training=read(E/m/'training_environment.json'))
        for k in keys:
            mask=t.feature.map(lambda x:x.split('__')[-1]==k or x.split('__')[-1].startswith(k+'_'))
            check(mask.sum()>0)
            importance.append(dict(model=m,feature=k,columns=mask.sum(),importance=t.importance[mask].sum(),fraction=t.importance[mask].sum()/t.importance.sum()))
        check(sum(a['columns'] for a in importance if a['model']==m)==len(t))
        for section,v in read(E/m/'best_parameters.json').items():
            for j,x in (v.items() if isinstance(v,dict) else [(section,v)]):params.append(dict(model=m,stage=section,parameter=j,value=x))
    export('FEATURE_EXPLANATION_SUMMARY',importance)
    export('HYPERPARAMETER_COMPARISON',params)
    atomic(D/'FEATURE_PROVENANCE.json',prov)
    print(inv)
if __name__=='__main__':run()
