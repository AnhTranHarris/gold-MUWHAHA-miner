"""New-gate challenge: reuse identical scores in common candidate set, evaluate only newly routed events."""
from refine import *

def alt_score(m):
 c=ExpertMonth(m);oldkeep=c.keep.copy();old=np.fromfile(W/f'expert{m:02}.bin',DD);c.keep=np.load(W/f'novkeep{m:02}.npy');ix=c.keep;pos=np.searchsorted(oldkeep,ix);common=(pos<len(oldkeep))&(oldkeep[np.minimum(pos,len(oldkeep)-1)]==ix);out=np.zeros(len(ix),DD);out[common]=old[pos[common]];i=np.flatnonzero(~common);j=ix[i];assert not c.old[j].any() and not (c.flags[j]!=0).any();out['t'][i]=c.t[j];out['f'][i]=c.f[j];out['flags'][i]=c.flags[j];out['old'][i]=c.old[j];out['gate'][i]=c.g[j];mods=[lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in ('correct','novel','subsequent')];deepout=np.empty(len(ix),D)
 for k,s in enumerate(SIDES):
  for lo in range(0,len(i),50000):
   ids=i[lo:lo+50000];x=c.x(ix[ids],s);out['p'][ids,k]=np.column_stack([md.predict(x,num_threads=4) for md in mods])
 for n in D.names:deepout[n]=out[n]
 c.deep=deepout;model=lgb.Booster(model_file=str(R/'expanded_expert.lgb'))
 for k,s in enumerate(SIDES):
  for lo in range(0,len(i),50000):
   ids=i[lo:lo+50000];out['q'][ids,k]=model.predict(c.ex(ids,s),num_threads=4)
  if len(i):
   ids=i[::max(1,len(i)//1000)];x=c.ex(ids,s);z=np.frombuffer(subprocess.check_output([str(W/'score'),str(x.shape[1]),str(R/'expanded_expert.txt')],input=x.tobytes()),'f4');assert abs(z-out['q'][ids,k]).max()<1e-6
 out.tofile(W/f'alt{m:02}.bin');print('alternate gate',m,'reused',int(common.sum()),'additional',len(i),'total',len(out),flush=True)
 (R/f'alt_qa_{m:02}.json').write_text(json.dumps(dict(month=m,reused=int(common.sum()),new=len(i),total=len(out)),indent=2))
def alt_arr(m,cal=False):
 _,a,leg,hits,counts,ps=arr(m,cal);b=np.fromfile(W/f'alt{m:02}.bin',DD)
 if cal:b=b[calok(b['t'],b['f'])]
 return b,a,leg,hits,counts,ps

def evaluate():
 cfgs=json.loads((R/'credit_selected.json').read_text());aa=[alt_arr(m,True) for m in M];rows=[]
 for name,cfg in cfgs.items():
  for m,a in zip(M,aa):
   r,_=run_credit(a,cfg);rows.append(dict(policy=name,month=m,**r))
 d=pd.DataFrame(rows);d['volume']=d.proposals/d.ledger;d.to_csv(R/'alt_calibration_transfer.csv',index=False);print('frozen credit configs alternate gate calibration',d.groupby('policy')[['correct','proposals','new_matches','retained','lost']].sum().to_string(),flush=True)
 rows=[]
 for m in M:
  a=alt_arr(m)
  for name,cfg in cfgs.items():
   r,_=run_credit(a,cfg,R/f'alt_{name}_{m:02}.csv.gz');rows.append(dict(policy='alt_'+name,month=m,**r));print('alternate full',name,m,r['correct'],r['proposals'],r['new_matches'],flush=True)
 d=pd.DataFrame(rows);d['volume']=d.proposals/d.ledger;d.to_csv(R/'alt_monthly.csv',index=False);s=d.groupby('policy').sum(numeric_only=True);s['recall']=s.correct/s.ledger;s['precision']=s.correct/s.proposals;s.to_csv(R/'alt_summary.csv');print(s[['proposals','correct','retained','lost','gained','new_matches','new_proposals','recall','precision']].to_string(),flush=True)
if __name__=='__main__':
 for m in M:alt_score(m)
 evaluate()
