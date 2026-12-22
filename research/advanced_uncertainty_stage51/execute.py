from .engine import *
from . import engine as e
def chunks(k,n):
    j=0
    while j<n:
        count=min(n-j,1 if k.startswith('K') else 10 if k in ['test','uniform20'] and j<30 else 50)
        for mode in (['dynamic'] if len(k)>2 else ['fixed','dynamic']) if k.startswith('K') else ['original']:
            yield k,j,count,mode
        j+=count
def pack(task):
    k,j,n,mode=task
    store,A,P=block(*task)
    data=dict(A=A,P=P)
    for key,L in store.items():
        names=sorted(set().union(*(r for r,s in L)))
        vals=np.empty((len(names),len(L),n))
        ids=np.full((len(L),n,10),-1,np.int16)
        for i,(r,s) in enumerate(L):
            ids[i,:,:s.shape[1]]=s
            for a,col in enumerate(names):vals[a,i]=r.get(col,np.nan)
        data[key]=vals
        data[key+'_names']=np.array(names)
        data[key+'_ids']=ids
    return data
def run():
    init()
    check(files()==read(I))
    tasks=[t for k,n in w.schedule() for t in chunks(k,n)]
    drill=[tasks[0],next(t for t in tasks if t[0]=='mean10'),next(t for t in tasks if t[0]=='K3' and t[3]=='dynamic')]
    lock=[sha(F)]+[sha(H/(p+'.py')) for p in ['base','engine','worlds','execute']]
    def execute(task,folder):
        safe()
        path=U/folder/('_'.join(map(str,task))+'.npz')
        path.parent.mkdir(exist_ok=True)
        seal=path.with_suffix('.json')
        if not seal.exists():
            data=pack(task)
            tmp=path.with_suffix('.'+str(time.time_ns())+'.part')
            with tmp.open('xb') as f:np.savez_compressed(f,**data)
            check(not path.exists())
            tmp.rename(path)
            atomic(seal,[lock,sha(path)])
        check(read(seal)==[lock,sha(path)])
        return path
    if 'interrupt' in sys.argv:
        for t in drill[:2]:execute(t,'drill')
        sys.exit(73)
    if not (V/'INTERRUPTION_RECOVERY_REPORT.json').exists():
        check(len(list((U/'drill').glob('*.json')))==2)
        for t in drill:
            a=execute(t,'drill')
            b=execute(t,'results')
            check(sha(a)==sha(b))
        atomic(V/'INTERRUPTION_RECOVERY_REPORT.json',dict(exit=73,identical=drill,lock=lock,benchmark='A0 1.859s, mean10 50 worlds .531s, test 10 2.547s, K3 dynamic 1.406s; projected several minutes, <1GiB disk'))
    start=time.time()
    for i,t in enumerate(tasks):
        execute(t,'results')
        if i%10==0:print(i,len(tasks),t,time.time()-start)
    atomic(U/'complete.json',dict(tasks=tasks,lock=lock))
if __name__=='__main__':
    with offline():run()
