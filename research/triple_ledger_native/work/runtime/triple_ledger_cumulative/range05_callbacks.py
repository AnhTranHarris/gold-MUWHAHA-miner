"""ctypes received-frontier bindings for original RANGE05 source; read-only and no fit."""
import ctypes as C, traceback, numpy as np, hashlib
from range05_source import Source,QT,WIDTH,ROOT,ptr
from range05_source import R
from v9_source import load
P=C.c_void_p;I=C.c_int;L=C.c_int64
FRAME=C.CFUNCTYPE(I,P,I,I,I,I,P,I,P,P,P,P);TARGET=C.CFUNCTYPE(I,P,I,I,P,P,P)
REF_TARGET=C.CFUNCTYPE(I,P,I,I,I,I,P,P,P)
def view(p,d,n):return np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
def population(m,q):
 z=np.load(ROOT/'v16_archive_union_all_months.npz');f=z[f'f{m}'];p=z[f'p{m}'];sel=p[:,0]>=0;f=f[sel];s=p[sel,0]
 path=ROOT/'original_v11/R55_balanced_actual.npz'
 with path.open('rb') as fh:
  if hashlib.file_digest(fh,'sha256').hexdigest()!='50484573e241e62078e292d1352c2469fdf78a1d09c008f1dd3fdd13d7b5db4a':raise ValueError('original R55 member hash mismatch')
 with np.load(path) as zz:a=zz['rows']
 a=a[a['month']==m];assert np.array_equal(a['entry_ordinal'],f);take=f<len(q);f=np.ascontiguousarray(f[take],'i4');s=np.ascontiguousarray(s[take],'i4');g=np.ascontiguousarray(a['population'][take],'i4');assert np.array_equal(q['t'][f],a['entry_ms'][take]);assert np.array_equal(q['t'][f-1],a['decision_ms'][take]);return f,g,s
class Binding:
 def __init__(self,source=None):
  self.source=source or Source();self.errors=[];self.cache=None;self.frames=0;self.targets=0;self.references=0;self.reference_schedule={};self.grade=load(ROOT/'original_range05/HFT_RANGE01/run.py',{'grade'},dict(LAT=[0,250,1000]))['grade']
  @FRAME
  def frame(p,n,m,pop,side,f,nf,b,x,pol,g):
   try:
    key=(p,n,m,pop,side,nf)
    if self.cache is None or self.cache[0]!=key:
     q=view(p,QT,n);ref=view(f,'i4',nf) if nf else np.empty(0,'i4');assert (ref<n).all();a=self.source.geometry(q,np.array([n-1],'i4'),np.array([pop],'i4'),np.array([side],'i1'),ref,m);self.cache=(key,a)
    a=self.cache[1];a['books']=view(b,'f4',40).copy().reshape(1,40);v=np.concatenate([a[k].ravel() for k in ['z','lead','fast','path','co','books','adv']]).astype('f4');view(x,'f4',WIDTH+1)[:]=v;view(pol,'f8',57)[:]=np.vstack([self.source.predictions(a,m),self.source.proposal(a,m)]).ravel();view(g,'i4',1)[0]=a['g'][0];self.frames+=1;return 1
   except BaseException:self.errors.append(traceback.format_exc());return 0
  @TARGET
  def target(p,n,f,y,k,r):
   try:
    q=view(p,QT,n);v,mask,req=self.source.targets(q,f);view(y,'i4',90)[:]=v.ravel();view(k,'u1',90)[:]=mask.ravel();view(r,'i4',30)[:]=req.ravel();self.targets+=1;return 1
   except BaseException:self.errors.append(traceback.format_exc());return 0
  @REF_TARGET
  def reference(p,n,m,f,s,y,k,rq):
   try:
    q=view(p,QT,n);assert q['t'][-1]>q['t'][f]+32000
    v,mask,req=self.reference(q,m,f,s);view(y,'i4',3)[:]=v;view(k,'u1',3)[:]=mask;view(rq,'i4',1)[0]=req;self.references+=1;return 1
   except BaseException:self.errors.append(traceback.format_exc());return 0
  self.frame=frame;self.target=target;self.reference_target=reference
 def reference(self,q,m,f,s):
  # Original protected R64 strict reference request is an archived teacher,
  # not a predicted order. It is accessible only after the received 32s embargo.
  assert q['t'][-1]>q['t'][f]+32000
  if m not in self.reference_schedule:
   with np.load(R/'menu'/f'decisions_{m}.npz') as z:self.reference_schedule[m]=(z['f'].copy(),z['strict_side'].copy(),z['strict_request'].copy())
  fs,ss,rs=self.reference_schedule[m];i=int(np.searchsorted(fs,f));assert i<len(fs) and fs[i]==f and ss[i]==s
  request=int(rs[i]);assert request<0 or f<=request<len(q)
  gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];values,known,_,_=self.grade(q,gap,np.array([f],'i4'),np.array([s],'i1'),np.array([request],'i4'))
  return values[0].astype('i4'),known[0],request
