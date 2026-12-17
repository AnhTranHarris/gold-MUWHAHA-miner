import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,sys,ctypes as C,hashlib,json
import numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parent;T=pathlib.Path('/tmp/range05');sys.path.insert(0,str(B/'HFT_RANGE03'));import prepare as P;import models as M
r=P.r;ptr=P.ptr;L=C.CDLL(str(D/'anticipate.so'));L.bilateral.argtypes=[C.c_void_p]*3+[C.c_int,C.c_void_p,C.c_int,C.c_void_p];L.path.argtypes=[C.c_void_p]*3+[C.c_int,C.c_void_p]
# Predeclare a compact subset of original, side-oriented 161-feature basis. No label-driven feature selection.
SUB=np.array([1+7*k+j for k in range(8) for j in [0,1,2,4,5]]+[81+12*k+j for k in range(4) for j in [0,1,2,5,8,9,10]]+[133,134,135,136,137,138,139,140],dtype=int)

def build(m):
 a=M.load(m);q=r.raw(m);gap=np.ascontiguousarray(np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')],'i4');f=np.ascontiguousarray(a['f'],'i4');n=len(f);sf,ss,se,sv=r.source(m,q,gap);ok=(sv>0)&(sf>0);sf=sf[ok];assert np.array_equal(ss[ok],a['ss']) and np.array_equal(sv[ok],a['sv']) and np.array_equal(q['t'][sf-1],a['st']);d=np.ascontiguousarray(np.r_[f-1,sf-1],'i4');N=len(d);t=q['t'];
 # Last quote at or before each past landmark. Same gap; missing represented by zero delta and indicator.
 idx=[];masks=[]
 for w in [250,1000,3000]:
  j=np.searchsorted(t,t[d]-w,side='right')-1;j=np.maximum(j,0);valid=(t[j]<=t[d]-w)&(gap[j]==gap[d])&(t[d]-w-t[j]<=1500);idx.append(np.where(valid,j,d).astype('i4'));masks.append(valid)
 ix=np.column_stack(idx);va=np.column_stack(masks);u,inv=np.unique(ix.ravel()+1,return_inverse=True);dc,x,g=P.scan(q,u);inv=inv.reshape(N,3);base=np.concatenate([a['z'],a['sz']]);z=[]
 for s in [0,1]:
  old=P.basis(dc,x,g,s)[:,SUB];delta=(base[:,s,SUB][:,None,:]-old[inv])*va[:,:,None];z.append(np.column_stack([delta.reshape(N,-1),va,(t[d,None]-t[ix])/1000.]));
 lead=np.ascontiguousarray(np.stack(z,1),'f4');path=np.zeros((N,70),'f4');L.path(ptr(q),ptr(gap),ptr(d),N,ptr(path));co=np.zeros((N,72),'f4');order=np.argsort(d);sorted_d=np.ascontiguousarray(d[order],'i4');L.bilateral(ptr(q),ptr(gap),ptr(f),n,ptr(sorted_d),N,ptr(co));co=co[np.argsort(order)];
 # Independent scalar and prefix checks on both actual and source anchors.
 checks=0;prefix=0;rng=np.random.default_rng(5500+m)
 for i in rng.choice(N,24,replace=False):
  j=d[i];sel=f[(f<=j)&(gap[f]==gap[j])];v=np.zeros((6,2,6),'f4')
  for k,w in enumerate([250,1000,3000,7000,14000,26500]):
   u0=sel[t[j]-t[sel]<=w];ages=t[j]-t[u0];c=len(u0)
   for s in (0,1):
    cash=(q['b'][j]-q['a'][u0]-2 if s==0 else q['b'][u0]-q['a'][j]-2)/100.;v[k,s]=[np.log1p(c),cash.sum()/max(1,c),(cash>0).sum()/max(1,c),(cash<=-.5).sum()/max(1,c),cash.max(initial=0),(cash*ages/w).sum()/max(1,c)]
  np.testing.assert_allclose(v.ravel(),co[i],rtol=1e-5,atol=1e-6);checks+=72
  pp=np.zeros((1,70),'f4');dd=np.array([j],'i4');L.path(ptr(q[:j+1]),ptr(gap[:j+1]),ptr(dd),1,ptr(pp));np.testing.assert_array_equal(pp[0],path[i]);prefix+=70
 # Exact original generator parity for sampled earlier landmarks on truncated prefix.
 ii=np.sort(rng.choice(len(u),min(12,len(u)),replace=False));d2,x2,g2=P.scan(q[:u[ii[-1]]+1],u[ii]);np.testing.assert_array_equal(d2,dc[ii]);np.testing.assert_array_equal(x2,x[ii]);np.testing.assert_array_equal(g2,g[ii]);prefix+=len(ii)*221
 assert np.isfinite(lead).all() and np.isfinite(path).all() and np.isfinite(co).all()
 np.savez(T/f'lead{m}.npz',lead=lead[:n],slead=lead[n:],path=path[:n],spath=path[n:],co=co[:n],sco=co[n:],valid=va[:n],f=f,ss=a['ss']);p=T/f'lead{m}.npz';(D/f'features_{m}.json').write_text(json.dumps(dict(month=m,paths=n,teacher=N-n,lead_support=va[:n].sum(0).tolist(),scalar_checks=checks,prefix_checks=prefix,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())));print('SEALED FEATURES',m,n,N-n,va[:n].sum(0),flush=True)
if __name__=='__main__':build(int(sys.argv[1]))
