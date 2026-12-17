from common import *
import lightgbm as lgb,hashlib,subprocess
rng=np.random.default_rng(4399);checks=[]
for name in ['recovery','extension','short','long','barrier','event_entry']:
 x=[]
 for m in range(1,10):
  q,k,y,mp=load(m)
  if name in ['recovery','extension']:
   ix=rng.choice(np.flatnonzero(y['valid']),min(300,int(y['valid'].sum())),replace=False);j=rng.integers(0,S-1,len(ix));z=y['s']['x'][ix,j]
  elif name=='event_entry':
   ix=rng.choice(len(y),min(300,len(y)),replace=False);z=entry_features(k,y,mp)[ix]
  else:
   D=np.dtype([('x','<f4',(41,)),('d05','<f4'),('d15','<f4'),('barrier','<i4')]);a=np.memmap(W/f'evsample{m:02}.bin',D,'r');ix=rng.choice(len(a),min(300,len(a)),replace=False);z=a['x'][ix]
  x.append(z)
 x=np.ascontiguousarray(np.concatenate(x),dtype='f4');pred=lgb.Booster(model_file=str(P/'models'/f'{name}.txt')).predict(x,num_threads=2);native=np.fromstring(subprocess.check_output([str(P/'native_predict'),str(P/'models'/f'{name}.forest'),str(x.shape[1])],input=x.tobytes()).decode(),sep='\n');err=float(np.max(np.abs(native-pred)));assert len(native)==len(pred) and err<1e-10,(name,err);checks.append(dict(model=name,rows=len(x),max_absolute_error=err))
# Retain the selected policy ledger with auditable order ordinals and a baseline comparator.
OUT=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);cols=['path_index','entry_ordinal','exit_ordinal','side','gross_usd_per_oz','timely','duration_ms','full_path_unverified'];receipt=[]
for m in range(1,10):
 q,k,y,mp=load(m);a=np.fromfile(W/f'env{m:02}.bin',OUT).reshape(len(k),3)[:,0];z=dict(v=a['mark']/100.,age=a['age'],mae=a['mae']/100.,ord=a['ord'],status=a['status']==1);r,l=portfolio(q,k,y,z,mp['LN41'],'all');f=pd.DataFrame(l,columns=cols);f.to_csv(P/f'envelope_ledger_LN41_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':5,'mtime':0});ok=f.exit_ordinal>=0;assert np.array_equal(f.loc[ok,'duration_ms'].to_numpy(),q['t'][f.loc[ok,'exit_ordinal'].to_numpy()]-q['t'][f.loc[ok,'entry_ordinal'].to_numpy()]);receipt.append(dict(month=m,**r))
pd.DataFrame(receipt).to_csv(P/'final_ledger_qa.csv',index=False);(P/'native_parity.json').write_text(json.dumps(checks,indent=2));print(checks)
