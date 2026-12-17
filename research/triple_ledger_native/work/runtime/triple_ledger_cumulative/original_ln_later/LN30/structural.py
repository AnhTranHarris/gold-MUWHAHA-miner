"""Structural transition, directional change and multi-clock quote intensity challenger."""
from research import *
from role import roles,extra
SF=256

def prepare_struct():
    rng=np.random.default_rng(3001)
    for m in M:
        i,t,f=candidates(m,500);a=ref(m);u=assign(f,a);k,dist=near(f,a);pr=np.where(u>=0,1.,np.where(dist<=1000,.22,np.where(dist<=4000,.14,.009)));z=(~cal(t,f))&(t%DAY>=5000)&(f%DAY<DAY-5000)&(rng.random(len(t))<pr);ix=np.flatnonzero(z);orig=np.load(W/f'train{m:02}.npz');assert np.array_equal(t[ix],orig['t']) and np.array_equal(f[ix],orig['f']);ids=W/f'struct_ids{m:02}.bin';i[ix].tofile(ids)
        with open(W/f'struct_train{m:02}.bin','wb') as o:subprocess.run([str(W/'fast_struct'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=o,check=True)
        ids.unlink();assert (W/f'struct_train{m:02}.bin').stat().st_size==len(ix)*SF*4;print('struct sample',m,len(ix),flush=True)
def feat(x,t):return np.ascontiguousarray(np.column_stack([extra(x[:,:F],t),x[:,F:]]),dtype='f4')
def fit_struct():
    n=sum(len(np.load(W/f'train{m:02}.npz')['y']) for m in M);xall=np.empty((n,278),'f4');ys=[];ws=[];at=0
    for m in M:
        z=np.load(W/f'train{m:02}.npz');x=np.fromfile(W/f'struct_train{m:02}.bin','f4').reshape(-1,SF);a=ref(m);leg=roles(m);k,dist=near(z['f'],a);hit=z['hit'];side=a[k,4];y=np.where(hit,np.where(leg[k]==1,0,2)+np.where(side>0,1,2),0).astype('i1');w=z['w']*np.where(hit,z['mass'],1);xall[at:at+len(y)]=feat(x,z['t']);at+=len(y);ys.append(y);ws.append(w)
    assert at==n;x=xall;del xall;y=np.concatenate(ys);w=np.concatenate(ws);p=dict(objective='multiclass',num_class=5,learning_rate=.12,num_leaves=95,max_depth=11,min_data_in_leaf=40,max_bin=63,num_threads=4,verbosity=-1,seed=3004,lambda_l2=3,feature_fraction=.85,deterministic=True,force_col_wise=True)
    t0=time.monotonic();model=lgb.train(p,lgb.Dataset(x,label=y,weight=w),num_boost_round=80);model.save_model(str(R/'structural.lgb'));print('struct fit',len(y),x.shape[1],model.num_trees(),time.monotonic()-t0,flush=True)
    (R/'struct_fit.json').write_text(json.dumps(dict(rows=len(y),features=x.shape[1],trees=model.num_trees()),indent=2))
def score_struct(m,h):
    i,t,f=candidates(m,h);ids=W/f'struct_full{m:02}.bin';i.tofile(ids);mod=lgb.Booster(model_file=str(R/'structural.lgb'));out=np.empty((len(i),2),'f4');t0=time.monotonic();p=subprocess.Popen([str(W/'fast_struct'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=subprocess.PIPE)
    for lo in range(0,len(i),50000):
        hi=min(lo+50000,len(i));buf=p.stdout.read((hi-lo)*SF*4);assert len(buf)==(hi-lo)*SF*4;x=np.frombuffer(buf,dtype='f4').reshape(-1,SF);r=mod.predict(feat(x,t[lo:hi]),num_threads=3);out[lo:hi]=np.column_stack([r[:,1]+r[:,3],r[:,2]+r[:,4]])
    assert p.wait()==0;ids.unlink();np.savez(W/f'score_d_{h}_{m:02}.npz',t=t,f=f,p=out);print('struct score',m,h,len(i),time.monotonic()-t0,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare_struct()
    elif sys.argv[1]=='fit':fit_struct()
    elif sys.argv[1]=='score':score_struct(int(sys.argv[2]),int(sys.argv[3]))
