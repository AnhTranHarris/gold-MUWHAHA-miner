import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='1')
import numpy as np, pandas as pd, ctypes, pathlib, sys, zipfile, json, hashlib, subprocess
from lightgbm import LGBMRegressor
D=pathlib.Path(__file__).resolve().parent;BASE=pathlib.Path(os.getenv('HG_BASE','/mnt/data'));RAW=pathlib.Path(os.getenv('HG_RAW','/tmp/aovl16/raw'));FR=BASE/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(FR));from load_entries import load_entries,Q
K=10;W=36;AGES=np.array([0,1,3,5,8,12,16,20,24,28]);NA=-2147483648
SO=pathlib.Path(os.getenv('H01_SO','/dev/shm/h01.so'))
if not SO.exists():subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(D/'lifecycle.cpp'),'-o',str(SO)],check=True)
lib=ctypes.CDLL(str(SO));lib.scan.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int]+[ctypes.c_void_p]*5;lib.scan.restype=None
def scan(q,f,s):
 f=np.ascontiguousarray(f,dtype=np.int32);s=np.ascontiguousarray(s,dtype=np.int8);n=len(f);x=np.zeros((n,K,W),np.float32);req=np.full((n,K),-1,np.int32);fill=req.copy();mark=np.full_like(req,NA);meta=np.empty((n,12),np.int32);lib.scan(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,n,*[a.ctypes.data for a in [x,req,fill,mark,meta]]);return x,req,fill,mark,meta
def source(m):
 p=next(BASE.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'));z=zipfile.ZipFile(p);n=next(n for n in z.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in n));a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','side','entry_time_msc']);return a.entry_quote_ordinal.to_numpy(np.int32)-1,(a.side=='SELL').to_numpy(np.int8),a.entry_time_msc.to_numpy(np.int64)
def raw(m):return np.memmap(RAW/f'month{m:02}.bin',dtype=Q,mode='r')
def train_data(m,src):
 q=raw(m)
 if src:f,s,t=source(m)
 else:
  r=load_entries(m,'R99 broad');f,s,t=r['fill_ordinal'],r['side'],r['fill_ms']
 idx=np.sort(np.random.default_rng(301000+m+100*src).choice(len(f),min(len(f),11000 if src else 22000),replace=False));f,s,t=f[idx],s[idx],t[idx];x,req,fill,mark,meta=scan(q,f,s);ok=(meta[:,0]==1)&(fill>=0).all(1);return x[ok],mark[ok].astype(np.float32)/100,s[ok],t[ok],np.full(ok.sum(),src,np.int8)
def basis(x):
 # fixed causal nonlinear basis; state/side-specific coefficients, no future fields
 z=x.copy();z[:,[0,5,6,34,35]]/=np.array([30,30,30,30,300]);z[:,[7,8,9,12,21,24,25]]/=np.array([5,5,6,10,4,9,12]);z=np.clip(z,-15,15);v=np.tanh(z);a=z[:,[1,2,3,4,16,17,18,19,20,22,23,26,32,33]];a=np.tanh(a);st=z[:,27].astype(int);h=np.column_stack([np.ones(len(z)),v,a*a,a[:,0]*a[:,3],a[:,0]*a[:,5],a[:,3]*a[:,5],a[:,1]*a[:,6],a[:,0]*v[:,5],a[:,0]*v[:,15],a[:,5]*v[:,10],a[:,6]*v[:,22],a[:,6]*v[:,23]]).astype(np.float32);return np.concatenate([h,h*(st==0)[:,None],h*(st==1)[:,None]],axis=1)
def ridgefit(x,y,w):
 h=basis(x);sw=np.sqrt(w).astype(np.float32);a=h*sw[:,None];b=y*sw;cov=a.T@a;cov.flat[::len(cov)+1]+=20.;return np.linalg.solve(cov,a.T@b).astype(np.float32)
