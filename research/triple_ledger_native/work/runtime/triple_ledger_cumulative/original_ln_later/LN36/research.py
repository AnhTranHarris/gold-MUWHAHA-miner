import os
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import sys,time,json,numpy as np,pandas as pd,lightgbm as lgb,numba as nb
P=Path(__file__).resolve().parent;R=P/'results';W=Path(os.environ.get('LN36_WORK','/tmp/ln36'));U=Path(os.environ.get('LN35_WORK','/tmp/ln35'));DAY=86400000
DT=np.dtype([('t','<i8'),('fill','<i8'),('state','<i4'),('clock','<i4'),('x','<f4',(64,)),('y','<f4',(2,8))]);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);N=60

def read(m):
 a=np.memmap(U/f'rows{m:02}.bin',DT,'r');f=np.memmap(W/f'flow{m:02}.bin','f4','r',shape=(len(a),N));return a,f

def blocks(a):
 t=a['t'];f=a['fill'];ok=(t%DAY>=120000)&(f%DAY<DAY-32000)&(f-t<=2000);b=t//DAY%5;return ok&(b>=2),ok&(b==0),ok&(b==1)

def features(a,f,ix):return np.ascontiguousarray(np.concatenate([a['x'][ix],f[ix]],axis=1),'f4')

def fit():
 rng=np.random.default_rng(3601);xs=[];ys=[];counts=[]
 for m in range(1,10):
  a,f=read(m);tr,_,_=blocks(a);ix=np.flatnonzero(tr&(rng.random(len(a))<.075)&np.isfinite(a['y'][:,0,3]));xs.append(features(a,f,ix));ys.append(a['y'][ix]/100.);counts.append({'month':m,'rows':len(a),'fit':len(ix)})
 x=np.concatenate(xs);y=np.concatenate(ys);del xs,ys; reward=.6*y[:,:,3]+.4*y[:,:,5];early=.5*y[:,:,1]+.5*y[:,:,2];contrast=(reward[:,0]-reward[:,1])/2;common=reward.mean(1);fast=(early[:,0]-early[:,1])/2;opp=(y[:,0,6]-y[:,1,6])/2
 cfg=dict(objective='regression',learning_rate=.075,num_leaves=23,max_bin=63,min_data_in_leaf=160,lambda_l2=10,verbosity=-1,num_threads=4,seed=3601,force_col_wise=True)
 for name,feat,target,nt in [('control_d',x[:,:64],contrast,48),('control_c',x[:,:64],common,32),('flow_d',x,contrast,48),('flow_c',x,common,32),('flow_fast',x,fast,40),('flow_potential',x,opp,40)]:
  st=time.monotonic();md=lgb.train(cfg,lgb.Dataset(feat,label=np.clip(target,-5,5)),num_boost_round=nt);md.save_model(str(R/f'{name}.txt'));print('FIT',name,len(x),round(time.monotonic()-st,1),flush=True)
 pd.DataFrame(counts).to_csv(R/'training.csv',index=False)

def score():
 models={p.stem:lgb.Booster(model_file=str(p)) for p in R.glob('*.txt')};dr=[]
 for m in range(1,10):
  a,f=read(m);z=np.empty((len(a),6),'f4');st=time.monotonic()
  for lo in range(0,len(a),100000):
   hi=min(lo+100000,len(a));x=features(a,f,slice(lo,hi));
   for k,n in enumerate(['control_d','control_c','flow_d','flow_c','flow_fast','flow_potential']):z[lo:hi,k]=models[n].predict(x[:,:models[n].num_feature()],num_threads=4)
  np.save(W/f'score{m:02}.npy',z)
  _,ca,di=blocks(a)
  for bn,b in [('cal',ca),('diag',di)]:
   ix=np.flatnonzero(b&np.isfinite(a['y'][:,0,3]));v=a['y'][ix]/100;true=.6*v[:,:,3]+.4*v[:,:,5];d=(true[:,0]-true[:,1])/2
   for k,n in [(0,'control'),(2,'flow'),(4,'fast'),(5,'potential')]:dr.append(dict(month=m,block=bn,model=n,n=len(ix),accuracy=np.mean((z[ix,k]>0)==(d>0)),corr=np.corrcoef(z[ix,k],d)[0,1]))
  print('SCORE',m,len(a),round(time.monotonic()-st,1),flush=True)
 pd.DataFrame(dr).to_csv(R/'discrimination.csv',index=False)

@nb.njit(cache=True)
def admit(t,p,th,cd):
 out=np.empty(len(t),np.int32);n=0;last=-10**18
 for i in range(len(t)):
  if p[i]>=th and t[i]-last>=cd:out[n]=i;n+=1;last=t[i]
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

@nb.njit(cache=True)
def confirmed(t,d,c,fast,flow):
 # Sequential confirmation: current decision uses only previous observed scores.
 # Fresh cross-clock agreement increases confidence; cancellation suppresses stale direction.
 out=np.empty(len(t),np.float32);side=np.empty(len(t),np.int8);prev=0.;last=-10**18
 for i in range(len(t)):
  dt=t[i]-last
  if dt>3000:prev=0.
  else:prev*=np.exp(-dt/1200.)
  v=.65*d[i]+.35*fast[i];sm=.75*v+.25*prev
  agreement=1. if v*prev>0 else .75
  # Signed short Bid/Ask flow agreement is supportive, not hard-gated.
  g=1. if sm*flow[i]>0 else .85
  out[i]=c[i]+abs(sm)*agreement*g;side[i]=1 if sm>=0 else -1
  prev=sm;last=t[i]
 return out,side

