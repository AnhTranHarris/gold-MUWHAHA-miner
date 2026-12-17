import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,numpy as np,pandas as pd,json,importlib.util
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R4F'));import run as f4
h=f4.h;CF=f4.CF;P=C.c_void_p;ptr=lambda x:x.ctypes.data;L=C.CDLL(str(D/'race.so'));L.scan.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P,P,C.c_int]
A=7;F=12;K=3;LAT=[0,250,1000];AGES=[1000,3000,5000,10000,15000,20000,25000];SCALES=[50,100,200];NA=-1000000000;W=pathlib.Path('/tmp/h06_work/4q');W.mkdir(exist_ok=True)
def scan(q,gap,f,s,r,labels=True):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.ascontiguousarray(r,'i4');x=np.zeros((len(f),A,F),'f4');o=np.full((len(f),A),-1,'i4');y=np.full((len(f),A,K,3,4),NA,'i4');L.scan(ptr(q),len(q),ptr(gap),ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(o),ptr(y),int(labels));return x,o,y

def verify(q,gap,f,s,r,x,o,y):
 # independent scalar labels and physically truncated prefixes on deterministic paths.
 checks=0;prefix=0
 for i in np.arange(0,len(f),max(1,len(f)//12))[:12]:
  for a in np.flatnonzero(o[i]>0):
   k=int(f[i]+o[i,a]);end=q['t'][f[i]]+30000;hi=np.searchsorted(q['t'],end,side='right');vv=lambda j: int(q['b'][f[i]]-q['a'][j]-2 if s[i] else q['b'][j]-q['a'][f[i]]-2);v=vv(k);assert round(x[i,a,0]*100)==v
   for b,d in enumerate(SCALES):
    up=v+d if v>0 else d;dn=v-d;hit=-1;event=0
    for j in range(k+1,hi):
     if gap[j]!=gap[f[i]]:event=3;break
     w=vv(j)
     if w>=up or w<=dn:hit=j;event=1 if w>=up else 2;break
    if hit<0 and (hi>=len(q) or gap[hi]!=gap[f[i]]):event=3
    for l,lat in enumerate(LAT):
     e=event;want=np.array([e,NA,NA,NA]);
     if hit>=0:
      z=max(hit+1,np.searchsorted(q['t'],q['t'][hit]+lat)) if lat else hit+1
      if z>=len(q) or q['t'][z]>end or gap[z]!=gap[f[i]]:want[0]=3
      else:
       w=vv(z);want=np.array([e,w,q['t'][z]-q['t'][k],int(w>=up if e==1 else w<=dn)])
     np.testing.assert_array_equal(y[i,a,b,l],want);checks+=4
  if np.any(o[i]>0):
   cut=f[i]+o[i,np.flatnonzero(o[i]>0)[len(np.flatnonzero(o[i]>0))//2]]+1;xx,oo,_=scan(q[:cut],gap[:cut],f[i:i+1],s[i:i+1],r[i:i+1],False);ok=oo[0]>0;np.testing.assert_array_equal(oo[0,ok],o[i,ok]);np.testing.assert_array_equal(xx[0,ok],x[i,ok]);prefix+=int(ok.sum())*F
 return checks,prefix

def aggregate(x,o,y,s,kind):
 i,a=np.where(o>0);g=s[i]*3+x[i,a,11].astype('i4');rows=[];kk=kind[i]
 for b,d in enumerate(SCALES):
  for l,lat in enumerate(LAT):
   z=y[i,a,b,l];code=((kk*6+g)*A+a)*4+z[:,0];n=np.bincount(code,minlength=4*6*A*4);mt=z[:,1]!=NA;cash=np.bincount(code[mt],weights=z[mt,1],minlength=len(n));time=np.bincount(code[mt],weights=z[mt,2],minlength=len(n));ret=np.bincount(code[mt],weights=z[mt,3],minlength=len(n));
   for k in np.flatnonzero(n):rows.append((k//(6*A*4),(k//(A*4))%6,AGES[(k//4)%A],d,lat,k%4,int(n[k]),int(cash[k]),int(time[k]),int(ret[k])))
 return rows
COLS=['entry_class','group','age_ms','barrier_cents','lat','event','n','cash_cents','elapsed_ms','maintained']
def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');sf,ss,se=f4.ledger(m,q);valid=(se>sf+1)&(q['t'][se]-q['t'][sf]<=30000)&(gap[se]==gap[sf]);allrows=[];qa=[]
 for c in ['source']+CF:
  if c=='source':f,s,r=sf[valid],ss[valid],se[valid]-sf[valid]-1;kind=np.zeros(len(f),'i1')
  else:
   d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');assert np.array_equal(q['t'][f],d['fill_ms']);kind=np.zeros(len(f),'i1')
   if c=='R99 broad':
    with np.load(B/'H06R4P'/f'trace_{m}.npz') as z:
     assert np.array_equal(f,z['f']) and np.array_equal(s,z['side']);kind=np.where(z['fallback'],0,np.where(z['parent']<0,2,np.where(z['parent']!=s,3,1))).astype('i1')
  # deterministic sample for subsequent policy research; full atlas otherwise.
  n=6000 if c=='R99 broad' else 2000;sample=np.sort(np.random.default_rng(45100+m+100*(['source']+CF).index(c)).choice(len(f),min(n,len(f)),False));save={k:[] for k in ['x','o','y','f','s','r','kind','ix']};rows=[];checks=prefix=events=0
  for lo in range(0,len(f),10000):
   hi=min(lo+10000,len(f));sl=slice(lo,hi);x,o,y=scan(q,gap,f[sl],s[sl],r[sl]);rows+=aggregate(x,o,y,s[sl],kind[sl]);events+=int((o>0).sum());ii=sample[(sample>=lo)&(sample<hi)]-lo
   if len(ii):
    for k,a in [('x',x[ii]),('o',o[ii]),('y',y[ii]),('f',f[sl][ii]),('s',s[sl][ii]),('r',r[sl][ii]),('kind',kind[sl][ii]),('ix',ii+lo)]:save[k].append(a)
   if lo==0:checks,prefix=verify(q,gap,f[sl],s[sl],r[sl],x,o,y)
  z=pd.DataFrame(rows,columns=COLS).groupby(COLS[:6],as_index=False).sum();z.insert(0,'config',c);z.insert(0,'month',m);allrows.append(z);qa.append(dict(month=m,config=c,paths=len(f),events=events,labels=checks,prefix=prefix,ledger_rows=len(sf) if c=='source' else 0));np.savez_compressed(W/f'{m}_{(["source"]+CF).index(c)}.npz',**{k:np.concatenate(v) for k,v in save.items()});print(m,c,len(f),events,flush=True)
 pd.concat(allrows).to_csv(D/f'atlas_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in [f'atlas_{m}.csv',f'qa_{m}.csv']}))
if __name__=='__main__':main(int(sys.argv[1]))
