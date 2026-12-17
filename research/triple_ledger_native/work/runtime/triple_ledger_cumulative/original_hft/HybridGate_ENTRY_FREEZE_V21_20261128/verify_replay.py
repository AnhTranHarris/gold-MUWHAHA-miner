"""Regrade frozen entries without any predecessor candidate/features/models. Needs raw monthly binaries, numpy, pandas, C++17."""
import argparse,tempfile,subprocess,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from load_entries import ROOT,CONFIGS,Q,load_entries
p=argparse.ArgumentParser();p.add_argument('--raw-dir',type=Path,default=Path('/tmp/aovl16/raw'));p.add_argument('--month',type=int,choices=range(1,10));p.add_argument('--out',type=Path,default=ROOT/'replay_receipt.csv');a=p.parse_args()
expected=pd.read_csv(ROOT/'expected_30s.csv');old15=pd.read_csv(ROOT/'audit/monthly.csv');old15=old15[(old15.horizon==15)&(old15.side=='all')];pins={Path(n).name:h for h,n in (line.split(maxsplit=1) for line in (ROOT/'audit/RAW_QUOTES.sha256').read_text().splitlines())};hashes=pd.read_csv(ROOT/'decision_receipt.csv');rows=[]
with tempfile.TemporaryDirectory(prefix='entry_freeze_') as tmp:
 t=Path(tmp);exe=t/'scan';subprocess.run(['g++','-O3','-std=c++17',str(ROOT/'audit/scan.cpp'),'-o',str(exe)],check=True)
 for m in ([a.month] if a.month else range(1,10)):
  raw=a.raw_dir/f'month{m:02}.bin';assert hashlib.file_digest(raw.open('rb'),'sha256').hexdigest()==pins[raw.name];q=np.memmap(raw,Q,'r');allr=[load_entries(m,c['name']) for c in CONFIGS];fs=np.unique(np.concatenate([r['fill_ordinal'] for r in allr]));fs.tofile(t/'f');subprocess.run([str(exe),str(raw),str(t/'f'),str(t/'g')],check=True,stdout=subprocess.DEVNULL);g=np.memmap(t/'g','<i4','r',shape=(len(fs),2,17))
  for c,r in zip(CONFIGS,allr):
   name=c['name'];F=r['fill_ordinal'];s=r['side'];assert np.all(np.diff(F)>0) and np.isin(s,[0,1]).all();assert np.all(r['decision_ordinal']==F-1);assert np.all(r['origin_decision_ordinal']<=F-1);assert np.all(q['t'][F]-q['t'][F-1]<=2000);assert (np.arange(len(F))-np.searchsorted(np.sort(q['t'][F]+30000),q['t'][F-1],'left')).max(initial=0)<3
   for field,rawfield,offset in [('decision_ms','t',-1),('fill_ms','t',0),('decision_bid_cents','b',-1),('decision_ask_cents','a',-1),('fill_bid_cents','b',0),('fill_ask_cents','a',0)]:assert np.array_equal(r[field],q[rawfield][F+offset]);
   assert hashlib.sha256(np.column_stack((F,s)).astype('<i4').tobytes()).hexdigest()==hashes[(hashes.month==m)&(hashes.model==name)].iloc[0].entry_stream_sha256
   G=g[np.searchsorted(fs,F)];j=np.arange(len(F));
   for h,H in enumerate([15,30]):
    v=G[:,h,0]>0;y=G[j,h,1+s];rec=dict(month=m,model=name,horizon=H,trades=len(F),strict=int(v.sum()),wins=int((v&(y>0)).sum()),net_cents=int(y[v].sum(dtype='i8')),unknown=int((~v).sum()),opportunity=int((v&(G[:,h,1:3].max(1)>0)).sum()));ref=(expected if H==30 else old15);ref=ref[(ref.month==m)&(ref.model==name)];ncheck=0
    if len(ref):
     assert len(ref)==1
     for k in ['trades','strict','wins','net_cents','unknown']:
      assert int(ref.iloc[0][k])==rec[k],(m,name,H,k);ncheck+=1
     if H==15:assert int(ref.iloc[0].opportunity)==rec['opportunity'];ncheck+=1
    rows.append(dict(**rec,reference_checks=ncheck,raw_hash='MATCH',entry_hash='MATCH',capacity='PASS'))
  print('verified',m,len(fs),flush=True);del g
pd.DataFrame(rows).to_csv(a.out,index=False)
