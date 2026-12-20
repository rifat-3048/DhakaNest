from .common import *
import csv,math
def check_outputs():
    s=read(O/'statistics.json')
    f=O/'publication'
    geo=read(O/'anchors.json')
    homes={h['id']:[h['longitude'],h['latitude']] for h in read(S/'properties.json')+read(S/'destinations.json')}
    stats={}
    from collections import defaultdict
    samples=defaultdict(list)
    for n,fam in read(P)['profiles'].items():
        z=read(O/'profiles'/(n+'.json'))
        a=read(O/'timing'/(n+'.json'))
        for k,r in {**z['rows'],**z['masks']}.items():
            for m,v in r.items():
                if type(v) in (float,int) and k in s:samples[k,m].append(v)
        for r in a['timing']:
            samples['time_'+r['method'],'ms'].append(r['ms'])
    for (k,m),v in samples.items():
        actual=s[k][m]
        check(len(v)==actual['n'] and math.isclose(sum(v)/len(v),actual['mean'],abs_tol=1e-8) and st.median(v)==actual['median'])
    for i in range(1,15):
        name='S4-%02d'%i
        rows=read(O/'tables'/(name+'.json'))
        with (O/'tables'/(name+'.csv')).open() as stream:
            check(list(csv.DictReader(stream))==[{k:str(v) if v!=None else '' for k,v in r.items()} for r in rows])
        for r in rows:
            if 'condition' in r:
                for k,v in r.items():
                    if k not in ['condition','n']:check(s[r['condition']][k]['mean']==v)
            if 'method' in r:check(st.median(samples['time_'+r['method'],'ms'])==r['median'])
        v=read(f/(name+'.json'))
        if i in [1,2]:
            check(next(iter(v['series'].values()))==[st.mean(samples['B'+k,'retention' if i==1 else 'loss']) for k in v['keys']])
        if i==3:
            for k,(x,y) in v.items():check(x==st.mean(samples['B'+k,'reduction']) and y==st.median(samples['time_'+k,'ms']))
        if i==4:check(v['series']['top1']==[st.mean(samples['drop_'+k,'top1']) for k in v['keys']])
        if i==5:
            for k,w in v.items():check(w==samples['drop_'+k,'mad'])
        if i==6:
            for k,w in v['series'].items():check(w==[s['multi_D'+k]['top1']['families'][t]['mean'] for t in v['keys']])
        if i==7:
            for d,p in zip(v['keys'],v['series']['premium']):check(abs(p-min(1,max(0,(30-d)/30)))<1e-12)
        if i==8:
            for k,w in v.items():check(w[-1][0]==st.mean(samples['E'+k+'_prem30','rent']))
        if i==9:check(v[0][0]==s['active_local-1_location']['top1']['mean'])
        if i==10:check(v['components']==[s['time_'+k]['components']['mean'] for k in ('10','50','exhaustive')])
        if i==11:
            for k,w in zip(v['keys'],v['series']['lost']):check(abs(sum(samples[k,'recovered'])-w)<1e-8)
        if i in (12,13):
            for xy in v.values():
                for x,y,k in xy:check(homes[k]==[x,y])
        if i==14:check(v['series']['similarity']==[st.mean(samples['B'+k,'cosine']) for k in v['keys']])
    print(len(samples))
    save(O/'verification/display.json',dict(mean_median_denominators=len(samples),table_roundtrips=14,figure_source_checks=14,scope='Selected fields per display; not exhaustive visual proof'))
if __name__=='__main__':check_outputs()
