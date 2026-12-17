import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW='/tmp/ddei07raw')
import sys,pathlib,ctypes as C,json
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'DDEI06'));import research as R
P=C.c_void_p;ptr=lambda x:x.ctypes.data;L=C.CDLL(str(D/'atlas.so'));L.atlas.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P]
NAMES=['n','reserve','adverse','reserve_ge1','adverse_ge1','premature','excess','early_better','both_ge1','ref_cash','now_cash']
def calc(q,f,s,r):
 f,s,r=[np.ascontiguousarray(x,d) for x,d in [(f,'i4'),(s,'i1'),(r,'i4')]];o=np.zeros((4,2,3,2,2,11),'i8');c=np.zeros(1,'i8');L.atlas(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(o),ptr(c));return o,c[0]
def pycheck(q,gap,f,s,r):
 o=np.zeros((4,2,3,2,2,11),'i8');cnt=0
 for a,side,req in zip(f,s,r):
  end=np.searchsorted(q['t'],q['t'][a]+30000,side='right');
  if end>=len(q) or gap[end]!=gap[a] or end<a+3:continue
  cnt+=1;b=q['b'][a+2:end]-q['a'][a]-2;v=q['b'][a]-q['a'][a+2:end]-2;rel=int(np.sign((v.max()-b.max()) if side else (b.max()-v.max())))+1
  for h,age in enumerate([5000,10000,15000,20000]):
   at=np.searchsorted(q['t'],q['t'][a]+age)
   if at>=end or at>=a+req or q['t'][at]>q['t'][a]+age+500:continue
   requests=np.arange(at,min(end,np.searchsorted(q['t'],q['t'][a]+29000,side='right')))-a
   for l,lat in enumerate([0,1000]):
    rc,rk=R.grade(q,gap,np.array([a]),np.array([side]),np.array([req]),lat)
    if not rk[0]:continue
    vals,ok=R.grade(q,gap,np.full(len(requests),a),np.full(len(requests),side),requests,lat)
    if not len(vals) or not ok[0]:continue
    gain=int(vals[ok].max()-vals[0]);risk=int(vals[0]-vals[ok].min());d=int(vals[0]-rc[0]);pos=int((q['b'][a]-q['a'][at]-2 if side else q['b'][at]-q['a'][a]-2)>0);o[h,side,rel,pos,l]+=[1,gain,risk,gain>=100,risk>=100,max(-d,0),max(d,0),d>0,gain>=100 and risk>=100,int(rc[0]),int(vals[0])]
 return o,cnt

def main(m):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];qa=[]
 for c in R.CF+['source']:
  if c=='source':f,s,r,nver=R.source(m,q,gap)
  else:f,s,r=R.frozen(m,c,q);nver=len(f)
  ix=np.random.default_rng(107+m).choice(len(f),min(128,len(f)),replace=False);a,n=calc(q,f[ix],s[ix],r[ix]);b,n2=pycheck(q,gap,f[ix],s[ix],r[ix]);np.testing.assert_array_equal(a,b);assert n==n2
  o,n=calc(q,f,s,r);qa.append(dict(month=m,config=c,paths=len(f),verified=nver,strict_paths=n,checks=a.size+1));
  for h,side,rel,pos,l in np.ndindex(o.shape[:-1]):rows.append(dict(month=m,config=c,age=[5,10,15,20][h],side=side,rel=rel-1,positive=pos,lat=l*1000,**dict(zip(NAMES,o[h,side,rel,pos,l]))))
  print(m,c,len(f),n,flush=True)
 for name,v in [('atlas',rows),('qa',qa)]:pd.DataFrame(v).to_csv(D/f'{name}_{m}.csv',index=False)
 (D/f'complete_{m}.json').write_text(json.dumps({f'{k}_{m}.csv':R.sha(D/f'{k}_{m}.csv') for k in ['atlas','qa']}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
