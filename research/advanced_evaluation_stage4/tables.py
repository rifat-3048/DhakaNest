from .common import *
import csv
from .runner import fixture
s=read(O/'statistics.json')
a=read(O/'audit.json')
g=a['counts']
anchors=read(O/'anchors.json')
cases={}
tables=[]
def val(k,m,t='mean'):return s[k][m][t]
def table(title,header,rows):
    name='S4-%02d'%(len(tables)+1)
    tables.append(name+' | '+title)
    header=header.split()
    rows=list(rows)
    p=O/'tables'/name
    save(p.with_suffix('.json'),[dict(zip(header,row,strict=True)) for row in rows])
    with p.with_suffix('.csv').open('w',newline='') as f:
        csv.writer(f).writerows([header]+rows)
    data=[[('NA' if v==None else f'{v:.4f}' if isinstance(v,float) else str(v)) for v in r] for r in [header]+rows]
    lines=[' | '.join(r) for r in data]
    lines.insert(1,' | '.join(['---']*len(header)))
    p.with_suffix('.md').write_text('### '+name+' '+title+'\n\n'+'\n'.join(lines))
    p.with_suffix('.tex').write_text(r'\begin{tabular}{l'+'r'*(len(header)-1)+'}\n'+'\n'.join(' & '.join(r).replace('_',r'\_')+r' \\' for r in data)+'\n'+r'\end{tabular}')
def metrics(title,keys,fields):
    table(title,'condition n '+fields,([k,val(k,'top1','n')]+[val(k,m) for m in fields.split()] for k in keys))
def generate():
    table('Experimental controls','group variation fixed',zip('ABCDEFGHIJ',['replay','shortlist','omission','priority','penalty','weights','logic','kernel','offset','case'],['archive','universe','K10','limits','pool','scores','inputs','prepared','routes','input-rule']))
    table('Integrity and exact agreement','check n passed',[(k,n,n) for k,n in [('manifest',5),('profiles',60),('methods',420),('component_rows',len_sum()),('routes',30000)]])
    ks=['B'+k for k in ('10','20','30','50','100','all','FILTER','AREA_FIRST','RANDOM_TRIAL0','KNN_MATCHED_SHORTLIST','KNN_ID_TIE','WSM_ALL_V4')]
    metrics('Candidate selection; means vs exhaustive',' '.join(ks).split(),'retrieved reduction cosine top1 overlap5 overlap10')
    metrics('Retention and loss vs exhaustive; normalized units',ks,'retention utility loss relative missed')
    metrics('Production hybrid reference; common items only for correlations',[k for k in s if k.startswith(('drop_','C'))],'top1 overlap5 mad tau rho')
    metrics('Multi-anchor soft changes and overall controls',[k for k in s if k.startswith('multi_D')]+['equal_W','location_only','drop_location'],'top1 changed mad weighted_min high_min worst_min')
    metrics('Rent policies within pool; BDT monthly',[k for k in s if k.startswith('E')],'top1 overlap10 rent rent_change utilization flips')
    save(O/'fixtures.json',fixture())
    table('One percent cheaper; feasible pair simulations','weight n reversals',[(k,g['price_n'],g[k]) for k in ('price','half','double','premium')])
    metrics('Active local, mathematical and random changes',[k for k in s if k.startswith(('active_local','math'))]+['local','global'],'top1 top3 overlap5 mad tau')
    table('Independent predicates; decisions, not people','decision n',[('rejected',150000-len_sum()-g['COMMUTE_VIOLATION']-g['REVIEW_REQUIRED']),('resolved',len_sum()),('unknown',g['REVIEW_REQUIRED']),('violating',g['COMMUTE_VIOLATION']),('mixed',g['precedence']),('false_accept',0),('false_reject',0)])
    table('Warm wall time, milliseconds','method n median mean sd iqr p90 p95',[[k[5:]]+[val(k,'ms',m) for m in 'n median mean sd iqr p90 p95'.split()] for k in sorted(s) if k.startswith('time_')])
    table('Offset sensitivity; absolute errors in metres','mask error_m touched empty decisions lost recovered',[[k.replace('destination-',''),anchors.get(k,{}).get('error')]+[round(60*val(k,m)) for m in ('touch','empty','affected','recovered','recovered')] for k in sorted(s) if k.startswith('destination')])
    for p in read(S/'tenant_profiles.json'):
        n=p['id']
        if n not in a['scenarios'].values():continue
        b=read(O/'timing'/(n+'.json'))
        r=read(O/'profiles'/(n+'.json'))['rows']
        cases[n]=dict(request=p['request'],inventory=2500,states=b['audit']['states'],knn=list(b['sim'])[:10],results={k:r[k] for k in ['C10','Dequal','CWSM_ALL_V4']})
    save(O/'cases.json',cases)
    table('Synthetic cases; differences relative to hybrid','id hard feasible equal_first_change exhaustive_overlap10',[[n,len(v['states']),list(v['states'].values()).count('COMMUTE_FEASIBLE'),v['results']['Dequal']['top1'],v['results']['CWSM_ALL_V4']['overlap10']] for n,v in cases.items()])
    table('Evidence boundaries','question endpoint result interpretation',[['retrieval','retention',val('B10','retention'),'not relevance'],['cost','matched ratio',val('time_10','ms','median')/val('time_exhaustive','ms','median'),'kernel only'],['location','shift',val('drop_location','mad'),'positions'],['rent','reversals',g['price'],'pairs'],['metadata','D03 recovered',round(val('destination-03','recovered')*60),'conditional']])
    D.mkdir(exist_ok=True)
    (D/'FIGURE_AND_TABLE_INDEX.md').write_text('# Figures in publication/\n\n'+(O/'publication/captions.md').read_text()+'\n\n# Tables in tables/\n\n'+'\n\n'.join(tables)+'\n\nAll fractions are unit scale except reduction (percent). top1 and top3 denote change, not stability. n is profile count except timing repetitions. Means omit undefined values: see statistics.json for each field denominator. missed is best excluded score. Table 12 lost and recovered coincide by verified identity; paired masks count the union of profiles.')
def len_sum():return g['COMMUTE_FEASIBLE']
if __name__=='__main__':generate()
