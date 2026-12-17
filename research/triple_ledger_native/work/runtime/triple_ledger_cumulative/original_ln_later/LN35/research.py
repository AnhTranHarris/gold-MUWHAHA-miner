"""LN35: state-specific economic forecasts; all periods historical development.
Never use retrospective virtual direction as the admitted direction. No production exit policy.
"""
import os
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import sys,json,time
import numpy as np,pandas as pd,lightgbm as lgb,numba as nb
P=Path(__file__).resolve().parent;W=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/ln35');R=P/'results';R.mkdir(exist_ok=True)
DT=np.dtype([('t','<i8'),('fill','<i8'),('state','<i4'),('clock','<i4'),('x','<f4',(64,)),('y','<f4',(2,8))]);DAY=86400000
NAMES=['formation_or_uncertain','continuation','exhaustion','opposing_recovery']
def read(m):return np.memmap(W/f'rows{m:02}.bin',DT,'r')
def blocks(a):
 t=a['t'];f=a['fill'];ok=(t%DAY>=120000)&(f%DAY<DAY-32000);b=t//DAY%5;return ok&(b>=2),ok&(b==0),ok&(b==1)
def fit():
 rng=np.random.default_rng(3501);xx=[];yy=[];ss=[];rr=[]
 for m in range(1,10):
  a=read(m);tr,_,_=blocks(a);ix=np.flatnonzero(tr&(rng.random(len(a))<.065));v=a['y'][ix];good=np.isfinite(v).all((1,2));ix=ix[good];v=v[good];xx.append(a['x'][ix]);yy.append(v);ss.append(a['state'][ix]);rr.append(dict(month=m,candidates=len(a),train=len(ix),eligible=int(np.isfinite(a['y'][:,0,3]).sum())))
 x=np.concatenate(xx);y=np.concatenate(yy)/100;s=np.concatenate(ss);del xx,yy,ss
 # Forecast genuinely forward price outcomes. Robust loss limits training leverage from spikes;
 # all evaluation payoffs remain untrimmed. Same targets and capacity for market-only/full.
 reward=.6*y[:,:,3]+.4*y[:,:,5];contrast=(reward[:,0]-reward[:,1])/2;common=reward.mean(1);short=(y[:,0,1]-y[:,1,1])/2
 cfg=dict(objective='regression',learning_rate=.075,num_leaves=23,max_bin=63,min_data_in_leaf=160,lambda_l2=10,verbosity=-1,num_threads=4,seed=3501,force_col_wise=True)
 def train(n,feat,label,mask,rounds=48):
  st=time.monotonic();md=lgb.train(cfg,lgb.Dataset(feat[mask],label=np.clip(label[mask],-5,5)),num_boost_round=rounds);md.save_model(str(R/f'{n}.txt'));print('FIT',n,int(mask.sum()),round(time.monotonic()-st,2),flush=True)
 all_=np.ones(len(x),bool)
 for n,f in [('market',x[:,:32]),('full',x)]:
  train(n+'_contrast',f,contrast,all_);train(n+'_common',f,common,all_,32)
 for k in range(4):train('state'+str(k),x,contrast,s==k,40)
 train('fast',x,short,all_,40)
 pd.DataFrame(rr).to_csv(R/'training.csv',index=False)
