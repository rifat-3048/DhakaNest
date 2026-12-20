from .common import *
import tempfile,zipfile
def files(folder):
    return [p for p in folder.rglob('*') if p.is_file() and not set(p.parts)&{'__pycache__','plotcache','figures'} and p.suffix in {'.py','.md','.tex','.json','.csv','.pdf','.png','.svg','.seal'}]
def main():
    previous=read(O/'protected.json')
    after=protected()
    check(after==previous,str([k for k in previous if after.get(k)!=previous[k]][:6]))
    print('Verified',len(after),flush=True)
    tests=[read(p) for p in sorted((O/'verification').glob('tests*'))]
    result=dict(verdict='PARTIAL',profiles=60,held_out=0,new_routes=0,models_changed=0,protected=len(after),
        protocol_sha256=sha(P),historical='all targeted files match',ranking_records=11280,unique_design_slots_per_profile=176,
        counting='188 records per profile including 12 C comparisons reusing B orders. Slots include equal reference controls and inactive changes; not distinct outputs. 13 timed methods x 600 measured plus shared preparation.',
        local_active=540,global_trials=6000,worker_seconds=[344.92,38.48],peak_bytes=399777792,
        tests=[{k:t[k] for k in ('modules','n','failed','skipped')} for t in tests],
        limits=['Process high water, not aggregate process tree; combined sklearn cosine and internal selection.','Mask restoration verified by input identity rather than fresh rank calls.','Independent checks cover main outcomes and selected figure fields, not every auxiliary field.','Guarded resume implemented; no full interruption drill.','No relevance or population claims.'])
    save(O/'stage4_final_report.json',result)
    save(D/'FINAL_INTEGRITY_REPORT.json',result)
    save(O/'checksums.json',{p.relative_to(O).as_posix():sha(p) for p in files(O)})
    allfiles=files(C)+files(D)+files(O)
    hashes={p.as_posix():sha(p) for p in allfiles}
    inventory=D/'file_inventory_sha256.json'
    save(inventory,hashes)
    hashes[inventory.as_posix()]=sha(inventory)
    archive=D/'DhakaNest_Stage4_Research_Evidence.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name in sorted(hashes):z.write(name,name)
    with tempfile.TemporaryDirectory(dir=D) as tmp,zipfile.ZipFile(archive) as z:
        check(sorted(z.namelist())==sorted(hashes))
        z.extractall(tmp)
        for name,h in hashes.items():check(sha(Path(tmp)/name)==h,name)
    manifest=dict(sha256=sha(archive),members=len(hashes),bytes=archive.stat().st_size,verified_extraction=True,
                  total_output_bytes_before_receipt=sum(p.stat().st_size for d in [O,D,C] for p in d.rglob('*') if p.is_file()))
    save(D/'archive_receipt.json',manifest)
    print(manifest)
if __name__=='__main__':main()
