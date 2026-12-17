import sys,json,itertools
from pathlib import Path
import numpy as np,pandas as pd
from numba import njit
P,O,W=map(Path,sys.argv[1:4]);D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);
def load(m):
 r=np.memmap(W/'work'/f'rows{m:02}.bin',D,'r');z=np.load(O/f'tmp_scores{m:02}.npz');e=np.load(W/'work'/f'exec{m:02}.npz');p=np.load(W/'work'/f'pred{m:02}.npz')['r1'];parent=p[:,:,1]+4*p[:,:,0];return r,z,e,parent
# Candidate formula weights defined before grading; May only chooses independent side authority and blend.
def head(z,ext,s,mode):
 a,b,c,d=[z[f'{ext}_{t}_{s}'] for t in ['ledger','imitation','native','economic']];return {'ledger':a,'imitation':b,'hybrid':.6*a+.25*b+.15*c,'native':c,'economic':.55*c+.45*(d+1)/2,'transfer':.4*a+.2*b+.25*c+.15*(d+1)/2}[mode]
def getscore(z,ext,bu,se):return np.column_stack([head(z,ext,0,bu),head(z,ext,1,se)])
def assess(r,sc):
 y=r['y'][:,:,0];good=(r['complete']==1)&(r['gap']<=2000);ex=(y[:,0]>0)^(y[:,1]>0);truth=y[:,1]>0;s=sc[:,1]>sc[:,0];peak=y[np.arange(len(r)),s.astype(int)];reg=y.max(1)-peak;acc=[];regret=[]
 for k in range(3):
  a=good&ex&(r['kind']==k);acc.append(np.mean(s[a]==truth[a]));regret.append(np.mean(reg[a]));
 return acc,regret
r,z,e,p=load(5);cal=[];modes=['ledger','imitation','hybrid','native','economic','transfer'];baseacc,basereg=assess(r,p)
for ext in [False,True]:
 for b,s in itertools.product(modes,repeat=2):
  sc=getscore(z,ext,b,s);a,g=assess(r,sc); objective=.5*a[0]+.25*a[1]+.25*a[2];cal.append(dict(extended=ext,buy=b,sell=s,anchor=a[0],clock=a[1],event=a[2],objective=objective,mean_regret=np.mean(g)))
cal=pd.DataFrame(cal);cal.to_csv(O/'may_calibration.csv',index=False);chosen={str(ext):cal[cal.extended==ext].sort_values(['objective','mean_regret'],ascending=[False,True]).iloc[0].to_dict() for ext in [False,True]}; print('chosen',chosen,flush=True)
# blend standardized R1 and new selected formula by calibration scale, no evaluation calibration.
cc=chosen['True'];sc=getscore(z,True,cc['buy'],cc['sell']);pdiff=p[:,1]-p[:,0];cdiff=sc[:,1]-sc[:,0];scale=float(np.std(pdiff)/max(np.std(cdiff),1e-9));bl=[]
for w in [0,.25,.5,.75,1]:
 diff=(1-w)*pdiff+w*scale*cdiff;a,g=assess(r,np.column_stack([np.zeros(len(r)),diff]));bl.append((.5*a[0]+.25*a[1]+.25*a[2],w,a,g));
best=max(bl,key=lambda x:x[0]);print('blend',bl,flush=True);(O/'selection.json').write_text(json.dumps(dict(chosen=chosen,scale=scale,blend_weight=best[1],blend_calibration=bl),indent=2,default=float))
@njit
def book(f,e,valid):
 slots=np.full(3,-1,np.int32);accepted=np.zeros(len(f),np.bool_)
 for i in range(len(f)):
  if not valid[i]:continue
  for j in range(3):
   if slots[j]<f[i]:
    accepted[i]=True;slots[j]=e[i] if e[i]>=0 else 2147483647;break
 return accepted
