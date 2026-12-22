from .base import *
os.environ['MPLCONFIGDIR']=str((U/'cache').absolute())
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import shutil
folder=D/'figures'
folder.mkdir(exist_ok=True)
mpl.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.axisbelow':True,'axes.grid':True,'grid.alpha':.19,'pdf.fonttype':42})
colors=['#006CA6','#BD5000','#008463']
labels=['XGBoost','CatBoost','Random Forest']
records=read(D/'stage51_handoff/STAGE51_ERROR_PROPAGATION_INPUTS.json')['records']
def table(name,split='validation'):
    return [x for x in csvrows(D/(name+'.csv')) if x.get('split',split)==split]
def col(rows,k):return np.array([float(r[k]) for r in rows])
def subset(rows,m):return [r for r in rows if r['model']==m]
index={}
def draw(i,title,n=1,h=4,scope='Validation | n = 2,289'):
    global fig,ax,stem
    guard()
    stem='S5-%02d'%i
    index[stem]=title+' | '+scope
    fig,axs=plt.subplots(1,n,figsize=(10 if n>1 else 7,h),layout='constrained')
    fig.suptitle(title+'\n'+scope,fontsize=12,weight='bold')
    ax=np.atleast_1d(axs)[0]
    return np.atleast_1d(axs)
def save():
    for ext in ('png','pdf','svg'):fig.savefig(folder/(stem+'.'+ext),dpi=310)
    plt.close(fig)
test='Historical XGBoost test | n = 2,291'
val=[subset([r for r in records if r['split']=='validation'],m) for m in models]
hold=[r for r in records if r['split']=='test']
draw(1,'How observations entered the historical comparison',scope='Recorded monthly rents | counts are rows')
ax.axis('off')
for j,t in enumerate(['28,800 source rows','15,259 distinct rows after removing index and duplicates','15,248 valid rents after 11 exclusions and pooling rare locations','10,668 training rows: grouped tuning of three regressors','2,289 validation rows: selection by lowest MAE','2,291 test rows: selected XGBoost candidate only']):
    ax.text(.5,.93-j*.175,t,ha='center',va='center',color='#003D59',bbox=dict(fc='#E2F2FA',ec='none',pad=5))
    if j<5:ax.text(.5,.835-j*.175,'↓',ha='center',va='center')
save()
perf=table('MODEL_PERFORMANCE_RECONSTRUCTION')
for a,k in zip(draw(2,'Average loss and explained variation',3),['MAE','RMSE','R2']):
    bars=a.bar(['XGB','Cat','RF'],col(perf,k),color=colors)
    a.bar_label(bars,fmt='%.3f' if k=='R2' else '%.0f')
    a.set_ylim(0,1 if k=='R2' else col(perf,k).max()*1.18)
    a.set_title('R²' if k=='R2' else k+' (BDT)')
save()
for i,sets in [(3,val),(4,[hold]),(6,val)]:
    axes=draw(i,'Residual spread by prediction' if i==6 else 'Recorded and predicted monthly rent',len(sets),scope=test if i==4 else 'Validation | n = 2,289 per model')
    lim=max(max(r['predicted'],r['actual']) for s in sets for r in s)/1000*1.05
    for j,(a,s) in enumerate(zip(axes,sets)):
        x,y=col(s,'actual')/1000,col(s,'predicted')/1000
        if i==6:
            a.scatter(y,y-x,s=7,alpha=.28,color=colors[j])
            a.axhline(0,color='black',lw=.8)
            a.set(xlabel='Predicted (k BDT)',ylim=(-lim,lim),xlim=(0,lim))
        else:
            a.scatter(x,y,s=7,alpha=.28,color=colors[j])
            a.plot([0,lim],[0,lim],'k--',lw=.8)
            a.set(xlabel='Recorded (k BDT)',xlim=(0,lim),ylim=(0,lim),aspect='equal')
        a.set_title(labels[j])
    ax.set_ylabel('Prediction minus recorded (k BDT)' if i==6 else 'Predicted (k BDT)')
    save()
for i,k,lab in [(5,'residual','Signed error (BDT)'),(7,'ae','Absolute error (BDT)'),(8,'relative','Absolute error (% of recorded rent)'),(17,'premium','Premium (% of predicted rent)')]:
    draw(i,'Cumulative share by '+lab.split(' (')[0].lower())
    for j,s in enumerate(val):
        v=col(s,k)
        if i==8:v=abs(v)*100
        ax.step(np.sort(v),np.arange(1,len(v)+1)*100/len(v),where='post',color=colors[j],label=labels[j])
    if i==17:ax.axvline(30,color='black',ls=':',label='Zero utility cutoff')
    ax.set_xscale('symlog',linthresh=10 if i>=8 else 1000)
    ax.set(xlabel=lab+' | symmetric log scale',ylabel='At or below (%)')
    ax.legend()
    save()
