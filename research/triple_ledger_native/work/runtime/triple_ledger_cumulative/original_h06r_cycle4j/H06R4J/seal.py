import pathlib,hashlib,json,zipfile,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for m in range(1,10):
 for n,v in json.loads((D/f'complete_{m}.json').read_text()).items():assert sha(D/n)==v
for name in ['atlas','v6','qa']:
 pd.concat([pd.read_csv(D/f'{name}_{m}.csv') for m in range(1,10)]).to_csv(D/f'{name}_all.csv',index=False)
a=pd.read_csv(D/'atlas_all.csv');a.groupby(['config','side','best_relation'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(D/'summary.csv',index=False);v=pd.read_csv(D/'v6_all.csv');v.groupby('relation',as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(D/'v6_summary.csv',index=False)
parents=['HybridGate_H06R_CYCLE4H_ENTRY_DUAL_LEDGER_EXIT_CLOCK_20261128.zip','HybridGate_H06R_CYCLE4I_ENTRY_DUAL_LEDGER_EXIT_TARGET_20261128.zip'];(D/'dependencies.json').write_text(json.dumps({n:sha(B/n) for n in parents},indent=2));files=sorted(p for p in D.iterdir() if p.is_file() and p.suffix!='.so' and p.name!='SHA256SUMS');(D/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files));p=B/'HybridGate_H06R_CYCLE4J_EXACT_PAIRED_ENTRY_EXIT_ATLAS_20261128.zip'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files+[D/'SHA256SUMS']:z.write(f,D.name+'/'+f.name)
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 for f in files:assert hashlib.sha256(z.read(D.name+'/'+f.name)).hexdigest()==sha(f)
print(p,p.stat().st_size,sha(p),len(files));print(a[(a.side==-1)&(a.best_relation=='all')].groupby('config').sum(numeric_only=True)[['common','actual_age_ms_sum','selected_peak_age_ms_sum','perfect_peak_age_ms_sum']].assign(actual=lambda d:d.actual_age_ms_sum/d.common/1000,selected=lambda d:d.selected_peak_age_ms_sum/d.common/1000,perfect=lambda d:d.perfect_peak_age_ms_sum/d.common/1000))
