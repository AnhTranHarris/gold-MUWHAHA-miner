"""Cycle 4: causal asymmetric multi-resolution analog memory, no reference outcomes in runtime."""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd
from numba import njit
from aovl30 import QT
W,Q,O=map(Path,sys.argv[1:]);N=228;DT=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(N,))]);
@njit
def digit(x,l,h): return 0 if x<l else 2 if x>h else 1
@njit
def keys(x,s):
 # BUY and SELL economic state is modeled separately: bid recovery vs ask deterioration,
 # spread, signed volatility, local range position, HTF and intrinsic transition geometry.
 z=1 if s==0 else -1; d=0 if s==0 else 1; v=2 if s==0 else 5; vopp=3 if s==0 else 4
 short=digit(z*x[2*16+6+d],-.25,.25); loc=digit((x[4*16+8+d]-.5)*z,-.2,.2);vol=digit(x[4*16+v]-x[4*16+vopp],-.6,.6);htf=digit(z*x[9*16+6+d],-.12,.12);pressure=digit(x[2*16+12]*z,-.03,.03);dc=digit(z*x[192+5],-.5,.5);spread=digit(x[1*16+11],15,35);clock=digit(x[223],-.5,.5)
 return np.array([0,short+3*loc,short+3*loc+9*vol+27*spread,loc+3*htf+9*dc+27*pressure+81*clock],np.int32)
@njit
def memory(t,dt,f,kind,complete,gap,x,y,net,duration):
 # Three exponentially decayed clocks, four nested state resolutions, separate side books.
 horizons=np.array([120000.,900000.,7200000.]);stats=np.zeros((2,3,4,243,4));last=np.zeros((2,3,4,243),np.int64);output=np.zeros((len(t),2,3),np.float32);h=0;lastf=-1
 for i in range(len(t)):
  # A strictly later observed quote timestamp witnesses completion. No matched reference outcome is used.
  while h<i and t[h]+30000<dt[i]:
   if kind[h]>0 and f[h]!=lastf:
    lastf=f[h]
    if complete[h] and gap[h]<=2000:
     for s in range(2):
      if not np.isfinite(net[h,s]) or duration[h,s]<0 or duration[h,s]>30000:continue
      k=keys(x[h],s);targets=np.array([1.,(1. if y[h,s,0]>0 else 0.),np.arcsinh(y[h,s,0]/100.),net[h,s]/100.]);tt=t[h]+30000
      for j in range(3):
       for l in range(4):
        b=k[l];dec=np.exp(-max(0,tt-last[s,j,l,b])/horizons[j]);stats[s,j,l,b,:]=stats[s,j,l,b,:]*dec+targets;last[s,j,l,b]=tt
   h+=1
  for s in range(2):
   k=keys(x[i],s);num=np.zeros(3);den=0.
   for j in range(3):
    for l in range(4):
     b=k[l];v=stats[s,j,l,b];count=v[0]*np.exp(-max(0,dt[i]-last[s,j,l,b])/horizons[j]);w=(l+1)*count/(count+8.)/(j+1)
     if v[0]>0:num+=w*v[1:]/v[0];den+=w
   if den>0:output[i,s]=num/den
   else:output[i,s,0]=.5
 return output
rows={};mem={};pred={}; chosen=json.loads((O/'fit_receipt.json').read_text())['chosen'];qa=[]
for m in range(1,10):
 a=np.memmap(W/f'rows{m:02}.bin',DT,'r');z=np.load(W/f'exec{m:02}.npz');x=np.ascontiguousarray(a['x']); y=np.ascontiguousarray(a['y']);net=np.ascontiguousarray(z['net'][:,:,1]);dur=np.ascontiguousarray(z['duration'][:,:,1]);args=(a['t'],a['decision_t'],a['f'],a['kind'],a['complete'],a['gap'],x,y,net,dur);v=memory(*args);cut=min(20000,len(a));v2=memory(*(u[:cut] for u in args));assert np.array_equal(v[:cut],v2);qa.append([m,cut]);rows[m]=a;mem[m]=v;pred[m]=np.load(W/f'pred{m:02}.npz')['r1'];print('online',m,len(a),flush=True)
# Use May only to choose how much analog evidence to give the retained R1 specialists.
a=rows[5];y=a['y'][:,:,0];good=(a['complete']==1)&(a['gap']<=2000);ex=(y[:,0]>0)^(y[:,1]>0);truth=y[:,1]>0; p=pred[5];r1=p[:,:,1]+chosen['r1']*p[:,:,0];v=mem[5];cal=[]
for w in [.125,.25,.5,1,2,4,8]:
 for economic in [0.,.5,1.]:
  sc=r1+w*(v[:,:,1]+4*v[:,:,0]+economic*v[:,:,2]);s=sc[:,1]>sc[:,0];acc=[np.mean(s[k]==truth[k]) for k in [good&ex&(a['kind']==0),good&ex&(a['kind']>0)]];cal.append(dict(w=w,economic=economic,anchor_acc=acc[0],probe_acc=acc[1],balanced=np.mean(acc)))
