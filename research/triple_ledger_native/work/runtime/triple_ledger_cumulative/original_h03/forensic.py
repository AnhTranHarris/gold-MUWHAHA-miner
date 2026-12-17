import numpy as np,pandas as pd,ctypes as C,sys,pathlib,os,zipfile,json,hashlib
D=pathlib.Path(__file__).resolve().parent;B=D.parent;FZ=B/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(FZ));from load_entries import load_entries,Q
lib=C.CDLL(str(D/'forensic.so'));lib.cols.restype=C.c_int;lib.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p];ptr=lambda x:x.ctypes.data;raw=pathlib.Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'));NA=np.iinfo('i4').min
m=int(sys.argv[1]);q=np.memmap(raw/f'month{m:02}.bin',dtype=Q,mode='r');t=q['t'];a=load_entries(m,'R99 broad');z=zipfile.ZipFile(next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip')));nn=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));L=pd.read_csv(z.open(nn),usecols=['entry_quote_ordinal','side']);rows=[];ceiling=[];qa=[]
for name,f,s in [('R99',a['fill_ordinal'],a['side']),('source',L.entry_quote_ordinal.to_numpy()-1,(L.side=='SELL').to_numpy())]:
 f=np.ascontiguousarray(f,dtype='i4');s=np.ascontiguousarray(s,dtype='i1');X=np.empty((len(f),lib.cols()),dtype='i4');lib.scan(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(X));strict=X[:,0]==1
 for sd in [-1,0,1]:
  mask=strict&((s==sd) if sd>=0 else True);ev=mask&(X[:,2]!=NA);ceiling.append(dict(month=m,source=name,side=sd,n=int(mask.sum()),event_known=int(ev.sum()),tick_wins=int((mask&(X[:,1]>0)).sum()),event_wins=int((ev&(X[:,2]>0)).sum()),tick_net=int(X[mask,1].astype('i8').sum()),event_net=int(X[ev,2].astype('i8').sum()),tick_common_net=int(X[ev,1].astype('i8').sum()),events=int(X[ev,3].astype('i8').sum())))
  for k,age in enumerate([5,10,15,20]):
   z0=X[:,4+k*13:4+(k+1)*13];
   for st in range(3):
    zz=mask&(z0[:,0]==st);p=z0[zz];firstadv=p[:,10]==2;rows.append(dict(month=m,source=name,side=sd,age=age,state=st,n=len(p),fav3=int((p[:,3]==1).sum()),adv3=int((p[:,3]==2).sum()),fav8=int((p[:,4]==1).sum()),adv8=int((p[:,4]==2).sum()),fav_any=int(p[:,5].sum()),adv_any=int(p[:,6].sum()),fav_first_any=int((p[:,10]==1).sum()),adv_first_any=int(firstadv.sum()),adv_first_then_fav=int((firstadv&(p[:,7]==1)).sum()),next_after_boundary_known=int((p[:,12]!=NA).sum()),next_after_boundary_net=int(p[p[:,12]!=NA,12].astype('i8').sum())))
 # Independent Python scalar cross-check of all output fields on random actual paths.
 rng=np.random.default_rng(30200+m);checks=0
 for i in rng.choice(len(f),min(180,len(f)),replace=False):
  u=int(f[i]);end=int(np.searchsorted(t,t[u]+30000,side='right'));ok=end<len(q) and end>u+1 and np.max(np.diff(t[u:end+1]))<=2000;assert X[i,0]==ok;checks+=1
  if not ok:continue
  p=(q['b'][u]-q['a'][u:end]-2 if s[i] else q['b'][u:end]-q['a'][u]-2).astype('i8');tt=t[u:end]-t[u];assert X[i,1]==p[1:].max();last=0;best=NA;events=0;base=np.flatnonzero(tt>=28000);b=base[0] if len(base) else len(p)-1
  for j in range(1,min(b+1,len(p)-1)):
   if j==b or tt[j]-tt[last]>=100 or abs(p[j]-p[last])>=8 or (p[j]>0)!=(p[last]>0):best=max(best,int(p[j+1]));events+=1;last=j
  assert X[i,2]==best and X[i,3]==events;checks+=3
  for k,age in enumerate([5000,10000,15000,20000]):
   j=int(np.searchsorted(tt,age));z0=X[i,4+k*13:4+(k+1)*13];
   if j>=len(p)-1:assert np.all(z0==NA);checks+=13;continue
   v=p[j];h=p[:j+1].max();st=2 if v>0 else 1 if h>0 else 0;up=h+20 if st==2 else 1;dn=v-(50 if st==2 else 100);later=p[j+1:];aa=np.flatnonzero(later>=up);bb=np.flatnonzero(later<=dn);a1=aa[0] if len(aa) else 10**9;b1=bb[0] if len(bb) else 10**9;ix=min(a1,b1);typ=1 if a1<b1 else 2 if b1<a1 else -1;offset=ix+j+1 if typ>0 else -1;duration=tt[offset]-tt[j] if offset>=0 else -1;expect=[st,v,h,typ if typ>0 and duration<=3000 else 0,typ if typ>0 and duration<=8000 else 0,int(len(aa)>0),int(len(bb)>0),int(len(aa)>0 and len(bb)>0 and aa[-1]>bb[0]),later.max(),later.min(),typ,duration,p[offset+1] if offset>=0 and offset+1<len(p) else NA];assert np.array_equal(z0,expect),(name,m,i,age,z0,expect);checks+=13
 qa.append(dict(month=m,source=name,paths=len(f),strict=int(strict.sum()),scalar_comparisons=checks))
pd.DataFrame(rows).to_csv(D/f'forensic_{m}.csv',index=False);pd.DataFrame(ceiling).to_csv(D/f'ceiling_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'forensic_qa_{m}.csv',index=False);print(m,qa,flush=True)