def predict_ridge(x,b):return basis(x)@b
# each side fitted separately; state interactions allow different recovery, reclaim and continuation functions.
def fit_policy(x,y,s,t,src,kind,modeldir):
 n=len(s);models={};u=y-.25*np.maximum(-y,0) if kind=='risk' else y;future=u[:,-1].copy();fold=(t//86400000)%2
 w=np.where(src==1,.25,1.).astype(np.float32) if kind=='transfer' else np.ones(n,np.float32)
 for k in range(K-2,-1,-1):
  delta=(u[:,k+1]-u[:,k]) if kind in ['myopic','hazard'] else future-u[:,k]
  out=np.zeros(n,np.float32)
  for side in (0,1):
   ii=np.flatnonzero(s==side);xx=x[ii,k];yy=delta[ii];ww=w[ii];ff=fold[ii]
   if kind=='hazard':
    # separate conditional gain/loss probabilities and magnitudes; product gives expected incremental value, plus asymmetric downside weighting
    g=(yy>0);l=(yy<0);targets=np.column_stack([g,l,np.maximum(yy,0),np.maximum(-yy,0)]).astype(np.float32)
    co=np.stack([ridgefit(xx,targets[:,j],ww) for j in range(4)]);models[side,k]=co;out[ii]=np.maximum(0,predict_ridge(xx,co[2]))-1.15*np.maximum(0,predict_ridge(xx,co[3]));continue
   if kind=='tree':
    def fit(a,b,c):return LGBMRegressor(n_estimators=36,num_leaves=15,min_child_samples=120,learning_rate=.08,reg_lambda=8,verbosity=-1,n_jobs=2,random_state=111).fit(a,b,sample_weight=c)
    mod=fit(xx,yy,ww);mod.booster_.save_model(str(modeldir/f'{kind}_{side}_{k}.txt'));models[side,k]=mod
    for f in (0,1):
     tr=ff!=f;te=ff==f
     if tr.sum() and te.sum():out[ii[te]]=fit(xx[tr],yy[tr],ww[tr]).predict(xx[te])
   else:
    co=ridgefit(xx,yy,ww);models[side,k]=co
    for f in (0,1):
     tr=ff!=f;te=ff==f
     if tr.sum() and te.sum():out[ii[te]]=predict_ridge(xx[te],ridgefit(xx[tr],yy[tr],ww[tr]))
  if kind not in ['myopic','hazard']:future=np.where(out>0,future,u[:,k])
 if kind!='tree':np.savez_compressed(modeldir/f'{kind}.npz',**{f'{s}_{k}':v for (s,k),v in models.items()})
 return models
def choose(x,req,s,models,kind):
 n=len(s);a=np.full(n,K-1,np.int8);active=np.ones(n,bool)
 for k in range(K-1):
  for side in (0,1):
   ix=np.flatnonzero(active&(s==side)&(req[:,k]>=0));xx=x[ix,k];co=models[side,k]
   if kind=='tree':pr=co.predict(xx)
   elif kind=='hazard':pr=np.maximum(0,predict_ridge(xx,co[2]))-1.15*np.maximum(0,predict_ridge(xx,co[3]))
   else:pr=predict_ridge(xx,co)
   cut=ix[pr<=0];a[cut]=k;active[cut]=False
 return a
def execute(q,f,s,req,meta,a,guard=0):
 r=req[np.arange(len(f)),a].copy();g=meta[:,4 if guard==2 else 5] if guard else np.full(len(f),-1);g=(g>=0)&((r<0)|(g<r));r[g]=meta[g,4 if guard==2 else 5];# gap response is an observed request, not prefilter
 gap=meta[:,6];gg=(gap>=0)&((r<0)|(gap<r));r[gg]=gap[gg];e=np.where(r>=0,r+1,-1);good=(e>=0)&(e<len(q));ix=np.flatnonzero(good);good[ix]&=q['t'][e[ix]]-q['t'][f[ix]]<=30000;observed=np.full(len(f),NA,np.int32);ix=np.flatnonzero(good);observed[ix]=np.where(s[ix]==0,q['b'][e[ix]]-q['a'][f[ix]]-2,q['b'][f[ix]]-q['a'][e[ix]]-2);# gaps before or at exit render path uncertain, not absent executed mark
 uncertain=good&(gap>=0)&(gap<=e);known=good&~uncertain;v=observed.copy();v[~known]=NA;e[~good]=-1;return r,e,v,observed,g,uncertain
def stats(v,obs,e,r,f,s,meta,q,guard,uncertain):
 k=v!=NA;z=v[k].astype(np.int64);p=meta[:,1];strict=meta[:,0]==1;common=k&strict;win=(p>0)&strict;out=dict(n=len(v),known=int(k.sum()),unresolved=int((~k).sum()),observed=int((obs!=NA).sum()),gap_uncertain=int(uncertain.sum()),wins=int((z>0).sum()),net_cents=int(z.sum()),gross_profit=int(z[z>0].sum()),gross_loss=int(z[z<0].sum()),worst=int(z.min()) if len(z) else 0,below_200=int((z<=-200).sum()),below_500=int((z<=-500).sum()),hold_ms_sum=int((q['t'][e[k]]-q['t'][f[k]]).sum()),guard=int(guard.sum()),strict=int(strict.sum()),strict_known=int(common.sum()),strict_net_cents=int(v[common].astype('int64').sum()),strict_oracle_cents=int(p[common].astype('int64').sum()),strict_oracle_winners=int((win&k).sum()),strict_winners_harvested=int((win&k&(v>0)).sum()),oracle_wins=int(win.sum()),oracle_net_cents=int(p[strict].astype('int64').sum()),observed_net_cents=int(obs[obs!=NA].astype('int64').sum()));return out
def main(m):
 q=raw(m);md=D/f'models_{m:02}';md.mkdir(exist_ok=True);models={};training=[]
 if m>1:
  R=train_data(m-1,0);L=train_data(m-1,1);training=[dict(month=m,training_month=m-1,R99=len(R[0]),source=len(L[0]))];mix=tuple(np.concatenate([a,b],axis=0) for a,b in zip(R,L));
  for kind,data in [('myopic',R),('hazard',R),('source',L),('transfer',mix),('bellman',R),('risk',R),('tree',R)]:
   models[kind]=fit_policy(*data,kind,md)
 rows=[];paired=[];qa=[];out={}
 for config in ['R99 broad','R64 balanced','R61 broad']:
  r=load_entries(m,config);f,s=r['fill_ordinal'],r['side'];assert np.array_equal(q['t'][f],r['fill_ms']) and np.array_equal(q['b'][f],r['fill_bid_cents']) and np.array_equal(q['a'][f],r['fill_ask_cents']);x,req,fill,mark,meta=scan(q,f,s)
  choices={'timer28':np.full(len(f),K-1,np.int8),'timer16':np.full(len(f),6,np.int8),'timer5':np.full(len(f),3,np.int8)}
  for kind,mods in models.items():choices[kind]=choose(x,req,s,mods,kind)
  # no model in January: identical warm-up baseline; all named policies reported.
  for kind in ['myopic','hazard','source','transfer','bellman','risk','tree']:choices.setdefault(kind,choices['timer28'])
  allv={};key=config.replace(' ','_');out[key+'_f']=f;out[key+'_s']=s
  for kind,a in choices.items():
   for cap in ([0,2,5] if kind in ['timer28','bellman','risk','tree','transfer','hazard'] else [0]):
    name=kind+(f'_guard{cap}' if cap else '');rq,e,v,obs,g,uncertain=execute(q,f,s,req,meta,a,cap);allv[name]=v;out[key+'_'+name+'_request']=rq;out[key+'_'+name+'_exit']=e
    for label,k in [('ALL',np.ones(len(f),bool)),('BUY',s==0),('SELL',s==1)]:rows.append(dict(month=m,config=config,policy=name,side=label,**stats(v[k],obs[k],e[k],rq[k],f[k],s[k],meta[k],q,g[k],uncertain[k])))
  base=allv['timer28'];
  for name,v in allv.items():
   k=(v!=NA)&(base!=NA);delta=v[k].astype(np.int64)-base[k];paired.append(dict(month=m,config=config,policy=name,common=int(k.sum()),delta_cents=int(delta.sum()),improved=int((delta>0).sum()),damaged=int((delta<0).sum()),rescued=int(((v>0)&(base<=0)&k).sum()),lost=int(((v<=0)&(base>0)&k).sum())))
  # raw independent oracle and feature prefix checks at physically truncated quote arrays, selected random trades
  rng=np.random.default_rng(m+419);cnt=0;pc=0
  for i in rng.choice(len(f),min(100,len(f)),replace=False):
   j=f[i];end=np.searchsorted(q['t'],q['t'][j]+30000,side='right');strict=end<len(q) and end>j+1 and np.diff(q['t'][j:end+1]).max()<=2000;assert strict==bool(meta[i,0]);cnt+=1
   if strict:
    p=q['b'][j]-q['a'][j+1:end]-2 if s[i] else q['b'][j+1:end]-q['a'][j]-2;assert p.max()==meta[i,1];cnt+=1
   for k in [0,3,6,9]:
    if req[i,k]<0:continue
    xx,rr,_,_,_=scan(q[:req[i,k]+1],f[i:i+1],s[i:i+1]);assert rr[0,k]==req[i,k] and np.array_equal(xx[0,k],x[i,k]);pc+=W
  qa.append(dict(month=m,config=config,scalar=cnt,prefix_features=pc,n=len(f),strict=int(meta[:,0].sum()),oracle=int(meta[meta[:,0]==1,1].astype('int64').sum())))
  del x,req,fill,mark,meta,allv
 # compress exact requests and exits; entries stored only as ordinals in frozen archive; compact stage and request deltas to limit storage
 packed={}
 for key,v in out.items():
  if key.endswith('_f') or key.endswith('_s'):continue
  c=next(c.replace(' ','_') for c in ['R99 broad','R64 balanced','R61 broad'] if key.startswith(c.replace(' ','_')+'_'));f=out[c+'_f'];delta=np.where(v>=0,v-f,-1);assert delta.max()<32767;packed[key]=delta.astype(np.int16)
 np.savez_compressed(D/f'decisions_{m:02}.npz',**packed);pd.DataFrame(rows).to_csv(D/f'monthly_{m}.csv',index=False);pd.DataFrame(paired).to_csv(D/f'paired_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);(D/f'train_{m}.json').write_text(json.dumps(training));print('DONE',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
