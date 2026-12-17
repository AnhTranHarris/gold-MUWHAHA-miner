import os,sys,json,hashlib,zipfile,pathlib,ctypes as C
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;FZ=B/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(FZ));from load_entries import load_entries,Q
H=B/'HybridGate_H03_COMPETING_LIFECYCLE';H1=B/'HybridGate_H01_LIFECYCLE';RAW=pathlib.Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'));NA=-1000000000;S=5;A=8;F=28;FF=40;lib=C.CDLL(str(D/'engine.so'));lib.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]+[C.c_void_p]*6
ptr=lambda x:x.ctypes.data
POL={'market_all':([0,1,2,3,4,5],False),'market_brackets':([2,3,4,5],False),'market_harvest':([0],False),'market_risk':([0,1,2,3,4,5],True),'tp_proxy':([6,7],False),'mixed_tp_proxy':(list(range(A)),False)}
CONFIGS=['R99 broad','R64 balanced','R61 broad'];TH=[5,10,20,35,60,100];
def raw(m):return np.memmap(RAW/f'month{m:02}.bin',dtype=Q,mode='r')
def read(m,config):
 a=load_entries(m,config);f=a['fill_ordinal'].copy();s=a['side'].copy();q=raw(m);assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['b'][f],a['fill_bid_cents']) and np.array_equal(q['a'][f],a['fill_ask_cents']);
 if config=='R99 broad':r=np.load(H/f'refine_decisions_{m}.npz')['ordered_initial'].copy()
 else:r=np.load(H1/f'decisions_{m:02}.npz')[config.replace(' ','_')+'_timer28_request'].copy()
 return q,f,s,r.astype('i2')
def scan(q,f,s,r):
 n=len(f);x=np.zeros((n,S,F),'f4');req=np.full((n,S,A),-1,'i4');cash=np.full_like(req,NA);target=np.full_like(req,NA);stage=np.full((n,S),-1,'i4');diag=np.zeros((n,22),'i8');lib.scan(ptr(q),len(q),ptr(f),ptr(s),ptr(r),n,*map(ptr,(x,req,cash,target,stage,diag)));return x,req,cash,target,stage,diag
def gaps(q):g=np.zeros(len(q),'i4');g[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');return g
def grade(q,g,f,s,req,target=None,lat=0):
 r=f+req.astype('i4'); rr=np.clip(r,0,len(q)-1);e=r+1
 if lat:e=np.maximum(e,np.searchsorted(q['t'],q['t'][rr]+lat))
 tp=np.zeros(len(f),bool) if target is None else target!=NA;e=np.where(tp,r,e);ee=np.clip(e,0,len(q)-1);known=(req>0)&(e<len(q))&(q['t'][ee]-q['t'][f]<=30000)&(g[ee]==g[f]);v=np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2);v=np.where(tp,target,v) if target is not None else v;return np.where(known,v,0).astype('i8'),known,ee

