from .base import *
def rows(k):
    p=V/'verified'/(k+'.csv')
    return readcsv(p if p.exists() else V/(k+'.csv'))
res=rows('results')
def select(keys=None,opts=['base'],ms=[1,7,8,9]):
    return [r for r in res if (keys is None or r['k'] in keys) and (opts is None or r['opt'] in opts) and int(r['m']) in ms]
def md(data,columns):
    keys=columns.split()
    def formatcell(x):
        try:return f'{float(x):.5f}' if '.' in x else x
        except ValueError:return x
    return '\n\n'+' | '.join(keys)+'\n'+' | '.join(['---']*len(keys))+'\n'+'\n'.join(' | '.join(formatcell(str(r[k])) for k in keys) for r in data)
def publish():
    index=[]
    standard='k mode m change keep5 keep10 rent minutes cos premium'
    def create(i,title,data,cols=standard):
        name='tables/T51-%02d'%i
        index.append('- ['+name[7:]+']('+name+'.md) '+title)
        data=[{k:str(r[k]) for k in cols.split()} for r in data]
        table(name,data)
        atomic(V/(name+'.json'),data)
        check(readcsv(V/(name+'.csv'))==read(V/(name+'.json'))==data)
        body=md(data,cols)
        write(name,title+body)
        if i not in [24]:
            lines=body.strip().splitlines()
            lines[1]=r'\hline\endhead'
            latex=[x if j==1 else x.replace('_',r'\_').replace('%',r'\%').replace(' | ',' & ')+r' \\' for j,x in enumerate(lines)]
            (V/(name+'.tex')).write_text(r'\begingroup\scriptsize\setlength{\tabcolsep}{2pt}\begin{longtable}{'+'l'*len(cols.split())+'}\n'+'\n'.join(latex)+'\n'+r'\end{longtable}\endgroup',encoding='utf8')
    p=read(F)
    create(1,'Development and historical populations',[dict(group=k,n=v) for k,v in dict(profiles=60,properties=2500,**p['counts'],**p['states'],**p['quality']).items()],'group n')
    create(2,'Architectures',[dict(method=m,pool=k or 'all',policy=f) for m,(k,f) in methods.items()],'method pool policy')
    create(3,'Natural log prediction errors; ratio is mean recorded over predicted',rows('sources'),'source n groups mean sd p05 p50 p95 ratio')
    create(4,'Archived controlled baseline',select(['A0']),'m n rent minutes cos premium usage amen space')
    for i,title,ks in [(5,'Systematic bias',[k for k in keys if k.startswith('A')]),(6,'Listing noise',[k for k in keys if k.startswith(('mean','uniform','median'))]),(7,'Historical test scenarios',['test','alt','center','geo','decile','band']),(8,'Matched validation scenarios',['xgb','cat','rf']),(9,'Shared shocks',[k for k in keys if k.startswith(('global','type','area')) or k=='band100']),(17,'Joint stress',['K3ind','K3bias','K1shared','K5area'])]:
        create(i,title,select(ks))
    create(10,'Continuous regions, counts by profile and method',rows('exposure'),'profile m n full active floor nearFull nearClip sensitivity')
    cert=[]
    for m in range(1,10):
        for t in sorted(set(int(a['t']) for a in rows('bounds_v2') if a['m']==str(m))):
            b=[a for a in rows('bounds_v2') if int(a['m'])==m and int(a['t'])==t]
            cert.append(dict(m=m,t=t,gap=st.median(float(x['gap']) for x in b),**{k:sum(int(x[k]) for x in b) for k in 'cert1 cert2 cert5 cert10 cert15 cert20 cert30'.split()}))
    create(11,'Certified winners out of 60; median margin',cert,'m t gap cert1 cert2 cert5 cert10 cert15 cert20 cert30')
    for i,letter in [(12,'T'),(13,'W')]:
        create(i,'Within-policy change and cross-policy differences',[r for r in res if r['opt'].startswith(letter)],'k opt reps change cross keep10 rent minutes full zero')
    create(14,'Original ask to prediction ratio by prediction band',rows('ratio_bands'),'band n mean sd median')
    create(15,'Alternative price worlds, unique price count per world',[x for x in rows('worlds') if x['mode']=='dynamic'],'k n rent sd p5 p95 unique pred size')
    create(16,'Eligibility; mean counts, empty fraction',[x for x in select() if x['mode']!='original'],'k mode m n new lost uncertain empty short invalid')
    create(18,'Destination effects on 40 multi-destination profiles',[r for r in res if r['dest_change']],'k mode opt m dest_change dest_keep5 dest_keep10 effect_minutes effect_rent')
    create(19,'Structural restriction, test shocks',select(['test'],ms=list(range(1,10))),'m change keep5 keep10 cos margin loss preLoss symLoss')
    create(20,'Family means and leave-one-out',[r for r in rows('families') if r['k']=='test'],'family m n change keep10 rent minutes omit_change')
    create(21,'Prespecified M8 cases, world zero',rows('cases'),'name k dest n rent pred premium minutes score')
    create(22,'Monte Carlo first-choice uncertainty',[r for r in rows('precision') if r['metric']=='change' and r['opt']=='base'],'k mode m n mean half mcse p5 p95')
    create(23,'Verification checks',[dict(check=k,count=v) for k,v in read(V/'INDEPENDENT_VERIFICATION.json')['counts'].items()],'check count')
    create(24,'Claim boundaries',read(V/'STAGE51_CLAIM_TO_EVIDENCE_MATRIX.json'),'issue evidence response avoid')
    figs=read(V/'figures/index.json')
    write('FIGURE_AND_TABLE_INDEX','Main: S51-02, 05, 10, 13, 17 and 21; T51-04, 07, 11, 16, 18. Others supplementary. Monthly BDT, minutes and fractions unless percent axes. See METRIC_DICTIONARY. Consolidation: 01/22 in executive synthesis, 04 in 02, 14 in T51-15, 19/20 in T51-20/21.\n\n'+'\n'.join(index)+'\n\n'+'\n'.join('- '+k+' '+v for k,v in sorted(figs.items())))
keys=sorted(set(x['k'] for x in res))
if __name__=='__main__':publish()
