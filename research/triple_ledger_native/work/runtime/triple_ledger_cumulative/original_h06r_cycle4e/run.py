import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,json,itertools
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R'));import research as h
P=C.c_void_p;lib=C.CDLL(str(D/'atlas.so'));lib.atlas.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P];ptr=lambda x:x.ctypes.data
AGES=[1000,3000,5000,10000,15000,20000];HS=[1000,3000,5000,8000];LS=[0,1000];CONFIGS=h.CONFIGS+[h.STRESS,'source'];KEYS=list(itertools.product(AGES,range(2),range(3),range(2),range(3),range(2),range(2),HS,LS));COL=['eligible','known','delta_sum','delta_sq','positive','gain25','loss25','immediate_positive'];IDX=['age_ms','side','state','adverse100','renewal','fib_state','spread_expansion','horizon_ms','latency_ms'];BASE=pd.DataFrame(KEYS,columns=IDX)
def native(q,gap,f,s):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');out=np.zeros((len(KEYS),len(COL)),'i8');obs=np.zeros((len(AGES),2),'i8');lib.atlas(ptr(q),len(q),ptr(gap),ptr(f),ptr(s),len(f),ptr(out),ptr(obs));return out,obs

def independent(q,gap,f,s):
 out=np.zeros((len(KEYS),len(COL)),'i8');obs=np.zeros((len(AGES),2),'i8');lookup={k:i for i,k in enumerate(KEYS)};ts=q['t'];bid=q['b'];ask=q['a']
 for u,side in zip(f,s):
  u=int(u);side=int(side);sg=1-2*side;t0=int(ts[u]);cash=lambda j:int(bid[u]-ask[j]-2 if side else bid[j]-ask[u]-2)
  def fill(r,lat):
   if r>=len(q) or r<=u or ts[r]>t0+29000 or gap[r]!=gap[u]:return None
   e=max(r+1,int(np.searchsorted(ts,ts[r]+lat))) if lat else r+1
   return e if e<len(q) and gap[e]==gap[u] and ts[e]<=t0+30000 else None
  for ai,age in enumerate(AGES):
   obs[ai,0]+=1;j=max(u+1,int(np.searchsorted(ts,t0+age)))
   if j>=len(q) or gap[j]!=gap[u] or ts[j]>t0+age+500:continue
   obs[ai,1]+=1;seq=bid[u]-ask[u:j+1]-2 if side else bid[u:j+1]-ask[u]-2;v=int(seq[-1]);hi=int(seq.max());lo=int(seq.min());st=2 if v>0 else int(np.any(seq>0));ad=int(lo<=-100);rng=max(1,hi-lo)
   j1=max(u,int(np.searchsorted(ts,ts[j]-1000))-1);j3=max(u,int(np.searchsorted(ts,ts[j]-3000))-1);d1=sg*int(ask[j]+bid[j]-ask[j1]-bid[j1]);d3=sg*int(ask[j]+bid[j]-ask[j3]-bid[j3]);ren=2 if d1>0 and d3>0 else 0 if d1<0 and d3<0 else 1;fib=int(1000*(hi-v)>=382*rng) if st==2 else int(1000*(v-lo)>=618*rng);sp=int(ask[j]-bid[j]>ask[u]-bid[u])
   for hz in HS:
    if ts[j]+hz>t0+29000:continue
    r=int(np.searchsorted(ts,ts[j]+hz))
    for lat in LS:
     z=out[lookup[(age,side,st,ad,ren,fib,sp,hz,lat)]];z[0]+=1;e0=fill(j,lat);e1=fill(r,lat)
     if e0 is None or e1 is None:continue
     now,later=cash(e0),cash(e1);d=later-now;z[1:]+=[1,d,d*d,later>0,d>25,d<-25,now>0]
 return out,obs

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];obsrows=[];checks=0;counts={}
 for c in CONFIGS:
  if c=='source':f,s=h.source(m,q)
  else:
   z=h.load_entries(m,c);f,s=z['fill_ordinal'],z['side'];assert np.array_equal(q['t'][f],z['fill_ms']) and np.array_equal(q['b'][f],z['fill_bid_cents']) and np.array_equal(q['a'][f],z['fill_ask_cents'])
  ix=np.sort(np.random.default_rng(16000+m).choice(len(f),min(24,len(f)),False));a,o=native(q,gap,f[ix],s[ix]);b,p=independent(q,gap,f[ix],s[ix]);np.testing.assert_array_equal(a,b);np.testing.assert_array_equal(o,p);checks+=len(ix)*len(AGES)*len(HS)*len(LS)
  a,o=native(q,gap,f,s);z=pd.concat([BASE,pd.DataFrame(a,columns=COL)],axis=1);z=z[z.eligible>0].copy();z.insert(0,'config',c);z.insert(0,'month',m);rows.append(z);obsrows.extend(dict(month=m,config=c,age_ms=age,attempted=int(v[0]),observed=int(v[1])) for age,v in zip(AGES,o));counts[c]=len(f);print(m,c,len(f),int(a[:,1].sum()),flush=True)
 n1=f'atlas_{m}.csv';n2=f'coverage_{m}.csv';pd.concat(rows).to_csv(D/n1,index=False);pd.DataFrame(obsrows).to_csv(D/n2,index=False);(D/f'complete_{m}.json').write_text(json.dumps(dict(month=m,counts=counts,qa_contracts=checks,files={n:h.sha(D/n) for n in [n1,n2]}),indent=2));print('SEALED',m,checks,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
