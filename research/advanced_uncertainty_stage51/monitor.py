from .base import *
from research.advanced_evaluation_stage41.monitor import sample
def run(module,*args):
    start=time.monotonic()
    p=U/'logs'/str(time.time_ns())
    p.parent.mkdir(exist_ok=True,parents=True)
    samples=[]
    with p.with_suffix('.txt').open('x') as f:
        worker=subprocess.Popen([sys.executable,'-B','-u','-m','research.advanced_uncertainty_stage51.'+module,*args],stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        while worker.poll()==None:
            row=sample(worker.pid)
            samples.append(dict(seconds=time.monotonic()-start,**row))
            if not (U/'STOP').exists() and (row['total']>=2**30 or row['available']<=384*2**20):atomic(U/'STOP',row)
            time.sleep(.2)
    atomic(p.with_suffix('.json'),dict(module=module,args=args,parent=os.getpid(),pid=worker.pid,seconds=time.monotonic()-start,code=worker.returncode,samples=samples))
    print(p.with_suffix('.txt').read_text(encoding='utf8',errors='replace')[-850:])
    return worker.returncode
if __name__=='__main__':sys.exit(run(*sys.argv[1:]))
