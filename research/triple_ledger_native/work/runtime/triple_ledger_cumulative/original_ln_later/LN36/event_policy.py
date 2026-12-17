"""Transfer and population-specific asynchronous clock models; no hindsight at admission."""
from research import *
ED=np.dtype([('t','<i8'),('fill','<i8'),('y','<f4',(2,8)),('channel','i1')])
def event_read(m):
 a=np.memmap(W/f'event_rows{m:02}.bin',DT,'r');f=np.memmap(W/f'event_flow{m:02}.bin','f4','r',shape=(len(a),N));assert np.array_equal(a['t'],np.fromfile(W/f'event{m:02}.bin','i8'));return a,f

def fit_event():
 rng=np.random.default_rng(3619);xs=[];ys=[];nn=[]
 for m in range(1,10):
  a,f=event_read(m);tr,_,_=blocks(a);ix=np.flatnonzero(tr&(rng.random(len(a))<.07)&np.isfinite(a['y'][:,0,3]));xs.append(features(a,f,ix));ys.append(a['y'][ix]/100.);nn.append(dict(month=m,events=len(a),training=len(ix)))
 x=np.concatenate(xs);y=np.concatenate(ys);del xs,ys;v=.6*y[:,:,3]+.4*y[:,:,5];cfg=dict(objective='regression',learning_rate=.075,num_leaves=23,max_bin=63,min_data_in_leaf=160,lambda_l2=10,verbosity=-1,num_threads=4,seed=3619,force_col_wise=True)
 for name,y,nt in [('event_d',(v[:,0]-v[:,1])/2,48),('event_c',v.mean(1),32)]:
  model=lgb.train(cfg,lgb.Dataset(x,label=np.clip(y,-5,5)),num_boost_round=nt);model.save_model(str(R/f'{name}.txt'));print('FIT',name,len(x),flush=True)
 pd.DataFrame(nn).to_csv(R/'event_training.csv',index=False)

def score_event():
 models={k:lgb.Booster(model_file=str(R/f'{k}.txt')) for k in ['flow_d','flow_c','event_d','event_c']}
 for m in range(1,10):
  a,f=event_read(m);z=np.empty((len(a),4),'f4')
  for lo in range(0,len(a),100000):
   hi=min(lo+100000,len(a));x=features(a,f,slice(lo,hi))
   for k,model in enumerate(models.values()):z[lo:hi,k]=model.predict(x,num_threads=4)
  np.save(W/f'event_score{m:02}.npy',z);print('EVENT SCORE',m,len(a),flush=True)

def grade_union(a,ix,s,rt,rs,ids):
 g=grade(a,ix,s,rt,rs,ids);e=a['channel'][ix]==1;g['event_proposals']=int(e.sum());g['event_matches']=int((match(a['fill'][ix],s,rt,rs)[e]>=0).sum());good=np.isfinite(a['y'][ix,(s<0).astype('i4'),3]);strict=good&(a['fill'][ix]-a['t'][ix]<=2000);v=a['y'][ix,(s<0).astype('i4')];g['strict_eligible']=int(strict.sum());g['strict_sum30']=float(v[strict,3].sum(dtype='f8')/100);g['strict_sumbar']=float(v[strict,5].sum(dtype='f8')/100);return g

