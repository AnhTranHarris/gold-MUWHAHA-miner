import numpy as np,pandas as pd,ctypes as C,subprocess,hashlib,glob
from pathlib import Path
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl17');V=Path('/tmp/aovl16');D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);lib=C.CDLL(str(T/'engine.so'));lib.branch.argtypes=[C.c_int]+[C.c_void_p]*9;lib.branch.restype=None
rng=np.random.default_rng(1799);checks=[];prefix=[];bc=[];scalar=[];population=[];cohorts=[];book=[]
def scalar_peak(q,f):
 t=int(q['t'][f]);j=np.searchsorted(q['t'],t+30000,'right');v=j>f+1 and j<len(q) and np.max(np.diff(q['t'][f:j+1]),initial=0)<=2000
 if not v:return 0,None,None
 b=q['b'][f+1:j].astype('i8')-int(q['a'][f])-2;s=int(q['b'][f])-q['a'][f+1:j].astype('i8')-2;return 1,(int(b.max()),int(s.max())),(int(f+1+b.argmax()),int(f+1+s.argmax()))
def unpack(z,key,n):return np.where(np.unpackbits(z[key+'_chosen'])[:n],np.unpackbits(z[key+'_sell'])[:n],-1).astype('i1')
def slotstate(sl,t):
 n=sum(v<t for v in sl)
 if n==0:return -1
 if n==3:return 6
 r=min(v-t for v in sl if v>=t);return (n-1)*3+(0 if r<5000 else 1 if r<15000 else 2)
def act(i,st,p,sc,th):
 if p[i]>=0:return int(p[i])
 z=sc[i,st]-th;j=int(z.argmax());return j if z[j]>0 else -1
