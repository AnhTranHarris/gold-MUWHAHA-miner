"""Profit-only contract competition on fixed R64 entry schedules, exact modeled quotes."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C,pathlib,sys,hashlib,zipfile,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent; TMP=pathlib.Path(os.getenv('RANGE_TMP','/tmp/pr_range'));F=pathlib.Path(os.getenv('RANGE_FREEZE','/tmp/ddeiwork/HybridGate_ENTRY_FREEZE_V21_20261128'));sys.path.insert(0,str(F));from load_entries import load_entries,Q
P=C.c_void_p;I=C.c_int;L=C.CDLL(str(D/'engine.so'));L.requests.argtypes=[P,I,P,P,P,I,P,P];L.features.argtypes=[P,I,P,P,P,I,P];ptr=lambda a:a.ctypes.data
DIMS=82; A=21; LAT=[0,250,1000]; TARGETS=np.array([0,25,50,75,100,150,200,300,500,700,1000,25,50,75,100,150,200,300,500,700,1000]); CFG='R64 balanced'
def raw(m):
 p=TMP/'raw'/f'month{m:02}.bin';pins={pathlib.Path(n).name:h for h,n in [x.split() for x in (F/'audit/RAW_QUOTES.sha256').read_text().splitlines()]};assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==pins[p.name];return np.memmap(p,dtype=Q,mode='r')
def load(m,q,c=CFG):
 z=load_entries(m,c);f=np.ascontiguousarray(z['fill_ordinal'],'i4');s=np.ascontiguousarray(z['side'],'i1');assert np.array_equal(q['t'][f],z['fill_ms']) and np.array_equal(q['b'][f],z['fill_bid_cents']) and np.array_equal(q['a'][f],z['fill_ask_cents']);r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');
 for folder,key in [('H06R4S',c+'_ledger_race_profit'),('H06R4X',c+'_ledger_profit')]:
  with np.load(B/folder/f'changes_{m}.npz') as z:
   if key+'_index' in z:r[z[key+'_index']]=z[key+'_request']
 return f,s,r

def grade(q,g,f,s,r):
 t=q['t'];tm=r<0;rt=t[f].copy();rt[tm]+=-r[tm]-1;rt[~tm]=t[r[~tm]];assert np.all((rt>=t[f])&(rt-t[f]<=26500));start=np.searchsorted(t,rt,side='right');start[~tm]=r[~tm]+1;v=[];k=[];ex=[];late=[]
 for lat in LAT:
  e=np.maximum(start,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(t)-1);cov=(e<len(t))&(g[ee]==g[f]);age=t[ee]-t[f];ok=cov&(age<30000);v.append(np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2));k.append(ok);ex.append(ee);late.append(cov&~ok)
 return np.stack(v,1),np.stack(k,1),np.stack(ex,1),np.stack(late,1)
def source(m,q,g):
 p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
 with zipfile.ZipFile(p) as z:
  n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','exit_quote_ordinal','entry_time_msc','exit_time_msc','entry_bid_usd','entry_ask_usd','exit_bid_usd','exit_ask_usd','side'])
 f=(a.entry_quote_ordinal.to_numpy()-1).astype('i4');e=(a.exit_quote_ordinal.to_numpy()-1).astype('i4');s=(a.side=='SELL').to_numpy().astype('i1');assert np.array_equal(q['t'][f],a.entry_time_msc) and np.array_equal(q['t'][e],a.exit_time_msc);assert np.array_equal(q['b'][f],np.rint(a.entry_bid_usd*100)) and np.array_equal(q['a'][f],np.rint(a.entry_ask_usd*100)) and np.array_equal(q['b'][e],np.rint(a.exit_bid_usd*100)) and np.array_equal(q['a'][e],np.rint(a.exit_ask_usd*100));v=np.where(s==0,q['b'][e]-q['a'][f]-2,q['b'][f]-q['a'][e]-2);ok=(e>f+1)&(q['t'][e]-q['t'][f]<30000)&(g[e]==g[f]);f,s,e,v=f[ok],s[ok],e[ok],v[ok];return f,s,e,v

def prepare(m):
 q=raw(m);g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];f,s,r=load(m,q);n=len(f);anc=np.full((n,2),-1,'i4');req=np.empty((n,2,A),'i4');L.requests(ptr(q),len(q),ptr(f),ptr(s),ptr(r),n,ptr(anc),ptr(req));sf,ss,se,sv=source(m,q,g);sa=np.full((len(sf),2),-1,'i4');sa[:,0]=sf;st=np.searchsorted(q['t'],q['t'][sf]+500);ok=(st<se)&(st<len(q));sa[ok,1]=st[ok];ff=np.concatenate([f,sf]);sides=np.concatenate([s,ss]);aa=np.concatenate([anc,sa]);xx=np.zeros((len(ff),2,DIMS),'f4');L.features(ptr(q),len(q),ptr(ff),ptr(sides),ptr(aa),len(ff),ptr(xx));x=xx[:n];sx=xx[n:];assert np.isfinite(xx).all();y=np.zeros((n,2,A,3),'i4');k=np.zeros_like(y,dtype=bool)
 for a in range(A):
  for j in range(2):
   y[:,j,a],k[:,j,a],_,_=grade(q,g,f,s,req[:,j,a]);
 # independently verify preserved strict baseline against archived full replay
 hist=pd.read_csv(B/'HFT04/window'/f'deadline_full_{m}.csv');hist=hist[(hist.ci==1)&(hist.cutoff_ms==26500)].sort_values('lat');assert np.array_equal((y[:,0,0]*k[:,0,0]).sum(0),hist.cash) and np.array_equal(k[:,0,0].sum(0),hist.known)
 # independent scalar request/feature causality checks
 rng=np.random.default_rng(m+113);checks=0;prefix=0
 for i in rng.choice(n,min(n,24),replace=False):
  for j in range(2):
   a=anc[i,j];
   if a<0:continue
   zz=np.zeros((1,2,DIMS),'f4');single=np.array([[a,-1]],'i4');L.features(ptr(q),int(a+1),ptr(f[i:i+1]),ptr(s[i:i+1]),ptr(single),1,ptr(zz));np.testing.assert_array_equal(zz[0,0],x[i,j]);prefix+=DIMS
   end= req[i,j,0] if req[i,j,0]>=0 else np.searchsorted(q['t'],q['t'][f[i]]+26500)-1
   for b in [1,4,8,11,17,20]:
    want=req[i,j,0];last=max(a,f[i]+1)
    for u in range(last,end+1):
     if q['t'][u]-q['t'][u-1]>2000:break
     mark=q['b'][u]-q['a'][f[i]]-2 if s[i]==0 else q['b'][f[i]]-q['a'][u]-2
     if mark>=TARGETS[b]+(15 if b>=11 else 0):want=u;break
    assert want==req[i,j,b];checks+=1
 np.savez(TMP/f'prepared_{m}.npz',f=f,s=s,anc=anc,req=req,x=x,y=y,k=k,ts=q['t'][f],sx=sx,ss=ss,sv=sv,sa=sa,sts=q['t'][sf]);(D/f'qa_{m}.json').write_text(json.dumps(dict(month=m,n=n,source=len(sf),prefix=prefix,contract_checks=checks,base_parity=3,known=k[:,0,0].sum(0).tolist())))
 print('prepared',m,n,len(sf),'fixed nominal',[(int(TARGETS[a]),int((y[:,0,a,0]*k[:,0,a,0]).sum())) for a in range(11)],flush=True)

if __name__=='__main__':prepare(int(sys.argv[1]))
