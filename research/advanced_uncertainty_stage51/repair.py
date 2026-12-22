"""Numerical amendment: CPython 3.12 float sum, no new scenarios."""
from .engine import *
from . import engine as e
def compensated(b,a,p,m,t=30,f=1,dest='orig'):
    _,pol=policy(m)
    wt=b.weights.copy()
    wt[-1]*=0 if pol=='none' else f
    l,u,s,v,r=wt/wt.sum()
    d=rounded((a-p)/p*100,2)
    fair=np.maximum(0,1-(abs(d) if pol=='sym' else np.maximum(0,d))/t)
    value=l*b.loc[dest]
    err=0
    for term in [u*np.maximum(0,1-a/b.M),s*b.space,v*b.amen,r*fair]:
        y=value+term
        err=err+np.where(value>=term,(value-y)+term,(term-y)+value)
        value=y
    return value+err,d,fair,r
def fix():
    e.scores=compensated
    init()
    check(files()==read(I))
    tasklist=read(U/'complete.json')['tasks']
    errors=read(V/'roundoff.json')['conflicts']
    plan=defaultdict(list)
    for k,mode,key,name,j,correct,old in errors:
        task=next(t for t in tasklist if t[0]==k and t[3]==mode and t[1]<=j<t[1]+t[2])
        plan['_'.join(map(str,task))].append((key,name,j-task[1],correct,old))
    root=U/'repair'
    for k,j,n,mode in tasklist:
        for opt,t,f,d,ms in config(k,j):
            if opt in ['T20','W1.5']:
                for ix in range(n):plan['_'.join(map(str,[k,j,n,mode]))].append((opt+'_8','tenant-08-17',ix))
    root.mkdir(exist_ok=True)
    lock=[sha(F),sha(V/'roundoff.json'),sha(Path(__file__)),sha(H/'engine.py')]
    for stem,items in plan.items():
        safe()
        file=stem+'.npz'
        seal=root/(stem+'.json')
        if seal.exists():
            check(read(seal)==[lock,sha(root/file)])
            continue
        k,j,n,mode=stem.rsplit('_',3)
        with np.load(U/'results'/file) as z:data=dict(z)
        def update(key,name,ix,expected=None,old=None):
            i=list(e.profiles).index(name)
            opt,m=key.split('_');m=int(m)
            t=int(opt[1:]) if opt.startswith('T') else 30
            f=float(opt[1:]) if opt.startswith('W') else 1
            d=opt if opt in ['equal','reverse','high','low'] else 'orig'
            A,P=data['A'][ix:ix+1],data['P'][ix:ix+1]
            orig=e.static[name]
            b=context(e.profiles[name],A[0],True) if mode=='dynamic' else orig
            ref=e.baseline[name][m] if opt=='base' else rank(orig,w.A[None],w.P[None],m,t,f,d)
            res=rank(b,A,P,m,t,f,d)
            out,sel=measure(name,b,A,P,m,ref,res,orig)
            if d!='orig':
                partner=data['base_'+str(m)+'_ids'][i,ix:ix+1,:sel.shape[1]]
                out.update({'dest_'+a:v for a,v in compare(partner,sel).items()})
            if expected is not None:check(sel[0].tolist()==expected)
            data[key+'_ids'][i,ix,:sel.shape[1]]=sel[0]
            for z,col in enumerate(data[key+'_names']):data[key][z,i,ix]=np.asarray(out[col]).item()
            if opt=='base':
                for dest in ['equal','reverse','high','low']:
                    other=dest+'_'+str(m)
                    if other in data and ix<data[other].shape[2]:update(other,name,ix)
        for x in items:update(*x)
        with (root/file).open('xb') as f:np.savez_compressed(f,**data)
        atomic(seal,[lock,sha(root/file)])
    atomic(U/'amended.json',dict(lock=lock,files=list(plan)))
if __name__=='__main__':fix()
