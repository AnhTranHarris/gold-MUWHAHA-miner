"""Received-window batching of the ORIGINAL source menus and recipient API."""
from pathlib import Path
import ctypes as C
import numpy as np
from protected_port import ptr,api,Prefix,Protected
from hold_port import cache_hft
from original_plerci.prepare_forecasts import protective_scores
from lifecycle_ordinary_consumers import LifecycleConsumers,NativeLifecycleBookInputs
I=C.c_int;P=C.c_void_p

class Menus:
 def __init__(self,lib,h,protection,port,outdir,*,persist=True):
  self.lib,self.h,self.protection,self.port=lib,h,protection,port
  self.persist=persist;self.q=port.q;self.ids=[];self.first=0;self.outdir=Path(outdir);self.outdir.mkdir(exist_ok=True)
  self.publish=api(lib,'hg_forward_virtual_menus',[P,I,I]+[P]*16)
  self.stat=api(lib,'hg_forward_virtual_menu_stat',[P,I])
 def offer(self,k,d):
  assert len(self.ids)==k
  self.ids.append(d+1)
 def advance(self,end):
  # CUT is the original hold source horizon. Physical quotes have already been
  # delivered to native ledgers. No menu or outcome from an open window is sent.
  q=self.q[:end];fills=np.array(self.ids,'i4');n=int(np.searchsorted(q['t'][fills],int(q['t'][-1])-26500,'left'))
  if n<=self.first:return
  f=np.repeat(fills[self.first:n],2);s=np.tile(np.array([0,1],'i1'),n-self.first)
  hp=self.port;pre=hp.prefix(q);z=cache_hft(q,f,s,hp.m,True,(pre,hp.mod,hp.pm,hp.m9))
  assert np.all(z['j7']<end) and np.all(z['j9']<end)
  src=self.protection.src;ff=np.asarray(self.protection.fills,'i4')
  src.bind(q,f,s)
  if not len(src.j):p=np.empty((0,65),'f4')
  elif not len(ff):p=np.stack([src.pred(int(src.i[k]),k,int(j),np.empty(0,'i8')) for k,j in enumerate(src.j)])
  else:p=protective_scores(src,q,f,s,ff)
  assert p.shape==(len(src.j),65) and np.isfinite(p).all()
  v=[z[k] for k in ('off7','j7','ch7','h7off','h7act','h7trend','h7pred','off9','j9','score9','pred9','mask9')]+[src.off,src.j,src.typ,p]
  v=[np.ascontiguousarray(a) for a in v]
  assert self.publish(self.h,2*self.first,len(f),*map(ptr,v)),(self.first,n,end)
  if self.persist:np.savez_compressed(self.outdir/f'menus_{self.first:06}_{n:06}.npz',fills=f,side=s,issued_index=np.arange(2*self.first,2*n,dtype='i4'),**z,offE=src.off,jE=src.j,eventE=src.typ,forecastE=p,received_cutoff=end-1)
  self.first=n
 def receipt(self,cutoff):
  f=np.repeat(np.array(self.ids,'i4'),2);s=np.tile(np.array([0,1],'i1'),len(self.ids))
  c=LifecycleConsumers(self.lib,self.h,self.q,f,s,NativeLifecycleBookInputs(self.lib,self.h,f,s))
  result=c.capture(cutoff)
  result['published_mature_paths_and_menus']=[self.stat(self.h,k) for k in range(4)]
  return result
