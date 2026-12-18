"""Small inclusive performance counters; no changes to callback payloads."""
from collections import Counter
from functools import wraps
import time
N=Counter();W=Counter();CPU=Counter()
def wrap(cls,name):
 old=getattr(cls,name)
 key=cls.__name__+'.'+name
 @wraps(old)
 def measure(*a,**kw):
  t=time.perf_counter();c=time.process_time()
  try:return old(*a,**kw)
  finally:
   N[key]+=1;W[key]+=time.perf_counter()-t;CPU[key]+=time.process_time()-c
 setattr(cls,name,measure)
def install():
 from protected_port import Prefix,Protected,FastHoldPort
 from menu_port import Menus
 from downstream import Downstream
 from pipeline import HoldPipeline
 from entry_bridge import LifecycleEntryBank
 for cls,names in [(Prefix,['__call__']),(Protected,['issue','forecast']),(FastHoldPort,['forecast']),(Menus,['advance','receipt']),(Downstream,['early_receipt','account_receipt']),(HoldPipeline,['receipt']),(LifecycleEntryBank,['receive'])]:
  for n in names:wrap(cls,n)
def receipt():
 return {k:dict(calls=N[k],wall_seconds=W[k],cpu_seconds=CPU[k]) for k in N}
