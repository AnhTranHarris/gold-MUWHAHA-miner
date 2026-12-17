from pathlib import Path
import hashlib,json,subprocess,tempfile
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;O=P/'results';C=P.parent/'LN_COOP';Q=P.parent/'LN_FULL_RECONSTRUCTION'
subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',str(P/'grade.cpp'),'-o',str(P/'grade')],check=True)
rows=[];coh=[];auth=[];provenance={};checks=[]
for m in range(5,10):
 targets=pd.read_csv(C/'results'/f'target_matches_{m:02}.csv.gz');assert not targets.target_id.duplicated().any();tt=targets.entry_time_msc.to_numpy('i8');p=tt%60000;groups={'role':np.where(targets.leg==1,'first','subsequent'),'range':np.where(targets.range60_usd<1.73,'low',np.where(targets.range60_usd<2.665,'mid','high')),'raw_clock_6h':(tt//21600000)%4,'side':targets.side.to_numpy()}
 for folder,names in [(O,['frozen_parent','authority_max']),(O/'rank',['rank_best','rank_balanced']),(O/'full',['full_best','full_robust','full_balanced'])]:
  for name in names:
   d=pd.read_csv(folder/f'{name}_{m:02}.csv.gz');assert (d.decision_time_msc<d.fill_time_msc).all() and not d.decision_time_msc.duplicated().any();
   with tempfile.NamedTemporaryFile(mode='w',dir=P,suffix='.txt') as f:
    np.savetxt(f,d[['fill_time_msc','side','target_id']].to_numpy('i8'),fmt='%d');f.flush();n,c,late=map(int,subprocess.check_output([str(P/'grade'),str(Q/f'target{m:02}.txt'),f.name],text=True).split());assert n==len(d) and c==(d.target_id>=0).sum()
   hit=targets.target_id.isin(d.target_id[d.target_id>=0]);assert hit.sum()==c;ph=d.decision_time_msc%60000;lp=int(((ph>=30000)&(ph<45000)).sum());rows.append(dict(name=name,month=m,proposals=n,correct=c,late_correct=late,late_proposals=lp));
   for dim,g in groups.items():
    for k in np.unique(g):
     ix=g==k;coh.append(dict(name=name,month=m,dimension=dim,cohort=k,ledger=int(ix.sum()),correct=int((hit&ix).sum())))
   if name.startswith('full'):
    dh=d[d.target_id>=0].merge(targets[['target_id','leg']],on='target_id',validate='one_to_one');
    for i in range(6):
     ix=d.authority==i;x=dh[dh.authority==i];auth.append(dict(name=name,month=m,authority=i,proposals=int(ix.sum()),correct=len(x),first=int((x.leg==1).sum()),subsequent=int((x.leg>1).sum())))
 for f in [C/'results'/f'events_{m:02}.npz',P/'work'/f'raw{m:02}.bin',Q/f'month{m:02}.bin',Q/f'target{m:02}.txt']+[C/v/f'raw{m:02}.bin' for v in ['16','19','21','25']]:
  h=hashlib.sha256();
  with f.open('rb') as s:
   while b:=s.read(4<<20):h.update(b)
  provenance[str(f.relative_to(P.parent))]=h.hexdigest()
 print('independent grade',m,flush=True)
d=pd.DataFrame(rows);d.to_csv(O/'independent_regrade.csv',index=False);pd.DataFrame(coh).to_csv(O/'cohort_audit.csv',index=False);pd.DataFrame(auth).to_csv(O/'authority_role.csv',index=False);(O/'cache_fingerprints.json').write_text(json.dumps(provenance,indent=2));s=d[d.month>=6].groupby('name').sum(numeric_only=True).drop(columns='month');print(s.to_string());s.to_csv(O/'independent_summary.csv')
