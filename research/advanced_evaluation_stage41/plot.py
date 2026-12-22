from .tables import *
os.environ['MPLCONFIGDIR']=str((U/'cache').resolve())
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.prop_cycle':plt.cycler(color=['#006294','#c04d00','#007458','#654487','#453d34','#587884','#a05470'])})
folder=U/'figures'
index=[]
def draw(i,title,y,x,series,note,mode='line'):
    name=f'S41-{i:02}'
    atomic(folder/(name+'.json'),dict(x=x,series=series))
    fig,a=plt.subplots(figsize=(6.3,3.8),layout='constrained')
    a.set_title(title,loc='left',fontweight='bold',pad=10)
    a.set_ylabel(y)
    for j,(label,values) in enumerate(series.items()):
        if mode=='bars':a.bar(x,values,label=label,bottom=[sum(col) for col in zip(*list(series.values())[:j])] if j else None)
        elif mode=='scatter':
            for l,b,d in zip(label.split(),x,values):
                a.scatter(b,d,s=35)
                a.annotate(l,(b,d),xytext=(3,4 if l not in ['M2','M4','M6','M8'] else -12),textcoords='offset points',fontsize=8)
            a.margins(.16)
        elif mode=='box':a.boxplot(values,tick_labels=x)
        else:a.plot(x,values,['o-','s--','^:','d-.','x-'][j],markevery=max(1,len(x)//14),label=label)
    a.grid(axis='y',alpha=.18)
    if len(series)>1:a.legend(loc='upper left',bbox_to_anchor=(1,1),frameon=False,fontsize=8)
    for ext in ['pdf','svg','png']:fig.savefig(folder/(name+'.'+ext),dpi=320)
    plt.close(fig)
    index.append(name+' | '+('Main' if i in [3,6,8,11,14] else 'Supplement')+' | '+title+'. '+note)
ms=list(methods)
pairs=['2-1','4-3','6-5','8-7']
ks=['K10','K50','K100','Direct']
def seq(field):return [val(m,field) for m in ms]
draw(3,'Retrieval and exhaustive Top-10 retention','Fraction retained',ks,{'Symmetric':seq('retain10')[:8:2],'Premium':seq('retain10')[1:8:2]},'60 profiles per point; same-policy reference. Direct is exhaustive by definition.')
draw(4,'Structural similarity versus first-choice regret','Mean same-policy regret',seq('cos')[:8],{' '.join(ms[:8]):seq('regret')[:8]},'Horizontal axis: mean Top-10 cosine. M7/M8 nearly coincide.','scatter')
r=list(range(10000,32001,100))
b=[max(0,1-i/25000) for i in r]
sym=[max(0,1-abs(i-20000)/6000) for i in r]
prem=[max(0,1-max(0,i-20000)/6000) for i in r]
draw(6,'Asking rent (BDT/month) and utility','Score',r,{'Budget':b,'Symmetric':sym,'Premium':prem,'Total: symmetric':[.6+.2*(a+j) for a,j in zip(b,sym)],'Total: premium':[.6+.2*(a+j) for a,j in zip(b,prem)]},'Illustration: estimate 20,000; maximum 25,000; other three components one; equal weights. Above maximum is algebra only.')
draw(7,'Price cuts and falling utility','Fraction of feasible pairs',[.5,1,2,5,10],{label:[val('price-'+str(i),f)/val('price-'+str(i),'n') for i in [.5,1,2,5,10]] for label,f in [('Symmetric','sym'),('Premium','premium')]},'Horizontal axis: percentage decrease. 28,545 pairs per condition.')
draw(8,'Premium minus symmetric asking rent','Mean difference (BDT/month)',ks,{'First choice':[val(k,'first_rent') for k in pairs],'Top 10':[val(k,'rent') for k in pairs]},'Paired means, 60 scenarios. K10 cannot alter full membership.')
by=read(U/'paired.json')
draw(9,'Distribution of Top-10 rent changes','Difference (BDT/month)',ks,{'changes':[[r['rent'] for r in by[k].values()] for k in pairs]},'Premium minus symmetric. Boxes show quartiles and median, whiskers to 1.5 IQR.','box')
draw(10,'Top-10 rent and weighted commute','Modeled minutes',seq('rent')[1:],{' '.join(ms[1:]):seq('minutes')[1:]},'Horizontal: mean monthly rent in BDT. M1 coincides with M2. ORS modeled driving, 60 profiles.','scatter')
draw(11,'Destination priorities and first choice','Fraction changed',ms,{j:[val(m+'_'+j,'top1') for m in ms] for j in ['equal','reverse','high','low']},'40 multiple-destination scenarios. High and low change only the soft criterion.')
draw(12,'Prices above the model benchmark','Fraction above estimate',ms,{'incidence':seq('above')},'600 placements per method. Does not measure market fairness.','bars')
draw(13,'Clipping threshold (%) and first choice','Fraction changed',[10,20,30,40,50],{m:[val(m+'_threshold'+str(t),'top1') for t in range(10,51,10)] for m in ['M1','M2','M7','M8']},'Each method compared with its own 30 percent rule.')
draw(14,'Warm kernel decomposition','Mean milliseconds',ms,{f:seq(f+'_ms') for f in ['features','cosine','selection','score','sort','output']},'Five repetitions per profile. Input checks and independent diagnostics excluded.','bars')
draw(15,'M8 minus M7: family sensitivity','Mean monthly difference (BDT)',['Family','Hospital','Strict'],{'Within family':[a['mean'] for a in s['8-7']['rent']['family'].values()],'Omit family':list(s['8-7']['rent']['omit'].values())},'Twenty scenarios per family; descriptive only.')
case=read(U/'cases.json')['tenant-03-01']
draw(16,'First-choice contributions | tenant-03-01','Weighted utility',['M1','M7','M8'],{f:[case[m][0]['contributions'][j] for m in ['M1','M7','M8']] for j,f in enumerate(['Location','Budget','Space','Amenities','Agreement'])},'Input-selected example. Different objectives; totals do not establish superiority.','bars')
log=next(read(p) for p in (U/'logs').glob('*.json') if read(p)['module']=='engine' and not read(p)['args'])
draw(18,'Primary worker tree over elapsed seconds','Sampled MiB',[p['seconds'] for p in log['samples']],{'Working set':[p['total']/2**20 for p in log['samples']],'Private commit':[p['private']/2**20 for p in log['samples']]},'Nominal 200 ms cadence; working sets may double-count shared pages.')
sheet=Image.new('RGB',(1040,7*312),'white')
for j,p in enumerate(sorted(folder.glob('S41*.png'))):
    im=Image.open(p)
    im.thumbnail((516,310))
    sheet.paste(im,(j%2*520,j//2*312))
sheet.save(folder/'contact.png')
(V/'FIGURE_AND_TABLE_INDEX.md').write_text('# Publication displays\n\n'+'\n\n'.join(index)+'\n\nS41-01 and 02 are consolidated into method and endpoint tables; 05 into 06; 17 into 04, 10 and diagnostics.json to avoid implying two dimensions determine dominance.\n\n'+'\n\n'.join(p.read_text().splitlines()[0]+' ('+p.stem+')' for p in sorted((U/'tables').glob('*.md'))))
