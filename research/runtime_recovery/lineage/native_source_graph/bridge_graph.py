"""Direct native callback ABI: no Python during V19/V20/V21 stage inference."""
import ctypes as C,os,time
from pathlib import Path
import numpy as np
P=C.c_void_p;I=C.c_int;L=C.c_int64
here=Path(__file__).resolve().parent
class Graph:
 def __init__(self,check=False):
  self.lib=C.CDLL(str(here/'source_graph.so'))
  self.lib.source_graph_load.argtypes=[C.c_char_p];self.lib.source_graph_load.restype=I
  assert self.lib.source_graph_load(os.fsencode(here/'source_graph.bin'))
  self.lib.source_graph_calls.argtypes=[I];self.lib.source_graph_calls.restype=C.c_uint64
  self.check=check;self.stats={};self.errors=[]
  self.finite18=os.environ.get('TL_V18_FINITE')=='1'
  if self.finite18:
   if check:raise ValueError('Finite V18 uses a different adaptive contract; inherited parity audit requires default mode')
   self.lib.graph_v18_finite_enable.argtypes=[I];self.lib.graph_v18_finite_enable.restype=I
   assert self.lib.graph_v18_finite_enable(1)
  self.spec=[('V9CB','v9_cb','graph9',[I,P,P,P],942,0,4),
   ('V9POL','v9_policy','graph9_policy',[I,I]+[P]*5,78,0,7),('V17CB','v17_cb','graph17',[I,I]+[P]*4,1340,0,4),
   ('V17POL','v17_policy','graph17_policy',[I,I,L,L,I]+[P]*3,34,0,5),
   ('V17TEACH','v17_teach','graph17_teach',[I,I,I,P,P],12,0,6),('V18CB','v18_cb','graph18',[I,I,L,L,I]+[P]*5,654,46,2),
   ('V18TEACH','v18_teach','graph18_teach',[I,P],0,0,0),
   ('V19CB','v19_cb','graph19',[I,I,I,I,L,L,L,I,I]+[P]*5,854,48,3),
   ('V20CB','v20_cb','graph20',[I,I,I,I,L,L,L,I,I]+[P]*7,696,40,3),
   ('V21CB','v21_cb','graph21',[I,I,I,I,I,I]+[P]*8,593,38,3),
   ('V21TARGET','v21_target','graph21_target',[P,P],32,0,1)]
 def install(self,ns):
  from v9_source import ROW
  ns['ROW']=ROW
  ns.update(W17=1340,O17=34,T17=12,W19=854,O19=48,W20=696,O20=40,W21=593,O21=38)
  for cls,name,symbol,args,width,pol,outputs in self.spec:
   ty=C.CFUNCTYPE(I,*args);native=ty((symbol,self.lib))
   ns[cls]=ty
   if not self.check:ns[name]=native;continue
   ref=ns[name]
   def wrap(ref,native,ty,name,width,pol,outputs):
    a=self.stats[name]=dict(calls=0,fields=0,max_abs=0.,decisions=0)
    @ty
    def run(*args):
     try:
      if outputs==0:
       assert ref(*args);assert native(*args);a['calls']+=1;return 1
      if outputs==2:
       rz=np.empty(width,'f8');rp=np.empty(pol,'i4');z=np.empty_like(rz);p=np.empty_like(rp)
       assert ref(*args[:-2],rz.ctypes.data,rp.ctypes.data);assert native(*args[:-2],z.ctypes.data,p.ctypes.data)
       np.testing.assert_array_equal(p,rp);np.testing.assert_allclose(z,rz,rtol=1e-4,atol=2e-5,equal_nan=True)
       for dest,src in zip(args[-2:],(z,p)):C.memmove(dest,src.ctypes.data,src.nbytes)
       a['calls']+=1;a['fields']+=width;a['decisions']+=pol;a['max_abs']=max(a['max_abs'],float(np.max(abs(z-rz),initial=0)));return 1
      if outputs in (4,5,6,7):
       if outputs==6 and not args[2]:
        assert ref(*args);assert native(*args);a['calls']+=1;return 1
       dt='i4' if outputs==5 else 'f8';rx=np.empty(width,dt);xx=np.empty_like(rx)
       assert ref(*args[:-1],rx.ctypes.data);assert native(*args[:-1],xx.ctypes.data)
       if outputs==5:np.testing.assert_array_equal(xx,rx);a['decisions']+=width
       else:
        if outputs==7:
         np.testing.assert_array_equal(xx.reshape(2,39)[:,30:],rx.reshape(2,39)[:,30:]);a['decisions']+=18
        if outputs==6 and not np.allclose(xx,rx,rtol=1e-4,atol=2e-5):
         print('TEACH',args[:3],xx,rx,flush=True)
        np.testing.assert_allclose(xx,rx,rtol=1e-4,atol=2e-5,equal_nan=True)
       C.memmove(args[-1],xx.ctypes.data,xx.nbytes);a['calls']+=1;a['fields']+=width
       return 1
      if outputs==1:
       rx=np.empty(width,'f4');xx=np.empty_like(rx)
       assert ref(*args[:-1],rx.ctypes.data)
       assert native(*args[:-1],xx.ctypes.data)
       np.testing.assert_allclose(xx,rx,rtol=2e-5,atol=2e-5,equal_nan=True)
       C.memmove(args[-1],xx.ctypes.data,xx.nbytes);a['calls']+=1;a['fields']+=width
       return 1
      rz=np.empty(width,'f8');rp=np.empty(pol,'i4');rr=np.empty(pol,'f4')
      z=np.empty_like(rz);p=np.empty_like(rp);r=np.empty_like(rr)
      assert ref(*args[:-3],rz.ctypes.data,rp.ctypes.data,rr.ctypes.data)
      assert native(*args[:-3],z.ctypes.data,p.ctypes.data,r.ctypes.data)
      np.testing.assert_array_equal(p,rp,err_msg=name);np.testing.assert_array_equal(np.isnan(z),np.isnan(rz),err_msg=name)
      finite=np.isfinite(rz)
      a['max_abs']=max(a['max_abs'],float(np.max(abs(z[finite]-rz[finite]),initial=0)))
      np.testing.assert_allclose(z,rz,rtol=1e-4,atol=2e-5,equal_nan=True,err_msg=name)
      np.testing.assert_allclose(r,rr,rtol=1e-4,atol=2e-5,equal_nan=True,err_msg=name)
      for dest,src in zip(args[-3:],(z,p,r)):C.memmove(dest,src.ctypes.data,src.nbytes)
      a['calls']+=1;a['fields']+=width;a['decisions']+=pol
      return 1
     except BaseException as e:
      self.errors.append(f'{name}: {e}');print(self.errors[-1],flush=True);return 0
    return run
   ns[name]=wrap(ref,native,ty,name,width,pol,outputs)
 def receipt(self):
  if self.errors:raise RuntimeError(self.errors)
  work=None
  if hasattr(self.lib,'graph9_work'):
   self.lib.graph9_work.argtypes=[I];self.lib.graph9_work.restype=C.c_uint64;work=[self.lib.graph9_work(i) for i in range(3)]
  if hasattr(self.lib,'graph_memory_stat'):
   self.lib.graph_memory_stat.argtypes=[I];self.lib.graph_memory_stat.restype=C.c_uint64
   names='v17_live v17_peak v17_retired v17_ids v18_all_live v18_all_peak v18_all_retired v18_mode0_live v18_mode0_peak v18_mode0_retired v18_mode1_live v18_mode1_peak v18_mode1_retired v18_ids'.split()
   print('GRAPH_MEMORY',dict(zip(names,[self.lib.graph_memory_stat(i) for i in range(len(names))])),flush=True)
  if hasattr(self.lib,'graph_policy_graph_stat'):
   self.lib.graph_policy_graph_stat.argtypes=[I];self.lib.graph_policy_graph_stat.restype=C.c_uint64
   keys='branch_visits branch_converged prefix_reuses norm_builds norm_matches forward_state_steps shared_state_hits saturated_pairs delivered_deltas peak_delta_links'.split()
   print('POLICY_GRAPH_WORK',dict(zip(keys,[self.lib.graph_policy_graph_stat(i) for i in range(len(keys))])),flush=True)
  if hasattr(self.lib,'graph_inference_stat'):
   self.lib.graph_inference_stat.argtypes=[I];self.lib.graph_inference_stat.restype=C.c_uint64
   keys='normalization_reuses shared_basis_reuses packed_head_evals prototype_rows skipped_zero_products'.split()
   print('COOPERATIVE_INFERENCE',dict(zip(keys,[self.lib.graph_inference_stat(i) for i in range(len(keys))])),flush=True)
  if self.finite18:
   self.lib.graph_v18_finite_stat.argtypes=[I,I];self.lib.graph_v18_finite_stat.restype=C.c_uint64
   names='live peak expired stale accepted cells peak_cells impulse_bytes cell_bytes matured'.split()
   print('V18_FINITE_MEMORY',__import__('json').dumps({name:dict(zip(names,[self.lib.graph_v18_finite_stat(i,k) for k in range(len(names))])) for i,name in enumerate(('mode0','mode1','probe'))}),flush=True)
  return dict(native_calls=[self.lib.source_graph_calls(i) for i in range(4)],reference=self.stats,v9_commit_preview_reset=work)
