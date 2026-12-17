import pathlib,hashlib,json,zipfile,pandas as pd,sys
D=pathlib.Path(__file__).resolve().parent;B=D.parent;which='C';sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
for m in range(1,10):
 x=json.loads((D/f'complete_{m}.json').read_text());assert all(sha(D/n)==h for n,h in x['files'].items())
for name in (['score','cal','prob'] if which=='B' else ['score']):
 a=[]
 for m in range(1,10):
  try:a.append(pd.read_csv(D/f'{name}_{m}.csv'))
  except pd.errors.EmptyDataError:pass
 pd.concat(a).to_csv(D/f'{name}_all.csv',index=False)
a=pd.read_csv(D/'score_all.csv');cols=['policy','latency'] if which=='B' else ['config','latency'];b=a[a.month>1] if which=='B' else a; b.groupby(cols).sum(numeric_only=True).drop(columns=[c for c in ['month','threshold'] if c in b.columns]).reset_index().to_csv(D/'summary.csv',index=False)
if which=='B':
 a=pd.read_csv(D/'prob_all.csv').groupby('mode').sum(numeric_only=True);a['brier']=a.brier_sum/a.n;a.to_csv(D/'prob_summary.csv')
else:
 a=pd.read_csv(D/'summary.csv');assert all(a.groupby('latency').n.sum()==2288211);assert sum(json.loads((D/f'complete_{m}.json').read_text())['sample_request_checks'] for m in range(1,10))==117000
pins={p.name:sha(p) for p in [*B.glob('HybridGate_ENTRY_FREEZE*.zip'),*B.glob('HybridGate_H06R_CYCLE2*.zip'),*B.glob('HybridGate_H06R_FORENSIC*.zip'),*B.glob('HybridGate_H06R_CYCLE4A*.zip')]};(D/'dependencies.json').write_text(json.dumps(pins,indent=2))
files=[p for p in D.iterdir() if p.is_file() and p.suffix!='.so' and p.name!='SHA256SUMS'];(D/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in sorted(files)));files+=[D/'SHA256SUMS'];out=B/('HybridGate_H06R_CYCLE4'+which+('_APEEG_COMPETING_HAZARDS_20261128.zip' if which=='B' else '_APEEG_FULL_HARVEST_STRESS_20261128.zip'))
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in files:z.write(p,p.name)
with zipfile.ZipFile(out) as z:assert z.testzip() is None;assert all(hashlib.sha256(z.read(n)).hexdigest()==h for h,n in (l.split() for l in z.read('SHA256SUMS').decode().splitlines()))
print(out,len(files)-1,out.stat().st_size,sha(out))