rows=[];ports=[];imit=[]
for m in range(1,10):
 r,z,e,p=load(m);y=r['y'][:,:,0];good=(r['complete']==1)&(r['gap']<=2000);ex=(y[:,0]>0)^(y[:,1]>0);truth=y[:,1]>0;rr=np.arange(len(r));ref=r['kind']==0;df=pd.read_csv(P/f'AOVL30_reference_{m:02}.csv.gz');assert np.array_equal(r['id'][ref],df.original_row); t=(df.side=='SELL').to_numpy();scores={'R1_parent':p,'R5A_ledger':getscore(z,False,'ledger','ledger'),'R5B_ordered':getscore(z,True,'ledger','ledger'),'R5B_imitation':getscore(z,True,'imitation','imitation'),'R5B_native':getscore(z,True,'native','native')}
 for ext,label in [(False,'R5A_calibrated'),(True,'R5C_asymmetric')]:
  c=chosen[str(ext)];scores[label]=getscore(z,ext,c['buy'],c['sell'])
 d1=p[:,1]-p[:,0];v=scores['R5C_asymmetric'];d2=v[:,1]-v[:,0];scores['R5D_parent_blend']=np.column_stack([np.zeros(len(r)),(1-best[1])*d1+best[1]*scale*d2]);
 for name,sc in scores.items():
  s=(sc[:,1]>sc[:,0]).astype('i4');peak=y[rr,s];reg=y.max(1)-peak
  for k in range(3):
   for cohort,cond in [('all',np.ones(len(r),bool)),('buy_only',~truth),('sell_only',truth),('high_value',y.max(1)>=400)]:
    a=good&ex&(r['kind']==k)&cond;rows.append(dict(month=m,model=name,kind=k,cohort=cohort,n=int(a.sum()),correct=int((s[a]==truth[a]).sum()),regret_cents=int(reg[a].sum(dtype='float64')),oracle_cents=int(y.max(1)[a].sum(dtype='float64')),selected_cents=int(peak[a].sum(dtype='float64'))))
  for side in range(2):
   a=(t==side)&(df.hold.to_numpy()<=30000);cap=a&(df.net.to_numpy()>=100)&(df.net.to_numpy()>=.8*df.same_peak.to_numpy());imit.append(dict(month=m,model=name,side=side,n=int(a.sum()),matches=int((s[ref][a]==side).sum()),high_capture_n=int(cap.sum()),high_capture_matches=int((s[ref][cap]==side).sum())))
  # independent native population, same next quote fill, same exit and same three-slot constraints as parent.
  ix=np.flatnonzero(r['kind']>0);ix=ix[np.r_[True,np.diff(r['f'][ix])!=0]];ff=r['f'][ix];ee=e['e'][rr,s,1][ix];net=e['net'][rr,s,1][ix];duration=e['duration'][rr,s,1][ix];ok=(r['t'][ix]-r['decision_t'][ix])<=2000;accepted=book(ff,ee,ok);closed=accepted&(ee>=0);pnl=net[closed].astype(np.int64);ports.append(dict(month=m,model=name,closed=int(closed.sum()),accepted=int(accepted.sum()),unclosed=int((accepted&~closed).sum()),late=int((duration[closed]>30000).sum()),net_cents=int(pnl.sum()),wins=int((pnl>0).sum()),gross_profit=int(pnl[pnl>0].sum()),gross_loss=int(pnl[pnl<0].sum())))
 print('grade',m,flush=True)
R=pd.DataFrame(rows);R.to_csv(O/'directional_monthly.csv',index=False);I=pd.DataFrame(imit);I.to_csv(O/'imitation_monthly.csv',index=False);A=pd.DataFrame(ports);A.to_csv(O/'execution_monthly.csv',index=False)
for scope,lo in [('all',1),('frozen',6)]:
 g=R[R.month>=lo].groupby(['model','kind','cohort']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.correct/g.n;g.to_csv(O/f'directional_{scope}.csv',index=False);i=I[I.month>=lo].groupby(['model','side']).sum(numeric_only=True).drop(columns='month').reset_index();i['match_rate']=i.matches/i.n;i['high_capture_match_rate']=i.high_capture_matches/i.high_capture_n;i.to_csv(O/f'imitation_{scope}.csv',index=False);p=A[A.month>=lo].groupby('model').sum(numeric_only=True).drop(columns='month').reset_index();p['win_rate']=p.wins/p.closed;p.to_csv(O/f'execution_{scope}.csv',index=False);print(scope,g[g.cohort=='all'].pivot(index='model',columns='kind',values='accuracy').to_string(),p[['model','closed','net_cents','win_rate']].to_string(index=False),flush=True)
