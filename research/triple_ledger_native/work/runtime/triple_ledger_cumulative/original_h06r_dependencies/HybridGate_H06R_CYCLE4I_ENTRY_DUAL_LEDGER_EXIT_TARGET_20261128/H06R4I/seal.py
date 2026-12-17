import pathlib,hashlib,json,zipfile,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for m in range(1,10):
 for n,v in json.loads((D/f'complete_{m}.json').read_text()).items():assert sha(D/n)==v
for name in ['score','qa','cal']:
 pd.concat([pd.read_csv(D/f'{name}_{m}.csv') for m in range(1,10) if (D/f'{name}_{m}.csv').stat().st_size>1]).to_csv(D/f'{name}_all.csv',index=False)
s=pd.read_csv(D/'score_all.csv');s[s.month>1].groupby(['config','policy','lat'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(D/'summary.csv',index=False)
p=B/'HybridGate_H06R_CYCLE4H_ENTRY_DUAL_LEDGER_EXIT_CLOCK_20261128.zip';(D/'dependencies.json').write_text(json.dumps({p.name:sha(p)},indent=2));files=sorted(p for p in D.iterdir() if p.is_file() and p.suffix!='.so' and p.name!='SHA256SUMS');(D/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files));p=B/'HybridGate_H06R_CYCLE4I_ENTRY_DUAL_LEDGER_EXIT_TARGET_20261128.zip'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files+[D/'SHA256SUMS']:z.write(f,D.name+'/'+f.name)
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 for f in files:assert hashlib.sha256(z.read(D.name+'/'+f.name)).hexdigest()==sha(f)
print(p,p.stat().st_size,sha(p),len(files))
