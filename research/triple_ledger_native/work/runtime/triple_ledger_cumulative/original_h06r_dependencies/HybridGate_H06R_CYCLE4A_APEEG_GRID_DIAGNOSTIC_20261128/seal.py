import pathlib,hashlib,json,zipfile,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
for m in range(1,10):
 x=json.loads((D/f'complete_{m}.json').read_text());assert all(sha(D/n)==h for n,h in x['files'].items())
for name in ['score','prob','atlas','qa','reference_full','cal']:
 a=[]
 for m in range(1,10):
  try:a.append(pd.read_csv(D/f'{name}_{m}.csv'))
  except pd.errors.EmptyDataError:pass
 pd.concat(a).to_csv(D/f'{name}_all.csv',index=False)
a=pd.read_csv(D/'score_all.csv');a[a.month>1].groupby(['config','policy','latency']).sum(numeric_only=True).drop(columns='month').reset_index().to_csv(D/'summary.csv',index=False)
a=pd.read_csv(D/'prob_all.csv').groupby(['config','mode']).sum(numeric_only=True).reset_index();a['brier']=a.brier_sum/a.n;a['mae_cents']=a.abs_delta_error_sum/a.n;a.to_csv(D/'prob_summary.csv',index=False)
a=pd.read_csv(D/'reference_full_all.csv').groupby(['config','latency']).sum(numeric_only=True).reset_index();a.to_csv(D/'reference_summary.csv',index=False)
assert a[a.latency==0].n.sum()==2288211
pins={p.name:sha(p) for p in [*B.glob('HybridGate_ENTRY_FREEZE*.zip'),*B.glob('HybridGate_H06R_CYCLE2*.zip'),*B.glob('HybridGate_H06R_FORENSIC*.zip'),*B.glob('R9_JAN_COINEXX*.zip'),*B.glob('R9_FEB_SEP_COINEXX*.zip')]};(D/'dependencies.json').write_text(json.dumps(pins,indent=2))
files=[p for p in D.iterdir() if p.is_file() and p.suffix not in ('.so',) and p.name not in ('SHA256SUMS','run_full_initial.py')];(D/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in sorted(files)));files+=[D/'SHA256SUMS'];out=B/'HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128.zip';
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in files:z.write(p,p.name)
with zipfile.ZipFile(out) as z:assert z.testzip() is None;assert all(hashlib.sha256(z.read(n)).hexdigest()==h for h,n in (l.split() for l in z.read('SHA256SUMS').decode().splitlines()))
print(out,len(files)-1,out.stat().st_size)
