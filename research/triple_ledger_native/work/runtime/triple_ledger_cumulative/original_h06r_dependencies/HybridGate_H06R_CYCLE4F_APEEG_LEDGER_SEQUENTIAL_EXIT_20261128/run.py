import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,sys,ctypes as C,numpy as np,pandas as pd,zipfile,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R'));import research as h
P=C.c_void_p;lib=C.CDLL(str(D/'exit.so'));lib.scan.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P,P,P,P,P];lib.exit_features.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P]
S,F,NA=28,29,h.NA;CF=h.CONFIGS+[h.STRESS];MODES=['tick','structural','ledger','dual'];LAT=[0,250,1000];W=pathlib.Path('/tmp/h06_work/4f');W.mkdir(exist_ok=True);ptr=lambda x:x.ctypes.data

def ledger(m,q):
 p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
 with zipfile.ZipFile(p) as z:
  n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','exit_quote_ordinal','entry_time_msc','exit_time_msc','entry_bid_usd','entry_ask_usd','exit_bid_usd','exit_ask_usd','side'])
 f=(a.entry_quote_ordinal.to_numpy()-1).astype('i4');e=(a.exit_quote_ordinal.to_numpy()-1).astype('i4');s=(a.side=='SELL').to_numpy().astype('i1')
 for idx,prefix in [(f,'entry'),(e,'exit')]:
  assert np.array_equal(q['t'][idx],a[prefix+'_time_msc']) and np.array_equal(q['b'][idx],np.rint(a[prefix+'_bid_usd']*100)) and np.array_equal(q['a'][idx],np.rint(a[prefix+'_ask_usd']*100))
 return f,s,e

def extract(q,gap,f,s):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');g=np.full((n,S),-1,'i1');y=np.full((n,S,3),NA,'i4');oracle=np.full(n,NA,'i4');term=np.full(n,-1,'i4');lib.scan(ptr(q),len(q),ptr(gap),ptr(f),ptr(s),n,ptr(x),ptr(o),ptr(g),ptr(y),ptr(oracle),ptr(term));return x,o,g,y,oracle,term

def basis(x,mode):
 z=x[:,:13] if mode=='tick' else x
 return np.column_stack([z,z[:,2:9]**2,z[:,2:3]*z[:,[5,6,7,8,9]]]).astype('f4')
def ridge(x,y):
 if len(x)<80:return np.zeros((x.shape[1],y.shape[1] if y.ndim>1 else 1),'f4')
 if y.ndim==1:y=y[:,None]
 a=x.T@x;a.flat[::len(a)+1]+=max(8,len(x)*.004);return np.linalg.solve(a,x.T@y).astype('f4')
def teach(d,sr,fit):
 x,o,g,y,oracle,term=d;co=np.zeros((6,basis(x[0,:1],'ledger').shape[1],2),'f4')
 for k in range(6):
  i,j=np.where(fit[:,None]&(g==k)&(y[:,:,0]!=NA)&(sr[:,None]>0));z=basis(x[i,j],'ledger');v=y[i,j,0];lab=np.column_stack([(v>0)&(v>=oracle[i]-25),(v>0)&(np.abs(o[i,j]-sr[i])<=2)]).astype('f4');co[k]=ridge(z,lab)
 return co

def memory(d,own,fit):
 x,o,g,y,oracle,term=d;co=np.zeros((6,basis(x[0,:1],'ledger').shape[1],3),'f4');req,cash,known=own;counts=[]
 for k in range(6):
  i,j=np.where(fit[:,None]&(g==k)&(y[:,:,0]!=NA)&known[:,None]&(o<req[:,None]));z=basis(x[i,j],'ledger');v=y[i,j,0];co[k,:,0]=ridge(z,np.clip(cash[i]-v,-1000,1000))[:,0];co[k,:,1]=ridge(z,(cash[i]>0).astype('f4'))[:,0]
  # Positive-only corrective rows: never a loss, superior to own matured exit.
  ii,jj=np.where(fit[:,None]&(g==k)&(y[:,:,0]>0)&known[:,None]&(y[:,:,0]>cash[:,None]+25));zz=basis(x[ii,jj],'ledger');co[k,:,2]=ridge(zz,np.clip(y[ii,jj,0]-cash[ii],0,1000))[:,0];counts.append([k,len(i),len(ii)])
 return co,counts

def transform(x,k,mode,t,m):
 z=basis(x,mode)
 if mode in ('ledger','dual'):z=np.column_stack([z,np.clip(basis(x,'ledger')@t[k],0,1)])
 if mode=='dual':
  p=basis(x,'ledger')@m[k];z=np.column_stack([z,np.clip(p[:,0]/100,-10,10),np.clip(p[:,1],0,1),np.clip(p[:,2]/100,0,10)])
 return z.astype('f4')