for m in range(1,10):
 a=np.fromfile(T/f'm{m}.rows',D);n=len(a);q=np.memmap(V/f'raw/month0{m}.bin',Q,'r');dt=a['dt'].copy();t=a['t'].copy();y=np.column_stack([a['valid'],a['y']]).astype('i4');assert len(np.unique(a['f']))==n and np.all(np.diff(dt)>=0);assert np.array_equal(q['t'][a['f']-1],dt) and np.array_equal(q['t'][a['f']],t)
 prior=np.load(V/f'input{m}.npz');ix=np.searchsorted(a['f'],prior['f']);assert np.array_equal(a['f'][ix],prior['f']);parents=np.full((n,2),-1,'i1');parents[ix]=prior['p'];population.append(dict(month=m,candidates=n,strict=int(a['valid'].sum()),quotes=len(q),native=int((a['pop']==0).sum()),event=int((a['pop']==1).sum()),transition=int((a['pop']==2).sum()),reversal=int((a['pop']==3).sum())))
 # independent raw quote oracle on 100 evenly stratified candidates from each source
 for pop in range(4):
  jj=np.flatnonzero(a['pop']==pop)
  for i in rng.choice(jj,min(len(jj),100),False):
   f=int(a['f'][i]);v,Y,e=scalar_peak(q,f);assert v==a['valid'][i]
   if v:assert tuple(a['y'][i])==Y
   scalar.append(dict(month=m,pop=pop,f=f,valid=v))
 # new HTF features must be identical when future quotes are removed
 cut=int(a['f'][min(19999,n-1)])+1;out=T/f'prefix{m}.reg';subprocess.run([str(T/'regime'),str(T/f'm{m}.rows'),str(V/f'raw/month0{m}.bin'),str(out),str(cut)],check=True,stdout=subprocess.DEVNULL);pfx=np.fromfile(out,'f4').reshape(-1,84);full=np.memmap(T/f'm{m}.reg','f4','r').reshape(n,84);assert np.array_equal(pfx,full[:len(pfx)]);prefix.append(dict(month=m,rows=len(pfx),comparisons=pfx.size));out.unlink()
 for mode in (0,1):
  p=parents[:,mode].copy();orig=unpack(np.load(O/f'decisions_{mode}_{m}.npz'),'parent',n);assert np.array_equal(p,orig)
  for family in ('','regime_'):
   d=pd.read_csv(O/f'{family}monthly_{m}.csv');z=np.load(O/f'{family}decisions_{mode}_{m}.npz');assert np.array_equal(z['f'],a['f']);
   for _,row in d[d.schedule==mode].iterrows():
    model=row.model;o=unpack(z,model,n);i=np.flatnonzero(o>=0);s=o[i];vv=a['valid'][i]>0;Y=a['y'][i,s];strict=Y[vv];ends=np.sort(t[i]+30000);assert (np.arange(len(i))-np.searchsorted(ends,dt[i],'left')).max(initial=0)<3;assert np.all(t[i]-dt[i]<=2000);assert np.all(np.diff(a['f'][i])>0)
    values=dict(trades=len(i),wins=int((strict>0).sum()),net_cents=int(strict.sum(dtype='i8')),strict=int(vv.sum()),unknown=int((~vv).sum()),losses=int((strict<0).sum()),be=int((strict==0).sum()),gross_profit=int(strict[strict>0].sum(dtype='i8')),gross_loss=int(strict[strict<0].sum(dtype='i8')),wins20=int((strict>20).sum()),regret=int((a['y'][i[vv]].max(1)-strict).sum(dtype='i8')))
    for side,name in enumerate(['buy','sell']):b=s==side;values.update({name+'_trades':int(b.sum()),name+'_wins':int((b&vv&(Y>0)).sum()),name+'_net':int(Y[b&vv].sum(dtype='i8'))})
    for k,v in values.items():assert v==row[k],(m,mode,model,k,v,row[k])
    checks.append(dict(month=m,schedule=mode,family=family,model=model,metrics=len(values),digest=hashlib.sha256(o.tobytes()).hexdigest()))
   z.close()
  # recompute branch labels then compare against independent scalar replay at sampled eligible states
  cf=pd.read_csv(O/f'calibration_{m}.csv');rr=cf[(cf.schedule==mode)&(cf.model=='R105_volume')].iloc[0];sc=np.zeros((n,7,2),'f4') if rr.fallback else np.ascontiguousarray(np.load(T/f'pred_{mode}_{m}.npz')['sc'][1]);th=np.array([np.inf,np.inf] if rr.fallback else [rr.buy,rr.sell],'f8');co=np.zeros((n,4),'f4');st=np.empty(n,'i4');chosen=np.empty(n,'i1');lib.branch(n,*[b.ctypes.data for b in [dt,t,p,sc,th,y,co,st,chosen]]);z=np.load(O/f'decisions_{mode}_{m}.npz');assert np.array_equal(chosen,unpack(z,'R105_volume',n));z.close()
  # derive current slots from actual policy schedule; only compare active multiset, slot ordering irrelevant
  eligible=np.flatnonzero((st>=0)&(t-dt<=2000));probe=np.sort(rng.choice(eligible,min(100,len(eligible)),False));sl=[-1]*3;u=0
  for i in probe:
   for j in range(u,i):
    if chosen[j]>=0:
     k=next(k for k in range(3) if sl[k]<dt[j]);sl[k]=int(t[j]+30000)
   u=i;assert slotstate(sl,int(dt[i]))==st[i];yes=sl.copy();no=sl.copy();k=next(k for k in range(3) if yes[k]<dt[i]);yes[k]=int(t[i]+30000);r=np.zeros(4,'i8');end=np.searchsorted(dt,dt[i]+90000,'right')
   for j in range(i+1,end):
    if t[j]-dt[j]>2000:continue
    for slots,sign in ((yes,-1),(no,1)):
     stj=slotstate(slots,int(dt[j]));
     if stj<0:continue
     s=act(j,stj,p,sc,th)
     if s<0:continue
     k=next(k for k in range(3) if slots[k]<dt[j]);slots[k]=int(t[j]+30000);v=int(y[j,0]);Y=int(y[j,1+s]);r+=sign*np.array([Y if v else 0,int(v and Y>0),1,1-v])
   assert np.array_equal(r,co[i]),(m,mode,i,r,co[i]);bc.append(dict(month=m,schedule=mode,i=i,free_state=int(st[i]),cash=int(r[0]),wins=int(r[1]),count=int(r[2]),unknown=int(r[3])))
  # preserve compact best-challenger actual and perfect addition records; retained parent outcomes reconstructed from prior ledger and choices
  if mode==1:family='regime_';key='R108_joint_htf'
  else:family='regime_';key='R107_sell_htf'
  z=np.load(O/f'{family}decisions_{mode}_{m}.npz');o=unpack(z,key,n);z.close();add=np.flatnonzero((o>=0)&(p<0));rem=np.flatnonzero((o<0)&(p>=0));ch=np.flatnonzero((o>=0)&(p>=0)&(o!=p));i=np.r_[add,ch];actual=[];virtual=[];addset=set(add)
  for j in i:
   f=int(a['f'][j]);v,Y,e=scalar_peak(q,f);s=int(o[j]);assert v==a['valid'][j];
   if v:assert Y==tuple(a['y'][j]);
   actual.append((f,int(dt[j]),int(t[j]),s,v,Y[s] if v else -100000,e[s] if v else -1))
   if v and max(Y)>0 and j in addset:
    b=int(Y[1]>Y[0]);virtual.append((f,int(dt[j]),int(t[j]),b,1,Y[b],e[b]))
  typ=np.dtype([('f','i4'),('dt','i8'),('t','i8'),('side','i1'),('valid','i1'),('net_cents','i4'),('exit_ordinal','i4')]);np.savez_compressed(O/f'ledger_delta_{mode}_{m}.npz',actual=np.array(actual,dtype=typ),virtual=np.array(virtual,dtype=typ),removed=a['f'][rem],changed=a['f'][ch]);book.append(dict(month=m,schedule=mode,model=key,added=len(add),removed=len(rem),changed=len(ch),actual_records=len(actual),virtual_records=len(virtual)))
  del sc,co,st,chosen
 print('verified',m,len(checks),flush=True)
for name,z in [('verification',checks),('regime_prefix_qa',prefix),('branch_scalar_qa',bc),('raw_scalar_qa',scalar),('population',population),('book_receipt',book)]:pd.DataFrame(z).to_csv(O/f'{name}.csv',index=False)
print('scorecards',len(checks),'metrics',sum(z['metrics'] for z in checks),'prefix',sum(z['comparisons'] for z in prefix),'branch',len(bc),'raw',len(scalar))
