"""Original V16 prepare.py source-stream construction restricted to recorded January prefix.
Archived accepted offers are a conditional-replay input, never a live source generator.
"""
import zipfile,numpy as np,io,pandas as pd,os
from pathlib import Path
root=Path(__file__).resolve().parent; os.chdir(root)
archives=Path(os.environ.get('V16_ARCHIVE_DIR','/mnt/data'))
q=np.fromfile('quotes.bin',dtype=[('t','i8'),('b','i4'),('a','i4')]);n=len(q); m=1; f=[];s=[];source=[]; v=[];y=[];e=[]
def add(fo,so,k,to,vo,yo,dt=None,ex=None):
 fo=np.asarray(fo);so=np.asarray(so);i=(fo>0)&(fo<n);fo=fo[i];assert np.array_equal(q['t'][fo],np.asarray(to)[i]),k
 if dt is not None: assert np.array_equal(q['t'][fo-1],np.asarray(dt)[i]),k
 f.extend(fo);s.extend(so[i]);source.extend([k]*len(fo));v.extend(np.asarray(vo)[i]);y.extend(np.asarray(yo)[i]);e.extend(np.asarray(ex)[i] if ex is not None else np.full(len(fo),-1));print(k,len(fo))
with zipfile.ZipFile(archives/'AOVL30_v11_trajectory_opportunity_research.zip') as z:
 for mode,name in enumerate(['R55_balanced','R51_broad']):
  a=np.load(io.BytesIO(z.read(f'AOVL30_v11/{name}_actual.npz')))['rows'];a=a[(a['month']==m)&(a['entry_ordinal']<n)].copy(); d=np.load(f'original_v12/actual_delta_{mode}.npz')['rows']; d=d[(d['month']==m)&(d['entry_ordinal']<n)];i=np.searchsorted(a['entry_ordinal'],d['entry_ordinal']);assert np.array_equal(a['entry_ordinal'][i],d['entry_ordinal']);assert np.array_equal(a['side'][i],d['old_side']);
  for col in ['side','valid','exit_ordinal','exit_ms','net_cents']: a[col][i]=d[col]
  add(a['entry_ordinal'],a['side'],mode,a['entry_ms'],a['valid'],a['net_cents'],a['decision_ms'],a['exit_ordinal'])
with zipfile.ZipFile(archives/'AOVL30_v4_cooperative_entry_whatif.zip') as z:
 with z.open('may_selected_trade_entries.csv.gz') as ff: a=pd.read_csv(ff,compression='gzip',usecols=['month','decision_ms','fill_ms','fill_ordinal_zero_based','side','strict30','buy_peak30_cents','sell_peak30_cents']);a=a[a.month==m];ss=(a.side=='SELL').to_numpy('i1');add(a.fill_ordinal_zero_based,ss,2,a.fill_ms,a.strict30,np.where(ss,a.sell_peak30_cents,a.buy_peak30_cents),a.decision_ms)
for mode in range(2):
 a=np.load(f'original_v13/new_actual_{mode}.npz')['rows'];a=a[a['month']==m];add(a['entry_ordinal'],a['side'],3+mode,a['entry_ms'],a['valid'],a['net_cents'],ex=a['exit_ordinal'])
for ver in (14,15):
 for mode in range(2):
  z=np.load(f'original_v{ver}/ledger_delta_{mode}_{m}.npz');add(z['entry'],z['direction'],5+2*(ver-14)+mode,z['t'],z['coverage'],z['outcome'],z['dt'],z['exit_ordinal'])
f=np.array(f,'i4');s=np.array(s,'i1');source=np.array(source,'i1');uf,i=np.unique(f,return_inverse=True);mask=np.zeros((len(uf),2),'i4');np.bitwise_or.at(mask,(i,s),1<<source);p=np.full((len(uf),2),-1,'i1');
for k in range(2): j=source==k;p[i[j],k]=s[j]
z=np.load('original_v16/decisions_0_1.npz');assert np.array_equal(z['f'][z['f']<n],uf);print('union',len(uf), 'parent', (p>=0).sum(0))
for k in range(2):
 z=np.load(f'original_v16/decisions_{k}_1.npz'); old=np.where(np.unpackbits(z['parent_chosen'])[:len(z['f'])],np.unpackbits(z['parent_sell'])[:len(z['f'])],-1).astype('i1');assert np.array_equal(old[:len(uf)],p[:,k])
np.savez_compressed('v16_archive_union_fixture.npz',f=uf,mask=mask,p=p,dt=q['t'][uf-1],t=q['t'][uf],receipt_i=i,receipt_source=source,receipt_side=s,receipt_v=v,receipt_y=y,receipt_e=e)
uf.tofile('v16_fixture_f.bin')
