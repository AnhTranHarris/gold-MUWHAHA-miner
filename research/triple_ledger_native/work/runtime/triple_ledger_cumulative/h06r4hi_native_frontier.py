"""Focused native 4H/4I receipt from existing ordinary book routes.
No change to ordinary engine or prior consumer source; reuse settled evidence.
"""
from types import MappingProxyType
from collections import defaultdict
import numpy as np
from h06r4hi_connection import H,LAT,ro,gaps
from ordinary_h04_connection import H04Recipients
class NativeFrontier:
 def __init__(self,lib,handle,book,q,cutoff,execution):
  self.q=q[:cutoff];self.gap=gaps(self.q);self.cutoff=cutoff;self.cache={};self.histories={};r=H04Recipients(lib,handle,book,cutoff);self.histories={k:[] for k in r.histories};q=self.q;g=self.gap
  def read(e):
   if e is None:return None
   i,b,s=int(e[0]),int(e[4]),int(e[5]);ident=(i,b,s)
   if ident in self.cache:return self.cache[ident]
   f=int(e[1]);exit=int(e[10]);ready=max(int(np.searchsorted(q['t'],q['t'][f]+32000,side='right')),int(e[8]),exit)
   if ready>=cutoff:self.cache[ident]=None;return None
   r0=int(execution[i,2])-f if b==0 else exit-f;cash=int(e[9]);strict=bool(f<exit<cutoff and q['t'][exit]-q['t'][f]<=30000 and g[exit]==g[f]);mark=int(q['b'][exit]-q['a'][f]-2 if s==0 else q['b'][f]-q['a'][exit]-2);strict &= mark==cash
   if b==0:assert execution[i,0]==1 and execution[i,1]==exit and execution[i,5]==cash*e[12]
   vv=[];kk=[];ee=[]
   for lat in LAT:
    if b!=0:v,k,ex=cash,strict,exit
    else:
     v,k,ex=(x[0] for x in H['grade'](q[:ready+1],g[:ready+1],np.array([f],'i4'),np.array([s],'i1'),np.array([r0],'i4'),lat));v,k,ex=int(v),bool(k),int(ex)
     if lat==0:k=k and strict and ex==exit and v==cash
    vv.append(v if k else 0);kk.append(k);ee.append(ex if k else -1)
   p=MappingProxyType(dict(identity=ident,book=b,side=s,fill=f,ready=ready,observed_signed_cash=cash,observed_exit=exit,requests={'reference':ro(np.array([r0],'i4'))},grades={'reference':dict(cash=ro(np.array(vv,'i8')),known=ro(np.array(kk,bool)),exit=ro(np.array(ee,'i4')))}));self.cache[ident]=p;return p
  for rows in r.byfill.values():
   for key,_,ident,own,peer,ready in rows:
    a,b=read(own),read(peer)
    if a is None or (peer is not None and b is None):continue
    ready=max(ready,a['ready'],b['ready'] if b else -1)
    if ready<cutoff:self.histories[key].append((ident,a,b,ready))
 def origin_rows(self,lane,origin,cutoff):
  out={}
  for ident,a,b,ready in self.histories[lane]:
   if ready>=cutoff:continue
   p=a if origin=='own' else b
   if p is not None:out[p['identity']]=p
  return sorted(out.values(),key=lambda p:(p['fill'],p['identity']))
