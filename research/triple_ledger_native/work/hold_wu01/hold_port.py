"""Inherited HFT07/09 forecasts on the physical received prefix only."""
import ast,ctypes as C,os,sys
from pathlib import Path
from collections import Counter
import numpy as np
W=Path(__file__).resolve().parents[1]/'runtime/triple_ledger_cumulative'
D=W/'original_hft'
os.environ.update(DDEI_WORK=str(D),H06_WORK=str(D),H06_RAW=str(W.parent/'tl_range05_scratch/raw'),DDEI_RAW=str(W.parent/'tl_range05_scratch/raw'))
sys.path.insert(0,str(D/'HFT09'))
import run09 as M
A=M.A7;S=M.U.S7
def defs(p,names):
 tree=ast.parse(p.read_text())
 nodes=[x for x in tree.body if (isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names) or (isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in names for y in x.targets))]
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),globals())
defs(D/'native/reference_precompute.py',{'TARGET','HORIZON','geometry','predict7'})
defs(D/'r03/fast_cache.py',{'cache_hft'})
I=C.c_int; B=C.c_int8; F=C.c_float; U=C.c_uint8; P=C.c_void_p
CB=C.CFUNCTYPE(I,I,I,I,I,I,C.POINTER(B),C.POINTER(F),C.POINTER(B),C.POINTER(B),C.POINTER(F),C.POINTER(F),C.POINTER(U))
def api(lib,n,args,ret=I):
 f=getattr(lib,n);f.argtypes=args;f.restype=ret;return f