def score():
 models={p.stem:lgb.Booster(model_file=str(p)) for p in R.glob('*.txt')};diag=[]
 for m in range(1,10):
  a=read(m);x=a['x'];s=a['state'];z=np.empty((len(a),5,2),'f4');t0=time.monotonic()
  for lo in range(0,len(a),125000):
   hi=min(len(a),lo+125000);xx=x[lo:hi];ss=s[lo:hi]
   def pred(n,f):return models[n].predict(f,num_threads=4).astype('f4')
   mc=pred('market_common',xx[:,:32]);md=pred('market_contrast',xx[:,:32]);fc=pred('full_common',xx);fd=pred('full_contrast',xx);sd=np.empty(len(xx),'f4')
   for k in range(4):
    mask=ss==k
    if mask.any():sd[mask]=pred('state'+str(k),xx[mask])
   fast=pred('fast',xx)
   for k,(c,d) in enumerate([(mc,md),(fc,fd),(fc,sd),(fc,.5*fd+.5*sd),(fc,.65*fd+.35*fast)]):z[lo:hi,k,0]=c+d;z[lo:hi,k,1]=c-d
  np.save(W/f'pred{m:02}.npy',z);print('SCORE',m,len(a),round(time.monotonic()-t0,2),flush=True)
  tr,ca,di=blocks(a)
  for block,b in [('cal',ca),('diag',di)]:
   for k in range(5):
    ix=np.flatnonzero(b&np.isfinite(a['y'][:,0,3]));v=a['y'][ix]/100;true=.6*v[:,:,3]+.4*v[:,:,5];pp=z[ix,k];d=pp[:,0]-pp[:,1];actual=true[:,0]-true[:,1];diag.append(dict(month=m,block=block,model=k,n=len(ix),direction_accuracy=np.mean((d>0)==(actual>0)),contrast_corr=np.corrcoef(d,actual)[0,1],payoff_corr=np.corrcoef(pp.ravel(),true.ravel())[0,1]))
 pd.DataFrame(diag).to_csv(R/'discrimination.csv',index=False)
@nb.njit(cache=True)
def admit(t,p,threshold,cd):
 out=np.empty(len(t),np.int32);n=0;last=-10**18
 for i in range(len(t)):
  if p[i]>=threshold and t[i]-last>=cd:out[n]=i;n+=1;last=t[i]
 return out[:n]
@nb.njit(cache=True)
def match(t,side,rt,rs):
 out=np.full(len(t),-1,np.int32)
 for s in (-1,1):
  i=0;j=0
  while i<len(t) and j<len(rt):
   if side[i]!=s:i+=1;continue
   if rs[j]!=s:j+=1;continue
   if t[i]<rt[j]-1000:i+=1
   elif t[i]>rt[j]+1000:j+=1
   else:out[i]=j;i+=1;j+=1
 return out