def basis(x):return np.concatenate((x,x[...,1:13]**2),axis=-1)
def fit(q,f,s,r,data,split):
 x,req,cash,target,stage,diag=data;g=gaps(q);v,k,_=grade(q,g,f,s,r);co=np.zeros((S,6,A,FF));risk=np.zeros_like(co);enabled=np.zeros((S,6,A),bool);rows=[]
 for j in range(S):
  st=np.where(x[:,j,25]>0,2,np.where(x[:,j,24]>0,1,0));xx=basis(x[:,j]);
  for c in range(6):
   use=(s==c//3)&(st==c%3)&(stage[:,j]>0)&(diag[:,20]==1)&k&(q['t'][f]<split-30000);idx=np.flatnonzero(use)[::2];
   for a in range(A):
    ii=idx[cash[idx,j,a]!=NA];N=len(ii);rows.append((j,c,a,N));
    if N<150:continue
    z=xx[ii].astype('f8');y=cash[ii,j,a].astype('f8')-v[ii];reg=np.eye(FF)*max(8,N*.001);reg[0,0]=.01;M=z.T@z+reg;co[j,c,a]=np.linalg.solve(M,z.T@np.clip(y,-1000,1000));risk[j,c,a]=np.linalg.solve(M,z.T@((cash[ii,j,a]<=-200).astype('f8')-(v[ii]<=-200)));enabled[j,c,a]=True
 return co,risk,enabled,rows

def predict(x,stage,s,co,risk,en,acts,penalty):
 n=len(s);score=np.full((n,S),-np.inf);action=np.full((n,S),-1,'i1');
 for j in range(S):
  state=np.where(x[:,j,25]>0,2,np.where(x[:,j,24]>0,1,0));z=basis(x[:,j]);
  for c in range(6):
   ii=np.flatnonzero((s==c//3)&(state==c%3)&(stage[:,j]>0));aa=np.array([a for a in acts if en[j,c,a]],dtype='i4');
   if not len(ii) or not len(aa):continue
   p=z[ii]@co[j,c,aa].T
   if penalty:p-=100*(z[ii]@risk[j,c,aa].T)
   b=p.argmax(1);score[ii,j]=p[np.arange(len(ii)),b];action[ii,j]=aa[b]
 return score,action

def select(r,data,score,action,threshold):
 _,req,cash,target,stage,diag=data;ok=score>threshold;j=ok.argmax(1);has=ok.any(1);ii=np.arange(len(r));a=np.maximum(action[ii,j],0);out=np.where(has,req[ii,j,a],r).astype('i4');tp=np.where(has,target[ii,j,a],NA).astype('i4');return out,tp,np.where(has,j,-1).astype('i1'),np.where(has,a,-1).astype('i1')

def diagnostics(diag,config,m):
 z=diag[diag[:,20]==1];rows=[]
 for i,l in enumerate([0,100,250,500]):
  a=z[:,i*5:i*5+5];valid=a[:,0]!=NA;rows.append(dict(month=m,config=config,latency_ms=l,strict=len(z),oracle_valid=int(valid.sum()),oracle_cents=int(a[valid,0].sum()),oracle_wins=int((a[:,0]>0).sum()),original_cents=int(z[:,21].sum()),original_wins=int((z[:,21]>0).sum()),positive_trigger=int(a[:,1].sum()),positive_preserved=int(a[:,2].sum()),mark_delta_cents=int(a[:,3].sum()),eligible=int(a[:,4].sum())))
 return rows

def run(m):
 co=np.zeros((S,6,A,FF));risk=np.zeros_like(co);en=np.zeros((S,6,A),bool);threshold={k:np.inf for k in POL};cal=[];fitrows=[]
 if m>1:
  q,f,s,r=read(m-1,CONFIGS[0]);d=scan(q,f,s,r);days=q['t'][f]//86400000;ds=np.unique(days);split=int(ds[max(1,int(len(ds)*.65))]*86400000);co,risk,en,fitrows=fit(q,f,s,r,d,split);g=gaps(q);base,bk,_=grade(q,g,f,s,r);val=q['t'][f]>=split;ud=np.unique(days[val]);
  for name,(acts,pen) in POL.items():
   score,action=predict(d[0],d[4],s,co,risk,en,acts,pen);best=0
   for th in TH:
    rq,tp,j,a=select(r,d,score,action,th);v,k,_=grade(q,g,f,s,rq,tp);mask=val&(j>=0);common=mask&k&bk;diff=v[common]-base[common];daily=np.array([diff[days[common]==i].sum() for i in ud]);lcb=daily.mean()-daily.std(ddof=1)/np.sqrt(len(daily));added=int((mask&bk&~k).sum());delta=int(diff.sum());cal.append(dict(month=m,policy=name,threshold=th,common=int(common.sum()),delta_cents=delta,added=added,lcb=lcb));
    if common.sum()>=40 and added==0 and lcb>0 and delta>best:best=delta;threshold[name]=th
  del d,q,g
 rows=[];diags=[];save={};qa=[]
 for config in CONFIGS:
  q,f,s,r=read(m,config);g=gaps(q);d=scan(q,f,s,r);diags+=diagnostics(d[5],config,m);base,bk,_=grade(q,g,f,s,r);assert np.array_equal(q['t'][f],load_entries(m,config)['fill_ms']);
  # All candidate economic labels checked independently, including conservative capped target proxy.
  checks=0
  for j in range(S):
   for a in range(A):
    v,k,e=grade(q,g,f,s,d[1][:,j,a],d[3][:,j,a]);assert np.array_equal(k,d[2][:,j,a]!=NA),(m,config,j,a);assert np.array_equal(v[k],d[2][:,j,a][k]);checks+=len(f)
  # independent physical prefix scan: observed stages and features must match on truncated data
  cut=int(f[len(f)//2]);nn=np.searchsorted(f,cut);pp=scan(q[:cut],f[:nn],s[:nn],r[:nn]);mask=(pp[4]>0);assert np.array_equal(pp[4][mask],d[4][:nn][mask]);assert np.array_equal(pp[0][mask],d[0][:nn][mask]);assert np.array_equal(pp[4]>0,(d[4][:nn]>0)&(f[:nn,None]+d[4][:nn]<cut));qa.append(dict(month=m,config=config,candidate_checks=checks,prefix_features=int(mask.sum()*F)))
  policies={'reference':(r.astype('i4'),np.full(len(f),NA,'i4'),np.full(len(f),-1,'i1'),np.full(len(f),-1,'i1'))}
  for name,(acts,pen) in POL.items():
   score,action=predict(d[0],d[4],s,co,risk,en,acts,pen);policies[name]=select(r,d,score,action,threshold[name])
  # Fixed first available 5s stage bracket, diagnostic only.
  for name,a in [('fixed_market_bracket',2),('fixed_tp_proxy',6)]:
   ok=d[4][:,2]>0;policies[name]=(np.where(ok,d[1][:,2,a],r),np.where(ok,d[3][:,2,a],NA),np.where(ok,2,-1).astype('i1'),np.where(ok,a,-1).astype('i1'))
  for name,(rq,tp,j,a) in policies.items():
   v,k,e=grade(q,g,f,s,rq,tp);both=k&bk;vs,ks,_=grade(q,g,f,s,rq,tp,250);bs,bks,_=grade(q,g,f,s,r,None,250);lc=ks&bks;
   for side in [-1,0,1]:
    mask=np.ones(len(f),bool) if side<0 else s==side;z=k&mask;c=both&mask;w=ks&mask;cc=lc&mask
    rows.append(dict(month=m,config=config,policy=name,side=side,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(v>0)).sum()),net_cents=int(v[z].sum()),loss2=int((z&(v<=-200)).sum()),loss5=int((z&(v<=-500)).sum()),changed=int((mask&(j>=0)).sum()),tp_proxy_fills=int((z&(tp!=NA)).sum()),common=int(c.sum()),delta_cents=int((v[c]-base[c]).sum()),unresolved_added=int((mask&bk&~k).sum()),stress250_known=int(w.sum()),stress250_net=int(vs[w].sum()),stress250_common_delta=int((vs[cc]-bs[cc]).sum())))
   # offsets compressed; target separate only if TP proxy, policy choice saved for exact reproducibility
   key=config.replace(' ','_')+'__'+name;save[key+'__request']=rq.astype('i4');save[key+'__target']=tp.astype('i4');save[key+'__stage']=j;save[key+'__action']=a
  print(m,config,len(f),flush=True);del d,pp,q,g,policies
 # independent source-anchor liquidity comparison; no source exit/target used.
 q=raw(m);zp=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
 with zipfile.ZipFile(zp) as zz:
  n=next(x for x in zz.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(zz.open(n),usecols=['entry_quote_ordinal','entry_time_msc','entry_bid_usd','entry_ask_usd','side']);f=(a.entry_quote_ordinal.to_numpy()-1).astype('i4');s=(a.side=='SELL').to_numpy().astype('i1');assert np.array_equal(q['t'][f],a.entry_time_msc);assert np.array_equal(q['b'][f],np.rint(a.entry_bid_usd*100)) and np.array_equal(q['a'][f],np.rint(a.entry_ask_usd*100));
 r=np.full(len(f),-1,'i2');d=scan(q,f,s,r);diags+=diagnostics(d[5],'source anchors',m);del d
 np.savez_compressed(D/f'decisions_{m}.npz',**save);np.savez_compressed(D/f'model_{m}.npz',co=co,risk=risk,enabled=en,threshold=np.array(list(threshold.values())));pd.DataFrame(rows).to_csv(D/f'month_{m}.csv',index=False);pd.DataFrame(diags).to_csv(D/f'liquidity_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);pd.DataFrame(cal,columns=['month','policy','threshold','common','delta_cents','added','lcb']).to_csv(D/f'cal_{m}.csv',index=False);pd.DataFrame(fitrows,columns=['stage','group','action','rows']).to_csv(D/f'fit_{m}.csv',index=False);names=[f'{k}_{m}.{ext}' for k,ext in [('decisions','npz'),('model','npz'),('month','csv'),('liquidity','csv'),('qa','csv'),('cal','csv'),('fit','csv')]];(D/f'completed_{m}.json').write_text(json.dumps({k:hashlib.file_digest(open(D/k,'rb'),'sha256').hexdigest() for k in names},indent=2));print('complete',m,threshold,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
