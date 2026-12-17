import pathlib,hashlib,json,zipfile,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for m in range(1,10):
 for n,v in json.loads((D/f'complete_{m}.json').read_text()).items():assert sha(D/n)==v
for name in ['score','qa','atlas','fit','cal']:
 parts=[pd.read_csv(D/f'{name}_{m}.csv') for m in range(1,10) if (D/f'{name}_{m}.csv').stat().st_size>1];pd.concat(parts).to_csv(D/f'{name}_all.csv',index=False)
s=pd.read_csv(D/'score_all.csv');s[s.month>1].groupby(['config','policy','lat'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(D/'summary.csv',index=False)
parents=['AOVL30_v6_dual_ledger_corrective_research.zip','HybridGate_ENTRY_FREEZE_V21_20261128.zip','HybridGate_H06R_CYCLE4C_APEEG_FULL_HARVEST_STRESS_20261128.zip','HybridGate_H06R_CYCLE4G_APEEG_LEDGER_INCREMENTAL_EXIT_20261128.zip','R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip'];receipt={}
for p in parents:
 z=zipfile.ZipFile(B/p);assert z.testzip() is None;nn=[n for n in z.namelist() if n.endswith('/SHA256SUMS') or n=='SHA256SUMS'];cnt=0
 for n in nn:
  pref=n[:-len('SHA256SUMS')];
  for line in z.read(n).decode().splitlines():
   digest,member=line.split(maxsplit=1);member=member.lstrip('*');assert hashlib.sha256(z.read(pref+member)).hexdigest()==digest;cnt+=1
 receipt[p]={'sha256':sha(B/p),'manifest_checks':cnt}
(D/'dependencies.json').write_text(json.dumps(receipt,indent=2));print('parent manifest checks',sum(x['manifest_checks'] for x in receipt.values()))
files=sorted(p for p in D.iterdir() if p.is_file() and p.suffix!='.so' and p.name!='SHA256SUMS');(D/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files));p=B/'HybridGate_H06R_CYCLE4H_ENTRY_DUAL_LEDGER_EXIT_CLOCK_20261128.zip';
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files+[D/'SHA256SUMS']:z.write(f,D.name+'/'+f.name)
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 for f in files:assert hashlib.sha256(z.read(D.name+'/'+f.name)).hexdigest()==sha(f)
print(p,p.stat().st_size,sha(p),len(files))