def terminal_values(q,gap,f,s,term):
 v=[];k=[]
 for lat in LAT:
  a,b,_=h.grade(q,gap,f,s,term,lat);v.append(a);k.append(b)
 return np.column_stack(v),np.column_stack(k)
def fit_policy(d,t,m,mode,fit,terminal):
 x,o,g,y,_,term=d;future,known=[a.copy() for a in terminal];dim=transform(x[0,:1],0,mode,t,m).shape[1];co=np.zeros((S,6,dim,3),'f4');counts=[]
 for j in range(S-2,-1,-1):
  for k in range(6):
   ii=np.flatnonzero(fit&(g[:,j]==k));z=transform(x[ii,j],k,mode,t,m);valid=(y[ii,j,:]!=NA);joint=valid&known[ii]
   for l in [0,2]:
    kk=joint[:,l];delta=np.clip(y[ii[kk],j,l]-future[ii[kk],l],-1500,1500);co[j,k,:,l//2]=ridge(z[kk],delta)[:,0]
   co[j,k,:,2]=ridge(z,((valid[:,0]&valid[:,2]).astype('f4')-(known[ii,0]&known[ii,2]).astype('f4')))[:,0];counts.append([j,k,len(ii),int(joint[:,0].sum()),int(joint[:,2].sum())])
   if len(ii)<80:continue
   p=z@co[j,k];sel=ii[(np.minimum(p[:,0],p[:,1])>0)&(p[:,2]>=-.02)];future[sel]=np.where(y[sel,j,:]!=NA,y[sel,j,:],0);known[sel]=y[sel,j,:]!=NA
 return co,counts

def predict(d,t,m,mode,co,threshold):
 x,o,g,y,oracle,term=d;rr=term.copy();opened=np.ones(len(rr),bool)
 for j in range(S-1):
  for k in range(6):
   ii=np.flatnonzero(opened&(g[:,j]==k));p=transform(x[ii,j],k,mode,t,m)@co[j,k];sel=ii[(np.minimum(p[:,0],p[:,1])>threshold)&(p[:,2]>=-.02)];rr[sel]=o[sel,j];opened[sel]=False
 return rr

def score(q,gap,f,s,r,req,mask,lat):
 v,k,e=h.grade(q,gap,f,s,req,lat);b,bk,be=h.grade(q,gap,f,s,r,lat);common=k&bk&mask;kk=k&mask;bb=bk&mask;return dict(n=int(mask.sum()),known=int(kk.sum()),wins=int((kk&(v>0)).sum()),net_cents=int(v[kk].sum()),ref_known=int(bb.sum()),ref_wins=int((bb&(b>0)).sum()),ref_net_cents=int(b[bb].sum()),common=int(common.sum()),delta_cents=int((v[common]-b[common]).sum()),lost_known=int((bb&~k).sum()),new_known=int((kk&~bk).sum()),loss5=int((kk&(v<=-500)).sum()),changed=int((mask&(req!=r)).sum()),loss_to_win=int((common&(b<=0)&(v>0)).sum()),win_to_loss=int((common&(b>0)&(v<=0)).sum()))
def get(q,gap,m,c):
 z=h.load_entries(m,c);f=z['fill_ordinal'];s=z['side'];assert np.array_equal(q['t'][f],z['fill_ms']) and np.array_equal(q['b'][f],z['fill_bid_cents']) and np.array_equal(q['a'][f],z['fill_ask_cents']);r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');idx=np.sort(np.random.default_rng(451600+m+100*CF.index(c)).choice(len(f),min(len(f),8000 if c==CF[0] else 2000),False));return idx,f[idx],s[idx],r[idx]
def check(q,gap,f,s,d):
 x,o,g,y,oracle,term=d;cnt=0
 for j in range(S):
  for l,lat in enumerate(LAT):
   v,k,_=h.grade(q,gap,f,s,o[:,j],lat);assert np.array_equal(k,y[:,j,l]!=NA);assert np.array_equal(v[k],y[:,j,l][k]);cnt+=len(f)
 ids=np.arange(0,len(f),max(1,len(f)//30));cut=int(f[ids[len(ids)//2]])+50;ids=ids[f[ids]<cut];xx,oo,*_=extract(q[:cut],gap[:cut],f[ids],s[ids]);mask=oo>0;np.testing.assert_array_equal(oo[mask],o[ids][mask]);np.testing.assert_array_equal(xx[mask],x[ids][mask]);return cnt,int(mask.sum())*F

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');f,s,e=ledger(m,q);n=len(f);x=np.zeros((n,F),'f4');valid=np.zeros(n,'i1');lib.exit_features(ptr(q),len(q),ptr(gap),ptr(f),ptr(s),ptr(e),n,ptr(x),ptr(valid));cash=np.where(s==0,q['b'][e]-q['a'][f]-2,q['b'][f]-q['a'][e]-2);at=[]
 for side in [0,1]:
  for outcome in [0,1]:
   a=(s==side)&((cash>0)==bool(outcome));v=a&(valid>0);at.append(dict(month=m,side=side,profit=outcome,total=int(a.sum()),in_contract=int(v.sum()),cash_cents=int(cash[v].sum()),**{f'feature_{i}_sum':float(x[v,i].sum()) for i in range(F)}))
 ix=np.sort(np.random.default_rng(651600+m).choice(n,min(5000,n),False));ds=extract(q,gap,f[ix],s[ix]);sr=np.where(valid[ix]>0,e[ix]-f[ix]-1,-1);sdays=q['t'][f[ix]]
 np.savez(W/f'source_{m}.npz',**dict(zip(['x','o','g','y','oracle','term'],ds)),source_exit=sr,times=sdays)
 models={};gates={};cal=[];fitrows=[];t=mem=None;mc=[]
 if m>1:
  with np.load(W/f'data_{m-1}.npz') as z:prev=tuple(z[k] for k in ['x','o','g','y','oracle','term']);pf,ps,pr,times,termv,termk,ownr,ownv,ownk=[z[k] for k in ['f','s','r','times','termv','termk','ownr','ownv','ownk']]
  days=times//86400000;ud=np.unique(days);split=ud[int(.65*len(ud))]*86400000;early=ud[int(.35*len(ud))]*86400000;fm=(times+30000<split)&(times>=early);cm=times>=split
  with np.load(W/f'source_{m-1}.npz') as z:sd=tuple(z[k] for k in ['x','o','g','y','oracle','term']);t=teach(sd,z['source_exit'],z['times']+30000<early)
  mem,mc=memory(prev,(ownr,ownv,ownk),times+30000<early);pq=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4')
  for mode in MODES:
   co,ct=fit_policy(prev,t,mem,mode,fm,(termv,termk));models[mode]=co;fitrows.extend([dict(month=m,mode=mode,landmark=j,group=k,rows=n,nominal=kn,stress=ks) for j,k,n,kn,ks in ct]);best=0;gates[mode]=None
   for thr in [0,10,25]:
    rr=predict(prev,t,mem,mode,co,thr);zs=[score(pq,pg,pf,ps,pr,rr,cm,l) for l in LAT];v=min(a['delta_cents'] for a in zs);lost=max(a['lost_known'] for a in zs);cal.append(dict(month=m,mode=mode,threshold=thr,worst_delta=v,lost_known=lost,nominal_delta=zs[0]['delta_cents'],changed=zs[0]['changed']))
    if v>best and lost==0 and zs[0]['changed']>=30:best=v;gates[mode]=thr
  del prev,sd,pq,pg
 rows=[];saved={};qa=[]
 for c in CF:
  ix,f,s,r=get(q,gap,m,c);d=extract(q,gap,f,s);cnt,pc=check(q,gap,f,s,d);qa.append(dict(month=m,config=c,label_checks=cnt,prefix_checks=pc));reqs={'reference':r,'timer':d[-1]}
  for mode,co in models.items():
   reqs[mode+'_shadow']=predict(d,t,mem,mode,co,0);reqs[mode+'_gated']=r if gates[mode] is None else predict(d,t,mem,mode,co,gates[mode]);
  for name,rr in reqs.items():
   for lat in LAT:rows.append(dict(month=m,config=c,policy=name,latency=lat,**score(q,gap,f,s,r,rr,np.ones(len(f),bool),lat)))
   saved[c+'_'+name]=rr
  saved[c+'_indices']=ix
  if c==CF[0]:
   own=reqs.get('dual_gated',r);ownv,ownk,_=h.grade(q,gap,f,s,own);termv,termk=terminal_values(q,gap,f,s,d[-1]);np.savez(W/f'data_{m}.npz',**dict(zip(['x','o','g','y','oracle','term'],d)),f=f,s=s,r=r,times=q['t'][f],termv=termv,termk=termk,ownr=own,ownv=ownv,ownk=ownk)
  print(m,c,len(f),flush=True)
 names=[]
 for key,z in [('score',rows),('atlas',at),('qa',qa),('cal',cal),('fit',fitrows),('memory',[dict(month=m,group=k,actual=a,corrective=b) for k,a,b in mc])]:
  name=f'{key}_{m}.csv';pd.DataFrame(z).to_csv(D/name,index=False);names.append(name)
 name=f'decisions_{m}.npz';np.savez_compressed(D/name,**saved);names.append(name);name=f'models_{m}.npz';np.savez_compressed(D/name,**models,**({'teacher':t,'memory':mem} if m>1 else {}));names.append(name);name=f'gates_{m}.json';(D/name).write_text(json.dumps(gates,indent=2));names.append(name);(D/f'complete_{m}.json').write_text(json.dumps(dict(month=m,files={n:h.sha(D/n) for n in names},source_rows=len(cash),source_eligible=int(valid.sum())),indent=2));print('SEALED',m,gates,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
