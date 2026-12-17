import pandas as pd,glob,json,pathlib,numpy as np
D=pathlib.Path(__file__).resolve().parent
for pat,out,keys in [('score_*csv','summary.csv',['stage','policy','lat']),('progress_score_*csv','progress_summary.csv',['policy','lat']),('roles_score_*csv','roles_summary.csv',['policy','lat']),('challenge_score_*csv','challenge_summary.csv',['policy','lat']),('progress_forecast_*csv','progress_forecast_summary.csv',['policy','action']),('ledger_progress_*csv','ledger_progress_summary.csv',['target','next_target'])]:
 d=pd.concat([pd.read_csv(f) for f in D.glob(pat)]);cols=[c for c in d.select_dtypes(include='number').columns if c not in keys+['month','stage','ci','side','trend']];z=d.groupby(keys).agg({c:('max' if c=='maxfill' else 'sum') for c in cols}).reset_index();z.to_csv(D/out,index=False)
# Check distinct entry-index sets and matched widening/role replay IDs, and monthly saved-request hashes.
from run06 import R,V
checks=[]
for m in range(2,10):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[0],q,g);b=q['t'][f]//1800000
 ar=[np.load(D/f'req_{m}_0_{i}.npz')['ix'] for i in (0,1)]+[np.load(D/f'progress_req_{m}_0_2.npz')['ix']];assert all(not np.intersect1d(ar[i],ar[j]).size for i in range(3) for j in range(i));assert all(not np.intersect1d(b[ar[i]],b[ar[j]]).size for i in range(3) for j in range(i))
 assert np.array_equal(ar[2],np.load(D/f'roles_req_{m}_0_2.npz')['ix']);assert np.array_equal(ar[2],np.load(D/f'challenge_req_{m}.npz')['ix']);old=[]
 for folder,pat in [('HFT04/window',f'req_{m}_0_*.npz'),('HFT05',f'req_{m}_0_*.npz'),('HFT05',f'proposal_req_{m}_*.npz')]:
  for p in (D.parent/folder).glob(pat):
   with np.load(p) as z:
    if 'ix' in z:old.extend(b[z['ix']].tolist())
 assert not np.intersect1d(b[np.concatenate(ar)],old).size
 checks.append(dict(month=m,initial=len(ar[0]),wide=len(ar[1]),third=len(ar[2]),disjoint=True,prior_block_excluded=True,matched=True))
pd.DataFrame(checks).to_csv(D/'allocation_qa.csv',index=False)
files=list(D.glob('qa_*json'))+list(D.glob('progress_qa_*json'))+list(D.glob('roles_qa_*json'))+list(D.glob('challenge_qa_*json'));parity=0;agg=0
for p in files:
 z=json.loads(p.read_text());req=p.name.replace('qa_','req_').replace('.json','.npz');assert R.sha(D/req)==z['sha'];parity+=z.get('parity',0);agg+=z.get('checks',z.get('grade_checks',0))
print('receipts',len(files),'parity',parity,'aggregate_grades',agg,'events',sum(json.load(open(p))['events'] for p in list(D.glob('qa_*json'))+list(D.glob('progress_qa_*json'))));print(pd.DataFrame(checks).sum(numeric_only=True))
