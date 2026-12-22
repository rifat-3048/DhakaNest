"""Sample Windows process tree including the venv launcher."""
from .base import *
import ctypes as c
from ctypes import wintypes as w
k=c.windll.kernel32
class Entry(c.Structure):
    _fields_=[('size',w.DWORD),('usage',w.DWORD),('pid',w.DWORD),('heap',c.c_size_t),('mod',w.DWORD),('threads',w.DWORD),('parent',w.DWORD),('priority',w.LONG),('flags',w.DWORD),('exe',w.WCHAR*260)]
def sample(pid):
    k.CreateToolhelp32Snapshot.restype=w.HANDLE
    k.OpenProcess.restype=w.HANDLE
    snap=w.HANDLE(k.CreateToolhelp32Snapshot(2,0))
    row=Entry()
    row.size=c.sizeof(row)
    ok=k.Process32FirstW(snap,c.byref(row))
    check(ok)
    parents={}
    while ok:
        parents[row.pid]=row.parent
        ok=k.Process32NextW(snap,c.byref(row))
    k.CloseHandle(snap)
    ids={os.getpid(),pid}
    while True:
        children={i for i,v in parents.items() if v in ids}
        if children<=ids:break
        ids.update(children)
    rss={}
    private=0
    for i in ids:
        handle=w.HANDLE(k.OpenProcess(0x410,False,i))
        if not handle:continue
        buf=(c.c_size_t*10)()
        if c.windll.psapi.GetProcessMemoryInfo(handle,c.byref(buf),c.sizeof(buf)):
            rss[i]=buf[2]
            private+=buf[9]
        k.CloseHandle(handle)
    return dict(rss=rss,total=sum(rss.values()),private=private,available=memory()['available_bytes'])
def run(module='engine',args=()):
    start=time.monotonic()
    log=U/'logs'/str(time.time_ns())
    log.parent.mkdir(exist_ok=True)
    points=[]
    with log.with_suffix('.txt').open('x') as stream:
        proc=subprocess.Popen([sys.executable,'-B','-u','-m','research.advanced_evaluation_stage41.'+module,*args],stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        while proc.poll() is None:
            m=sample(proc.pid)
            points.append(dict(seconds=time.monotonic()-start,**m))
            if m['total']>=1024**3 or m['available']<=384*2**20:
                if not (U/'STOP').exists():atomic(U/'STOP',m)
            time.sleep(.2)
    info=dict(module=module,args=args,code=proc.returncode,parent=os.getpid(),launcher=proc.pid,seconds=time.monotonic()-start,peak=max(p['total'] for p in points),samples=points)
    atomic(log.with_suffix('.json'),info)
    print(info['seconds'],info['peak'],log.with_suffix('.txt').read_text()[-700:])
    return proc.returncode
if __name__=='__main__':sys.exit(run(*([sys.argv[1],sys.argv[2:]] if len(sys.argv)>1 else [])))
