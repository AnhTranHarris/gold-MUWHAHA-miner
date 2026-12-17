from pathlib import Path
import numpy as np,pandas as pd,json,hashlib,zipfile,sys
from forensics import P,Q,O,NAMES,near,target,match_detail,pairs
from router import prepare,score_models,load_models,select
# Whole frozen-month attribution, pairwise relationships, archived count verification, causal router ablations.
months=range(6,10);gr=pd.concat([pd.read_csv(O/f'router_grade_{m:02}.csv') for m in months]);gr.to_csv(O/'router_monthly.csv',index=False)
g=gr.groupby('name',sort=False).agg(proposals=('proposals','sum'),correct=('correct','sum'),timing=('timing','sum'),min_monthly_volume=('volume_ratio','min'),max_monthly_volume=('volume_ratio','max'));g['recall']=g.correct/109193;g['precision']=g.correct/g.proposals;g['unmatched']=g.proposals-g.correct;g.to_csv(O/'router_summary.csv');print(g.to_string())
rows=[];attrib=[];coh=[];agree=[];basecfg=json.loads((O/'router_selected.json').read_text());sel=basecfg['champion'];name=sel['name'];models=load_models();reg=json.loads((O/'regime_definition.json').read_text());v1,v2=reg['may_range_cutoffs_usd']
for m in range(5,10):
 gg=pd.read_csv(O/f'grades_{m:02}.csv');t,d=target(m)
 for v,n,arch in [('16','LN16','lattice'),('19','LN19','graph'),('21','LN21','micro_supervised'),('25','LN25','context50')]:
  p=P/v
  if m==5:
   if v=='25': r=json.loads((p/'selectedctx.json').read_text())[arch]
   else:r=next(x for x in json.loads((p/('grid_selected.json' if v=='16' else 'graph_selected.json' if v=='19' else 'selected.json')).read_text()) if x['name']==arch)
  elif v=='25':r=pd.read_csv(p/f'context{m:02}_context50.csv').iloc[0]
  else:r=pd.read_csv(p/(f'grid_result{m:02}.csv' if v=='16' else f'graph_result{m:02}.csv' if v=='19' else f'result{m:02}.csv')).query('name==@arch').iloc[0]
  x=gg.query('model==@n').iloc[0];rows.append(dict(month=m,model=n,archived_proposals=int(r['proposals']),replayed_proposals=int(x.proposals),archived_correct=int(r['joint']),replayed_correct=int(x.correct),archived_timing=int(r['timing']),replayed_timing=int(x.timing)))
 for n in NAMES[:2]:
  r=pd.read_csv(Q/'trained'/'independent_regrade.csv').query('model==@n and month==@m').iloc[0];x=gg.query('model==@n').iloc[0];assert (r.proposals,r.joint,r.timing)==(x.proposals,x.correct,x.timing)
 if m==5:continue
 h=pd.read_csv(O/f'target_matches_{m:02}.csv.gz');q=pd.read_csv(O/f'router_champion_{m:02}.csv.gz');hit=h.target_id.isin(q.loc[q.target_id>=0,'target_id']);base=h.LN04_R1;anynear=near(q.fill_time_msc.to_numpy(),t[:,2]);same=np.zeros(len(q),bool)
 for side in [-1,1]:ix=q.side.to_numpy()==side;same[ix]=near(q.fill_time_msc.to_numpy()[ix],t[t[:,4]==side,2]);
 off=q.target_id<0;attrib.append(dict(month=m,correct=int(hit.sum()),retained_LN04=int((hit&base).sum()),new_vs_LN04=int((hit&~base).sum()),lost_LN04=int((~hit&base).sum()),not_in_individual_match_union=int((hit&(h.match_count==0)).sum()),unmatched=int(off.sum()),off_ledger=int((off&~anynear).sum()),opposite_only=int((off&anynear&~same).sum()),same_near_unmatched=int((off&same).sum())))
 h['router']=hit;h['volatility']=np.where(h.range60_usd<v1,'low',np.where(h.range60_usd<v2,'mid','high'));h['structure']=np.where(h.efficiency60.abs()>=.35,'directional','mixed');h['clock_block']=(h.entry_time_msc//21600000)%4;h['leg_group']=np.where(h.leg==1,'first','subsequent');h['phase']=pd.cut((h.entry_time_msc//1000)%60,[-1,4,9,19,29,44,59],labels=['0-4','5-9','10-19','20-29','30-44','45-59']);h['historical_outcome']=np.where(h.historical_net_usd>0,'positive','nonpositive')
 for col in ['leg_group','volatility','structure','clock_block','phase','historical_outcome','side']:
  for k,z in h.groupby(col,observed=True):coh.append(dict(month=m,dimension=col,cohort=k,ledger=len(z),router=int(z.router.sum()),base=int(z.LN04_R1.sum()),new=int((z.router&~z.LN04_R1).sum()),lost=int((~z.router&z.LN04_R1).sum())))
 # Decision-time co-occurrence, not retrospective target match: same/contradictory direction at a timestamp.
 r=prepare(m);mask=r['mask'];votes=np.array([int(x).bit_count() for x in mask]);conf=r['X'][:,43]>0
 for k in range(1,7):
  ix=votes==k;agree.append(dict(month=m,support=k,events=int(ix.sum()),opposite_events=int((ix&conf).sum()),eligible_same_side=int(r['y'][ix].sum()),matched_dedup=int(r['assigned'][ix].sum())))
pd.DataFrame(rows).to_csv(O/'archived_replay_comparison.csv',index=False);pd.DataFrame(attrib).to_csv(O/'router_attribution.csv',index=False);pd.DataFrame(coh).to_csv(O/'router_cohorts.csv',index=False);pd.DataFrame(agree).to_csv(O/'event_support_diagnostic.csv',index=False)
print('attribution',pd.DataFrame(attrib).sum(numeric_only=True).to_dict());print('archive replay',pd.DataFrame(rows).to_string(index=False))
# Exact archive hashes (not raw dataset copies); all binary-month fingerprints to permit equivalent replay.
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
paths=[*P.parent.glob('LN15*.zip'),*P.parent.glob('LN17*.zip'),*P.parent.glob('LN20*.zip'),*P.parent.glob('LN23*.zip'),*Q.glob('*FULL_TRAINED_RECONSTRUCTION*.zip'),*P.parent.glob('R9*20261122.zip'),*[Q/f'month{m:02}.bin' for m in range(5,10)]]
(O/'audit_source_hashes.json').write_text(json.dumps({str(p.relative_to(P.parent)):sha(p) for p in paths},indent=2))
# Informative May-calibrated relative path-efficiency cohort diagnostic.
may=pd.read_csv(O/'target_matches_05.csv.gz');v1,v2=may.efficiency60.abs().quantile([1/3,2/3]);d=pd.concat([pd.read_csv(O/f'target_matches_{m:02}.csv.gz') for m in range(6,10)]);d['relative_path_efficiency']=np.where(d.efficiency60.abs()<v1,'low',np.where(d.efficiency60.abs()<v2,'mid','high'));ids=set(pd.concat([pd.read_csv(O/f'router_champion_{m:02}.csv.gz',usecols=['target_id']) for m in range(6,10)]).target_id);d['router']=d.target_id.isin(ids);d['union']=d.match_count>0;rows=[]
for k,z in d.groupby('relative_path_efficiency'):
 for n in NAMES+['union','router']:rows.append(dict(cohort=k,model=n,ledger=len(z),correct=int(z[n].sum()),recall=z[n].mean()))
pd.DataFrame(rows).to_csv(O/'relative_path_efficiency.csv',index=False);j=json.loads((O/'regime_definition.json').read_text());j['may_abs_efficiency_tertiles']=[float(v1),float(v2)];j['absolute_directional_threshold_caution']='Only 109 of 109193 targets exceed .35; relative terciles added for informative diagnostic, not trading gate.';(O/'regime_definition.json').write_text(json.dumps(j,indent=2))
