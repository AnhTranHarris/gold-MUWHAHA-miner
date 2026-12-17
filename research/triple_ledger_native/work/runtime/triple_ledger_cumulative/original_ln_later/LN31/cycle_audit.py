import sys, numpy as np,pandas as pd, json, numba as nb
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN30_REMEDIATION'));import research as old
from study import ledger, EX
R=P/'results';BINS=np.array([0,1000,3000,5000,10000,20000,30000,45000,60000,90000,180000,300000,10**15],dtype='i8')
rows=[];gaps=[]
for m in range(1,10):
 d=ledger(m);a=old.ref(m);assert np.array_equal(d.original_row,a[:,0]);s=a[:,4];t=a[:,2];end=a[:,3];leg=d.leg.values;gap=t[1:]-t[:-1];exgap=t[1:]-end[:-1];same=s[1:]==s[:-1];same_min=t[1:]//60000==t[:-1]//60000;curleg=leg[1:];orig=d.original_entry_sec.values;ogap=orig[1:]-orig[:-1]
 for name,mask in [('all',np.ones(len(same),bool)),('first',curleg==1),('subsequent',curleg>1),('same_mapped_minute',same_min),('different_mapped_minute',~same_min)]:
  rows.append(dict(month=m,group=name,n=int(mask.sum()),opposite=int((~same&mask).sum()),same=int((same&mask).sum()),overlap=int(((exgap<0)&mask).sum()),median_entry_gap_ms=float(np.median(gap[mask])),median_post_exit_gap_ms=float(np.median(exgap[mask])),median_original_gap_s=float(np.median(ogap[mask]))))
 for k in range(len(BINS)-1):
  mask=(gap>=BINS[k])&(gap<BINS[k+1]);gaps.append(dict(month=m,bin=k,lo=int(BINS[k]),hi=int(BINS[k+1]),n=int(mask.sum()),same=int((same&mask).sum())))
pd.DataFrame(rows).to_csv(R/'cycle.csv',index=False);G=pd.DataFrame(gaps);G.to_csv(R/'cycle_gap.csv',index=False);stats=G.groupby('bin')[['n','same']].sum();prior=(stats.same.values+10)/(stats.n.values+20);print('transition audit',stats.assign(p_same=prior).to_string(),flush=True)
# Runtime has own previous proposal only. Decision timestamps fixed; scores do not depend on future data.
@nb.njit
def dec(t,b,p,alpha,prior,bins):
 out=np.empty(len(t),np.int8);last=-10**15;side=0
 for i in range(len(t)):
  score=np.log(max(1e-8,b[i,0]))-np.log(max(1e-8,b[i,1]));gap=t[i]-last;k=min(len(prior)-1,np.searchsorted(bins,gap,side='right')-1);z=prior[k];v=np.log(z/(1-z))
  if gap<300000:score+=alpha*side*v
  side=1 if score>=0 else -1;out[i]=side;last=t[i]
 return out
A=[]
for m in range(5,10):
 b=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',EX);a=old.ref(m);j=old.admit(b['t'],b['q'].max(1),.0884649157524108,1500);t=b['t'][j];f=b['f'][j];v=b['q'][j];A.append((m,t,f,v,a))
res=[]
for alpha in [0.,.2,.5,1.,1.5,2.,3.]:
 for m,t,f,v,a in A:
  side=dec(t,v,0,alpha,prior,BINS);match=old.match(f,side,a);cal=old.cal(t,f);ac=a[a[:,2]//old.DAY%5==0];mc=old.match(f[cal],side[cal],ac);res.append(dict(month=m,alpha=alpha,proposals=len(t),correct=int((match>=0).sum()),cal_correct=int((mc>=0).sum())))
res=pd.DataFrame(res);res.to_csv(R/'cycle_decoder.csv',index=False);g=res.groupby('alpha')[['proposals','correct','cal_correct']].sum();print(g.to_string(),flush=True);best=float(g.cal_correct.idxmax());(R/'cycle_decoder_selected.json').write_text(json.dumps(dict(alpha=best,bins=BINS.tolist(),p_same=prior.tolist(),**{k:int(v) for k,v in g.loc[best].items()})))
for m,t,f,v,a in A:
 side=dec(t,v,0,best,prior,BINS);match=old.match(f,side,a);pd.DataFrame(dict(decision_time_msc=t,fill_time_msc=f,side=side,target_id=np.where(match>=0,a[np.maximum(match,0),0],-1))).to_csv(R/f'cycle_proposals{m:02}.csv.gz',index=False,compression='gzip')
