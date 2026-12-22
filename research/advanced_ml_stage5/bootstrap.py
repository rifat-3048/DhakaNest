from .data import *
def batch(y,p,groups,rng,size):
    draw=rng.integers(0,len(groups),size=(size,len(groups)))
    # Compress repeated cluster draws to integer observation weights.
    weights=np.stack([np.bincount(d,minlength=len(groups)) for d in draw])[:,groups.codes]
    n=weights.sum(1)
    a=np.abs(p-y[:,None])
    mae=(weights@a)/n[:,None]
    rmse=np.sqrt((weights@(a*a))/n[:,None])
    med=[]
    for e in a.T:
        j=e.argsort()
        cum=weights[:,j].cumsum(1)
        med.append((e[j][(cum>=(n[:,None]+1)//2).argmax(1)]+e[j][(cum>=(n[:,None]+2)//2).argmax(1)])/2)
    return np.column_stack([mae,rmse,*med])
class Groups:
    def __init__(self,keys):
        self.codes=pd.factorize(keys,sort=True)[0]
    def __len__(self):return int(self.codes.max()+1)
def draws(a,ms,seed,tag,total,interrupt=False):
    groups=Groups(a[DG])
    rng=np.random.default_rng(seed)
    lock=[sha(F),sha(Path(__file__)),sha(H/'data.py'),seed,total,ms]
    chunks=[]
    for j in range(total//250):
        safe()
        path=U/'bootstrap'/tag/(str(j)+'.json')
        if path.exists():
            saved=read(path)
            check(saved['lock']==lock and saved['index']==j and saved['hash']==hashlib.sha256(json.dumps([saved['rows'],saved['state']]).encode()).hexdigest())
            rng.bit_generator.state=saved['state']
            rows=saved['rows']
        else:
            rows=np.vstack([batch(a[Y].to_numpy(),a[ms].to_numpy(),groups,rng,25) for _ in range(10)]).tolist()
            state=rng.bit_generator.state
            atomic(path,dict(lock=lock,index=j,state=state,rows=rows,hash=hashlib.sha256(json.dumps([rows,state]).encode()).hexdigest()))
        chunks.extend(rows)
        if interrupt and j==0:sys.exit(73)
    return np.array(chunks)
def run():
    validate()
    splits=inputs()
    if 'interrupt' in sys.argv:draws(splits['validation'],models,42,'validation',10000,True)
    original=sha(U/'bootstrap/validation/0.json')
    rows=[]
    for k,ms,seed in [('validation',models,42),('test',models[:1],43)]:
        a=splits[k]
        matrix=draws(a,ms,seed,k,10000)
        if k=='validation':
            check(sha(U/'bootstrap/validation/0.json')==original)
            rng=np.random.default_rng(seed)
            group=Groups(a[DG])
            for j in range(400):
                check(np.array_equal(batch(a[Y].to_numpy(),a[ms].to_numpy(),group,rng,25),matrix[j*25:j*25+25]))
            atomic(U/'recovery.json',dict(exit=73,preserved=original,identical_replicates=10000))
        def add(label,metric,v):
            l,h=np.quantile(v,[.025,.975])
            rows.append(dict(split=k,model=label,metric=metric,n=len(a),clusters=a[DG].nunique(),draws=len(v),lower=l,upper=h))
        for i,m in enumerate(ms):
            for j,metric in enumerate(['MAE','RMSE','MedAE']):add(m,metric,matrix[:,i+j*len(ms)])
        for i,j in combinations(range(len(ms)),2):
            name=ms[i]+' vs '+ms[j]
            for t,metric in enumerate(['MAE','RMSE']):
                diff=matrix[:,j+t*3]-matrix[:,i+t*3]
                add(name,metric+'_gain',diff)
                if t==0:add(name,'relative_gain_pct',100*diff/matrix[:,j])
    export('BOOTSTRAP_INTERVALS',rows)
    export('PAIRWISE_STATISTICAL_TESTS',[dict(first=a,second=b,test='Not justified: latent dependence, selection and no exchangeability',holm='NA') for a,b in pairs])
if __name__=='__main__':
    with offline():run()
