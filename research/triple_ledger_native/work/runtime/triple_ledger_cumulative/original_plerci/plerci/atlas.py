from fit import *
# Complete candidate menu forensic bound; one early action per parent; not a policy.
rows=[];ev=[]
for m in map(int,sys.argv[1:]):
 a=data(m);v=np.load(V/f'execution_{m:02}.npz');b=v['hft07_hft09_0'][:,5]/100;ix=a['valid'].astype(bool);i=a['i'][ix];y=a['y'][ix];ty=a['typ'][ix];gain=y[:,0]-y[:,3];ben=np.minimum(y[:,0],0)-np.minimum(y[:,3],0);d=pd.DataFrame(dict(i=i,kind=ty,mark=a['x'][ix,2],peak=a['x'][ix,3],gain=gain,benefit=ben,destructive=y[:,6],recovered=y[:,7],parent=y[:,3],close=y[:,0]));
 for (k,side,loss),g in d.assign(side=a['x'][ix,16],loss=y[:,3]<0).groupby(['kind','side','loss']):
  ev.append(dict(month=m,kind=k,side=side,parent_loss=loss,n=len(g),mean_gain=g.gain.mean(),mean_benefit=g.benefit.mean(),benefit_positive=(g.benefit>0).mean(),cash_positive=(g.gain>0).mean(),mean_destructive=g.destructive.mean(),mean_recovered=g.recovered.mean()))
 # Maximum loss savings with no negative net change: retrospective outcome selection only.
 chosen=d[(d.benefit>0)&(d.gain>=0)].sort_values(['i','benefit','gain'],ascending=[True,False,False]).drop_duplicates('i');best=d.sort_values(['i','gain'],ascending=[True,False]).drop_duplicates('i');best=best[best.gain>0];losses=b<0;represented=np.unique(i[y[:,3]<0]);rows.append(dict(month=m,scheduled=len(b),anchors=len(a['j']),labeled=len(d),base_loss_cash=np.minimum(b,0).sum(),losers=int(losses.sum()),losers_eligible=len(represented),unrepresented_loss_cash=float(b[losses & ~np.isin(np.arange(len(b)),represented)].sum()),retrospective_both_benefit_actions=len(chosen),retrospective_loss_saving=float(chosen.benefit.sum()),retrospective_net_gain=float(chosen.gain.sum()),retrospective_best_cash_gain=float(best.gain.sum())))
pd.DataFrame(rows).to_csv(D/'action_envelope.csv',index=False);pd.DataFrame(ev).to_csv(D/'event_atlas.csv',index=False)
