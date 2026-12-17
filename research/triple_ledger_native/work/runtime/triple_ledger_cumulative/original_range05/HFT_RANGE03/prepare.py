import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C,sys,pathlib,zipfile,io,hashlib,json
D=pathlib.Path(__file__).resolve().parent; B=D.parent; T=pathlib.Path('/tmp/range03'); V12=pathlib.Path('/tmp/pr_range/v12.zip');V11=T/'v11.zip'
sys.path.insert(0,str(B/'HFT_RANGE01'));import run as r
L=C.CDLL(str(D/'original_scan.so'));P=C.c_void_p;I=C.c_int;L.scan.argtypes=[P,I,P,I,P,P,P];ptr=lambda a:a.ctypes.data
with zipfile.ZipFile(V12) as z:
 src=z.read('AOVL30_v12/research.py').decode();exec(src[src.index('def basis('):src.index('def fit(')]);exec(src[src.index('def apply('):src.index('def adaptive(')])
def decode(z,k,n):return np.where(np.unpackbits(z[k+'_chosen'])[:n],np.unpackbits(z[k+'_sell'])[:n],-1).astype('i1')
def scan(q,f):
 f=np.ascontiguousarray(f,'i4');dc=np.empty((len(f),2,80),'f4');x=np.empty((len(f),60),'f4');g=np.empty(len(f),'i4');L.scan(ptr(q),len(q),ptr(f),len(f),ptr(dc),ptr(x),ptr(g));return dc,x,g
def build(m):
 q=r.raw(m);gaps=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];f,s,old=r.load(m,q);n=len(f)
 with zipfile.ZipFile(V11) as a:
  book=np.load(io.BytesIO(a.read('AOVL30_v11/R55_balanced_actual.npz')))['rows'];book=book[book['month']==m];assert np.array_equal(book['entry_ordinal'],f);assert np.array_equal(q['t'][f-1],book['decision_ms']);assert np.array_equal(q['t'][f],book['entry_ms'])
 with zipfile.ZipFile(V12) as a:
  v=np.load(io.BytesIO(a.read(f'AOVL30_v12/path_decisions_0_{m}.npz')));base=np.empty(n,'i1');expected=base.copy();pop=book['population'];ci=book['candidate'];
  for p,key in [(0,'native'),(1,'event')]:
   k=pop==p;nn=int(v[key+'_n']);base[k]=decode(v,'parent_'+key,nn)[ci[k]];expected[k]=decode(v,'R64_exclusive_'+key,nn)[ci[k]]
  assert np.array_equal(base,book['side']);assert np.array_equal(expected,s)
  sf,ss,se,sv=r.source(m,q,gaps);ok=(sv>0)&(sf>0);sf,ss,sv=sf[ok],ss[ok],sv[ok];uni,ind=np.unique(np.r_[f,sf],return_inverse=True);dc,x,g=scan(q,uni);fi,si=ind[:n],ind[n:];sg=g[si].copy();g=g[fi].copy();g[pop==0]=0;assert (g[pop==1]>0).all();z=np.stack([basis(dc[fi],x[fi],g,k) for k in (0,1)],axis=1);sz=np.stack([basis(dc[si],x[si],sg,k) for k in (0,1)],axis=1)
  adv=np.zeros(n,'f4');out=base.copy()
  if m>=2:
   h=np.load(io.BytesIO(a.read(f'AOVL30_v12/path_heads_{m}.npz')));adv=z[:,1]@h['1_exclusive']-z[:,0]@h['0_exclusive']
   if m>=3:
    cal=np.load(io.BytesIO(a.read(f'AOVL30_v12/path_cal_0_{m}.npz')))['R64_exclusive'];out=apply(base,np.column_stack([adv,adv,adv]),g,cal)
  assert np.array_equal(out,s),(m,int((out!=s).sum()))
 rng=np.random.default_rng(300+m);ii=np.sort(rng.choice(len(uni),32,replace=False));d2,x2,g2=scan(q[:uni[ii[-1]]+1],uni[ii]);np.testing.assert_array_equal(d2,dc[ii]);np.testing.assert_array_equal(x2,x[ii]);
 # Both sides share a fixed timer; the old reference is kept separately. No use of future fill in features.
 timer=np.full(n,-26501,'i4');rq=np.where((old>0)&(q['t'][np.minimum(f+np.maximum(old,0),len(q)-1)]-q['t'][f]<26500),f+old,timer).astype('i4');
 vals=[];known=[];ends=[];late=[]
 for side in (0,1):
  v,k,e,l=r.grade(q,gaps,f,np.full(n,side,'i1'),timer);vals.append(v);known.append(k);ends.append(e);late.append(l)
 y=np.stack(vals,1);k=np.stack(known,1);e=np.stack(ends,1);l=np.stack(late,1);ref,rk,re,rl=r.grade(q,gaps,f,s,rq)
 hist=pd.read_csv(B/'HFT04/window'/f'deadline_full_{m}.csv');hist=hist[(hist.ci==1)&(hist.cutoff_ms==26500)].sort_values('lat');assert np.array_equal((ref*rk).sum(0),hist.cash) and np.array_equal(rk.sum(0),hist.known),(m,(ref*rk).sum(0),hist.cash.tolist())
 # Source teacher direction represents the selected positive ledger path, not a calibrated success label.
 ts=q['t'][f-1].copy();time=q['t'][f].copy();st=q['t'][sf-1].copy(); # source outcomes used only prior months
 # Compact independent HFT state at decision; no entry-fill market fields.
 aa=np.column_stack([uni-1,np.full(len(uni),-1,'i4')]).astype('i4');ff=np.ascontiguousarray(uni-1,'i4');fast=np.zeros((len(uni),2,82),'f4');r.L.features(ptr(q),len(q),ptr(ff),ptr(np.zeros(len(uni),'i1')),ptr(aa),len(uni),ptr(fast));fast=fast[:,0,4:]
 np.savez(T/f'prep{m}.npz',z=z,sz=sz,fast=fast[fi],sfast=fast[si],ss=ss,sv=sv,st=st,f=f,s=s,base=base,g=g,adv=adv,ts=ts,time=time,y=y,k=k,e=e,l=l,ref=ref,rk=rk,re=re,rl=rl,rq=rq,exit_ts=q['t'][e[:,0,:]],ref_ts=q['t'][re]);
 (D/f'qa_{m}.json').write_text(json.dumps(dict(month=m,n=n,teacher=len(sf),original_side_parity=n,flips=int((base!=s).sum()),prefix=32*220,strict_parity=3,native=int((pop==0).sum()),event=int((pop==1).sum())),indent=2));print('prep',m,n,'teacher',len(sf),'parity',n,'strict',ref[rk].sum(),flush=True)
if __name__=='__main__':build(int(sys.argv[1]))
