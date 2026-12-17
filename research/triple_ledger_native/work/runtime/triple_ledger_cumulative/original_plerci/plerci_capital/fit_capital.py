import pathlib,sys,os,ctypes as C
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_capital');sys.path.insert(0,str(D.parent/'plerci_seq'))
from fit_sequence import S,maturity,weights,np,pd,lgb,load,features
L=C.CDLL(str(T/'cadence.so'));L.cadence.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p]
K=np.array([0.,2.,10.,40.],dtype='f4')
# Continuity utility is differentiable at the admission cliff and penalizes deficits; no fictional bailout.
def utility(x):return np.where(x>=0,np.log1p(np.maximum(x,0)),x)
def cadence(q,j,s):
 j=np.ascontiguousarray(j,'i4');s=np.ascontiguousarray(s,'i1');x=np.empty((len(j),38),'f4');L.cadence(q.ctypes.data,j.ctypes.data,s.ctypes.data,len(j),x.ctypes.data);assert np.isfinite(x).all();return x

def get(m,kind):
 p=T/f'features_{kind}_{m:02}.npz'
 if p.exists():return dict(np.load(p))
 q=S.qload(m);v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];side=v['correct_side'];a=S.stressdata(m)
 if kind=='entry':
  x=cadence(q,np.maximum(f-1,0),side);ys=[];ends=[];gaps=[]
  for l in [0,250,1000]:
   base=np.column_stack([v[f'hft07_hft09_{l}'],np.zeros(len(f),'i8')]);d=np.load(f'/tmp/plerci_next/diff_{m:02}_residual_{l}.npz') if m>1 else None
   if d is not None:base[d['i']]=d['o']
   ys.append(base[:,5]/100);ends.append(base[:,4]);gaps.append(base[:,6])
  y=np.column_stack(ys).astype('f4');end=np.max(ends,axis=0);gap=np.max(gaps,axis=0);valid=(np.min(ends,axis=0)>0)&(f>0);ids=np.arange(len(f),dtype='i4')
 else:
  # Joint current state, causal ordered monetary history, and current quote cadence.
  x=np.column_stack([features(m,a,load(m)),cadence(q,a['j'],side[a['i']])]).astype('f4');y=a['y'][:,:6];ids=a['i'];end=np.maximum.reduce([v[f'hft07_hft09_{l}'][:,4] for l in [0,250,1000]])[ids];end=np.maximum(end,q['t'][f[ids]]+30000);valid=a['valid'].astype(bool);gap=a['y'][:,10]
 S.atomic(p,x=x,y=y,end=end,valid=valid,ids=ids,gap=gap);return dict(x=x,y=y,end=end,valid=valid,ids=ids,gap=gap)

def fit(m,kind):
 p=T/f'pred_{kind}_{m:02}.npz';rp=D/f'fit_{kind}_{m:02}.csv'
 if p.exists() and rp.exists():return
 a,b=get(m,kind),get(m-1,kind);valid=b['valid']&(b['end']<S.qload(m)['t'][0]);A=a['x'];B=b['x'][valid];w=weights(b['ids'][valid]);Y=b['y'][valid];Z=a['y'];pred=np.zeros((len(A),len(K)+1),'f4');rows=[]
 def label(y,k):
  if kind=='entry':return utility(y+k).mean(1)-utility(k)
  return (utility(y[:,:3]+k)-utility(y[:,3:6]+k)).mean(1)
 for i,k in enumerate(K):
  path=D/f'{kind}_{m:02}_u{i}.txt';model=lgb.Booster(model_file=str(path)) if path.exists() else S.lgb_fit(B,label(Y,k),w,rounds=20);model.save_model(str(path));pr=model.predict(A,num_threads=3).astype('f4');pred[:,i]=pr;ok=a['valid'];yy=label(Z,k)[ok];rows.append(dict(month=m,kind=kind,knot=k,train=int(valid.sum()),excluded=int(b['valid'].sum()-valid.sum()),validation=int(ok.sum()),mae=float(abs(pr[ok]-yy).mean()),bias=float((pr[ok]-yy).mean()),positive=int((pr>0).sum())))
 # Gap likelihood is independent, not a claim of actual broker latency.
 path=D/f'{kind}_{m:02}_gap.txt';model=lgb.Booster(model_file=str(path)) if path.exists() else S.lgb_fit(B,b['gap'][valid].astype('f4'),w,objective='binary',rounds=18);model.save_model(str(path));pred[:,-1]=model.predict(A,num_threads=3);ok=a['valid'];rows.append(dict(month=m,kind=kind,knot=-1,train=int(valid.sum()),validation=int(ok.sum()),mae=float(abs(pred[ok,-1]-a['gap'][ok]).mean()),brier=float(((pred[ok,-1]-a['gap'][ok])**2).mean()),observed=float(a['gap'][ok].mean()),forecast=float(pred[ok,-1].mean())))
 assert np.isfinite(pred).all();S.atomic(p,pred=pred);pd.DataFrame(rows).to_csv(rp,index=False);print('FIT',m,kind,len(A),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[2:]):fit(m,sys.argv[1])
