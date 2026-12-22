from .base import *
import csv
s=read(U/'statistics.json')
def val(k,m,t='mean'):return s[k][m][t]
def table(i,title,cols,rows):
    p=U/'tables'/f'T41-{i:02}'
    header=cols.split()
    values=[dict(zip(header,r,strict=True)) for r in rows]
    atomic(p.with_suffix('.json'),values)
    with p.with_suffix('.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=header)
        writer.writeheader()
        writer.writerows(values)
    lines=[header]+[[f'{v:.4f}' if isinstance(v,float) else 'NA' if v==None else str(v) for v in r.values()] for r in values]
    md=[' | '.join(r) for r in lines]
    md.insert(1,' | '.join(['---']*len(header)))
    p.with_suffix('.md').write_text('### '+title+'\n\n'+'\n'.join(md))
    p.with_suffix('.tex').write_text(r'\begin{tabular}{l'+'r'*(len(header)-1)+'}\n'+'\n'.join(' & '.join(r).replace('_',r'\_')+r' \\' for r in lines)+'\n'+r'\end{tabular}')
def metrics(i,title,cols,keys=methods):
    table(i,title,'condition '+cols,[[k]+[val(k,m) for m in cols.split()] for k in keys])
def generate():
    v=read(V/'INDEPENDENT_VERIFICATION.json')
    table(1,'Decision and route counts','scope n',list(v['counts'].items())+list(v['quality'].items()))
    table(2,'Controlled methods','method retrieval policy',[(m,k or 'exhaustive',p) for m,(k,p) in methods.items()])
    table(3,'Stage 4 reuse','category per_profile total',[('design',176,10560),('comparison',12,720),('combined',188,11280)])
    metrics(4,'Same-objective retention and score loss','retain1 retain3 retain5 retain10 regret gap reduction')
    metrics(5,'Top-10 mean structural deviations','first_cos five_cos cos bed bath sqft furnishing type amenities')
    metrics(6,'Monthly rents in BDT and premium shares','first_rent rent median_rent usage above below premium discount')
    table(7,'Counterfactual pair counts','percent n eligible symmetric premium eligible_sym',[[i]+[round(60*val('price'+str(i),f)) for f in ['n','valid','sym','premium','sym_valid']] for i in [-10,-5,-2,-1,-.5,.5,1,2,5,10]])
    metrics(8,'Paired effects and contrasts relative to K10','top1 first_rent rent usage minutes cos above amenities space',['2-1','4-3','6-5','8-7','9-8','interaction4-3','interaction6-5','interaction8-7'])
    metrics(9,'Original priorities; durations in minutes','first_minutes five_minutes minutes high worst limit slack location')
    metrics(10,'Multi-anchor changes (40 per condition)','top1 overlap5 overlap10 mad minutes high first_minutes',[m+'_'+v for m in methods for v in ['equal','reverse','high','low']])
    metrics(11,'Incremental ranking contrasts','top1 overlap5 overlap10 tau rho minutes above rent',['8-7','9-8','9-7'])
    metrics(12,'Clipping sensitivity','top1 overlap5 overlap10 utility minutes rent',[k for k in s if '_threshold' in k])
    metrics(13,'Weight changes; local includes inactive attempts','top1 active_change overlap5 overlap10 tau utility minutes rent',[k for k in s if '_weight' in k or k.endswith(('_random','_local'))])
    table(14,'Warm milliseconds; 300 runs each','method median mean sd iqr p90 p95 low high',[[m]+[val(m,'warm',f) for f in 'median mean sd iqr p90 p95 low high'.split()] for m in methods])
    table(15,'Family effects: M8 minus M7','family rent minutes omit_rent',[[f,r['mean'],s['8-7']['minutes']['family'][f]['mean'],s['8-7']['rent']['omit'][f]] for f,r in s['8-7']['rent']['family'].items()])
    table(16,'Input-selected first choices','profile method eligible rent predicted minutes utility',[[n,m,a['eligible'],a[m][0]['rent'],a[m][0]['pred'],a[m][0]['minutes'],a[m][0]['total']] for n,a in read(U/'cases.json').items() for m in ['M1','M7','M8']])
    table(17,'Independent checks','scope n',[('primary',v['counts']['primary']),('drill',len(read(V/'INTERRUPTION_RECOVERY_REPORT.json')['identical'])),('tests',sum(r['n'] for r in read(V/'REGRESSION_TEST_REPORT.json')))])
    table(18,'Central endpoints','condition field mean',[(k,f,val(k,f)) for k,f in [('M1','retain10'),('M5','retain10'),('8-7','rent'),('9-8','top1'),('M8_reverse','top1')]])
if __name__=='__main__':generate()
