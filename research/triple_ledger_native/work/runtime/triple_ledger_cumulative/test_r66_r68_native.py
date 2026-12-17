"""Real received-quote native V12 component; authentic archived V11 parent frames.
Every selected decision is processed by the original C++ Clock/Connection and
OriginalV12 policy code with recovered immutable historical state. Not the
protected assembled operational replay. No archived decisions substituted for outputs.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,json,sys,traceback
from pathlib import Path
import numpy as np
from r66_r68_connection import HistoricalV12,QT
from v12_source import WIDTH
W=Path(__file__).resolve().parent;T=Path(sys.argv[1]);RAW=Path(sys.argv[2]);months=[int(x) for x in sys.argv[3:]] or list(range(1,10));P=C.c_void_p;I=C.c_int;L=C.c_int64
lib=C.CDLL(str(W/'v12_fixture_native.so'))
def bind(name,types,ret=I):
 f=getattr(lib,name);f.argtypes=types;f.restype=ret;return f
STATIC=C.CFUNCTYPE(I,I,I,P,P,P);POLICY=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P);TEACH=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P,P,P)
new=bind('v12_fixture_new',[STATIC,POLICY,TEACH],P);free=bind('v12_fixture_free',[P],None);run=bind('v12_fixture_run',[P,P,I,I,I,P,P,P,P]);read=bind('v12_fixture_read',[P,I,I,P,P,P,P]);targets=bind('v12_fixture_targets',[P,I,I,P]);ptr=lambda a:a.ctypes.data
def arr(p,d,n):return np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
report=[]
for m in months:
 path=RAW/f'month{m:02}.bin';v=HistoricalV12(path,m);q=np.fromfile(path,QT,count=60000);v.verify_prefix(q);z=np.load(T/f'upstream_{m}.npz');ix=np.argsort(z['f']);f=np.ascontiguousarray(z['f'][ix],'i4');d=np.ascontiguousarray(f-1,'i4');g=np.ascontiguousarray(z['g'][ix],'i4');x=np.ascontiguousarray(z['features'][ix],'f4');p=np.ascontiguousarray(z['parent'][ix],'i4');want=z['expected'][ix];assert len(f)==len(np.unique(f)) and int(f[-1])<len(q);err=[];tally=dict(policy=0,teach=0);n=len(q)
 @STATIC
 def static(m,g,dc,x,out):
  try:arr(out,'f8',WIDTH)[:]=v.static(m,[g],arr(dc,'f4',160),arr(x,'f4',60))[0];return 1
  except BaseException:err.append(traceback.format_exc());return 0
 @POLICY
 def policy(m,g,dt,t,d,f,x,p,out):
  try:arr(out,'i4',28)[:]=v.policy(m,g,dt,t,d,f,arr(x,'f8',WIDTH),arr(p,'i4',14));tally['policy']+=1;return 1
  except BaseException:err.append(traceback.format_exc());return 0
 @TEACH
 def teach(m,g,dt,t,d,teacher,x,p,o,y,out):
  try:arr(out,'f8',46)[:]=v.teach(m,g,dt,t,d,teacher,arr(x,'f8',WIDTH),arr(p,'i4',14),arr(o,'i4',28),arr(y,'i4',15));tally['teach']+=1;return 1
  except BaseException:err.append(traceback.format_exc());return 0
 h=new(static,policy,teach);assert h
 try:
  assert run(h,ptr(q),0,n,len(d),ptr(d),ptr(g),ptr(x),ptr(p)),err
  assert not err and tally['policy']==len(d)
  meta=np.empty(5,'i8');fv=np.empty(WIDTH,'f8');o=np.empty(28,'i4');y=np.empty(15,'i4');target=np.empty(46,'f8');got=[];mature=early=0;upstream_diff=0;changed=[0,0,0];comp=0
  for k,di in enumerate(d):
   di=int(di);assert read(h,di,n-1,ptr(meta),ptr(fv),ptr(o),ptr(y));assert tuple(meta[[0,1,3,4]])==(di,int(f[k]),int(g[k]),m)
   a=o[[10,11,12,24,25,26]].copy();got.append(a);base=np.repeat(p[k,[5,8]],3);eligible=base>=0;comp+=int(eligible.sum())
   for j in range(3):changed[j]+=int(((a[j::3]!=base[j::3])&(base[j::3]>=0)).sum())
   # Independent archive comparison for the upstream decision slots which drive R67 and R68.
   upstream_diff+=int((o[np.r_[1:11,15:25]]!=z['archived_upstream'][ix[k]]).sum())
   mature_cut=int(meta[2]);assert not read(h,di,di-1,ptr(meta),ptr(fv),ptr(o),ptr(y));early+=1
   if mature_cut>=0:
    assert targets(h,di,n-1,ptr(target));assert not targets(h,di,mature_cut,ptr(target));mature+=1;early+=1
   else:assert not targets(h,di,n-1,ptr(target))
  got=np.asarray(got);diff=(got!=want).sum(0);print('month',m,'quotes',n,'rows',len(d),'mature',mature,'diff',diff.tolist(),'upstream_diff',upstream_diff,'corrections',changed,'reads',v.prior_reads,flush=True)
  report.append(dict(month=m,quotes=n,rows=len(d),mature=mature,early_rejections=early,policy_comparisons=comp,archive_disagreements=diff.tolist(),upstream_disagreements=upstream_diff,corrections=changed,prior_reads=v.prior_reads.copy()))
  if diff.any():
   ii,jj=np.where(got!=want);print('examples',[(int(f[i]),int(j),int(got[i,j]),int(want[i,j])) for i,j in zip(ii[:10],jj[:10])],flush=True)
  # Fail closed on a clock mismatch, even for a real month.
  try:v.policy(m,int(g[0]),int(q['t'][d[0]])-1,int(q['t'][f[0]]),int(d[0]),int(f[0]),np.zeros(WIDTH),p[0]);raise AssertionError('invalid clock accepted')
  except ValueError:pass
  try:v.peer_table(m,0);raise AssertionError('unscoped prior accepted')
  except ValueError:pass
 finally:free(h)
res=dict(status='PASS_NATIVE_V12_COMPONENT' if all(not any(r['archive_disagreements']) for r in report) else 'PARTIAL_NATIVE_ARCHIVE_DISAGREEMENTS',months=report,fit_called=False,authority_changed=False,protected_operational_qualified=False,scope='Pinned authentic quote prefixes; archived original V11 parent frames only; original V12 C++ and Python outputs recomputed. No assembled operational claim.')
(W/'r66_r68_native_receipt.json').write_text(json.dumps(res,indent=2)+'\n');assert res['status'].startswith('PASS'),res
