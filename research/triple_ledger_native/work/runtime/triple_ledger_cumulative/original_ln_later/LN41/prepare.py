import os,sys,json,hashlib,zipfile,subprocess
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='4'
from pathlib import Path
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;ROOT=P.parent;W=Path('/tmp/ln41');U=Path('/tmp/ln35');R=P/'results';DAY=86400000
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);V=np.dtype([('ord','<i8'),('t','<i8'),('s','<i4',(4,)),('out','<i4')]);K=np.dtype([('ord','<i8'),('side','<i4')]);F=np.dtype([('ord','<i8'),('votes','<i4',(4,))]);Y=np.dtype([(k,'<i4') for k in ['valid','mark','mfe','mae','best_age','opp_mfe','mae_before_best']]+[('first','<i4',(4,)),('hit_age','<i4',(4,))]+[(k,'<i4',(4,)) for k in ['hit_price','stop_age','stop_price','hit_ord','stop_ord']]+[(k,'<i4') for k in ['mark3','mark8','mark15']]+[('best_ord','<i8')]);
def verify():
 pins={};refs={}
 for n in [36,37,38,39,40]:
  p=next((ROOT/f'LN{n}').glob('*.zip'))
  with zipfile.ZipFile(p) as z:
   mf=json.loads(z.read('MANIFEST.json'));assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in mf.items());pins[p.name]={'members':len(mf),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 for p in ROOT.glob('R9_*OUTCOME*.zip'):
  pins[p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
  with zipfile.ZipFile(p) as z:
   for n in z.namelist():
    if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):
     d=pd.read_csv(z.open(n));m=pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month;refs[m]=d
 assert sum(map(len,refs.values()))==272352
 (R/'source_pins.json').write_text(json.dumps(pins,indent=2));return refs
if __name__=='__main__':
 refs=verify();counts=[]
 for m in range(1,10):
  q=np.memmap(U/f'month{m:02}.bin',Q,'r');v=np.fromfile(f'/tmp/ln40/native{m:02}.bin',V);v=v[v['ord']+1<len(q)];r=refs[m];ix=r.entry_quote_ordinal.to_numpy('i8')-1
  for l in ['entry','exit']:
   j=r[l+'_quote_ordinal'].to_numpy('i8')-1;assert np.array_equal(q['t'][j],r[l+'_time_msc']) and np.array_equal(q['b'][j],np.rint(r[l+'_bid_usd']*100)) and np.array_equal(q['a'][j],np.rint(r[l+'_ask_usd']*100))
  a=np.empty(len(v)+len(r),F);a['ord']=np.r_[v['ord'],ix-1];a['votes'][:len(v)]=v['s'];a['votes'][len(v):]=0;assert (a['ord']>=0).all();a.tofile(W/f'key{m:02}.bin')
  k=np.empty(2*len(a),K);k['ord']=np.repeat(a['ord']+1,2);k['side']=np.tile([1,-1],len(a));k.tofile(W/f'grade_key{m:02}.bin')
  subprocess.run([str(W/'scan'),str(U/f'month{m:02}.bin'),str(W/f'key{m:02}.bin'),str(W/f'x{m:02}.bin')],check=True);subprocess.run(['/tmp/ln40/grade',str(U/f'month{m:02}.bin'),str(W/f'grade_key{m:02}.bin'),str(W/f'y{m:02}.bin')],check=True)
  np.save(W/f'meta{m:02}.npy',np.c_[a['ord'],q['t'][a['ord']],q['t'][a['ord']+1],np.r_[v['out'],np.where(r.side=='BUY',1,-1)],np.r_[v['s'][:,0],np.zeros(len(r),int)],np.r_[np.zeros(len(v),int),np.ones(len(r),int)]])
  counts.append({'month':m,'quotes':len(q),'union':len(v),'reference':len(r)});print(counts[-1],flush=True)
 (R/'counts.json').write_text(json.dumps(counts,indent=2))
