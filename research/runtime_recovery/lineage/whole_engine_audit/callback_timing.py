"""Connect light timing and consumer read counters without changing formulas."""
import ctypes as C
import functools, time, json, collections
from pathlib import Path
class Audit:
 def __init__(self):
  self.stats={};self.exports=collections.Counter();self.read_calls=collections.Counter();self.callbacks={};self.keepers=[]
  self.original_getitem=C.CDLL.__getitem__
  def getitem(lib,name):
   f=self.original_getitem(lib,name)
   if name not in ('hg_aovl_decision_read','hg_aovl_lane_read'):return f
   self.exports[name]+=1
   class Counted:
    def __getattr__(this,k):return getattr(f,k)
    def __setattr__(this,k,v):setattr(f,k,v)
    def __call__(this,*args):self.read_calls[name]+=1;return f(*args)
   return Counted()
  C.CDLL.__getitem__=getitem
 def time(self,name,fn):
  a=self.stats.setdefault(name,dict(calls=0,ns=0,first_ns=0,max_ns=0))
  @functools.wraps(fn)
  def invoke(*args,**kw):
   start=time.perf_counter_ns()
   try:return fn(*args,**kw)
   finally:
    delta=time.perf_counter_ns()-start;a['calls']+=1;a['ns']+=delta
    if a['calls']==1:a['first_ns']=delta
    a['max_ns']=max(a['max_ns'],delta)
  return invoke
 def install(self,ns):
  for name in ('history','oracle','grade','v4_cb','ev_cb','v11_cb','ev_union','r1','r2','r3'):
   original=ns[name];ty=type(original);wrapped=ty(self.time(name,original));self.keepers.append((original,wrapped));ns[name]=wrapped
  ev=ns['ev11'];v4=ns['v4']
  for obj,attr,n in ((ev,'static','V11_event_static'),(ev.nm,'pred','V11_event_7_tree_heads'),(ev.ac,'pred','V11_event_actual_virtual_projection'),(v4,'calculate','V4_calculate'),(v4,'features','V4_features')):
   setattr(obj,attr,self.time(n,getattr(obj,attr)))
  for obj,k,n in ((ev.e,'policy','V11_event_policy'),(ev.c,'infer','V11_event_competing_infer'),(ev.c,'ctx','V11_event_context'),(ev.c,'apply','V11_event_polarity_apply')):
   obj[k]=self.time(n,obj[k])
  # V1 call may JIT the first time. Record this separately without moving it.
  for name in ('history','oracle'):
   mod=ns['V1'];setattr(mod,name,self.time('V1_'+name+'_formula',getattr(mod,name)))
  return ns
 def receipt(self,path):
  C.CDLL.__getitem__=self.original_getitem
  Path(path).write_text(json.dumps(dict(callbacks=self.stats,v1_exports_looked_up=dict(self.exports),v1_exports_called=dict(self.read_calls)),indent=2)+'\n')
