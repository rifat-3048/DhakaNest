from .common import *
os.environ['MPLCONFIGDIR']=str((O/'plotcache').resolve())
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
import numpy as np
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.prop_cycle':plt.cycler(color=['#006498','#bd5000','#00775c','#764475'])})
folder=O/'publication'
folder.mkdir(exist_ok=True)
index=[]
stats=read(O/'statistics.json')
audit=read(O/'audit.json')
def val(k,v,t='mean'):return stats[k][v][t]
def fig():return plt.subplots(figsize=(6.8,4),layout='constrained')[1]
def finish(a,title,y,data,note):
    i=len(index)+1
    name=f'S4-{i:02}'
    a.set_title(title,loc='left',weight='bold',pad=13)
    a.set_ylabel(y)
    if a.get_legend_handles_labels()[1] and not a.get_legend():a.legend(fontsize=8,frameon=False)
    index.append(f'{name} | {"Main" if i in (1,6,8,13) else "Supplement"} | {title}. {note}')
    save(folder/(name+'.json'),data)
    for ext in ['pdf','svg','png']:a.figure.savefig(folder/(name+'.'+ext),dpi=320)
    plt.close(a.figure)
ks=['10','20','30','50','100','all']
def lines(keys,x,metrics,title,y,note):
    a=fig()
    data={}
    for j,(label,fn) in enumerate(metrics.items()):
        vals=[fn(k) for k in keys]
        data[label]=vals
        a.plot(x,vals,['o-','s--','^:','d-.'][j],markevery=10 if len(x)>100 else 1,label={'top1':'First choice changed','overlap5':'Top-5 loss','overlap10':'Top-10 loss'}.get(label,label) if len(metrics)>1 else None)
    a.grid(axis='y',alpha=.23)
    finish(a,title,y,dict(x=x,series=data,keys=keys),note)
for metric,title,label in [('retention','Shortlist size and exhaustive Top-10 retention','Mean fraction retained'),('loss','Shortlist size and objective loss','Mean score difference')]:
    lines(ks,ks,{metric:lambda k:val('B'+k,metric)},title,label,'K on categorical axis; 60 profiles. Reference: exhaustive WSM, not relevance.')
a=fig()
data={}
for j,k in enumerate(ks):
    x,y=val('B'+k,'reduction'),val('time_'+k,'ms','median')
    data[k]=[x,y]
    a.scatter(x,y,marker=['o','s','^','D','x','+'][j],label='K = '+k)
a.set_xlabel('Mean candidate reduction (%)')
finish(a,'Reduction and matched ranking cost','Median wall time (ms)',data,'Warm prepared inputs; 600 measurements per setting. Overlapping marks indicate similar costs.')
crit=['location','budget','space','amenities','rent_fairness']
labels=['Location','Budget','Space','Amenities','Agreement']
lines(crit,labels,{v:lambda k,v=v:val('drop_'+k,v) if v=='top1' else 1-val('drop_'+k,v) for v in ['top1','overlap5','overlap10']},'Removing one criterion at a time','First change or membership loss (fraction)','Series overlap5/10 show one minus overlap. Fixed K10; 60 scenarios.')
a=fig()
data={k:[] for k in crit}
for name in read(P)['profiles']:
    z=read(O/'profiles'/(name+'.json'))
    for k in crit:data[k].append(z['rows']['drop_'+k]['mad'])
a.boxplot(list(data.values()),tick_labels=labels)
finish(a,'Displacement on the same ten homes','Mean absolute shift (positions)',data,'Median, quartiles, 1.5 IQR whiskers and outliers across profiles.')
families=sorted(stats['Dequal']['top1']['families'])
lines(families,[f.replace('_',' ') for f in families],{k:lambda f,k=k:stats['multi_D'+k]['top1']['families'][f]['mean'] for k in ['equal','reverse','high','low']},'First-choice changes in multi-anchor scenarios','Fraction changed','Only soft priorities change; first input resolves tied extrema.')
curve=list(range(-60,61))
lines(curve,curve,{'symmetric':lambda d:max(0,1-abs(d)/30),'premium':lambda d:max(0,1-max(0,d)/30)},'Agreement as a function of signed deviation (%)','Component score','Algebraic response at 30%; no empirical valuation implied.')
a=fig()
data={}
for k in ['10','50','all']:
    pts=[[val('E'+k+'_'+v,m) for m in ['rent','utilization']] for v in ['sym30','half_sym','removed','half_prem','prem30']]
    data[k]=pts
    a.plot(*zip(*pts),'o-',label='K = '+k)
