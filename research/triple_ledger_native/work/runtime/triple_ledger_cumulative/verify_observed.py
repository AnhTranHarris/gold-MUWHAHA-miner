"""Verify original selected-side censored path contract on all Actual settlements."""
from types import SimpleNamespace
import tempfile,inspect
import numpy as np
from pathlib import Path
from v9_source import load
from v21_source import OriginalV21,BUY,SELL

def verify(g,l):
 globals().update(g);globals().update(l)
 from v21_source import OriginalV21,BUY,SELL
 src=W/'original_observed'/'observed_path_and_gram.py';ref=OriginalV21();env=load(src,{'actual_paths','observed_payload'},{'Path':Path,'v21_env':lambda:ref.r});a=np.load(W/'v21_fixture_capture.npz');rows=a['rows'];basis=ref.r['xget']((a['duration'],a['reg'],a['morph']),slice(None));by={int(v):i for i,v in enumerate(rows['f'])};nb=len(book);out=np.zeros((nb,3,2,3,14),'i8');ext=np.zeros((nb,3,2,7,2),'i8');excluded={'unsettled':0,'short':0,'gap':0,'no_horizon':0,'cash_mismatch':0,'no_origin':0};horiz=[1000,3000,5000,10000,15000,20000,30000]
 for i,(f,ms,s,u,bid,ask,e,em,cash,*_) in enumerate(book):
  if e<0 or e>=n-1:excluded['unsettled']+=1;continue
  if int(f) not in by:excluded['no_origin']+=1;continue
  a0=out[i,0,s,0];a0[7]=1;a0[8]=e;a0[9]=cash;a0[10]=e
  if q['t'][e]-q['t'][f]<20000:excluded['short']+=1;continue
  if np.diff(q['t'][f:e+1]).max(initial=0)>2000:excluded['gap']+=1;continue
  path=q['b'][f+1:e+1].astype('i8')-q['a'][f]-2 if s==0 else q['b'][f]-q['a'][f+1:e+1].astype('i8')-2
  if path[-1]!=cash:excluded['cash_mismatch']+=1;raise AssertionError('observed cash inconsistent')
  if not np.any(q['t'][f+1:e+1]-q['t'][f]<=1000):excluded['no_horizon']+=1
  for k,t in enumerate(horiz):
   v=path[q['t'][f+1:e+1]-q['t'][f]<=t];ext[i,0,s,k,0]=v.max(initial=-10**9)
 c=SimpleNamespace(fill=book[:,0],side=book[:,2],outcomes=out,rows=np.array([by.get(int(f),-1) for f in book[:,0]]))
 with tempfile.TemporaryDirectory() as p:
  np.savez(Path(p)/'native_morphology_evidence.npz',signed_extrema_cents=ext);expected,checks=env['actual_paths'](c,q,p,n-1)
 lookup={int(f):r for r in expected for f in [book[r[0],0]]};assert len(lookup)>0 and len(lookup)+sum(excluded.values())==nb,(len(lookup),excluded,nb)
 cnt=B('hg_aovl_observed_count',[P,I,I,I,I]);read=B('hg_aovl_observed_read',[P,I,I,I,I,I,L,P,P,P,P,P]);m=np.empty(16,'i8');X=np.empty(166,'f4');raw=np.empty(12,'f4');y=np.empty(13,'f4');cols=np.empty(13,'i4');seen=[set(),set()];peer=np.zeros((3,3),'i8');rejections=0;coordinates=0;actual=[];bindings=[]
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[x for x in range(3) if x!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     cap=cnt(h,r,rs,t,ts)
     if r!=0 and t!=0:assert cap==0;continue
     for j in range(cap):
      args=(h,r,rs,t,ts,j)
      if not read(*args,n-1,ptr(m),ptr(X),ptr(raw),ptr(y),ptr(cols)):rejections+=1;continue
      z=lookup[int(m[1])];i,idx,d,mt,s,dur,cash,want=z;np.testing.assert_array_equal(m[[2,3,4,5,6]],[d,mt,s,dur,cash]);np.testing.assert_array_equal(m[8:12],[r,rs,t,ts]);np.testing.assert_array_equal(raw,np.asarray(want,'f4'));np.testing.assert_array_equal(X,basis[idx]);v,k=env['observed_payload'](np.asarray(want,'f4')[None,:],s);np.testing.assert_array_equal(y,v[0]);np.testing.assert_array_equal(cols,k);assert np.all(np.isfinite(y));np.testing.assert_array_equal(m[14:],([mt,cash] if r==0 else [book[i,10],(book if r==1 else loss)[i,13+rs]]));coordinates+=len(X)+len(raw)+len(y)
      if t>=0:
       np.testing.assert_array_equal(m[12:14],([mt,cash] if t==0 else [book[i,10],(book if t==1 else loss)[i,13+ts]]));peer[t,r]+=1
      else:assert r==0 and s==rs;seen[rs].add(int(m[1]));actual.append((m.copy(),X.copy(),raw.copy(),y.copy(),cols.copy()))
      cutoff=max(int(m[3]),int(m[12]),int(m[14]));assert not read(*args,cutoff,ptr(m),ptr(X),ptr(raw),ptr(y),ptr(cols));rejections+=1
 assert set.union(*seen)==set(lookup),(list(map(len,seen)),len(lookup));assert all(peer[t,r]>0 for t,r in [(0,1),(1,0),(0,2),(2,0)]) and peer[1,2]==peer[2,1]==0
 M=np.stack([a[0] for a in actual]);XX=np.stack([a[1] for a in actual]);Y=np.stack([a[3] for a in actual]);R=np.stack([a[2] for a in actual]);K=np.stack([a[4] for a in actual]);np.savez_compressed(W/'observed_fixture_capture.npz',metadata=M,features=XX,raw=R,payload=Y,payload_indices=K)
 for s in (0,1):
  i=M[:,4]==s
  for name,ix in [('duration',np.arange(60)),('joint',np.arange(166)),('side_forest',BUY if s==0 else SELL)]:
   assert i.any() and np.isfinite(XX[i][:,ix]).all() and Y[i].shape[1]==13;bindings.append(dict(side=s,model=name,rows=int(i.sum()),input_width=len(ix),targets=13))
 return dict(status='PASS_ACTUAL_SELECTED_SIDE',actual_settlements=nb,eligible_observed=len(lookup),excluded=excluded,actual_buy=len(seen[0]),actual_sell=len(seen[1]),source_horizon_checks=checks,coordinates=coordinates,peer_counts={f'{t}->{r}':int(peer[t,r]) for t,r in [(0,1),(1,0),(0,2),(2,0)]},premature_reads_rejected=rejections,bindings=bindings,actual_30s_counterfactual_targets=0,actual_opposite_side_targets=0,fit_called=False)
