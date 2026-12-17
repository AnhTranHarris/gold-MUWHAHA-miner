"""Reconstruct all nine archived accepted/changed proposal identities (not raw quote replay)."""
from pathlib import Path
import io,zipfile,hashlib,json,os
import pandas as pd,numpy as np
W=Path(__file__).resolve().parent;os.chdir(W);A=Path(os.environ.get('V16_ARCHIVE_DIR','/mnt/data'))
for l in (W/'original_v16/ARCHIVES.sha256').read_text().splitlines():
 h,name=l.split();p=A/Path(name).name;assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==h,p
base=[]
with zipfile.ZipFile(A/'AOVL30_v11_trajectory_opportunity_research.zip') as z:
 for mode,name in enumerate(['R55_balanced','R51_broad']):
  a=np.load(io.BytesIO(z.read(f'AOVL30_v11/{name}_actual.npz')))['rows'].copy();d=np.load(f'original_v12/actual_delta_{mode}.npz')['rows'];
  for m in range(1,10):
   k=np.flatnonzero(a['month']==m);v=d[d['month']==m];i=k[np.searchsorted(a['entry_ordinal'][k],v['entry_ordinal'])];assert np.array_equal(a['entry_ordinal'][i],v['entry_ordinal']) and np.array_equal(a['side'][i],v['old_side'])
   for col in ['side','valid','exit_ordinal','exit_ms','net_cents']:a[col][i]=v[col]
  base.append(a);assert len(a)==[398167,604152][mode]
with zipfile.ZipFile(A/'AOVL30_v4_cooperative_entry_whatif.zip') as z:
 with z.open('may_selected_trade_entries.csv.gz') as f: old=pd.read_csv(f,compression='gzip',usecols=['month','fill_ordinal_zero_based','side'])
new=[np.load(f'original_v13/new_actual_{i}.npz')['rows'] for i in range(2)];rows=[];out={};ref=pd.read_csv('original_v16/population.csv')
for m in range(1,10):
 ss=[]
 for a in base:
  b=a[a['month']==m];ss.append((b['entry_ordinal'],b['side']))
 b=old[old.month==m];ss.append((b.fill_ordinal_zero_based.to_numpy('i4'),(b.side=='SELL').to_numpy('i1')))
 for a in new:
  b=a[a['month']==m];ss.append((b['entry_ordinal'],b['side']))
 for v in (14,15):
  for i in range(2):
   z=np.load(f'original_v{v}/ledger_delta_{i}_{m}.npz');ss.append((z['entry'],z['direction']))
 f=np.concatenate([a[0] for a in ss]);s=np.concatenate([a[1] for a in ss]);src=np.concatenate([np.full(len(a[0]),k,'i1') for k,a in enumerate(ss)]);uf,i=np.unique(f,return_inverse=True);mask=np.zeros((len(uf),2),'i4');np.bitwise_or.at(mask,(i,s),1<<src);p=np.full((len(uf),2),-1,'i1');
 for k in range(2):
  j=src==k;p[i[j],k]=s[j];z=np.load(f'original_v16/decisions_{k}_{m}.npz');assert np.array_equal(uf,z['f']);orig=np.where(np.unpackbits(z['parent_chosen'])[:len(uf)],np.unpackbits(z['parent_sell'])[:len(uf)],-1).astype('i1');assert np.array_equal(orig,p[:,k]);
 x=ref[ref.month==m].iloc[0];assert len(f)==x.offers and len(uf)==x['unique'];assert np.count_nonzero(p[:,0]>=0)==x.base0 and np.count_nonzero(p[:,1]>=0)==x.base1
 out[f'f{m}']=uf;out[f'mask{m}']=mask;out[f'p{m}']=p;rows.append(dict(month=m,offers=len(f),unique=len(uf),source_counts=[len(a[0]) for a in ss],parents=[int((p[:,k]>=0).sum()) for k in range(2)]));print(rows[-1],flush=True)
np.savez_compressed('v16_archive_union_all_months.npz',**out);res=dict(status='PASS',archive_pins_verified=6,unique=sum(x['unique'] for x in rows),offers=sum(x['offers'] for x in rows),months=rows,scope='Archived proposal identities, provenance masks and parent sides only; no full nine-month quote replay.')
Path('v16_archive_union_receipt.json').write_text(json.dumps(res,indent=2)+'\n')
