from .base import *
import tempfile
def files():
    return sorted(p for d in (U,V,H) for p in d.rglob('*') if p.is_file() and not {'__pycache__','cache'}.intersection(p.parts) and p.suffix in {'.md','.py','.txt','.csv','.json','.png','.svg','.tex','.pdf'})
def main():
    check(inventory()==read(U/'before.json'))
    check(sha(F)==read(U/'freeze.json'))
    state=git()
    check(state[0]=='## main...origin/main' and all(any(x.startswith('?? '+d.as_posix()+'/') for d in (U,V,H)) for x in state[1:]))
    logs=[read(p) for p in sorted((U/'logs').glob('*.json'))]
    samples=[t for r in logs for t in r['samples']]
    resource=dict(nominal_interval_seconds=.2,tree_peak=max(t['total'] for t in samples),private_peak=max(t['private'] for t in samples),
        worker_peak=max(max(t['rss'].values(),default=0) for t in samples),available_min=min(t['available'] for t in samples),
        monitored_seconds=sum(r['seconds'] for r in logs),primary_seconds=logs[3]['seconds'],samples=len(samples),
        caveats='Sampled Windows working sets include shared pages. Per PID records in logs. Worker peak here is largest individual sample. No unique physical peak or cold service measurement. Sum excludes report generation, plotting and packaging.',
        runs=[{k:v for k,v in a.items() if k!='samples'} for a in logs])
    save(V/'RESOURCE_MONITORING_REPORT.json',resource)
    check(len(list((U/'primary').glob('*.json')))==60)
    check(read(U/'auxiliary_checks.json')['counts']['reranked']==65400)
    check(sum(t['failed'] for t in read(V/'REGRESSION_TEST_REPORT.json'))==0)
    for p in (U/'primary').glob('*.json'):
        x=read(p)
        check(x['lock']==[sha(F),sha(H/'engine.py'),sha(H/'base.py'),p.stem,False])
        check(x['digest']==hashlib.sha256(json.dumps(x['science'],separators=(',',':')).encode()).hexdigest())
    save(V/'FINAL_INTEGRITY_REPORT.json',dict(technical='PASS within exploratory scope',protected=len(inventory()),initial='clean main',final='new Stage 4.1 directories only',protocol_sha256=sha(F),heldout=0,requests=0,approval=False,
        primary=540,auxiliary=65400,verification=['INDEPENDENT_VERIFICATION.json','auxiliary_checks.json','display_checks.json'],limitations='Scientific recovery tested on two profiles, not interrupted timing replay. No user, unseen-profile or market inference.'))
    hashes={p.as_posix():sha(p) for p in files()}
    inv=V/'file_inventory_sha256.json'
    atomic(inv,hashes)
    hashes[inv.as_posix()]=sha(inv)
    archive=V/'DhakaNest_Stage41_Integrated_Research_Evidence.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in hashes:z.write(p,p)
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory(dir=V) as folder:
        check(sorted(z.namelist())==sorted(hashes))
        z.extractall(folder)
        for p,h in hashes.items():check(sha(Path(folder)/p)==h,p)
    receipt=dict(sha256=sha(archive),members=len(hashes),bytes=archive.stat().st_size,verified=True)
    save(V/'receipt.json',receipt)
    print(receipt,resource['tree_peak'],resource['monitored_seconds'],resource['available_min'],len(files())+1)
if __name__=='__main__':main()
