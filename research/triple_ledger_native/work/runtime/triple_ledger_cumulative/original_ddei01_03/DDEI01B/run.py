import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,numpy as np,pandas as pd,json,importlib.util
D=pathlib.Path(__file__).resolve().parent;B=D.parent
spec=importlib.util.spec_from_file_location('contract4u',B/'H06R4U/run.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u);h=u.h;CF=u.CF;NA=h.NA;P=C.c_void_p;ptr=lambda a:a.ctypes.data
L=C.CDLL(str(D/'lifecycle.so'));L.scan.argtypes=[P,C.c_int,P,P,C.c_int,P,P,P,P,C.c_int];S=7;F=22;Y=8;AGES=[1,3,5,10,15,20,25];W=pathlib.Path('/tmp/h06_work/ddei');W.mkdir(exist_ok=True)
def scan(q,f,s,labels=1):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');y=np.full((n,S,Y),NA,'i4');p=np.zeros((n,5),'i4');L.scan(ptr(q),len(q),ptr(f),ptr(s),n,ptr(x),ptr(o),ptr(y),ptr(p),labels);return x,o,y,p
def ref(m,c):
 r=u.reference(m,c);z=np.load(B/'H06R4X'/f'changes_{m}.npz');key=c+'_ledger_profit';r[z[key+'_index']]=z[key+'_request'];return r

def atlas(q,f,s,r,ex,c,m,z):
 x,o,y,p=z;n=len(f);i=np.arange(n);sel=p[i,1+s];opp=p[i,2-s];strict=p[:,0]>0;rel=np.sign(sel-opp);rows=[]
 for k,age in enumerate(AGES):
  v=x[:,k,0];a=y[:,k];ok=strict&(a[:,0]!=NA)&(o[:,k]>0);state=np.where(v>0,2,np.where(x[:,k,13]>0,1,0));fresh=np.where(s==0,a[:,2]-a[:,3],a[:,3]-a[:,2]);
  for ss in [0,1]:
   for rr in [-1,0,1]:
    for st in [0,1,2]:
     mask=ok&(s==ss)&(rel==rr)&(state==st)
     if not mask.any():continue
     rows.append(dict(month=m,config=c,age=age,side=ss,relation=rr,state=st,n=int(mask.sum()),open_n=int((mask&(o[:,k]<r)&(r>0)).sum()),mark_sum=float(v[mask].sum()),peak_sum=int(sel[mask].sum()),remaining_peak_sum=int(a[mask,0].sum()),future_positive=int((mask&(a[:,0]>0)).sum()),future_gain100=int((mask&(a[:,0]>=np.rint(v*100)+100)).sum()),future_loss100=int((mask&(a[:,1]<=np.rint(v*100)-100)).sum()),favorable_first=int((mask&(a[:,4]==1)).sum()),adverse_first=int((mask&(a[:,4]==-1)).sum()),fresh_superior=int((mask&(fresh>0)).sum()),fresh_inferior=int((mask&(fresh<0)).sum()),fresh_margin_sum=int(fresh[mask].sum()),peak_passed=int((mask&(p[i,3+s]<=f+o[:,k])).sum()),immediate_sum=int(a[mask,5].sum()),end_sum=int(a[mask,7].sum())))
 return rows

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];qa=[]
 for ci,c in enumerate(['source']+CF):
  if c=='source':f,s,e=u.f4.ledger(m,q);r=e-f-1;valid=(r>0)&(q['t'][e]-q['t'][f]<=30000)&(gap[e]==gap[f]);f,s,r=f[valid],s[valid],r[valid]
  else:
   d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];r=ref(m,c);assert np.array_equal(q['t'][f],d['fill_ms'])
  n=len(f);pool=np.arange(n)
  if c!='source':
   with np.load(B/'H06R4U'/f'decisions_{m}.npz') as a:pool=np.setdiff1d(pool,a[c+'_indices'],assume_unique=True)
  ix=np.sort(np.random.default_rng(991000+m+ci*100).choice(pool,min(len(pool),4500 if c==CF[0] else 2000),False));samples=[];checks=0;prefix=0
  for lo in range(0,n,10000):
   hi=min(n,lo+10000);z=scan(q,f[lo:hi],s[lo:hi]);rows.extend(atlas(q,f[lo:hi],s[lo:hi],r[lo:hi],None,c,m,z));ii=ix[(ix>=lo)&(ix<hi)]-lo
   if len(ii):samples.append(tuple(a[ii] for a in z))
  z=tuple(np.concatenate([a[j] for a in samples]) for j in range(4));x,o,y,p=z
  for j,k in zip(np.arange(0,len(ix),max(1,len(ix)//30))[:30],np.arange(30)%S):
   if o[j,k]<=0:continue
   ff=f[ix[j]];jj=ff+o[j,k];xx,oo,_,_=scan(q[:jj+1],f[ix[j:j+1]],s[ix[j:j+1]],0);assert oo[0,k]==o[j,k];np.testing.assert_array_equal(xx[0,k],x[j,k]);prefix+=F
   if y[j,k,0]==NA:continue
   end=np.searchsorted(q['t'],q['t'][ff]+30000,side='right');v=q['b'][jj+1:end]-q['a'][ff]-2 if s[ix[j]]==0 else q['b'][ff]-q['a'][jj+1:end]-2;fb=q['b'][jj+3:end]-q['a'][jj+1]-2;fs=q['b'][jj+1]-q['a'][jj+3:end]-2;assert (v.max(),v.min(),fb.max(),fs.max(),v[0],v[-1])==tuple(y[j,k,[0,1,2,3,5,7]]);checks+=6
  np.savez_compressed(W/f'{m}_{ci}.npz',ix=ix,f=f[ix],s=s[ix],r=r[ix],x=x,o=o,y=y,p=p,day=q['t'][f[ix]]//86400000)
  qa.append(dict(month=m,config=c,entries=n,sampled=len(ix),checks=checks,prefix=prefix));print(m,c,n,checks,flush=True)
 df=pd.DataFrame(rows);cols=['month','config','age','side','relation','state'];df.groupby(cols,as_index=False).sum().to_csv(D/f'atlas_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);(D/f'complete_{m}.json').write_text(json.dumps({p.name:h.sha(p) for p in [D/f'atlas_{m}.csv',D/f'qa_{m}.csv']}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
