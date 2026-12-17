"""Compact exact execution receipt: base scenario + per-scenario integer deltas, no quote duplication."""
import pathlib,numpy as np,hashlib,zipfile,json,shutil
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/'compact_receipts';OUT.mkdir(exist_ok=True)
META=['fill_ordinal','correct_side','original_side','fill_ms','common','oracle_covered']
checks=0
for m in range(1,10):
 with np.load(ROOT/f'execution_{m:02}.npz') as e:
  f=e['fill_ordinal'].astype('i8');t=e['fill_ms'];keys=[k for k in e.files if k not in META];basekey='timer_0'
  def compact(a):
   a=a.copy();a[:,1]=np.where(a[:,1]>=0,a[:,1]-f,-1);a[:,2]=np.where(a[:,2]>=0,a[:,2]-f,-1);a[:,3]=np.where(a[:,3]>=0,a[:,3]-t,-1);a[:,4]=np.where(a[:,4]>=0,a[:,4]-t,-1);a[:,12]-=f
   assert np.array_equal(a.astype('i4').astype('i8'),a);return a.astype('i4')
  def restore(a):
   a=a.astype('i8');a[:,1]=np.where(a[:,1]>=0,a[:,1]+f,-1);a[:,2]=np.where(a[:,2]>=0,a[:,2]+f,-1);a[:,3]=np.where(a[:,3]>=0,a[:,3]+t,-1);a[:,4]=np.where(a[:,4]>=0,a[:,4]+t,-1);a[:,12]+=f;return a
  base=compact(e[basekey]);data={k:e[k] for k in META};data['base_timer_0']=base;aliases={};distinct=[(basekey,base)]
  for k in keys:
   a=compact(e[k]);np.testing.assert_array_equal(restore(a),e[k]);checks+=len(a)
   if k==basekey:continue
   alias=next((q for q,b in distinct if np.array_equal(a,b)),None)
   if alias:aliases[k]=alias;continue
   data['delta_'+k]=a-base;distinct.append((k,a))
  data['aliases_json']=np.array(json.dumps(aliases,sort_keys=True));data['keys_json']=np.array(json.dumps(keys));file=OUT/f'month{m:02}.npz';np.savez_compressed(file,**data)
  with np.load(file) as z:
   for k in keys:
    kk=aliases.get(k,k);a=z['base_timer_0'] if kk==basekey else z['base_timer_0']+z['delta_'+kk];np.testing.assert_array_equal(restore(a),e[k])
  print(m,file.stat().st_size,len(keys),len(distinct),len(aliases),flush=True)
(ROOT/'compact_receipt_verification.json').write_text(json.dumps(dict(months=9,scenario_rows_roundtrip_verified=checks,format='int32 base+delta; exact original execution array restoration',no_original_quotes_or_model_libraries=True),indent=2))
