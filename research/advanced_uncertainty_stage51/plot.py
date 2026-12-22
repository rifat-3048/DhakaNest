from .base import *
os.environ['MPLCONFIGDIR']=str((U/'cache').resolve())
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
out=V/'figures'
out.mkdir(exist_ok=True)
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18,'axes.axisbelow':True,'pdf.fonttype':42})
palette=['#006CA6','#BC5500','#008267','#703D90']
index={}
def csvdata(k):return readcsv(V/(k+'.csv'))
res=csvdata('verified/results')
def get(k,m=8,opt='base',mode='original'):
    return next(x for x in res if (x['k'],x['m'],x['opt'],x['mode'])==(k,str(m),opt,mode))
def start(n,title,y,scope='60 development profiles'):
    global fig,ax,key
    key='S51-%02d'%n
    index[key]=title+' | '+scope
    fig,ax=plt.subplots(figsize=(7.1,4),layout='constrained')
    ax.set_title(title+'\n'+scope,fontsize=11)
    ax.set_ylabel(y)
def save(x,labels=None):
    ax.set_xlabel(x)
    if labels:ax.set_xticks(range(len(labels)),labels,rotation=20,ha='right')
    if ax.get_legend_handles_labels()[0]:ax.legend(fontsize=8,ncol=2)
    for ext in ['pdf','svg','png']:fig.savefig(out/(key+'.'+ext),dpi=310)
    plt.close(fig)
def series(n,title,ys,keys,x,scope='60 development profiles',mode='original',opt='base',labels=None):
    start(n,title,ys,scope)
    for j,m in enumerate([1,7,8,9]):
        v=[float(get(k,m,opt,mode)['dest_change' if n==17 else 'keep10' if n==3 else 'change'])*100 for k in keys]
        ax.plot(range(len(v)) if labels else [int(k[1:]) for k in keys],v,'o-',label='M'+str(m),color=palette[j],ms=4)
    ax.set_ylim(-2,102)
    save(x,labels)
keys=sorted([x['k'] for x in res if x['m']=='8' and x['opt']=='base' and x['k'].startswith('A')],key=lambda k:int(k[1:]))
series(2,'Systematic prediction bias','First choice changed (%)',keys,'Prediction change (%)')
series(3,'Top-10 membership under systematic error','Top-10 retained (%)',keys,'Prediction change (%)')
for n,title,ks,labs,scope in [(5,'Historical XGBoost error transfer',['test','decile','band','geo','center'],['Global','Decile','Price band','Broad area','Centered'],'60 profiles | test shocks, 200 global / 100 other worlds'),(6,'Matched historical validation shocks',['xgb','cat','rf'],['XGBoost','CatBoost','RF'],'60 profiles | 100 paired worlds, not replacement models'),(7,'Shared broad-area prediction shocks',['area'+str(v) for v in [0,25,50,75,100]],['0','.25','.50','.75','1'],'60 profiles | 100 worlds, log SD 0.20'),(17,'Effect of reversing destination priorities',['A0','A-20','A20','uniform20','test'],['Original','-20%','+20%','Uniform','Historical'],'40 multi-destination profiles | matched worlds')]:
    series(n,title,'First choice changed (%)',ks,'Shared variance fraction' if n==7 else 'Scenario',scope,opt='reverse' if n==17 else 'base',labels=labs)
start(8,'Rent utility at fixed asking rent','Continuous utility','Analytical curves | 30% clip')
x=np.linspace(.5,1.8,1001)
for j,(f,label) in enumerate([(abs(1/x-1),'Symmetric'),(np.maximum(0,1/x-1),'Premium only')]):
    ax.plot(x,np.maximum(0,1-f/.3),label=label,color=palette[j+1],ls=['-','--'][j])
