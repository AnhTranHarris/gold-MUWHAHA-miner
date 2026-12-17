"""Verify book-specific R99 windows and R61 source-basis/paired-loss reads.
No learned coefficient or source routing state is changed."""
import numpy as np
from v16_source import OriginalV16
from v12_source import OriginalV12

def verify(g,l):
 globals().update(g);globals().update(l)
 A=np.load(W/'v16_live_capture.npz');ref=OriginalV16();Z=np.vstack([ref.static(1,A['x'][j:j+1],A['mask'][j:j+1],A['p'][j:j+1]) for j in range(len(A['f']))]);idx={int(f):i for i,f in enumerate(A['f'])};np.testing.assert_allclose(Z,ref.static(1,A['x'],A['mask'],A['p']),atol=2e-6,rtol=2e-6)
 a=np.load(W/'v12_fixture_capture.npz');print('v12 fixture keys and shapes',[(k,a[k].shape) for k in a.files],flush=True)
 # Source V12 raw features and independent intrinsic-time scanner are already
 # verified by V12. Recompute the original basis from received source records.
 ref12=OriginalV12();basis12={}
 # All V12 source callbacks retain original raw dc, 60 features and group.
 for d,v in v12.rows.items():
  xx=v['x'];gg=int(v['g']);expected=[ref12.r['basis'](xx[:160].astype('f4').reshape(1,2,80),xx[160:220].astype('f4').reshape(1,60),np.array([gg],'i4'),s)[0] for s in (0,1)];basis12[int(d)]=(gg,int(v['parent'][8]),expected)
 gram=B('hg_aovl_r99_evidence',[P,I,I,I,I,I,L,P,P,P,P]);r61=B('hg_aovl_r61_evidence',[P,I,I,I,I,I,L,P,P,P]);M=np.empty(13,'i8');X=np.empty(239,'f4');Y=np.empty(2,'f4');P2=np.empty(2,'f4');X61=np.empty(161,'f4');Y61=np.empty(2,'i4');lm=np.empty(14,'i8');hh=np.empty(300,'f8');pp=np.empty(24,'f8');rr=np.empty(134,'f4');edges=np.zeros((3,3),'i8');edges61=edges.copy();own=np.zeros((3,2),'i8');own61=own.copy();coord=coord61=reject=expire=0;cap={};hits=0
 lookup={int(row[0]):i for i,row in enumerate(book)}
 def target(row,b,s):
  if b==0:return np.array([row[8]/100.,row[8]>0],'f4') if row[2]==s and row[6]>=0 else None
  if not row[22]:return None
  cash=(book if b==1 else loss)[lookup[int(row[0])],17:19].copy();cash=cash if b==1 else -cash
  if cash.max()<=0 or cash[0]==cash[1]:return None
  return np.array([cash.argmax()==s,np.nan],'f4')
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[x for x in range(3) if x!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     args0=(h,r,rs,t,ts);count=lane_count(*args0)
     for k in range(count):
      args=(*args0,k)
      if not lane_read(*args,n-1,ptr(lm),ptr(hh),ptr(pp),ptr(rr)):continue
      f=int(lm[1]);d=f-1;row=book[lookup[f]];c=max(int(lm[5]),int(lm[10]),f)+1
      if c>=n:continue
      y=target(row,r,rs);peer=target(row,t,ts) if t>=0 else np.full(2,np.nan,'f4');valid=f in idx and y is not None and peer is not None and q['t'][f]>q['t'][c]-120000
      ok=gram(*args,c,ptr(M),ptr(X),ptr(Y),ptr(P2));assert bool(ok)==valid,(r,rs,t,ts,k,f,ok,valid)
      if ok:
       np.testing.assert_array_equal(M[[1,2,3,4,5,6,7,8,9,10,11,12]],[f,d,lm[5],lm[10],r,rs,t,ts,q['t'][f],q['t'][c],2 if r==0 else 1,0 if t<0 else 2 if t==0 else 1]);np.testing.assert_array_equal(X,Z[idx[f],140+239*rs:140+239*(rs+1)].astype('f4'));np.testing.assert_array_equal(Y,y);np.testing.assert_array_equal(P2,peer);coord+=239+int(M[11]+M[12]);assert not gram(*args,c-1,ptr(M),ptr(X),ptr(Y),ptr(P2));reject+=1
       ex=int(np.searchsorted(q['t'],q['t'][f]+120000,'left'))
       if ex<n:assert not gram(*args,ex,ptr(M),ptr(X),ptr(Y),ptr(P2));expire+=1
       if t<0:own[r,rs]+=1
       else:edges[t,r]+=1
       cap.setdefault((r,rs,t,ts),[]).append((k,f,c))
      c2=max(c,int(row[10])+1)
      if c2>=n:continue
      expected=(r==2 or t==2) and bool(row[22]) and d in basis12 and row[10]>=0
      ok=r61(*args,c2,ptr(M),ptr(X61),ptr(Y61));assert bool(ok)==expected,(r,rs,t,ts,k,f,ok,expected)
      if ok:
       group,parent,bb=basis12[d];np.testing.assert_array_equal(M[[1,2,3,4,5,6,7,8,9,10,11,12]],[f,d,row[10],group,parent,r,rs,t,ts,q['t'][d],q['t'][row[10]],row[2]]);np.testing.assert_array_equal(X61,bb[rs]);np.testing.assert_array_equal(Y61,loss[lookup[f],17:19]);coord61+=163;assert not r61(*args,int(row[10]),ptr(M),ptr(X61),ptr(Y61));reject+=1
       if t<0:own61[r,rs]+=1
       else:edges61[t,r]+=1
 # Test each accepted lane record against each union decision cutoff, not just the first maturity.
 for (r,rs,t,ts),rows in cap.items():
  for f0 in A['f']:
   c=int(f0)-1
   for k,f,first in rows:
    expected=c>=first and q['t'][f]>q['t'][c]-120000
    assert bool(gram(h,r,rs,t,ts,k,c,ptr(M),ptr(X),ptr(Y),ptr(P2)))==expected;hits+=1
 assert np.all(own>0) and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r);assert np.all(own61[2]>0) and all(edges61[t,r]>0 for t,r in [(0,2),(2,0),(1,2),(2,1)])
 return dict(status='PASS_NATIVE_EVIDENCE_ONLY',own=own.tolist(),peers=edges.tolist(),r99_coordinates=coord,window_membership_checks=hits,expiry_rejections=expire,premature_rejections=reject,r61_own=own61.tolist(),r61_peers=edges61.tolist(),r61_coordinates=coord61,loss_mode5_calibration_executed=False,gram_prior_qualified=False,fit_called=False)
