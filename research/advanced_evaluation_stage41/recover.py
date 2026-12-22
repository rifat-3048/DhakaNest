from .monitor import run
from .base import *
if __name__=='__main__':
    initial=next((U/'resumed').glob('*.json'))
    before=sha(initial)
    check(run('engine',['resumed'])==0)
    check(sha(initial)==before)
    check(run('engine',['continuous'])==0)
    first,second=[{p.name:read(p)['digest'] for p in (U/d).glob('*.json')} for d in ['resumed','continuous']]
    check(first==second and len(first)==2)
    save(V/'INTERRUPTION_RECOVERY_REPORT.json',dict(scope='two profiles; all nine methods, perturbations and counterfactuals; no timing; deliberate exit 73 after first atomic checkpoint; process waited',identical=first,first_preserved=True,duplicates=0))
    check(run()==0)
