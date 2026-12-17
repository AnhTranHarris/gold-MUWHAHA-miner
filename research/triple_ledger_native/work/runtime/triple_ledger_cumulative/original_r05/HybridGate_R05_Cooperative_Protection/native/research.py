"""Cooperative protection screening. Prior-month fit/calibration only; no future input in observation.
Offline settlement labels compare an additional exit request to inherited R04 nominal receipts.
No fixed-receipt screen is an autonomous or integrated account replay.
"""
import os
os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
import numpy as np, json, hashlib, lightgbm as lgb, sys, gc, time
D=Path(__file__).resolve().parent; OUT=Path('/mnt/data/HybridGate_R05_Cooperative_Protection');OUT.mkdir(exist_ok=True)
P=D.parent/'protection_r04'; RAW=Path('/tmp/hg_entryfix/raw'); Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); TR=np.dtype([('i','<i4'),('j','<i4'),('x','<f4',(56,))]); DELAY=[0,250,1000,2000]; variants={'A':list(range(23)),'B':list(range(50)),'C':list(range(56))}
class Data:
 def __init__(self,m):
  self.m=m; path=RAW/f'month{m:02}.bin'; self.q=np.memmap(path,Q,'r');self.t=np.ascontiguousarray(self.q['t']);self.nreal=len(self.q)
  p=D/f'm{m:02}_ladder_100_0.npz';self.z=dict(np.load(p));ref=np.load(P/p.name);assert all(np.array_equal(v,ref[k]) for k,v in self.z.items());ref.close(); self.o=self.z['o'];self.f=self.z['f'];self.s=self.z['s'];self.u=self.o[:,16];self.base=self.o[:,5];self.N=len(self.f)
  self.tr=np.memmap(D/f'trace_m{m:02}_100_0.bin',TR,'r'); self.i=np.ascontiguousarray(self.tr['i']);self.j=np.ascontiguousarray(self.tr['j']);self.X=self.tr['x']; self.n=len(self.tr);self.side=self.s[self.i];assert (np.diff(self.j)>=0).all();assert np.array_equal(self.X[:,0],self.side);assert np.all(self.o[self.i,14]==1);assert np.all(self.j<self.o[self.i,1]);assert np.all(np.where(self.o[self.i,2]>=0,self.j<self.o[self.i,2],self.t[self.j]<self.o[self.i,3]));assert np.all(self.j>self.f[self.i]);assert np.isfinite(self.X).all()
  # Next-month first quote used only for a boundary witness, as in parent runner.
  if m<9 and self.t[-1]-self.t[self.f[-1]]<31000:
   self.q=np.concatenate([self.q,np.memmap(RAW/f'month{m+1:02}.bin',Q,'r')[:1]]);self.t=np.ascontiguousarray(self.q['t'])
  qi=self.q;f=self.f[self.i];s=self.side;self.ex=np.empty((self.n,4),'i4');self.Y=np.empty((self.n,4),'i4'); self.valid=np.ones(self.n,bool)
  for k,delay in enumerate(DELAY):
   j=np.maximum(self.j+1,np.searchsorted(self.t,self.t[self.j]+delay,'left'));ok=j<len(qi);self.valid&=ok;self.ex[:,k]=np.where(ok,j,-1);j=np.minimum(j,len(qi)-1);self.Y[:,k]=np.where(s,qi['b'][f]-qi['a'][j]-2,qi['b'][j]-qi['a'][f]-2)
  base=(self.base[self.i]//self.u[self.i]).astype('i4');self.gain=(self.Y-base[:,None]).astype('f4')*.01;self.loss=(np.maximum(0,-base[:,None])-np.maximum(0,-self.Y)).astype('f4')*.01
  self.ts=self.t[self.j];self.bound=int(self.t[0]+.7*(self.t[self.nreal-1]-self.t[0]));self.train=self.valid&(self.o[self.i,4]<self.bound-125000)&(self.ex[:,-1]>=0)&(self.t[np.maximum(0,self.ex[:,-1])]<self.bound-125000);self.cal=self.valid&(self.t[self.f[self.i]]>=self.bound+125000)&(self.o[self.i,4]<=self.t[self.nreal-1])&(self.ex[:,-1]<self.nreal)
 def features(self,ix,cols):return np.ascontiguousarray(self.X[ix][:,cols])
 def report(self):
  h={'month':self.m,'anchors':self.N,'filled':int((self.o[:,14]>0).sum()),'rows':self.n,'phase_counts':[int(np.sum(self.X[:,23]==i)) for i in range(3)],'plerci_rows':int((self.X[:,38]>=0).sum()),'h7_rows':int((self.X[:,30]>=0).sum()),'h9_rows':int((self.X[:,25]>0).sum()),'invalid_label_rows':int((~self.valid).sum()),'train':int(self.train.sum()),'cal':int(self.cal.sum()),'split_ms':self.bound,'trace_sha256':hashlib.file_digest((D/f'trace_m{self.m:02}_100_0.bin').open('rb'),'sha256').hexdigest(),'baseline_exact':True}; (OUT/f'trace_m{self.m:02}.json').write_text(json.dumps(h,indent=2));return h

def first(d,take):
 ix=np.flatnonzero(take); first=np.full(d.N,d.n,'i4');np.minimum.at(first,d.i[ix],ix); t=np.flatnonzero(first<d.n);return first[t],t

def grade(d,take,mask=None,keep=False):
 r,t=first(d,take if mask is None else take&mask);valid=d.valid[r];unknown=int((~valid).sum());r,t=r[valid],t[valid];v=d.Y[r].astype('i8')*d.u[t,None];b=d.base[t];gain=(v-b[:,None]).sum(0);loss=(np.maximum(0,-b[:,None])-np.maximum(0,-v)).sum(0);ans=dict(changed=len(t),unknown=unknown,net_delta_cents=gain.tolist(),loss_avoided_cents=loss.tolist(),rescued=int(((b<0)&(v[:,0]>=0)).sum()),lost_winners=int(((b>0)&(v[:,0]<=0)).sum()),by_phase=[int((d.X[r,23]==k).sum()) for k in range(3)],by_side=[int((d.side[r]==k).sum()) for k in range(2)])
 if keep:return ans,dict(anchor=t,request=d.j[r],exit=d.ex[r],net=v,base=b,phase=d.X[r,23].astype('i1'),side=d.side[r],units=d.u[t])
 return ans

# Fit three widening evidence sets and objective families. State-only ablation A/B uses identical objective.
# C widens to capital/sequence evidence and independent multi-output stress and loss heads.
def fit(d,variant,m):
 cols=variants[variant];heads=[];targets=[d.gain.mean(1)+.4*d.loss.mean(1)-.25*np.maximum(0,-d.gain.min(1))]
 if variant=='C':targets += [d.gain.min(1),d.loss.mean(1)]
 for side in (0,1):
  ix=np.flatnonzero(d.train&(d.side==side));ix=ix[::max(1,(len(ix)+199999)//200000)];X=d.features(ix,cols);group=[]
  for k,y in enumerate(targets):
   dest=OUT/f'{variant}_m{m:02}_s{side}_h{k}.txt'
   if dest.exists():
    try:
     b=lgb.Booster(model_file=str(dest));assert b.num_feature()==len(cols) and b.num_trees()==64;group.append(b);continue
    except (lgb.basic.LightGBMError,AssertionError):pass
   model=lgb.LGBMRegressor(n_estimators=64,max_depth=6,num_leaves=31,min_child_samples=220,learning_rate=.055,n_jobs=2,verbosity=-1,random_state=105,force_col_wise=True);model.fit(X,np.clip(y[ix],-25,25));model.booster_.save_model(str(dest.with_suffix('.tmp')));os.replace(dest.with_suffix('.tmp'),dest);group.append(model.booster_)
  heads.append(group)
 return heads

def predict(d,variant,heads):
 cols=variants[variant];k=len(heads[0]);pred=np.empty((d.n,k),'f4')
 for side in (0,1):
  ii=np.flatnonzero(d.side==side)
  for start in range(0,len(ii),100000):
   ix=ii[start:start+100000];X=d.features(ix,cols)
   for h,b in enumerate(heads[side]):pred[ix,h]=b.predict(X,num_threads=2).astype('f4')
 return pred

def take(p,variant,gate):
 if gate is None:return np.zeros(len(p),bool)
 a,b,c=gate;v=p[:,0]>a
 if variant=='C':v &= (p[:,1]>b)&(p[:,2]>c)
 return v

def calibrate(d,p,variant):
 # Fixed ex ante candidate menu; all four latency comparisons must preserve nominal baseline net and lower loss.
 # Calibration exclusively prior-month late segment; no test-month feedback.
 menu=[(a,0,0) for a in (.03,.06,.10,.15,.25,.40,.65,1.0)] if variant!='C' else [(a,b,c) for a in (.05,.15,.35,.65) for b in (-.15,0,.10) for c in (.02,.10)]
 best=None;rank=0;rows=[]
 for g in menu:
  r=grade(d,take(p,variant,g),d.cal);rows.append(dict(gate=g,**r));k=min(r['loss_avoided_cents']);n=min(r['net_delta_cents']);
  if r['unknown']==0 and r['changed']>=15 and k>0 and n>=0 and k>rank:best=g;rank=k
 return best,rows

def run(m):
 tr=Data(m-1);te=Data(m);print('trace',tr.report(),te.report(),flush=True)
 for v in variants:
  path=OUT/f'{v}_m{m:02}.json'
  if path.exists():continue
  heads=fit(tr,v,m);p=predict(tr,v,heads);g,cr=calibrate(tr,p,v);del p;gc.collect();p=predict(te,v,heads);r,w=grade(te,take(p,v,g),keep=True);np.savez_compressed(OUT/f'{v}_m{m:02}_witness.npz',**w);result=dict(month=m,variant=v,prior_month=m-1,gate=g,calibration=cr,features=variants[v],grade=r,base_net_cents=int(te.base.sum()),base_loss_cents=int(-te.base[te.base<0].sum()),anchors=te.N,trace_rows=te.n,filled=int((te.o[:,14]>0).sum()));path.write_text(json.dumps(result,indent=2));print('GRADE',m,v,g,r,flush=True);del p,heads;gc.collect()
if __name__=='__main__':run(int(sys.argv[1]))
