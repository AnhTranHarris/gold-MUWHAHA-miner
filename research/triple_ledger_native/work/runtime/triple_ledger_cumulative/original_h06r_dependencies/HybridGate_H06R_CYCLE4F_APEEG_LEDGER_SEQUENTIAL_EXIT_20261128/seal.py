import pathlib,hashlib,json,zipfile,sys
B=pathlib.Path('/mnt/data') if not len(sys.argv)>1 else pathlib.Path(sys.argv[1]);H=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
parents=['HybridGate_ENTRY_FREEZE_V21_20261128.zip','HybridGate_H06R_CYCLE1_EXECUTABLE_PERSISTENCE_20261128.zip','HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128.zip','HybridGate_H06R_CYCLE4C_APEEG_FULL_HARVEST_STRESS_20261128.zip','HybridGate_H06R_CYCLE4D_APEEG_ECONOMIC_SURFACE_20261128.zip','HybridGate_H06R_CYCLE4E_APEEG_LEDGER_TRANSFER_ATLAS_20261128.zip','HybridGate_H06R_FORENSIC_HOLD_SURVIVABILITY_BASELINE_20261128.zip','R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip']
for stage,name in [('4F','LEDGER_SEQUENTIAL_EXIT'),('4G','LEDGER_INCREMENTAL_EXIT')]:
 d=B/('H06R'+stage); receipts=0
 for i in range(1,10):
  a=json.loads((d/f'complete_{i}.json').read_text());assert a['month']==i
  for fn,sha in a['files'].items():assert H(d/fn)==sha,(stage,i,fn);receipts+=1
 deps={n:H(B/n) for n in parents};(d/'dependencies.json').write_text(json.dumps(deps,indent=2))
 fs=sorted(p for p in d.iterdir() if p.is_file() and p.name!='SHA256SUMS' and p.suffix!='.so');(d/'SHA256SUMS').write_text(''.join(f'{H(p)}  {p.name}\n' for p in fs))
 target=B/f'HybridGate_H06R_CYCLE{stage}_APEEG_{name}_20261128.zip'
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in fs+[d/'SHA256SUMS']:z.write(p,p.name)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for line in z.read('SHA256SUMS').decode().splitlines():sha,fn=line.split('  ',1);assert hashlib.sha256(z.read(fn)).hexdigest()==sha
 print(stage,'monthly',receipts,'archive',len(fs),'bytes',target.stat().st_size,'sha',H(target),flush=True);parents.append(target.name)