NAMES=['ln35','control','flow','fast_mix','potential_mix','confirmed']
def get(a,f,z,m):
 old=np.load(U/f'pred{m:02}.npy',mmap_mode='r')[:,1];d=z[:,2];c=z[:,3];fast=z[:,4];pot=z[:,5];raw=[(old.max(1),np.where(old[:,0]>=old[:,1],1,-1).astype('i1'))]
 for q,k in [(z[:,0],z[:,1]),(d,c),(.65*d+.35*fast,c),(.7*d+.3*pot,c)]:raw.append((k+abs(q),np.where(q>=0,1,-1).astype('i1')))
 raw.append(confirmed(np.ascontiguousarray(a['t']),d,c,fast,f[:,59]))
 return raw

def grade(a,ix,s,rt,rs,ids):
 mp=match(a['fill'][ix],s,rt,rs);v=a['y'][ix,(s<0).astype('i4')]/100;good=np.isfinite(v).all(1);w=v[good];un=mp[good]<0
 return dict(proposals=len(ix),matches=int((mp>=0).sum()),eligible=len(w),sum3=float(w[:,0].sum(dtype='f8')),sum8=float(w[:,1].sum(dtype='f8')),sum15=float(w[:,2].sum(dtype='f8')),sum30=float(w[:,3].sum(dtype='f8')),sumbar=float(w[:,5].sum(dtype='f8')),win=int((w[:,4]>0).sum()),positive30=int((w[:,3]>0).sum()),unmatched_eligible=int(un.sum()),unmatched_sum30=float(w[un,3].sum(dtype='f8')),unmatched_sumbar=float(w[un,5].sum(dtype='f8')))

def eval():
 A=[];target=0
 for m in range(1,10):
  a,f=read(m);z=np.load(W/f'score{m:02}.npy',mmap_mode='r');_,ca,di=blocks(a);r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');target+=int(((rt//DAY%5==0)&(rt%DAY>=120000)&(rt%DAY<DAY-32000)).sum());A.append((m,a,np.ascontiguousarray(a['t']),ca,di,rt,rs,ids,get(a,f,z,m)))
 rr=[];settings={}
 for k,name in enumerate(NAMES):
  for ratio in [.5,1.]:
   lo=min(float(v[-1][k][0].min()) for v in A)-1;hi=max(float(v[-1][k][0].max()) for v in A)+1;cap=round(target*ratio)
   for _ in range(19):
    th=(lo+hi)/2;n=sum(int(ca[admit(t,p[-1][k][0],th,1500)].sum()) for p in A for t,ca in [(p[2],p[3])]);lo,hi=(th,hi) if n>cap else (lo,th)
   policy=f'{name}_{ratio:g}x';settings[policy]={'threshold':hi,'cooldown_ms':1500,'model':name,'calibration_target':cap}
   for m,a,t,ca,di,rt,rs,ids,p in A:
    score,side=p[k];ix=admit(t,score,hi,1500)
    for block,mask,bnum in [('all',None,-1),('cal',ca,0),('diag',di,1)]:
     j=ix if mask is None else ix[mask[ix]];rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));rr.append(dict(month=m,block=block,policy=policy,reference=int(rm.sum()),**grade(a,j,side[j],rt[rm],rs[rm],ids[rm])))
   print('EVAL',policy,flush=True)
 df=pd.DataFrame(rr);df.to_csv(R/'monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['recall']=g.matches/g.reference;g['precision']=g.matches/g.proposals
 for n in ['3','8','15','30','bar']:g['mean'+n]=g['sum'+n]/g.eligible
 g['combined']=.6*g.mean30+.4*g.meanbar;g['barrier_win']=g.win/g.eligible;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;g.to_csv(R/'summary.csv');print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
 cal=g.xs('cal',level='block');sel=['ln35_1x','control_1x','flow_1x'];sel+= [str(cal.loc[[n for n in cal.index if n.endswith('_'+r) and not n.startswith(('ln35','control'))]].combined.idxmax()) for r in ['0.5x','1x']];sel=list(dict.fromkeys(sel));settings['selected']=sel;(R/'settings.json').write_text(json.dumps(settings,indent=2))
 for policy in sel:
  st=settings[policy];k=NAMES.index(st['model'])
  for m,a,t,ca,di,rt,rs,ids,p in A:
   score,side=p[k];ix=admit(t,score,st['threshold'],1500);mp=match(a['fill'][ix],side[ix],rt,rs);v=a['y'][ix,(side[ix]<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=a['fill'][ix],side=side[ix],score=score[ix],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5])).to_csv(R/f'{policy}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
if __name__=='__main__':
 for c in sys.argv[1:]:{'fit':fit,'score':score,'eval':eval}[c]()
