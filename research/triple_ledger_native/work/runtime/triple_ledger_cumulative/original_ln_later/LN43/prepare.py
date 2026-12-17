import pathlib as pl, pandas as pd,numpy as np,subprocess,json
P=pl.Path(__file__).parent; W=P.parent/'raw'; Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); K=np.dtype([('ord','<i8'),('side','<i4')]); N=33; S=18
ST=np.dtype([('x','<f4',(N,)),('mark','<i4'),('observed','<i4'),('peak','<i4'),('mae','<i4'),('age','<i4'),('remaining_best','<i4'),('ord','<i8')]); R=np.dtype([('valid','<i4'),('best','<i4'),('best_age','<i4'),('mae','<i4'),('best_ord','<i8'),('s',ST,(S,)),('bmark','<i4',(4,)),('bage','<i4',(4,)),('bmae','<i4',(4,)),('bstatus','<i4',(4,)),('bord','<i8',(4,)),('entry','<f4',(20,))]);DAY=86400000
CLOCK=[100,250,500,750,1000,1500,2000,3000,4000,5000,6500,8000,10000,12000,16000,20000,24000,28000]
def load(m):
 q=np.memmap(W/f'month{m:02}.bin',Q,'r');k=np.fromfile(W/f'k{m:02}.bin',K);y=np.memmap(W/f'y{m:02}.bin',R,'r');mp=np.load(W/f'map{m:02}.npz');return q,k,y,mp
if __name__=='__main__':
 import concurrent.futures
 def run(m):
  q=np.memmap(W/f'month{m:02}.bin',Q,'r'); ds=[pd.read_csv(P.parent/'LN41/results'/f'clean_1.0_{m:02}.csv.gz'),pd.read_csv(P.parent/'LN42/results'/f'early100_{m:02}.csv.gz')]; keys=np.unique(np.concatenate([d.fill_quote_ordinal.values for d in ds])); k=np.empty(2*len(keys),K);k['ord']=np.repeat(keys,2);k['side']=np.tile([-1,1],len(keys));k.tofile(W/f'k{m:02}.bin'); maps={};
  for name,d in zip(['LN41','LN42'],ds):
   o=d.fill_quote_ordinal.values;assert np.array_equal(q['t'][o],d.fill_time_msc) and np.array_equal(q['t'][o-1],d.decision_time_msc);maps[name]=np.searchsorted(keys,o)*2+(d.side.values==1);maps[name+'_t']=d.decision_time_msc.values
  np.savez(W/f'map{m:02}.npz',**maps);subprocess.run([str(P/'scan'),str(W/f'month{m:02}.bin'),str(W/f'k{m:02}.bin'),str(W/f'y{m:02}.bin')],check=True);y=np.memmap(W/f'y{m:02}.bin',R,'r');assert len(y)==len(k);rng=np.random.default_rng(m); good=np.flatnonzero(y['valid']);
  for i in rng.choice(good,min(200,len(good)),replace=False):
   a=k[i]['ord'];e=q[a];end=np.searchsorted(q['t'],e['t']+30000,'right');v=q['b'][a+1:end]-e['a'] if k[i]['side']==1 else e['b']-q['a'][a+1:end];assert y[i]['best']==v.max() and y[i]['best_ord']==a+1+v.argmax();
   for h,t in enumerate(CLOCK):
    j=max(a+1,np.searchsorted(q['t'],e['t']+t));assert y[i]['s'][h]['ord']==j and y[i]['s'][h]['remaining_best']==v[j-a-1:].max()
  print(m,len(k),len(good),flush=True);return dict(month=m,paths=len(k),valid=len(good),scalar_checks=min(200,len(good)))
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e: r=list(e.map(run,range(1,10)))
 (P/'scan_receipt.json').write_text(json.dumps(r,indent=2))