seg=table('RENT_SEGMENT_PERFORMANCE')
for i in (9,20):
    draw(i,'Error by recorded rent' if i==9 else 'Share within 20% by recorded rent')
    for j,m in enumerate(models):
        z=subset(seg,m)
        ax.plot(range(8),col(z,'MAE' if i==9 else 'within20'),marker='o',label=labels[j],color=colors[j])
    if i==9:ax.set_yscale('log')
    else:ax.set_ylim(0,100)
    ax.set_xticks(range(8),[a+'\nn='+r['n'] for a,r in zip(['≤10','≤15','≤20','≤30','≤40','≤60','≤100','>100'],z)],fontsize=9)
    ax.set(xlabel='Successive band upper limits (thousand BDT)',ylabel='MAE (BDT, log scale)' if i==9 else 'Within tolerance (%)')
    ax.legend()
    save()
draw(10,'Cumulative advantage as expensive rents enter')
for j,(a,b) in enumerate([(0,1),(0,2),(1,2)]):
    x=col(val[a],'actual')
    pos=np.argsort(x)
    idx=np.where(np.r_[np.diff(x[pos])!=0,True])[0]
    ax.step(x[pos][idx]/1000,(col(val[b],'ae')-col(val[a],'ae'))[pos].cumsum()[idx]/1000,where='post',color=colors[j],label=labels[a]+' over '+labels[b])
ax.axhline(0,color='k',lw=.7)
ax.set(xlabel='Included rent ceiling (thousand BDT)',ylabel='Net absolute error saved (thousand BDT)')
ax.legend()
save()
draw(11,'Paired reduction in mean absolute error')
for j,(r,t) in enumerate(zip(table('PAIRED_MODEL_COMPARISON'),[t for t in table('BOOTSTRAP_INTERVALS') if t['metric']=='MAE_gain'])):
    ax.plot([float(t['lower']),float(t['upper'])],[j,j],lw=3,color=colors[j])
    ax.scatter(float(r['MAE']),j,color='black',zorder=5)
ax.axvline(0,ls=':',color='k')
ax.set_yticks(range(3),['XGB over Cat','XGB over RF','Cat over RF'])
ax.set_xlabel('BDT | conditional 95% group bootstrap intervals')
save()
draw(12,'Broad areas with at least 30 test observations',h=5,scope=test)
z=sorted([r for r in table('GEOGRAPHIC_ERROR_ANALYSIS','test') if r['dimension']=='broad_area' and int(r['n'])>=30],key=lambda r:float(r['MAE']))
ax.barh([r['level']+' ('+r['n']+')' for r in z],col(z,'MAE'),color=colors[0])
ax.set_xlabel('MAE (BDT)')
save()
draw(13,'Mean calibration by predicted rent decile')
for j,m in enumerate(models):
    z=subset(table('REGRESSION_CALIBRATION'),m)
    ax.plot(col(z,'predicted')/1000,col(z,'recorded')/1000,'o-',color=colors[j],label=labels[j])
ax.plot([0,85],[0,85],'k--',lw=.8)
ax.set(xlabel='Mean predicted (thousand BDT)',ylabel='Mean recorded (thousand BDT)')
ax.legend()
save()
draw(14,'Grouped feature importance | XGBoost',scope='Historical candidate | training n = 10,668')
z=subset(table('FEATURE_EXPLANATION_SUMMARY'),'xgboost')
ax.barh([r['feature'] for r in z],100*col(z,'fraction'),color=colors[0])
ax.set_xlabel('Share of summed normalized column importance (%)')
save()
for m in models[:2]:
    for target in ('log','raw'):
        p=L/'evidence/figures'/m/(target+'_target_learning_curve.png')
        dest=folder/('S5-15_'+m+'_'+target+'.png')
        shutil.copyfile(p,dest)
        check(sha(p)==sha(dest))
index['S5-15']='Archived learning curves | original PNGs, unchanged'
draw(16,'Accuracy at fixed monetary tolerances')
for j,m in enumerate(models):
    z=subset([r for r in table('PRACTICAL_ACCURACY_THRESHOLDS') if r['unit']=='BDT'],m)
    ax.plot(col(z,'threshold'),col(z,'pct'),'o-',color=colors[j],label=labels[j])
ax.set(xlabel='Absolute error ceiling (BDT)',ylabel='Within tolerance (%)',ylim=(0,100))
ax.legend()
save()
for a,k in zip(draw(18,'Median inventory characteristics',4,scope='Train n = 10,668 | synthetic n = 2,500'),['area_sqft','bedrooms','bathrooms',Y]):
    z=[r for r in table('FEATURE_DISTRIBUTION_COMPARISON') if r['feature']==k]
    a.bar(['Train','Synthetic'],col(z,'median'),color=['#54516B','#009788'])
    a.set_title('Monthly BDT' if k==Y else k)
save()
draw(19,'Candidate and training-only reference errors')
z=table('REFERENCE_BASELINE_COMPARISON')
ax.barh(labels+[r['reference'] for r in z],col(perf+z,'MAE'),color=colors+['#687687']*5)
ax.set_xlabel('MAE (BDT)')
save()
atomic(folder/'index.json',index)
sheet=Image.new('RGB',(1200,6*210),'white')
for j,p in enumerate(sorted(folder.glob('S*.png'))):
    with Image.open(p) as im:
        im.thumbnail((294,200))
        sheet.paste(im,(j%4*300,j//4*210))
sheet.save(folder/'contact.png')