MODELS=['market','virtual','state_specific','state_blend','fast_blend']
def evaluate():
 A=[];target=0
 for m in range(1,10):
  a=read(m);p=np.load(W/f'pred{m:02}.npy',mmap_mode='r');tr,ca,di=blocks(a);ref=pd.read_csv(W/f'ref{m:02}.csv').sort_values('entry_time_msc');rt=ref.entry_time_msc.to_numpy('i8');rs=np.where(ref.side=='BUY',1,-1).astype('i1');rc=(rt//DAY%5==0)&(rt%DAY>=120000)&(rt%DAY<DAY-32000);target+=rc.sum();A.append((m,a,p,ca,di,rt,rs,ref.original_row.to_numpy('i8')))
 rows=[];settings={}; cache={}
 def grade(m,a,ix,s,rt,rs,ids,block,policy):
  # Match within each block, so boundary trades cannot take credit across blocks.
  mp=match(a['fill'][ix],s,rt,rs);v=a['y'][ix,(s<0).astype('i4')]/100;good=np.isfinite(v).all(1);w=v[good];un=mp[good]<0
  return dict(month=m,block=block,policy=policy,reference=len(rt),proposals=len(ix),matches=int((mp>=0).sum()),eligible=len(w),sum3=float(w[:,0].sum(dtype='f8')),sum8=float(w[:,1].sum(dtype='f8')),sum15=float(w[:,2].sum(dtype='f8')),sum30=float(w[:,3].sum(dtype='f8')),sumbar=float(w[:,5].sum(dtype='f8')),win=int((w[:,4]>0).sum()),positive30=int((w[:,3]>0).sum()),mfe=float(w[:,6].sum(dtype='f8')),mae=float(w[:,7].sum(dtype='f8')),unmatched_eligible=int(un.sum()),unmatched_sum30=float(w[un,3].sum(dtype='f8')),unmatched_sumbar=float(w[un,5].sum(dtype='f8')),buy=int((s==1).sum()))
 for k,name in enumerate(MODELS):
  scores=[np.ascontiguousarray(p[:,k].max(1)) for _,a,p,*_ in A];ts=[np.ascontiguousarray(a['t']) for _,a,*_ in A];ds=[np.where(p[:,k,0]>=p[:,k,1],1,-1).astype('i1') for _,a,p,*_ in A]
  for ratio in [0.25,.5,1.,1.15]:
   policy=f'{name}_{ratio:g}x';cd=1500;lo=min(float(z.min()) for z in scores)-1;hi=max(float(z.max()) for z in scores)+1;cap=round(target*ratio)
   for _ in range(20):
    th=(lo+hi)/2;n=sum(int(c[admit(t,z,th,cd)].sum()) for (_,a,p,c,*_),t,z in zip(A,ts,scores));lo,hi=(th,hi) if n>cap else (lo,th)
   settings[policy]=dict(threshold=hi,cooldown_ms=cd,calibration_target=cap,model=name)
   for (m,a,p,c,d,rt,rs,ids),t,z,side in zip(A,ts,scores,ds):
    ix=admit(t,z,hi,cd)
    for block,mask,bnum in [('all',np.ones(len(a),bool),-1),('cal',c,0),('diag',d,1)]:
     i=ix[mask[ix]];rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));rows.append(grade(m,a,i,side[i],rt[rm],rs[rm],ids[rm],block,policy))
   print('EVAL',policy,flush=True)
  del scores,ts,ds
 df=pd.DataFrame(rows);df.to_csv(R/'monthly.csv',index=False)
 def summary(d):
  g=d.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['recall']=g.matches/g.reference;g['precision']=g.matches/g.proposals
  for n in ['3','8','15','30','bar']:g['mean'+n]=g['sum'+n]/g.eligible
  g['barrier_win']=g.win/g.eligible;g['positive30_rate']=g.positive30/g.eligible;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;g['unmatched_meanbar']=g.unmatched_sumbar/g.unmatched_eligible;g['mean_mfe']=g.mfe/g.eligible;g['mean_mae']=g.mae/g.eligible;return g
 allg=summary(df);allg.to_csv(R/'summary.csv');summary(df[df.month>=5]).to_csv(R/'summary_may_sep.csv');cal=allg.xs('cal',level='block');print(cal[['proposals','matches','mean30','meanbar','sum30']].to_string(),flush=True);print('diag',allg.xs('diag',level='block')[['proposals','matches','mean30','meanbar','sum30']].to_string(),flush=True)
 # Choose highest blended mean at 1x based on calibration alone. Also choose strongest 0.25x and 0.5x for volume sensitivity.
 sel=[]
 for r in ['0.25x','0.5x','1x','1.15x']:
  a=cal.loc[[n for n in cal.index if n.endswith('_'+r)]];sel.append(str((.6*a.mean30+.4*a.meanbar).idxmax()))
 settings['selected']=sel;(R/'settings.json').write_text(json.dumps(settings,indent=2))
 for policy in sel:
  k=MODELS.index(settings[policy]['model']);th=settings[policy]['threshold'];cd=settings[policy]['cooldown_ms']
  for m,a,p,c,d,rt,rs,ids in A:
   z=p[:,k].max(1);side=np.where(p[:,k,0]>=p[:,k,1],1,-1).astype('i1');ix=admit(np.ascontiguousarray(a['t']),z,th,cd);mp=match(a['fill'][ix],side[ix],rt,rs);v=a['y'][ix,(side[ix]<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=a['t'][ix],fill_time_msc=a['fill'][ix],side=side[ix],score=z[ix],state=a['state'][ix],clock=a['clock'][ix],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5],barrier=v[:,4])).to_csv(R/f'{policy}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
if __name__=='__main__':
 for c in sys.argv[2:]:{'fit':fit,'score':score,'eval':evaluate}[c]()
