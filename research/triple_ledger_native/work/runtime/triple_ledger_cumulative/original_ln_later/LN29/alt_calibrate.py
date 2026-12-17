"""Bounded calibration of the improved reach screen. Original models and original credit policies remain frozen."""
from alternate import *
from itertools import product

def search():
 aa=[alt_arr(m,True) for m in M];parent=np.concatenate([b['q'][b['flags'][:,0]!=0].max(1) for b,*_ in aa]);new=np.concatenate([b['q'][b['old']==0].max(1) for b,*_ in aa]);alt=np.concatenate([b['q'][(b['old']>0)&(b['flags'][:,0]==0)].max(1) for b,*_ in aa]);rows=[]
 for pc,nc,ac,cd,boost in product(np.quantile(parent,[.02,.04,.06,.08]),np.quantile(new,[.8,.9,.95,.98]),[1.0,*np.quantile(alt,[.85,.95])],(1000,1500),(0.,.25)):
  cfg=dict(pcut=float(pc),ncut=float(nc),acut=float(ac),cd=cd,cap=6,boost=boost,maxage=3600000);rr=[run_credit(a,cfg)[0] for a in aa];r=pd.DataFrame(rr);z=r.sum().to_dict();vol=r.proposals/r.ledger;rows.append(dict(**cfg,**z,min_volume=float(vol.min()),max_volume=float(vol.max()),precision=z['correct']/max(1,z['proposals']),worst_delta=int((r.correct-r.parent_correct).min()),safe=bool(z['proposals']<=z['parent_proposals'] and vol.min()>=.95 and vol.max()<=1.15)))
 d=pd.DataFrame(rows);d.to_csv(R/'alt_recalibration.csv',index=False);safe=d[d.safe & (d.new_proposals>0)];print('alternate recalibration',len(d),'safe',len(safe),flush=True);best=safe.sort_values(['correct','retained','precision'],ascending=False).iloc[0];k=['pcut','ncut','acut','cd','cap','boost','maxage'];cfg={a:int(best[a]) if a in ('cd','cap','maxage') else float(best[a]) for a in k};(R/'alt_recalibrated_selected.json').write_text(json.dumps(cfg,indent=2));print(best[['correct','proposals','retained','lost','gained','new_matches','outside']].to_dict(),flush=True);return cfg
if __name__=='__main__':
 cfg=search();rows=[]
 for m in M:
  r,_=run_credit(alt_arr(m),cfg,R/f'alt_recalibrated_{m:02}.csv.gz');rows.append(dict(month=m,**r));print('recalibrated',m,r,flush=True)
 d=pd.DataFrame(rows);d['volume']=d.proposals/d.ledger;d.to_csv(R/'alt_recalibrated_monthly.csv',index=False);s=d.sum(numeric_only=True);s['recall']=s.correct/s.ledger;s['precision']=s.correct/s.proposals;s['min_volume']=d.volume.min();s['max_volume']=d.volume.max();s.to_frame('value').to_csv(R/'alt_recalibrated_summary.csv');print(s.to_string(),flush=True)