a.set_xlabel('Mean asking rent (BDT/month)')
finish(a,'Price outcomes across rent policies','Mean rent / maximum budget',data,'Symmetric, half symmetric, removed, half premium, premium. K10 points coincide by design.')
a=fig()
v=[[val('active_local'+s+'_'+c,'top1') if 'active_local'+s+'_'+c in stats else None for c in crit] for s in ['-1','1']]
im=a.imshow(np.array(v,dtype=float),cmap='Blues',vmin=0,vmax=1)
for i,row in enumerate(v):
    for j,r in enumerate(row):a.text(j,i,'NA' if r==None else f'{r:.2f}',ha='center',color='white' if r and r>.55 else 'black')
a.set_xticks(range(5),labels)
a.set_yticks([0,1],['Decrease','Increase'])
finish(a,'One-level priority changes','',v,'First-choice reversal fraction among active changes only. NA: none applicable.')
a=fig()
data={}
bottom=np.zeros(3)
for part in ['features','cosine_and_all_neighbors','stable_selection','components','sort','explanation','serialize']:
    v=[stats['time_'+k].get(part,{'mean':0})['mean'] for k in ['10','50','exhaustive']]
    data[part]=v
    a.bar(['K10','K50','Exhaustive'],v,bottom=bottom,color=['#005883','#c35200','#008567','#744386','#d6a122','#72bed5','#484848'][len(data)-1],label=part.replace('_',' '),width=.45)
    bottom+=v
a.set_xlim(-.5,4)
finish(a,'Matched kernel components','Mean wall time (ms)',data,'Prepared inputs. Cosine includes library selection; stable selection is secondary sorting.')
keys=sorted(k for k in stats if k.startswith('destination') and '+' not in k)
lines(keys,[k[-2:] for k in keys],{'lost':lambda k:60*val(k,'recovered'),'restored':lambda k:60*val(k,'recovered')},'Feasibility loss and recovery by destination','Profile-home decisions','Coincident series; D03 naturally missing, others simulated. Not independent trips.')
homes=read(S/'properties.json')
anchors=read(S/'destinations.json')
case=audit['scenarios']['multiple']
b=read(O/'timing'/(case+'.json'))
p=next(p for p in read(S/'tenant_profiles.json') if p['id']==case)
for detail in [False,True]:
    a=fig()
    data={}
    def points(label,items,color,size,marker):
        xy=[[h['longitude'],h['latitude'],h['id']] for h in items]
        data[label]=xy
        if xy:a.scatter([r[0] for r in xy],[r[1] for r in xy],s=size,color=color,label=label,marker=marker,alpha=.8)
    points('Inventory',homes,'#8395ac',10,'.')
    if detail:
        for state,color in [('COMMUTE_VIOLATION','#bd5000'),('REVIEW_REQUIRED','#70488a'),('COMMUTE_FEASIBLE','#00775c')]:
            points(state.split('_')[-1].title(),[h for h in homes if b['audit']['states'].get(h['id'])==state],color,9,'.')
        for k,marker,color in [('WSM_ALL_V4','+','#222222'),('HYBRID_V4','x','#006498')]:
            points(k.split('_')[0],[h for h in homes if h['id'] in b['original'][k]['ids']],color,45,marker)
        points('First',[h for h in homes if h['id']==b['original']['HYBRID_V4']['ids'][0]],'#c22740',90,'*')
    points('Anchors',p['request']['important_destinations'] if detail else anchors,'#111111',17,'^')
    a.ticklabel_format(useOffset=False)
    a.set_aspect(1.09)
    a.set_xlabel('Longitude (degrees east)')
    a.set_xlim(90.35,90.51)
    a.set_xticks([90.36,90.40,90.44,90.48])
    a.legend(loc='upper left',bbox_to_anchor=(1,1),fontsize=8)
    finish(a,case+' | Eligibility and Top 10' if detail else 'Dhaka | Synthetic inventory and anchors','Latitude (degrees north)',data,'Synthetic points and area anchors only; no paths or street boundaries.')
lines(ks,ks,{'similarity':lambda k:val('B'+k,'cosine'),'utility retained':lambda k:1-val('B'+k,'relative'),'time / slowest':lambda k:val('time_'+k,'ms','median')/max(val('time_'+s,'ms','median') for s in ks)},'Shortlist trade-offs by K','Dimensionless ratio','Numerical time normalized by slowest median. Higher time is more expensive.')
(folder/'captions.md').write_text('\n\n'.join(index),encoding='utf8')
sheet=Image.new('RGB',(1060,7*315),'white')
for j,path in enumerate(sorted(folder.glob('S4*.png'))):
    pic=Image.open(path)
    pic.thumbnail((525,310))
    sheet.paste(pic,(j%2*530,j//2*315))
sheet.save(folder/'contact.png')
