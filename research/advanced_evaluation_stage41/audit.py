from .base import *
import csv,math
from research.advanced_evaluation_stage4.statistics4 import stats
def audit():
    by=read(U/'paired.json')
    s=read(U/'statistics.json')
    case=read(U/'cases.json')
    mlist=list(methods)
    tested=0
    for key,rows in by.items():
        for field,r in s[key].items():
            if field=='warm':continue
            seq=[v[field] for v in rows.values() if v.get(field)!=None]
            check(len(seq)==r['n'] and (not seq or abs(sum(seq)/len(seq)-r['mean'])<1e-7))
            tested+=1
    wall=defaultdict(list)
    for name in read(F)['profiles']:
        x=read(U/'primary'/(name+'.json'))
        z=x['science']
        for t in x['times']:
            if t['rep']:wall[t['method']].append(t['ms'])
        for m,r in z['records'].items():
            check(all(r[f]==v for f,v in by[m][name].items() if f in r))
            for k in ['random','local','equal','reverse','high','low']:
                rr=[t for j,t in z['trials'][m].items() if j.startswith(k)]
                if name in by[m+'_'+k]:check(by[m+'_'+k][name]['top1']==st.mean(t['top1'] for t in rr))
            if name in case and m in case[name]:
                for item,i in zip(case[name][m],r['ids'],strict=True):
                    check(item['id']==i and z['data'][i]['rent']==item['rent'])
                    check(abs(sum(item['contributions'])-item['total'])<1e-12)
        for key,r in z['prices'].items():check(r==by['price'+key][name])
        for j in [2,4,6,8,9]:
            for f in ['rent','minutes','first_rent','cos','above']:
                check(z['records']['M'+str(j)][f]-z['records']['M'+str(j-1)][f]==by[f'{j}-{j-1}'][name][f])
    for m in methods:
        check(dict(stats(wall[m]),positive=len(wall[m]),negative=0,ties=0)==s[m]['warm'] and min(wall[m])>0)
    for i in range(1,19):
        path=U/'tables'/f'T41-{i:02}'
        rows=read(path.with_suffix('.json'))
        with path.with_suffix('.csv').open() as f:check(list(csv.DictReader(f))==[{k:str(v) if v!=None else '' for k,v in r.items()} for r in rows])
        for r in rows:
            if 'condition' in r:
                k=r['condition']
                if i==18:check(s[k][r['field']]['mean']==r['mean'])
                else:check(all(s[k][f]['mean']==v for f,v in list(r.items())[1:]))
            if i==14:check(all(s[r['method']]['warm'][f]==v for f,v in list(r.items())[1:]))
            if i==7:check([r['n'],r['eligible'],r['symmetric'],r['premium'],r['eligible_sym']]==[sum(v[k] for v in by['price'+str(r['percent'])].values()) for k in ['n','valid','sym','premium','sym_valid']])
            if i==15:check(r['rent']==s['8-7']['rent']['family'][r['family']]['mean'])
            if i==16:check(r['utility']==case[r['profile']][r['method']][0]['total'])
    for path in (U/'figures').glob('*.json'):
        i=int(path.stem[-2:])
        for ext in ['pdf','png','svg']:check(path.with_suffix('.'+ext).stat().st_size>1000)
        a=read(path)
        x=a['x']
        for key,y in a['series'].items():
            def seq(f,keys=methods):return [s[k][f]['mean'] for k in keys]
            if i==3:expected=seq('retain10')[int(key=='Premium'):8:2]
            if i in (4,10):
                check(x==seq('cos' if i==4 else 'rent',key.split()))
                expected=seq('regret' if i==4 else 'minutes',key.split())
            if i==6:
                def curve(r):
                    b=max(0,(25000-r)/25000)
                    v=max(0,1-(abs(r-20000) if 'sym' in key.lower() else max(r-20000,0))/6000)
                    return b if key=='Budget' else (3+b+v)/5 if key.startswith('Total') else v
                check(all(abs(curve(r)-v)<1e-12 for r,v in zip(x,y)))
                continue
            if i==7:expected=[sum(v['sym' if key=='Symmetric' else 'premium'] for v in by['price-'+str(t)].values())/28545 for t in x]
            if i==8:expected=seq('first_rent' if key=='First choice' else 'rent',['2-1','4-3','6-5','8-7'])
            if i==9:expected=[[v['rent'] for v in by[k].values()] for k in ['2-1','4-3','6-5','8-7']]
            if i==11:expected=seq('top1',[m+'_'+key for m in methods])
            if i==12:expected=seq('above')
            if i==13:expected=seq('top1',[key+'_threshold'+str(t) for t in x])
            if i==14:expected=seq(key+'_ms')
            if i==15:expected=[r['mean'] for r in s['8-7']['rent']['family'].values()] if key.startswith('Within') else list(s['8-7']['rent']['omit'].values())
            if i==16:expected=[case['tenant-03-01'][m][0]['contributions'][list(a['series']).index(key)] for m in x]
            if i==18:
                log=next(read(p) for p in (U/'logs').glob('*.json') if read(p)['module']=='engine' and not read(p)['args'])
                expected=[p['total' if key=='Working set' else 'private']/2**20 for p in log['samples']]
            check(y==expected or all(math.isclose(a,b) for a,b in zip(y,expected,strict=True)),str(path))
    print(tested)
    save(U/'display_checks.json',dict(summary_fields=tested,figures=14,table_roundtrips=18,case_orders=True))
if __name__=='__main__':audit()
