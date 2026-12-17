"""Lossless, deduplicated result preservation; no tick or model-library copies."""
from pathlib import Path
import json,zipfile,hashlib,io,numpy as np,pandas as pd
D=Path(__file__).resolve().parent
OUT=D/'final_complete.zip'
records=[]
for p in sorted(D.glob('*.json')):
 try:r=json.loads(p.read_text())
 except Exception:continue
 if 'scenario' in r and 'tested_entries' in r:records.append((p,r))
assert records
month_summary=pd.read_csv(D/'clean_monthly.csv');original=pd.read_csv('/tmp/v4fix/v4/all_accounts.csv');old=original.query("policy=='V4' and period=='month' and risk==1 and latency==0");new=month_summary.query("scenario=='fresh' and leverage==50 and latency_ms==0")
cols=['month','capital','closed','net','gross_loss','late','min_equity','max_dd_pct','hft07_commits','early'];old=old[cols].copy();old['gross_loss']=-old.gross_loss;new=new.rename(columns={'early_exits':'early'})[cols];delta=old.merge(new,on=['month','capital'],suffixes=('_original','_dual'));delta['net_delta']=delta.net_dual-delta.net_original;delta['gross_loss_delta']=delta.gross_loss_dual-delta.gross_loss_original;delta.to_csv(D/'paired_original_V4_vs_dual_HFT07_50x.csv',index=False)
# Separate preserved source documents, metrics, receipts, exact source pins. No compiled binaries needed.
keep=['run_clean.py','spool.py','grade_clean.py','pack_clean.py','entry_assembly.py','inference_helpers.py','reference_precompute.py','reference_v4.py','stream_release.cpp','parent_stream_release.cpp','holding_feedback.hpp','original_competition.cpp','original_paired.cpp','path_diagnostics.cpp','read_source_report.py','compile.sh','verify_activation.cpp','quote_pins.json','report_costs.json','clean_monthly.csv','clean_aggregate.csv','clean_daily.csv','clean_protection_cohorts.csv','receipt_verification.csv','paired_original_V4_vs_dual_HFT07_50x.csv','april_activation_prefix_parity.json','march_100_gap_witness.json','README.md','source_archive_pins.json','ORIGINAL_LOGGER_FILES.sha256','V3_PARENT_ARCHIVES.sha256','V4_PARENT_ARCHIVES.sha256','recovery_lock.json']
manifest={};unique=0;total=0
with zipfile.ZipFile(OUT,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 def add(name,raw):z.writestr(name,raw);manifest[name]=hashlib.sha256(raw).hexdigest()
 for k in keep:
  p=D/k
  if p.exists():add(k,p.read_bytes())
 for p in sorted(D.glob('m0*.log')):add('logs/'+p.name,p.read_bytes())
 add('logs/report.log',(D/'report.log').read_bytes())
 for m in sorted({r['month'] for p,r in records}):
  rr=[(p,r) for p,r in records if r['month']==m]
  rr.sort(key=lambda v:0 if v[1]['scenario']=='fresh' and v[1]['initial_capital']==500 and v[1]['leverage']==500 and v[1]['latency_ms']==0 else 1)
  base=None;arrays={};meta={};aliases={}
  for k,(p,r) in enumerate(rr):
   with np.load(p.with_suffix('.npz')) as a:
    f=a['f'];s=a['s'];orig=a['original'];o=a['o'];h=hashlib.sha256(o.tobytes()).hexdigest();tag=f'r{k:02}'
    if base is None:base=o.copy();arrays.update(f=f,s=s,original=orig,base=base);fh=hashlib.sha256(f.tobytes()+s.tobytes()+orig.tobytes()).hexdigest();aliases[h]='base';unique+=1
    else:assert fh==hashlib.sha256(f.tobytes()+s.tobytes()+orig.tobytes()).hexdigest()
    if h not in aliases:
     idx=np.flatnonzero(np.any(o!=base,axis=1)).astype('i4');d=o[idx]-base[idx];arrays['idx_'+tag]=idx;arrays['delta_'+tag]=d;aliases[h]=tag;unique+=1
    arrays['state_'+tag]=a['state'];arrays['diag_'+tag]=a['diag'];meta[tag]={'receipt_alias':aliases[h],'receipt_sha256':h,'record':r,'filename':p.name};total+=1
  arrays['metadata']=np.array(json.dumps(meta));buf=io.BytesIO();np.savez_compressed(buf,**arrays);data=buf.getvalue()
  with np.load(io.BytesIO(data),allow_pickle=False) as a:
   for tag,v in meta.items():
    o=a['base'].copy();ali=v['receipt_alias'];
    if ali!='base':o[a['idx_'+ali]]+=a['delta_'+ali]
    assert hashlib.sha256(o.tobytes()).hexdigest()==v['receipt_sha256']
  add(f'receipts/month{m:02}.npz',data)
 add('MANIFEST.sha256',''.join(f'{h}  {k}\n' for k,h in manifest.items()).encode())
with zipfile.ZipFile(OUT) as z:
 assert z.testzip() is None
 for k,h in manifest.items():assert hashlib.sha256(z.read(k)).hexdigest()==h
print(json.dumps(dict(path=str(OUT),size=OUT.stat().st_size,sha256=hashlib.file_digest(OUT.open('rb'),'sha256').hexdigest(),scenarios=total,unique_receipts=unique,months=len(set(r['month'] for _,r in records))),indent=2))