for z in [1/1.3,1,1/.7]:ax.axvline(z,color='grey',ls=':')
save('Prediction / asking rent')
b=csvdata('bounds_v2')
for n in [9,10]:
    start(n,'Winner margins' if n==9 else 'First choices certified under independent shocks','Cumulative share (%)' if n==9 else 'Certified (%)')
    for j,m in enumerate([1,7,8,9]):
        a=[r for r in b if r['m']==str(m) and r['t']=='30']
        if n==9:ax.step(sorted(float(v['gap']) for v in a),np.arange(1,61)*100/60,label='M'+str(m),color=palette[j])
        else:
            x=[1,2,5,10,15,20,30]
            ax.plot(x,[sum(int(v['cert'+str(z)]) for v in a)*100/60 for z in x],'o-',label='M'+str(m),color=palette[j])
    save('First minus second score' if n==9 else 'Maximum absolute relative error (%)')
for n,opts in [(11,['T'+str(v) for v in [10,15,20,25,30,35,40,50]]),(12,['W'+str(v) for v in [0,.25,.5,.75,1,1.25,1.5,2]])]:
    start(n,'M8 policy sensitivity','First choice changed (%)','60 profiles | own baseline, 30 random worlds per stochastic series')
    for j,k in enumerate(['A-20','A20','uniform20','test']):
        ax.plot([float(o[1:]) for o in opts],[float(get(k,8,o)['change'])*100 for o in opts],'o-',color=palette[j],label=['-20%','+20%','Uniform ±20%','Historical test'][j])
    save('Clip (%)' if n==11 else 'Rent priority multiplier')
start(13,'Price generation versus archived historical ratios','Cumulative share (%)','2,500 synthetic listings | 2,291 historical XGBoost test rows')
for j,v in enumerate([[p['asking_rent_bdt']/p['rent_assessment']['predicted_rent_bdt'] for p in read(S/'properties.json')],[p['ratio'] for p in read(HAND/'STAGE51_ERROR_PROPAGATION_INPUTS.json')['records'] if p['split']=='test']]):
    ax.step(sorted(v),np.arange(1,len(v)+1)*100/len(v),color=palette[j],label=['Synthetic','Test'][j])
save('Asking / predicted rent')
ks=['K'+str(v) for v in range(1,9)]
start(15,'M8 eligibility and price generation','Top-10 retained (%)','60 profiles | 20 price worlds per scenario, K8 deterministic')
for j,mode in enumerate(['fixed','dynamic']):
    ax.bar(np.arange(8)+j*.36-.18,[100*float(get(k,8,mode=mode)['keep10']) for k in ks],width=.36,label=mode,color=palette[j])
save('Price mechanism',ks)
start(16,'Affordability and access across dynamic prices','Mean commute (min)','60 profiles | dots = scenario means K1–K8')
for j,m in enumerate([1,7,8,9]):
    a=[get(k,m,mode='dynamic') for k in ks]
    ax.scatter([float(r['rent']) for r in a],[float(r['minutes']) for r in a],color=palette[j],label='M'+str(m))
save('Mean recommended monthly rent (BDT)')
start(18,'Retrieval depth and uncertainty','Share (%)','60 profiles | 200 test-shock worlds')
for j,c in enumerate(['change','keep5','keep10']):
    ax.bar(np.arange(9)+(j-1)*.26,[float(get('test',m)[c])*100 for m in range(1,10)],width=.26,color=palette[j],label=['First changed','Top-5 retained','Top-10 retained'][j])
save('Architecture',['M'+str(m) for m in range(1,10)])
start(21,'Premium versus symmetric exhaustive ranking','M8 minus M7 (BDT)','60 profiles | original and dynamic alternative prices')
ax.bar(range(9),[float(get(k,8,mode=v)['rent'])-float(get(k,7,mode=v)['rent']) for k,v in [('A0','original')]+[(k,'dynamic') for k in ks]],color=palette[2])
ax.axhline(0,c='k',lw=.8)
save('Price mechanism',['Original']+ks)
if (out/'index.json').exists():check(read(out/'index.json')==index)
else:atomic(out/'index.json',index)
sheet=Image.new('RGB',(1200,((len(index)+2)//3)*230),'white')
for i,p in enumerate(sorted(out.glob('S*.png'))):
    with Image.open(p) as im:
        im.thumbnail((396,226))
        sheet.paste(im,(400*(i%3),230*(i//3)))
sheet.save(out/'contact.png')