class HoldPort:
 def __init__(self,lib,h,q,m,*,offers=None):
  self.q=q;self.m=m;self.lib=lib;self.h=h;self.error=None;self.rows=[];self.count=Counter();self.offers=offers
  self.mod=dict(np.load(A.D/f'model_{m}.npz'));self.pm=dict(np.load(A.D/f'persist_model_{m}.npz'));self.m9=dict(np.load(M.D/f'model_{m}.npz'))
  self.last=-1;self.pre=None;self.cb=CB(self.callback)
  assert api(lib,'hg_forward_hft_bind',[P,CB])(h,self.cb)
 def forecast(self,f,s,j,family):
  # HFT01 native extractor is labels=False. Evaluate only the current source
  # row; the original cache evaluates every earlier row again. Source formulas
  # and coefficients below are unchanged from original r03/fast_cache.py.
  q=self.q[:j+1]
  if self.last!=j:self.pre=A.prefix(q);self.last=j
  ff=np.array([f],'i4');ss=np.array([s],'i1');jj=np.array([j],'i4')
  if os.getenv('TL_HFT_BATCH')=='1':return cache_hft(q,ff,ss,self.m,True,(self.pre,self.mod,self.pm,self.m9))
  x=A.P.H.extract(q,ff,ss,False)
  if not len(x['o']) or x['o'][-1]!=j-f:return {f'j{family}':np.empty(0,'i4')}
  xx=x['x'][-1:];age0=q['t'][jj]-q['t'][ff];mk=np.rint(xx[:,0]*100).astype('i4')
  prev=np.where(ss==0,q['b'][j-1]-q['a'][f]-2,q['b'][f]-q['a'][j-1]-2)
  if family==7:
   if not (age0[0]<26250 and mk[0]>=49):return {'j7':np.empty(0,'i4')}
   mod,pm=self.mod,self.pm
   gr=2*ss+(xx[:,0]>0);zz=dict(x=xx,age=age0.astype('i4'),gr=gr,geo7=geometry(q,self.pre,ff,ss,jj))
   tc=mod['teacher'];pp,rp=A.predict(zz,tc,mod['2_co'],mod['2_ref'],2);pp=A.apply(zz,pp,mod['2_tab'])
   persist=S.apply(zz,S.predict(zz,tc,pm['co']),pm['tab']);pp[:,:,1]=persist@np.array([.45,.35,.20],'f4')
   gain=pp[:,:,0]-pp[:,0:1,0];risk=.10*np.maximum(0,pp[:,:,4]);s0=np.minimum(gain,pp[:,:,0]-rp[:,None])-risk;s1=gain-risk
   ok=(TARGET[None,:]>=200)&(TARGET[None,:]>mk[:,None]+10)&(pp[:,:,3]>=.94)&(mk[:,None]>=50)&(age0[:,None]<26250)&(np.minimum(HORIZON[None,:],26500-age0[:,None])>=250)&(np.maximum(s0,s1)+.35001>=.30)
   fixed_ok=(TARGET[None,:]>=200)&(TARGET[None,:]>mk[:,None]+10)&(pp[:,:,3]>=.94)&(pp[:,:,1]>=.35)&(mk[:,None]>=50)&(age0[:,None]<26250)&(np.minimum(HORIZON[None,:],26500-age0[:,None])>=250)
   fixed=np.empty((len(xx),4),'i1')
   for k,prev0 in enumerate([0,200,300,500]):
    score=s0 if k==0 else s1;valid=fixed_ok&(TARGET[None,:]>prev0)&(score>=.30);fixed[:,k]=np.where(valid.any(1),np.argmax(np.where(valid,score,-1e10),axis=1),0)
   r0,c0=np.nonzero(ok)
   return dict(j7=jj,ch7=fixed,h7off=np.array([0,len(c0)],'i4'),h7act=c0.astype('i1'),h7trend=(np.sign(xx[:,24])*3+np.sign(xx[:,36])).astype('i1'),h7pred=np.column_stack([s0[r0,c0],s1[r0,c0],pp[r0,c0,1]]).astype('f4'))
  if not (any(mk[0]>=v>prev[0] for v in (200,215,300,315)) and age0[0]<26500 and 100<=mk[0]<500):return {'j9':np.empty(0,'i4')}
  y=M.U.scan(q,self.pre,ff,ss,jj,jj);m9=self.m9;p,a,t0=M.predict(y,m9['tc'],m9['co1'],m9['ac1'],m9['t1'],1)
  sc=a[:,:,0]-a[:,0:1,0]+.5*(a[:,:,2]-a[:,0:1,2])+.12*a[:,:,4]+.20*p[:,9:10]*np.maximum(0,t0[:,0:1]-5)*(M.TARGET[None,:]>=500)
  mask=(np.arange(13)[None,:]>0)&(a[:,:,5]>=.94)&(y['x'][:,0:1]>=1)&(y['x'][:,0:1]<5)&((M.TARGET[None,:]==0)|(M.TARGET[None,:]>y['x'][:,0:1]*100+10))&(p[:,9:10]>=.15)
  return dict(j9=jj,score9=sc.astype('f4'),pred9=a[:,:,0].astype('f4'),mask9=mask.astype('u1'))
 def callback(self,family,trade,f,s,j,act,pred,trend,fixed,sc9,pr9,ma9):
  try:
   assert 0<=f<j<len(self.q) and s in (0,1)
   self.count[f'calls_{family}']+=1
   z=self.forecast(f,s,j,family);ix=np.flatnonzero(z[f'j{family}']==j)
   if len(ix)==0:return -1
   assert len(ix)==1;ix=int(ix[0])
   if family==7:
    lo,hi=map(int,z['h7off'][ix:ix+2]);n=hi-lo
    np.ctypeslib.as_array(act,shape=(71,))[:n]=z['h7act'][lo:hi]
    np.ctypeslib.as_array(pred,shape=(213,))[:n*3]=z['h7pred'][lo:hi].ravel()
    trend[0]=z['h7trend'][ix];np.ctypeslib.as_array(fixed,shape=(4,))[:]=z['ch7'][ix]
    self.count['eligible7']+=n;self.rows.append((family,trade,f,s,j,n,int(z['ch7'][ix,0])))
   elif family==9:
    for dst,key in [(sc9,'score9'),(pr9,'pred9'),(ma9,'mask9')]:np.ctypeslib.as_array(dst,shape=(13,))[:]=z[key][ix]
    n=int(z['mask9'][ix].sum());self.count['eligible9']+=n;self.rows.append((family,trade,f,s,j,n,-1))
   else:raise ValueError('unknown family')
   if os.getenv('TL_HFT_BATCH')!='1' and self.count[f'anchors_{family}']%97==0:
    ref=cache_hft(self.q[:j+1],np.array([f],'i4'),np.array([s],'i1'),self.m,True,(self.pre,self.mod,self.pm,self.m9))
    pos=np.flatnonzero(ref[f'j{family}']==j);assert len(pos)==1
    k=int(pos[0])
    if family==7:
     l,h=ref['h7off'][k:k+2];np.testing.assert_array_equal(z['h7act'],ref['h7act'][l:h]);np.testing.assert_array_equal(z['ch7'][0],ref['ch7'][k]);np.testing.assert_array_equal(z['h7trend'][0],ref['h7trend'][k]);np.testing.assert_allclose(z['h7pred'],ref['h7pred'][l:h],rtol=1e-5,atol=2e-6)
    else:
     np.testing.assert_array_equal(z['mask9'][0],ref['mask9'][k])
     for a0 in ('score9','pred9'):np.testing.assert_allclose(z[a0][0],ref[a0][k],rtol=1e-5,atol=2e-6)
    self.count['original_batch_match']+=1
   self.count[f'anchors_{family}']+=1
   return n
  except Exception as e:
   import traceback;self.error=traceback.format_exc();print(self.error,flush=True);return -2
 def receipt(self):
  assert self.error is None,self.error
  counts=[api(self.lib,'hg_forward_hft_count',[P,I],C.c_int64)(self.h,i) for i in range(4)]
  assert counts[:2]==[self.count['anchors_7'],self.count['anchors_9']]
  return dict(counts=dict(self.count),native_counts=counts,source='original HFT07 & persistence07 + HFT09, original adaptive chooser and quote execution',frozen_prior_bank=self.m,rows=self.rows)
