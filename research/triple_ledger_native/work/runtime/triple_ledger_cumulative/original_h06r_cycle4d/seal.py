import pathlib,hashlib,json,zipfile,pandas as pd,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parent
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
parents=['HybridGate_ENTRY_FREEZE_V21_20261128.zip','HybridGate_H06R_CYCLE1_EXECUTABLE_PERSISTENCE_20261128.zip','HybridGate_H06R_CYCLE2_SEQUENTIAL_AUTHORITY_20261128.zip','HybridGate_H06R_FORENSIC_HOLD_SURVIVABILITY_BASELINE_20261128.zip','HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128.zip','HybridGate_H06R_CYCLE4B_APEEG_COMPETING_HAZARDS_20261128.zip','HybridGate_H06R_CYCLE4C_APEEG_FULL_HARVEST_STRESS_20261128.zip','R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip']
def parent_receipts():
 receipt={}
 for name in parents:
  p=B/name;cnt=0
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None
   for m in (n for n in z.namelist() if n.endswith('/SHA256SUMS') or n=='SHA256SUMS'):
    root=str(pathlib.PurePosixPath(m).parent);root='' if root=='.' else root+'/'
    for line in z.read(m).decode().splitlines():
     if not line.strip():continue
     h,n=line.split(maxsplit=1);n=n.strip().lstrip('*');assert hashlib.sha256(z.read(root+n)).hexdigest()==h,(name,n);cnt+=1
  receipt[name]={'sha256':sha(p),'manifest_members':cnt,'zip_crc':'PASS'}
 # Compare original archived executable sources and frozen decision/model data with working copies.
 for ar,root,prefix,patterns in [(parents[1],B/'H06R','H06R/',['research.py','engine.cpp']),(parents[4],B/'H06R4','',['run.py','grid.cpp']),(parents[6],B/'H06R4C','',[f'decisions_{m}.npz' for m in range(1,10)])]:
  with zipfile.ZipFile(B/ar) as z:
   for n in patterns:
    assert hashlib.sha256(z.read(prefix+n)).hexdigest()==sha(root/n),(ar,n)
 # Verify original ledger pins against the prior 4A dependency register, not just self-computed values.
 pins=json.loads((B/'H06R4/dependencies.json').read_text())
 for name,h in pins.items():assert receipt[name]['sha256']==h,(name,h)
 return receipt

def seal(folder,output,receipt):
 for m in range(1,10):
  x=json.loads((folder/f'complete_{m}.json').read_text());assert all(sha(folder/n)==h for n,h in x['files'].items())
 (folder/'dependencies.json').write_text(json.dumps(receipt,indent=2))
 fs=sorted(p for p in folder.iterdir() if p.is_file() and p.suffix!='.so' and p.name!='SHA256SUMS');(folder/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in fs));out=B/output
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for p in fs+[folder/'SHA256SUMS']:z.write(p,p.name)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None
  assert all(hashlib.sha256(z.read(n)).hexdigest()==h for h,n in (l.split() for l in z.read('SHA256SUMS').decode().splitlines()))
 print(out,len(fs),out.stat().st_size,sha(out),flush=True);return out

def main():
 for name in ['score','cal','fit','forecast','atlas']:
  a=[]
  for m in range(1,10):
   try:a.append(pd.read_csv(D/f'{name}_{m}.csv'))
   except pd.errors.EmptyDataError:pass
  pd.concat(a).to_csv(D/f'{name}_all.csv',index=False)
 s=pd.read_csv(D/'score_all.csv');g=s[s.month>1].groupby(['config','policy','latency'],as_index=False).sum(numeric_only=True).drop(columns='month');g.to_csv(D/'summary.csv',index=False)
 f=pd.read_csv(D/'forecast_all.csv').groupby(['config','mode','horizon_ms','latency'],as_index=False).sum(numeric_only=True).drop(columns='month');f['cash_mae_cents']=f.abs_error/f.known
 for c in ['positive','gain','loss','coverage']:f[c+'_brier_mean']=f[c+'_brier']/f['eligible' if c=='coverage' else 'known']
 f.to_csv(D/'forecast_summary.csv',index=False)
 r=parent_receipts();print('parent manifests',sum(x['manifest_members'] for x in r.values()),flush=True)
 d=seal(D,'HybridGate_H06R_CYCLE4D_APEEG_ECONOMIC_SURFACE_20261128.zip',r)
 e=B/'H06R4E';r[d.name]={'sha256':sha(d),'zip_crc':'PASS'};seal(e,'HybridGate_H06R_CYCLE4E_APEEG_LEDGER_TRANSFER_ATLAS_20261128.zip',r)
if __name__=='__main__':main()
