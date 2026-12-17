import numpy as np,pandas as pd,zipfile,hashlib, pathlib
R=pathlib.Path('/tmp/h06_work/4p/recovery'); O=pathlib.Path('/tmp/h06_work/4p/work'); T=pathlib.Path('/tmp/h06_work/4p/work');Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);
# Reconstruct selected R64 and R61 precisely from the v11 parent and v12 changed directions.
base=[]
for mode,name in enumerate(['R55_balanced','R51_broad']):
 a=np.load(R/f'AOVL30_v11/{name}_actual.npz')['rows'].copy(); z=np.load(R/f'AOVL30_v12/actual_delta_{mode}.npz')['rows'];
 for m in range(1,10):
  k=np.flatnonzero(a['month']==m); d=z[z['month']==m]; i=k[np.searchsorted(a['entry_ordinal'][k],d['entry_ordinal'])]; assert np.array_equal(a['entry_ordinal'][i],d['entry_ordinal']);assert np.array_equal(a['side'][i],d['old_side']);
  for col in ['side','valid','exit_ordinal','exit_ms','net_cents']: a[col][i]=d[col]
 base.append(a)
 assert len(a)==[398167,604152][mode] and int(a['net_cents'][a['valid']>0].sum(dtype='i8'))==[57506676,70404180][mode] and int(((a['valid']>0)&(a['net_cents']>0)).sum())==[334978,486349][mode]
with zipfile.ZipFile('/tmp/h06_work/4p/AOVL30_v4_cooperative_entry_whatif.zip') as z:
 with z.open('may_selected_trade_entries.csv.gz') as f: old=pd.read_csv(f,compression='gzip',usecols=['month','decision_ms','fill_ms','fill_ordinal_zero_based','side','strict30','buy_peak30_cents','sell_peak30_cents'])
new=[np.load(R/f'AOVL30_v13/new_actual_{i}.npz')['rows'] for i in range(2)]; receipt=[]
for m in range(1,10):
 q=np.memmap(T/f'raw/month0{m}.bin',Q,'r');fs=[];ss=[];src=[];dts=[];tms=[];vs=[];ys=[];ex=[]
 def add(f,s,source,t,v,y,dt=None,e=None):
  f=np.asarray(f,dtype='i4'); s=np.asarray(s,dtype='i1');assert np.all(f>0) and np.all(f<len(q));assert np.array_equal(q['t'][f],t); d=q['t'][f-1];
  if dt is not None: assert np.array_equal(d,dt),(m,source,np.max(abs(d-dt)))
  fs.append(f);ss.append(s);src.append(np.full(len(f),source,'i1'));dts.append(d);tms.append(t);vs.append(np.asarray(v,'i1'));ys.append(np.asarray(y,'i4'));ex.append(np.full(len(f),-1,'i4') if e is None else np.asarray(e,'i4'))
 for i,a in enumerate(base):
  b=a[a['month']==m];add(b['entry_ordinal'],b['side'],i,b['entry_ms'],b['valid'],b['net_cents'],b['decision_ms'],b['exit_ordinal'])
 b=old[old.month==m]; s=(b.side=='SELL').to_numpy('i1'); add(b.fill_ordinal_zero_based,s,2,b.fill_ms,b.strict30,np.where(s==1,b.sell_peak30_cents,b.buy_peak30_cents),b.decision_ms)
 for i,a in enumerate(new):
  b=a[a['month']==m];add(b['entry_ordinal'],b['side'],3+i,b['entry_ms'],b['valid'],b['net_cents'],e=b['exit_ordinal'])
 for v in (14,15):
  for i in (0,1):
   z=np.load(R/f'AOVL30_v{v}/ledger_delta_{i}_{m}.npz'); add(z['entry'],z['direction'],5+2*(v-14)+i,z['t'],z['coverage'],z['outcome'],z['dt'],z['exit_ordinal'])
 f=np.concatenate(fs);s=np.concatenate(ss);source=np.concatenate(src);v=np.concatenate(vs);y=np.concatenate(ys);e=np.concatenate(ex);uf,ind=np.unique(f,return_inverse=True);n=len(uf);mask=np.zeros((n,2),'i4');np.bitwise_or.at(mask,(ind,s),1<<source);p=np.full((n,2),-1,'i1');
 for i in (0,1): j=source==i;p[ind[j],i]=s[j]
 # Keep observed archived receipts to verify every strict selected outcome and exit against the raw scan.
 np.savez(T/f'input{m}.npz',f=uf,mask=mask,p=p,dt=q['t'][uf-1],t=q['t'][uf],receipt_i=ind,receipt_side=s,receipt_v=v,receipt_y=y,receipt_e=e,receipt_source=source)
 uf.tofile(T/f'f{m}.bin');receipt.append(dict(month=m,offers=len(f),unique=n,base0=int((p[:,0]>=0).sum()),base1=int((p[:,1]>=0).sum()),alternative0=int((p[:,0]<0).sum()),alternative1=int((p[:,1]<0).sum())))
 print(receipt[-1],flush=True)
pd.DataFrame(receipt).to_csv(O/'population.csv',index=False)
