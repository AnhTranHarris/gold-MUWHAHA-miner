import os,zipfile,pathlib
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd,numba as nb,json
from grade_base import emit
P=pathlib.Path(__file__).parent
exec((P/'full_forensic.py').read_text().split('rows=[];phases=[]')[0].split('from grade_base import emit')[1])
root=pathlib.Path(os.environ.get('LEDGER_DATA','/mnt/data'));ledgers={}
for name in json.loads((P/'source_pins.json').read_text()):
 if not name.endswith('.zip'):continue
 with zipfile.ZipFile(root/name) as z:
  for member in z.namelist():
   if not member.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):continue
   d=pd.read_csv(z.open(member));m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month)
   if m>=6:ledgers[m]=d.sort_values(['entry_time_msc','entry_quote_ordinal','original_row']).reset_index(drop=True)
rows=[];phase_rows=[];cohort_rows=[];names=['control_aux','micro_control','micro_supervised'];settings=json.loads((P/'selected.json').read_text());dtype=np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(6,))]);
for month in range(6,10):
 a=np.memmap(P/f'score{month:02}.bin',dtype,mode='r');t=a['t'].copy();tar=np.loadtxt(P/f'target_{month:02}.txt',dtype='i8');ts=tar[:,2];positive=tar[:,4]>0;ledger=ledgers[month];assert np.array_equal(ledger.entry_time_msc,ts) and np.array_equal(ledger.entry_quote_ordinal,tar[:,1]);
 for s in settings:
  n=s['name'];i=names.index(n);p=np.ascontiguousarray(a['p'][:,2*i:2*i+2]);ix=emit(t,p,s['hi'],s['lo'],s['mode']);tt=t[ix];side=p[ix,0]>=p[ix,1];m=np.zeros(len(ts),bool);pm=np.zeros(len(tt),bool)
  for d in (False,True):m[positive==d],pm[side==d]=pairs(tt[side==d],ts[positive==d]);
  w=window(t,p,tar);miss=~m;no=w[:,0]==0;none=(w[:,1]<s['hi'])&(w[:,2]<s['hi'])&~no;opp=(w[:,1]<s['hi'])&(w[:,2]>=s['hi']);same=w[:,1]>=s['hi'];idx=np.searchsorted(ts,tt);left=np.maximum(0,idx-1);right=np.minimum(len(ts)-1,idx);nearest=np.minimum(abs(ts[left]-tt),abs(ts[right]-tt));rows.append(dict(month=month,name=n,ledger=len(tar),proposals=len(tt),joint=int(m.sum()),missed=int(miss.sum()),no_candidate=int((miss&no).sum()),neither_score_qualified=int((miss&none).sum()),opposite_only_qualified=int((miss&opp).sum()),same_score_qualified_unmatched=int((miss&same).sum()),unmatched_no_near_ledger=int((~pm&(nearest>1000)).sum()),unmatched_near_ledger=int((~pm&(nearest<=1000)).sum())))
  phase=(ts//1000)%60;pp=(tt//1000)%60
  for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:k=(phase>=lo)&(phase<hi);kp=(pp>=lo)&(pp<hi);phase_rows.append(dict(month=month,name=n,phase=f'{lo}-{hi}',ledger=int(k.sum()),proposals=int(kp.sum()),joint=int((m&k).sum())))
  for role,k in [('winning',ledger.original_target_net_usd>0),('losing',ledger.original_target_net_usd<0),('flat',ledger.original_target_net_usd==0),('first_leg',ledger.leg==1),('second_leg',ledger.leg==2)]:
   k=np.asarray(k);cohort_rows.append(dict(month=month,name=n,cohort=role,ledger=int(k.sum()),joint=int((m&k).sum()),missed=int((miss&k).sum())))
d=pd.DataFrame(rows);d.to_csv(P/'frozen_forensic.csv',index=False);d.groupby('name').sum(numeric_only=True).drop(columns='month').to_csv(P/'frozen_forensic_total.csv');pd.DataFrame(phase_rows).to_csv(P/'frozen_phase.csv',index=False);pd.DataFrame(cohort_rows).to_csv(P/'frozen_cohorts.csv',index=False);print(d.groupby('name').sum(numeric_only=True).drop(columns='month').to_string());print(pd.DataFrame(cohort_rows).groupby(['name','cohort']).sum(numeric_only=True).drop(columns='month').to_string())
s=pd.concat([pd.read_csv(P/f'result{m:02}.csv') for m in range(6,10)]).groupby('name')[['ledger','proposals','timing','joint','unmatched']].sum();s['recall']=s.joint/s.ledger;s['precision']=s.joint/s.proposals;s.to_csv(P/'new_frozen_summary.csv');print(s.to_string())