best=max(cal,key=lambda v:v['balanced']);pd.DataFrame(cal).to_csv(O/'online_calibration.csv',index=False);print('selected',best,flush=True)
@njit
def book(f,e,eligible,entry_ok):
 slots=np.full(3,-1,np.int32);accepted=np.zeros(len(f),np.bool_);expired=0;occupied=0;unclosed=0
 for i in range(len(f)):
  if not eligible[i]:continue
  if not entry_ok[i]:expired+=1;continue
  k=-1
  for j in range(3):
   if slots[j]<=f[i]-1:k=j;break
  if k<0:occupied+=1;continue
  accepted[i]=True
  if e[i]<0:slots[k]=2147483647;unclosed+=1
  else:slots[k]=e[i]
 return accepted,expired,occupied,unclosed
result=[];port=[];daily=[]; predout=[]
for m,a in rows.items():
 p=pred[m];v=mem[m];r1=p[:,:,1]+chosen['r1']*p[:,:,0];score=r1+best['w']*(v[:,:,1]+4*v[:,:,0]+best['economic']*v[:,:,2]);s=(score[:,1]>score[:,0]).astype('i4');rr=np.arange(len(a));y=a['y'][:,:,0];peak=y[rr,s];hi=y.max(axis=1);good=(a['complete']==1)&(a['gap']<=2000);ex=(y[:,0]>0)^(y[:,1]>0);truth=y[:,1]>0
 for k in range(3):
  for scope,mask in [('all_observed',(a['kind']==k)&(a['complete']==1)),('strict',(a['kind']==k)&good)]:
   x=mask&ex
   for cohort,c in [('all',mask),('buy_only',x&~truth),('sell_only',x&truth),('high_value',x&(hi>=400))]:
    z=x&c;result.append(dict(month=m,model='r4',kind=k,scope=scope,cohort=cohort,n=int(c.sum()),exclusive=int(z.sum()),correct=int((z&(s==truth)).sum()),best_peak_cents=int(np.sum(hi[c],dtype='float64')),chosen_peak_cents=int(np.sum(peak[c],dtype='float64')),direction_regret_cents=int(np.sum(hi[c]-peak[c],dtype='float64'))))
 ix=np.flatnonzero(a['kind']>0);ix=ix[np.r_[True,np.diff(a['f'][ix])!=0]];z=np.load(W/f'exec{m:02}.npz');e=z['e'][rr,s,1][ix];net=z['net'][rr,s,1][ix];dur=z['duration'][rr,s,1][ix];accepted,expired,occ,unclosed=book(a['f'][ix],e,np.ones(len(ix),bool),a['t'][ix]-a['decision_t'][ix]<=2000);closed=accepted&(e>=0);v=net[closed].astype('i8');port.append(dict(month=m,model='r4',arm='common_capture',candidates=len(ix),accepted=int(accepted.sum()),closed=int(closed.sum()),expired=expired,occupied=occ,unclosed=unclosed,late=int((dur[closed]>30000).sum()),net_cents=int(v.sum()),wins=int((v>0).sum()),gross_profit_cents=int(v[v>0].sum()),gross_loss_cents=int(v[v<0].sum())));q=np.memmap(Q/f'month{m:02}.bin',QT,'r');d=pd.DataFrame(dict(day=pd.to_datetime(q['t'][e[closed]],unit='ms').strftime('%Y-%m-%d'),net=v,late=dur[closed]>30000));d['win']=d.net>0;g=d.groupby('day').agg(n=('net','size'),net_cents=('net','sum'),wins=('win','sum'),late=('late','sum')).reset_index();g['model']='r4';g['arm']='common_capture';g['month']=m;daily.append(g);i=np.flatnonzero(a['kind']==0);predout.append(pd.DataFrame(dict(month=m,id=a['id'][i],model='r4',selected_side=np.where(s[i]==0,'BUY','SELL'),buy_score=score[i,0],sell_score=score[i,1])))
for path,new in [('directional_monthly.csv',pd.DataFrame(result)),('portfolio_monthly.csv',pd.DataFrame(port)),('portfolio_daily.csv',pd.concat(daily)),('reference_predictions.csv.gz',pd.concat(predout))]:
 old=pd.read_csv(O/path);old=old[old.model!='r4'];pd.concat([old,new],ignore_index=True).to_csv(O/path,index=False)
for split,mo in [('all',1),('frozen',6)]:
 r=pd.DataFrame(result);r=r[(r.month>=mo)&(r.scope=='strict')&(r.cohort=='all')].groupby(['model','kind'])[['n','exclusive','correct','direction_regret_cents','best_peak_cents','chosen_peak_cents']].sum().reset_index();r['accuracy']=r.correct/r.exclusive;r['split']=split;old=pd.read_csv(O/f'directional_{split}.csv');pd.concat([old[old.model!='r4'],r]).to_csv(O/f'directional_{split}.csv',index=False);print(r.to_string(index=False));p=pd.DataFrame(port);p=p[p.month>=mo].groupby(['model','arm'])[['candidates','accepted','closed','expired','occupied','unclosed','late','net_cents','wins','gross_profit_cents','gross_loss_cents']].sum().reset_index();p['win_rate']=p.wins/p.closed;p['profit_factor']=p.gross_profit_cents/-p.gross_loss_cents;p['split']=split;old=pd.read_csv(O/f'portfolio_{split}.csv');pd.concat([old[old.model!='r4'],p]).to_csv(O/f'portfolio_{split}.csv',index=False);print(p.to_string(index=False))
pd.DataFrame(qa,columns=['month','prefix_rows_equal']).to_csv(O/'online_prefix_qa.csv',index=False);(O/'online_selection.json').write_text(json.dumps(best,indent=2))
