from research import *
import glob

def main(m):
 q=raw(m);tt=q['t'];gap=np.zeros(len(q),dtype=np.int32);np.cumsum(np.diff(tt)>2000,dtype=np.int32,out=gap[1:]);rows=[];bench=[];draw=[];forensic=[]
 for prefix in ['','selective_']:
  z=np.load(D/f'{prefix}decisions_{m:02}.npz');ref=pd.read_csv(D/f'{prefix}monthly_{m}.csv');p=pd.read_csv(D/f'{prefix}paired_{m}.csv');cfgs=ref.config.unique()
  for cfg in cfgs:
   r=load_entries(m,cfg);f=r['fill_ordinal'];s=r['side'];n=len(f);end=np.searchsorted(tt,tt[f]+30000,side='right');witness=end<len(q);valid=witness&(end>f+1);ix=np.flatnonzero(valid);valid[ix]&=gap[end[ix]]==gap[f[ix]];policies=ref[ref.config==cfg].policy.unique();V={};key=cfg.replace(' ','_')+'_' if not prefix else ''
   if not prefix:
    x,rq,fi,marks,meta=scan(q,f,s);assert np.array_equal(meta[:,0].astype(bool),valid);strict=valid;oracle=meta[:,1];qa=pd.read_csv(D/f'qa_{m}.csv');assert int(oracle[strict].astype(np.int64).sum())==int(qa[qa.config==cfg].oracle.iloc[0]);grid=np.max(marks,axis=1);ok=strict&(grid!=NA);assert np.all(grid[ok]<=oracle[ok]);b=dict(month=m,config=cfg,n=n,strict=int(strict.sum()),oracle_net_cents=int(oracle[strict].astype('int64').sum()),grid_ceiling_cents=int(grid[ok].astype('int64').sum()),grid_known=int(ok.sum()),oracle_same_grid_cents=int(oracle[ok].astype('int64').sum()),grid_wins=int((grid[ok]>0).sum()),oracle_wins_same=int((oracle[ok]>0).sum()));bench.append(b)
    del x,rq,fi,marks,meta
   for pol in policies:
    dr=z[key+pol+'_request'].astype(np.int32);de=z[key+pol+'_exit'].astype(np.int32);req=np.where(dr>=0,f+dr,-1);e=np.where(de>=0,f+de,-1);assert np.all(req[req>=0]>f[req>=0]);assert np.all(tt[req[req>=0]]-tt[f[req>=0]]<=30000);ex=e>=0;assert np.array_equal(e[ex],req[ex]+1);assert np.all(tt[e[ex]]-tt[f[ex]]<=30000);expected=(req>=0)&(req+1<len(q));i=np.flatnonzero(expected);expected[i]&=tt[req[i]+1]-tt[f[i]]<=30000;assert np.array_equal(ex,expected)
    good=ex.copy();i=np.flatnonzero(ex);good[i]&=gap[e[i]]==gap[f[i]];v=np.full(n,NA,np.int32);obs=v.copy();obs[i]=np.where(s[i]==0,q['b'][e[i]]-q['a'][f[i]]-2,q['b'][f[i]]-q['a'][e[i]]-2);v[good]=obs[good];V[pol]=v
    for label,k in [('ALL',np.ones(n,bool)),('BUY',s==0),('SELL',s==1)]:
     i=np.flatnonzero(good&k);a=v[i].astype('int64');sr=ref[(ref.config==cfg)&(ref.policy==pol)&(ref.side==label)].iloc[0];vals={'n':int(k.sum()),'known':len(i),'wins':int((a>0).sum()),'net_cents':int(a.sum()),'gross_profit':int(a[a>0].sum()),'gross_loss':int(a[a<0].sum()),'below_200':int((a<=-200).sum()),'below_500':int((a<=-500).sum()),'strict_known':int((good&k&valid).sum()),'strict_net_cents':int(v[good&k&valid].astype('int64').sum()),'observed':int((ex&k).sum()),'gap_uncertain':int((ex&~good&k).sum()),'hold_ms_sum':int((tt[e[i]]-tt[f[i]]).sum())};assert all(int(sr[j])==v0 for j,v0 in vals.items()),(m,cfg,pol,label,[(j,sr[j],v0) for j,v0 in vals.items() if int(sr[j])!=v0]);rows.append(dict(month=m,workflow=prefix or 'first',config=cfg,policy=pol,side=label,metrics=len(vals)))
    if cfg=='R99 broad':
     # closed P&L curve only: aggregate simultaneous exit ordinal, not actual account equity.
     i=np.flatnonzero(good);order=np.argsort(e[i],kind='stable');j=i[order];ee=e[j];vals=v[j].astype('int64');bound=np.r_[0,np.flatnonzero(np.diff(ee))+1];cash=np.add.reduceat(vals,bound) if len(vals) else np.array([],np.int64);cum=np.r_[0,np.cumsum(cash)];draw.append(dict(month=m,workflow=prefix or 'first',policy=pol,net=int(cum[-1]),min_prefix=int(cum.min()),max_prefix=int(cum.max()),max_closed_drawdown=int((np.maximum.accumulate(cum)-cum).max()),extra20_net=int(vals.sum()-20*len(vals)),extra20_wins=int((vals>20).sum()),known=len(vals)))
   for pol,v in V.items():
    base=V['timer28'];k=(base!=NA)&(v!=NA);diff=v[k].astype('int64')-base[k];sr=p[(p.config==cfg)&(p.policy==pol)].iloc[0];assert int(sr.common)==k.sum() and int(sr.delta_cents)==diff.sum() and int(sr.improved)==(diff>0).sum() and int(sr.damaged)==(diff<0).sum();
    if cfg=='R99 broad' and pol in ['timer28','source','bellman','risk','tree','ridge_joint','tree_positive','tree_joint','tree_risk_joint','timer28_guard2']:
     forensic.append(dict(month=m,workflow=prefix or 'first',policy=pol,common=int(k.sum()),net_on_common=int(v[k].astype('int64').sum()),baseline_on_common=int(base[k].astype('int64').sum()),delta=int(diff.sum()),unresolved=int((v==NA).sum()),newly_known=int(((v!=NA)&(base==NA)).sum()),newly_unresolved=int(((v==NA)&(base!=NA)).sum())))
 pd.DataFrame(rows).to_csv(D/f'verify_{m}.csv',index=False);pd.DataFrame(bench).to_csv(D/f'grid_{m}.csv',index=False);pd.DataFrame(draw).to_csv(D/f'draw_{m}.csv',index=False);pd.DataFrame(forensic).to_csv(D/f'comparison_{m}.csv',index=False);print('VERIFIED',m,len(rows),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
