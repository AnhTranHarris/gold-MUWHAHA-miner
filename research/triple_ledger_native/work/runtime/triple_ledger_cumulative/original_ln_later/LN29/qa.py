"""Independent native model/decoder and proposal grading. Offline forensic join is never imported by inference."""
from policy import *
import subprocess
# verify frozen context cache identity and sample probability parity
pins=json.loads((R/'source_pins.json').read_text());up=json.loads((L/'results/context_source_pins.json').read_text());
for k,v in up.items():assert sha(P.parent/k)==v;pins[k]=v
(R/'source_pins.json').write_text(json.dumps(pins,indent=2));gate=lgb.Booster(model_file=str(R/'gate.lgb'));heads=[lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in ('correct','novel','subsequent')];receipt=[];native=[];grade=[];cfgs=json.loads((R/'selected.json').read_text());rng=np.random.default_rng(2903)
for m in M:
 c=Month(m);b=np.fromfile(W/f'deep{m:02}.bin',D);ix=c.keep;assert np.array_equal(b['t'],c.t[ix]);q=np.sort(rng.choice(len(c.b),2000,replace=False));x=gx(c.b,c.c.f,q);g=np.frombuffer(subprocess.check_output([str(W/'score'),str(x.shape[1]),str(R/'gate.txt')],input=x.tobytes()),dtype='f4');err=float(abs(g-c.g[q]).max());assert err<1e-6
 ids=np.sort(rng.choice(len(ix),2000,replace=False));q=ix[ids];maxerr=0.;nfeat=0
 for k,s in enumerate(SIDES):
  x=c.x(q,s);raw=subprocess.check_output([str(W/'score'),str(x.shape[1]),*[str(R/(n+'.txt')) for n in ('correct','novel','subsequent')]],input=x.tobytes());pr=np.frombuffer(raw,'f4').reshape(-1,3);err2=float(abs(pr-b['p'][ids,k]).max());assert err2<1e-6;maxerr=max(maxerr,err2)
  # truncate source and parent streams after a fixed timestamp, not just query selection
  cutoff=int(q[len(q)//2]);j=np.searchsorted(ix,cutoff,side='right');test=ix[max(0,j-1000):j];orig=c.x(test,s);tmax=int(c.t[cutoff]);
  from copy import copy
  z=copy(c);z.c=copy(c.c);z.c.b=c.c.b[:cutoff+1];z.c.f=c.c.f[:cutoff+1];z.c.raw=[(bb[:np.searchsorted(bb['t'],tmax,side='right')],kk,hh,cc) for bb,kk,hh,cc in c.c.raw];kp=np.searchsorted(c.c.pt,tmax,side='right');z.c.pt=c.c.pt[:kp];z.c.pd=c.c.pd[:kp];z.c.auth=c.c.auth[:kp];z.b=c.b[:cutoff+1];z.t=z.b['t'];z.f=z.b['fill'];z.g=c.g[:cutoff+1];z.flags=c.flags[:cutoff+1];z.old=c.old[:cutoff+1];z.ages=[t[t<=tmax] for t in c.ages];z.sides=[ss[:len(t)] for ss,t in zip(c.sides,z.ages)];assert np.array_equal(orig,z.x(test,s));assert np.array_equal(gx(c.b,c.c.f,test),gx(z.b,z.c.f,test));nfeat+=len(test)
 receipt.append(dict(month=m,gate_parity_rows=len(g),gate_max_error=err,deep_side_rows=4000,deep_max_error=maxerr,truncated_prefix_rows=nfeat))
 for n,cfg in cfgs.items():
  v=utility(b,*[cfg[k] for k in ['novel','protect','support','balanced']]);sub=np.ascontiguousarray(b['p'][:,:,2]);args=[cfg[k] for k in ['threshold','cd','debt','boost','discount']];i,d,u=admit(b['t'].copy(),v,b['flags'].copy(),b['old'].copy(),b['gate'].copy(),sub,*args);inp=np.empty(len(b),dtype=[('t','<i8'),('v','<f4',(2,)),('sub','<f4',(2,)),('old','i1')]);inp['t']=b['t'];inp['v']=v;inp['sub']=sub;inp['old']=b['old'];raw=subprocess.check_output([str(W/'admit'),*map(str,args)],input=inp.tobytes());out=np.frombuffer(raw,dtype=[('i','<i4'),('s','i1'),('u','<f4')]);assert np.array_equal(i,out['i']) and np.array_equal(d,out['s']) and np.array_equal(u,out['u']);native.append(dict(month=m,policy=n,decisions=len(i)));p=pd.read_csv(R/f'{n}_{m:02}.csv.gz');assert np.array_equal(p.decision_time_msc,b['t'][i]) and np.array_equal(p.side,d);dest=W/'grade_input.txt';p[['fill_time_msc','side','target_id']].to_csv(dest,sep=' ',index=False,header=False);st=subprocess.check_output([str(W/'grade'),str(P.parent/'LN_FULL_RECONSTRUCTION'/f'target{m:02}.txt'),str(dest)]).decode().strip();grade.append(dict(month=m,policy=n,receipt=st))
 print('verified',m,receipt[-1],flush=True)
(R/'qa.json').write_text(json.dumps(dict(context_pins=len(up),probability=receipt,native=native,independent_grade=grade),indent=2))
# Preserve the original ledger reference details for matched primary proposals only, explicitly offline.
# No use of hypothetical exits or profit for entry selection. Also retain full proposal ledgers for unmatched opportunities.
parts=[];summary=[]
with zipfile.ZipFile(next(P.parent.glob('R9_FEB_SEP_*OUTCOME*20261122.zip'))) as z:
 for m in M:
  n=next(n for n in z.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and f'2026-{m:02}/' in n);d=pd.read_csv(z.open(n),usecols=['original_row','role','side','leg','cycle_legs','entry_time_msc','exit_time_msc','entry_quote_ordinal','exit_quote_ordinal','entry_bid_usd','entry_ask_usd','exit_bid_usd','exit_ask_usd','aligned_hold_seconds','aligned_net_usd','original_target_net_usd','hindsight_outcome_conditioned','causal_backtest_eligible']);p=pd.read_csv(R/f'primary_{m:02}.csv.gz');k=p.target_id>=0;join=p[k].merge(d,left_on='target_id',right_on='original_row',how='left',validate='one_to_one',suffixes=('_proposal','_reference'));assert len(join)==int(k.sum()) and join.original_row.notna().all();join.insert(0,'month',m);join['fill_minus_reference_entry_ms']=join.fill_time_msc-join.entry_time_msc;join['offline_reference_only']=True;parts.append(join)
  for phase in range(6):
   for side in (-1,1):
    q=p[(p.side==side)&((p.decision_time_msc%60000)//10000==phase)];summary.append(dict(month=m,side=side,phase_10sec=phase,proposals=len(q),matched=int((q.target_id>=0).sum()),expanded_proposals=int((q.old_pool==0).sum()),expanded_matches=int(((q.old_pool==0)&(q.target_id>=0)).sum())))
pd.concat(parts,ignore_index=True).to_csv(R/'OFFLINE_matched_trade_reference.csv.gz',index=False);pd.DataFrame(summary).to_csv(R/'opportunity_execution_bridge.csv',index=False);print('offline reference rows',sum(map(len,parts)),flush=True)