def evaluate():
 A=[];target=0
 for m in range(1,10):
  n,nf=read(m);e,ef=event_read(m);z=np.load(W/f'score{m:02}.npy',mmap_mode='r');v=np.load(W/f'event_score{m:02}.npy',mmap_mode='r');t=np.r_[n['t'],e['t']];o=np.argsort(t,kind='stable');assert np.all(np.diff(t[o])>0);a=np.memmap(W/f'union{m:02}.bin',ED,'w+',shape=(len(t),));a['t']=t[o];a['fill']=np.r_[n['fill'],e['fill']][o];a['y']=np.concatenate([n['y'],e['y']])[o];a['channel']=np.r_[np.zeros(len(n),'i1'),np.ones(len(e),'i1')][o];a.flush();a=np.memmap(W/f'union{m:02}.bin',ED,'r');_,ca,di=blocks(a);r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');target+=int(((rt//DAY%5==0)&(rt%DAY>=120000)&(rt%DAY<DAY-32000)).sum());p=[]
  for model in ['native','transfer','event_only','specialist','blend']:
   nd=z[:,2];nc=z[:,3];ed=v[:,0];ec=v[:,1]
   if model in ['event_only','specialist']:ed=v[:,2];ec=v[:,3]
   elif model=='blend':ed=.5*(v[:,0]+v[:,2]);ec=.5*(v[:,1]+v[:,3])
   sd=np.r_[nd,ed][o];sc=np.r_[nc+abs(nd),ec+abs(ed)][o];
   if model=='native':sc[a['channel']==1]=-1e6
   if model=='event_only':sc[a['channel']==0]=-1e6
   p.append((sc.astype('f4'),np.where(sd>=0,1,-1).astype('i1')))
  A.append((m,a,np.ascontiguousarray(a['t']),ca,di,rt,rs,ids,p));print('UNION',m,len(n),len(e),flush=True)
 names=['native','transfer','event_only','specialist','blend'];rr=[];settings={}
 for k,name in enumerate(names):
  # Calibration capacity held fixed; no parent quota or inherited priority.
  cap=target;lo=-10.;hi=10.
  for _ in range(18):
   th=(lo+hi)/2;n=sum(int(ca[admit(t,p[k][0],th,1500)].sum()) for m,a,t,ca,di,rt,rs,ids,p in A);lo,hi=(th,hi) if n>cap else (lo,th)
  settings[name]=dict(threshold=hi,cooldown_ms=1500,calibration_target=cap)
  for m,a,t,ca,di,rt,rs,ids,p in A:
   score,side=p[k];ix=admit(t,score,hi,1500)
   for block,mask,bnum in [('all',None,-1),('cal',ca,0),('diag',di,1)]:
    j=ix if mask is None else ix[mask[ix]];rm=np.ones(len(rt),bool) if bnum<0 else ((rt//DAY%5==bnum)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));rr.append(dict(month=m,block=block,policy=name,reference=int(rm.sum()),**grade_union(a,j,side[j],rt[rm],rs[rm],ids[rm])))
  print('EVENT EVAL',name,flush=True)
 df=pd.DataFrame(rr);df.to_csv(R/'event_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['recall']=g.matches/g.reference;g['precision']=g.matches/g.proposals
 for n in ['3','8','15','30','bar']:g['mean'+n]=g['sum'+n]/g.eligible
 g['combined']=.6*g.mean30+.4*g.meanbar;g['strict_mean30']=g.strict_sum30/g.strict_eligible;g['strict_meanbar']=g.strict_sumbar/g.strict_eligible;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;g['barrier_win']=g.win/g.eligible;g.to_csv(R/'event_summary.csv');print(g[['proposals','event_proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
 cal=g.xs('cal',level='block');sel=['native',str(cal.loc[[n for n in names if n!='native']].combined.idxmax())];settings['selected']=sel;(R/'event_settings.json').write_text(json.dumps(settings,indent=2))
 for name in sel:
  k=names.index(name);th=settings[name]['threshold']
  for m,a,t,ca,di,rt,rs,ids,p in A:
   score,side=p[k];ix=admit(t,score,th,1500);mp=match(a['fill'][ix],side[ix],rt,rs);v=a['y'][ix,(side[ix]<0).astype('i4')];pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=a['fill'][ix],side=side[ix],score=score[ix],channel=a['channel'][ix],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3],barrier_cents=v[:,5])).to_csv(R/f'event_{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
if __name__=='__main__':
 for c in sys.argv[1:]:{'fit':fit_event,'score':score_event,'eval':evaluate}[c]()
