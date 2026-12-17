import os,sys,glob,zipfile,tempfile,subprocess
from pathlib import Path
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent;BASE=Path(os.environ.get('HG_BASE','/mnt/data'));RAW=Path(os.environ.get('HG_RAW','/tmp/aovl16/raw'));sys.path.insert(0,str(BASE/'HybridGate_ENTRY_FREEZE_V21_20261128'));from load_entries import load_entries
NA=np.iinfo(np.int32).min;names=['strict']+[f'{k}_{h}' for h in (5,10,15,20) for k in ('mark','prior_peak','prior_mae','future_peak','future_mae','future_first_positive_ms','future_first_increment20_ms')]+['post_exit_peak','post_exit_mae','post_exit_first_positive_ms','post_exit_first_better_ms','trail20_10_ms','trail50_25_ms','trail100_50_ms','trail200_100_ms','stop30_ms','stop50_ms','stop100_ms','hold_ms','net'];assert len(names)==42
qdt=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);frames=[];cycles=[];checks=0
for m in range(1,10):
 z=zipfile.ZipFile(next(BASE.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip')));a=pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in n))));qfile=RAW/f'month{m:02}.bin';q=np.memmap(qfile,dtype=qdt,mode='r');r=load_entries(m,'R99 broad');F=a.entry_quote_ordinal.to_numpy()-1;E=a.exit_quote_ordinal.to_numpy()-1;S=(a.side=='SELL').astype(int).to_numpy()
 for src,f,e,s in [('ledger',F,E,S),('R99',r['fill_ordinal'],np.full(len(r),-1),r['side'])]:
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);np.column_stack([f,e,s]).astype('<i4').tofile(p/'in');subprocess.run(['/tmp/h00_transition',str(qfile),str(p/'in'),str(p/'out')],check=True);x=pd.DataFrame(np.fromfile(p/'out',dtype='<i4').reshape(-1,42),columns=names)
  x['source']=src;x['month']=m;x['side']=np.where(s==0,'BUY','SELL');frames.append(x)
  rng=np.random.default_rng(m+181);valid=np.flatnonzero(x.strict==1)
  for i in rng.choice(valid,100,replace=False):
   u=int(f[i]);end=int(np.searchsorted(q['t'],q['t'][u]+30000,'right'));times=q['t'][u+1:end]-q['t'][u];y=q['b'][u]-q['a'][u+1:end]-2 if s[i] else q['b'][u+1:end]-q['a'][u]-2
   for h in (5,10,15,20):
    zz=y[times>h*1000];assert zz.max()==x[f'future_peak_{h}'].iloc[i];checks+=1
   if e[i]>u and e[i]+1<end:assert y[int(e[i])-u:].max()==x.post_exit_peak.iloc[i];checks+=1
 # original sequential reference cycle pair, only consecutive rows with explicit leg2 and two-leg marker
 a1=a.iloc[:-1].reset_index(drop=True);a2=a.iloc[1:].reset_index(drop=True);k=(a1.leg==1)&(a2.leg==2)&(a1.cycle_legs==2)&(a2.cycle_legs==2)&(a2.original_row==a1.original_row+1);p=a1[k].reset_index(drop=True);t=a2[k].reset_index(drop=True);prot=(p.aligned_net_usd<0)&(p.cycle_target_net_usd>0);cycles.append(dict(month=m,pairs=len(p),protected_negative_first_positive_cycle=int(prot.sum()),protected_overlaps=int(((t.entry_quote_ordinal<=p.exit_quote_ordinal)&prot).sum()),opposite_side=int((p.side!=t.side).sum()),protected_first_net=p.loc[prot,'aligned_net_usd'].sum(),protected_second_net=t.loc[prot,'aligned_net_usd'].sum()))
 print(m,flush=True)
A=pd.concat(frames,ignore_index=True);L=A[A.source=='ledger'];out=[];post=[];trail=[]
for src,g in A.groupby('source'):
 for side,z in [('ALL',g)]+list(g.groupby('side')):
  v=z[z.strict==1]
  for h in [5,10,15,20]:
   mark=v[f'mark_{h}'];peak=v[f'prior_peak_{h}'];future=v[f'future_peak_{h}'];state=np.select([(mark<=0)&(peak<=0),(mark<=0)&(peak>0),(mark>0)&(peak-mark>=50)],['never_positive','reversal_after_profit','positive_retraced_50c'],default='positive_other')
   for a in sorted(set(state)):
    t=v[state==a];out.append(dict(source=src,side=side,age=h,state=a,n=len(t),future_positive=int((t[f'future_peak_{h}']>0).sum()),future_better_than_current=int((t[f'future_peak_{h}']>t[f'mark_{h}']).sum()),future_better_than_prior_peak_20c=int((t[f'future_first_increment20_ms_{h}']>=0).sum()),median_future_peak=t[f'future_peak_{h}'].median()/100,median_future_mae=t[f'future_mae_{h}'].median()/100))
for side,g in [('ALL',L)]+list(L.groupby('side')):
 for outcome,z in [('all',g),('win',g[g.net>0]),('nonpositive',g[g.net<=0])]:
  for policy in ['trail20_10','trail50_25','trail100_50','trail200_100','stop30','stop50','stop100']:
   a=z[policy+'_ms'];ok=a!=NA;trail.append(dict(side=side,outcome=outcome,policy=policy,n=len(z),triggered=int(ok.sum()),trigger_before_record_exit=int((ok&(a<z.hold_ms)).sum()),trigger_at_record_exit=int((ok&(a==z.hold_ms)).sum()),median_trigger_to_exit_ms=(z.loc[ok,'hold_ms']-a[ok]).median()))
  for band,w in [('all',z),('0–5s',z[z.hold_ms<=5000]),('5–15s',z[(z.hold_ms>5000)&(z.hold_ms<=15000)]),('15–30s',z[(z.hold_ms>15000)&(z.hold_ms<=30000)])]:
   v=w[(w.strict==1)&(w.post_exit_peak!=NA)];post.append(dict(side=side,outcome=outcome,hold_band=band,n=len(v),future_positive=int((v.post_exit_peak>0).sum()),future_better=int((v.post_exit_peak>v.net).sum()),future_increment20=int((v.post_exit_peak>=v.net+20).sum()),future_increment100=int((v.post_exit_peak>=v.net+100).sum()),positive_increment_sum_usd=(v.post_exit_peak-v.net).clip(lower=0).sum()/100,median_future_peak=v.post_exit_peak.median()/100,median_future_mae=v.post_exit_mae.median()/100))
for name,data in [('lifecycle_states',out),('source_trailing_footprints',trail),('source_post_exit',post),('source_two_leg_cycles',cycles)]:pd.DataFrame(data).to_csv(D/(name+'.csv'),index=False)
(D/'transition_qa.txt').write_text(f'Independent scalar future-peak/post-exit comparisons: {checks}\n');print('done',checks)
