import json,hashlib,zipfile,pathlib,pandas as pd, numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
rows=[]
archives=sorted(B.glob('HybridGate_H*.zip'))+list(B.glob('HybridGate_ENTRY_FREEZE*.zip'))+list(B.glob('R9_*COINEXX*zip'))
for p in archives:
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  ns=[n for n in z.namelist() if pathlib.PurePosixPath(n).name=='SHA256SUMS'];checks=0
  if ns:
   m=min(ns,key=lambda n:n.count('/'));prefix=m.rsplit('/',1)[0]+'/' if '/' in m else ''
   for line in z.read(m).decode().splitlines():
    if not line.strip():continue
    h,n=line.split(maxsplit=1);assert sha(z.read(prefix+n.lstrip('*').removeprefix('./')))==h;checks+=1
  else:
   n=next((n for n in z.namelist() if n.endswith(('MANIFEST.json','RELEASE_FILE_SHA256.json'))),None)
   if n:
    m=json.loads(z.read(n));m=m.get('members',m.get('files',m));prefix=n.rsplit('/',1)[0]+'/' if '/' in n else ''
    for f,v in m.items():
     h=v if isinstance(v,str) else v['sha256'];assert sha(z.read(prefix+f))==h,(p,f);checks+=1
  local_checks=0
  if 'H06R_CYCLE' in p.name:
   i=int(p.name.split('CYCLE')[1][0]);folder=B/['H06R','H06R2','H06R3'][i-1]
   for m in range(1,10):
    f=f'decisions_{m}.npz';n=next(n for n in z.namelist() if n.endswith('/'+f) or n==f);assert sha(z.read(n))==sha((folder/f).read_bytes());local_checks+=1
   for f in ['summary.csv']+(['research.py','engine.cpp'] if i==1 else []):
    n=next(n for n in z.namelist() if n.endswith('/'+f) or n==f);assert sha(z.read(n))==sha((folder/f).read_bytes());local_checks+=1
  rows.append(dict(file=p.name,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),manifest_checks=checks,local_input_checks=local_checks,crc='PASS'))
print('verified',sum(r['manifest_checks'] for r in rows),'archive manifest checks;',sum(r['local_input_checks'] for r in rows),'local comparisons')
pd.DataFrame(rows).to_csv(D/'archive_receipts.csv',index=False)
# Reconcile the original entry and strict-path counts; alternate post-fill decision oracle kept separate.
fz=pathlib.Path('/tmp/h06_work/HybridGate_ENTRY_FREEZE_V21_20261128');e=pd.read_csv(fz/'expected_30s.csv');a=pd.read_csv(D/'paths_monthly.csv');a=a[(a.side==-1)&(a.cohort=='all_strict')&~(a.config=='source anchors')];m=a.merge(e,left_on=['month','config'],right_on=['month','model']);assert len(m)==36 and (m.n==m.strict).all();m[['month','config','trades','strict','wins','net_cents','positive_peak','oracle_net']].to_csv(D/'oracle_reconciliation.csv',index=False)
p=pd.read_csv(D/'policy_summary.csv');count=0
for i,d in enumerate(['H06R','H06R2','H06R3'],1):
 old=pd.read_csv(B/d/'summary.csv');old=old[old.side==-1];v=p[p.cycle==i].merge(old,on=['config','policy'],suffixes=('_new','_old'));v=v[v.latency==v.latency_ms] if 'latency_ms' in v else v[v.latency==0]
 for key in ['n','known','wins','net_cents','common','delta_cents','lost_known','new_known']:
  assert (v[key+'_new']==v[key+'_old']).all();count+=len(v)
print('scorecard comparisons',count,'policy path evaluations',int(p.n.sum()))
# All monthly outputs sealed by the original checkpoint receipt, then packaged without raw tick data.
for m in range(1,10):
 r=json.loads((D/f'complete_{m}.json').read_text());assert all(sha((D/f).read_bytes())==h for f,h in r['files'].items())
print('monthly receipts verified')
