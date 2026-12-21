"""Deterministic synthetic pre-expiry equivalence, strict expiry, and compaction QC."""
import ctypes as C, json, sys
from pathlib import Path
import numpy as np
P=C.c_void_p;I=C.c_int
def setup(lib,finite):
 l=C.CDLL(str(Path(lib).resolve()))
 names=['cohort','probe'];base='v18_finite_' if finite else 'v18_'
 for kind in names:
  for action,typ,args in [('new',P,[]),('free',None,[P]),('cursor',I,[P]),('step',I,[P,I]+[P]*(8 if kind=='cohort' else 5)+([I] if finite else []))]:
   f=getattr(l,base+kind+'_'+action);f.restype=typ
   if action!='step':f.argtypes=args
  if finite:
   f=getattr(l,base+kind+'_stat');f.restype=C.c_uint64;f.argtypes=[P,I]
 if finite:
  l.v18_finite_cohort_step.argtypes=[P,I]+[P]*8+[I]
  l.v18_finite_probe_step.argtypes=[P,I]+[P]*5+[I]
 else:
  l.v18_cohort_step_offset.argtypes=[P,I]+[P]*6+[I]+[P]*3+[I]
  l.v18_cohort_step_offset.restype=I
  l.v18_probe_step_offset.argtypes=[P,I]+[P]*6+[I];l.v18_probe_step_offset.restype=I
 return l
def run(lib,finite,data,compact=False):
 dt,t,p,y,k,z=data;n=len(dt);outs=np.full((5,n),-1,'i1');ev=np.zeros((5,n,6),'f4');pr=np.zeros((n,6),'f4');r=np.zeros(3,'i8')
 l=setup(lib,finite);b='v18_finite_' if finite else 'v18_'
 ch=[getattr(l,b+'cohort_new')() for _ in range(1 if finite else 5)];ph=getattr(l,b+'probe_new')()
 assert all(ch) and ph
 base=0; stats=[]
 for i in range(n):
  a=[x[base:].ctypes.data for x in data];op=(P*5)(*[x[base:].ctypes.data for x in outs]);ep=(P*5)(*[x[base:].ctypes.data for x in ev])
  if finite:
   assert l.v18_finite_cohort_step(ch[0],i-base,*a,op,ep,base)
   assert l.v18_finite_probe_step(ph,i-base,a[0],a[1],a[3],a[4],pr[base:].ctypes.data,base)
  else:
   for q in range(5):assert l.v18_cohort_step_offset(ch[q],i-base,*a,q,op[q],ep[q],r.ctypes.data,base)
   assert l.v18_probe_step_offset(ph,i-base,a[0],a[1],a[3],a[4],pr[base:].ctypes.data,r.ctypes.data,base)
  if compact and i%17==0:
   base=min([getattr(l,b+'cohort_cursor')(h) for h in ch]+[getattr(l,b+'probe_cursor')(ph)])
 if finite:stats=[[l.v18_finite_cohort_stat(ch[0],i) for i in range(10)],[l.v18_finite_probe_stat(ph,i) for i in range(10)]]
 for h in ch:getattr(l,b+'cohort_free')(h)
 getattr(l,b+'probe_free')(ph)
 return outs,ev,pr,stats
def make(t,seed=32):
 rng=np.random.default_rng(seed);n=len(t)
 dt=np.asarray(t,dtype='i8');fill=dt+100
 p=rng.integers(0,2,n,dtype='i1');y=np.column_stack((rng.integers(0,2,n),rng.integers(-1200,1300,(n,2)))).astype('i4')
 k=rng.integers(0,3,(n,6),dtype='i4');k[:,0]=0;z=rng.normal(0,.2,n).astype('f4')
 return dt,fill,p,y,k,z
def same(a,b):
 np.testing.assert_array_equal(a[0],b[0]);np.testing.assert_allclose(a[1],b[1],atol=2e-6,rtol=2e-6);np.testing.assert_allclose(a[2],b[2],atol=2e-6,rtol=2e-6)
 return max(float(np.max(abs(a[1]-b[1]))),float(np.max(abs(a[2]-b[2]))))
if __name__=='__main__':
 native,original=sys.argv[1:3]
 d=make(100000+np.arange(650)*5000)
 a=run(original,False,d);b=run(native,True,d);c=run(native,True,d,True)
 s=same(a,b);same(b,c)
 # All older labels must lose influence even when the receipt was delayed.
 d=make(np.r_[100000+np.arange(100)*5000,4300000+np.arange(550)*5000])
 whole=run(native,True,d,True);fresh=run(native,True,tuple(x[100:].copy() for x in d),True)
 tail=(whole[0][:,100:],whole[1][:,100:],whole[2][100:])
 gap=same(tail,fresh);assert whole[3][0][2]>0 and whole[3][0][3]>0 and whole[3][1][2]>0
 # Single valid label: influence at fill+TTL-1, exactly zero at fill+TTL.
 d=make([100000,140000,3700099,3700100]);d[3][:,0]=0;d[3][0]=[1,300,-300];d[4][:]=0
 a=run(native,True,d,True);assert np.any(a[1][:,2]) and np.any(a[2][2]);assert not np.any(a[1][:,3]) and not np.any(a[2][3]);assert a[3][0][0]==a[3][1][0]==0
 print(json.dumps({'pre_expiry_rows':650,'policy_exact':3250,'max_abs':s,'compaction_exact':True,'gap_rows':550,'gap_max_abs':gap,'strict_boundary_zero':True,'stats_gap':whole[3],'stats_expiry':a[3]},indent=2))
