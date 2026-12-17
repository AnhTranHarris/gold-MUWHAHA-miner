"""Independent raw quote-event opportunities and native/event competition.
Native parent admission reproduced exactly. One shared 3-slot 30s schedule; oracle used only after execution for research grading.
"""
from research import *
import lightgbm as lgb
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
merge=L.merge_route;merge.restype=C.c_int;merge.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*5+[C.c_double]+[C.c_void_p]*8+[C.c_int,C.c_void_p,C.c_void_p]
# 7 event pointers plus threshold pointer = 8.
def merge_route(a,e,base,sc,nth,es,score,th,use_native=True):
 nn=np.empty(len(a),'i1');ee=np.empty(len(e),'i1');arr=[np.ascontiguousarray(k) for k in (a['f'],a['dt'],a['t'],base,sc)];er=[np.ascontiguousarray(k) for k in (e['f'],e['dt'],e['t'],es,score,e['reason'],np.asarray(th,'f8'))];n=merge(len(a),len(e),*(ptr(k) for k in arr),float(nth),*(ptr(k) for k in er),int(use_native),ptr(nn),ptr(ee));assert n==int((nn>=0).sum()+(ee>=0).sum());return nn,ee
# event pointers: f,dt,t,side,score,reason,threshold = 7.
merge.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*5+[C.c_double]+[C.c_void_p]*7+[C.c_int,C.c_void_p,C.c_void_p]
def feature(x,reason):
 n=len(x);r=np.zeros((n,4),'f4');r[np.arange(n),reason]=1;return np.column_stack([np.asarray(x,dtype='f4'),r]).astype('f4')
def metrics(a,o):
 ix=np.flatnonzero(o>=0);s=o[ix];ok=a['valid'][ix]>0;y=a['y'][ix,s];v=y[ok];g=dict(trades=len(ix),strict=int(ok.sum()),unknown=int((~ok).sum()),wins=int((v>0).sum()),losses=int((v<0).sum()),breakeven=int((v==0).sum()),gross_profit_cents=int(np.maximum(v,0).sum(dtype='i8')),gross_loss_cents=int(np.minimum(v,0).sum(dtype='i8')),net_cents=int(v.sum(dtype='i8')),wins20=int((v>20).sum()),net20=int((v-20).sum(dtype='i8')),regret_cents=int((a['y'][ix][ok].max(1)-v).sum(dtype='i8')),exclusive=int((np.sum(a['y'][ix][ok]>0,axis=1)==1).sum()),exclusive_correct=int(((np.sum(a['y'][ix][ok]>0,axis=1)==1)&(v>0)).sum()));
 for k,name in enumerate(('buy','sell')):
  b=s==k;g[name+'_trades']=int(b.sum());g[name+'_wins']=int((b&ok&(y>0)).sum());g[name+'_net_cents']=int(y[b&ok].sum(dtype='i8'))
 return g
def combined(a,e,no,eo):
 x=metrics(a,no);v=metrics(e,eo);q={k:x[k]+v[k] for k in x};q.update(native_trades=x['trades'],event_trades=v['trades'],event_wins=v['wins'],event_net_cents=v['net_cents'],event_unknown=v['unknown'],active_days=len(np.unique(np.r_[a['t'][no>=0]//86400000,e['t'][eo>=0]//86400000])));return q

def train_lgb(X,y,kind):
 p=dict(objective=kind,learning_rate=.095,num_leaves=20,max_depth=6,min_data_in_leaf=150,verbosity=-1,num_threads=2,seed=5001,force_col_wise=True,feature_fraction=.9);return lgb.train(p,lgb.Dataset(X,label=y),num_boost_round=46)
class NativeModels:
 def __init__(self):self.X=[];self.Y=[];self.V=[];self.C=[];self.CY=[]
 def add(self,x,y,v,rng):
  i=np.flatnonzero(v);i=rng.choice(i,min(14000,len(i)),False);k=rng.choice(len(x),min(16000,len(x)),False);self.X.append(x[i].copy());self.Y.append(y[i].copy());self.C.append(x[k].copy());self.CY.append(v[k].astype('i1'))
 def fit(self):
  # last 6 batches = 3 preceding months, native + independent clock.
  X=np.concatenate(self.X[-6:]);Y=np.concatenate(self.Y[-6:]);models=[]
  for j in (0,1):models.extend([train_lgb(X,(Y[:,j]>0).astype('i1'),'binary'),train_lgb(X,(Y[:,j]>20).astype('i1'),'binary'),train_lgb(X,np.arcsinh(Y[:,j]/100.),'regression')]);
  models.append(train_lgb(np.concatenate(self.C[-6:]),np.concatenate(self.CY[-6:]),'binary'));return models
 def pred(self,x,m):
  y=np.column_stack([h.predict(x,num_threads=2) for h in m]).astype('f4');return y[:,[0,3]],y[:,[1,4]],y[:,[2,5]],y[:,6]
class Actual:
 def __init__(self):self.G=np.zeros((2,65,65));self.H=np.zeros((2,65,3));self.VG=np.zeros((65,65));self.VH=np.zeros((65,2));self.n=np.zeros(2,'i8');self.nv=0
 def z(self,x):return np.column_stack([np.ones(len(x),'f4'),np.tanh(2*x)]).astype('f4')
 def add(self,x,y,o,valid,t,end,rng):
  i=np.flatnonzero(valid&(o>=0)&(t+32000<end));i=rng.choice(i,min(16000,len(i)),False);z=self.z(x[i]);s=o[i];Y=y[i]
  for j in (0,1):
   k=s==j;u=z[k];v=Y[k,j];self.G[j]+=u.T@u;self.H[j]+=u.T@np.column_stack([v>0,v>20,np.arcsinh(v/100.)]);self.n[j]+=len(u)
  k=(Y.max(1)>0)&(Y[:,0]!=Y[:,1]);u=z[k];b=Y[k].argmax(1);self.VG+=u.T@u;self.VH+=u.T@np.column_stack([b==0,b==1]);self.nv+=len(u)
 def fit(self):
  r=np.eye(65)*150;r[0,0]=1.;return np.stack([solve(self.G[j]+r,self.H[j],assume_a='pos').astype('f4') for j in (0,1)]),solve(self.VG+r,self.VH,assume_a='pos').astype('f4')
 def pred(self,x,w):
  z=self.z(x);p=np.stack([z@w[0][j] for j in (0,1)],axis=1);v=np.clip(z@w[1],0,1);return p,v

def policy(x,p,ac,w):
 win,mar,cash,cov=p;at,v=ac.pred(x,w);ap=np.clip(at[:,:,0],0,1);am=np.clip(at[:,:,1],0,1);au=at[:,:,2];
 # Actual side-specific and perfect-positive lookbacks remain complementary, not replacement direction.
 raw=.58*win+.22*mar+.20*(.5+.5*np.tanh(cash));actual=.58*ap+.22*am+.20*(.5+.5*np.tanh(au));blend=.80*raw+.15*actual+.05*v;side=blend.argmax(1).astype('i1');score=(.85*raw+.15*actual)*(.8+.2*cov[:,None]);return side,np.ascontiguousarray(score[np.arange(len(x)),side],dtype='f4'),raw.argmax(1).astype('i1'),np.ascontiguousarray((raw*(.8+.2*cov[:,None])).max(1),dtype='f4')

def calibrate_union(pr,kind):
 a,e,b,sc,nth,parent,es,score,raws,rawsc=pr;use=kind!='R50_clock';direction=raws if kind=='R53_probe_union' else es;value=rawsc if kind=='R53_probe_union' else score;base=metrics(a,parent);bt=base['trades'];ba=base['wins']/bt;best=None;bestth=np.inf
 vals=np.unique(np.r_[np.quantile(value,[0,.15,.3,.45,.6,.7,.8,.85,.9,.93,.95,.97,.985,.995,.999]),np.inf]);
 for th in vals:
  n,o=merge_route(a,e,b,sc,nth,direction,value,[th]*3,use);g=combined(a,e,n,o);acc=g['wins']/max(1,g['trades']);
  if kind=='R50_clock':tup=(-abs(g['trades']-bt),g['net_cents'])
  elif kind=='R51_quality':
   if g['trades']<bt or acc<ba-1e-12 or g['net_cents']<base['net_cents']:continue
   tup=(g['wins']-base['wins'],g['net_cents']-base['net_cents'])
  elif kind=='R52_cash' or kind=='R53_probe_union':tup=(g['net_cents'],g['wins'])
  else:tup=(-abs(g['trades']-int(bt*1.1)),g['net_cents'])
  if best is None or tup>best:best=tup;bestth=th
 return float(bestth)

def pack_decision(out,nm,n,e):
 for suffix,o in [('native',n),('event',e)]:out[nm+'_'+suffix+'_chosen']=np.packbits(o>=0);out[nm+'_'+suffix+'_sell']=np.packbits(o==1)

def run_events():
 rng=np.random.default_rng(5001);nm=NativeModels();ac=[Actual(),Actual()];prev=[None,None];recs=[];cal=[];qa=[];train=[];forensics=[];receipt=[];names=['R50_clock','R51_quality','R52_cash','R53_probe_union','R54_volume'];
 with zipfile.ZipFile(ARC) as arc:
  cal40=[pd.read_csv(io.BytesIO(arc.read(f'AOVL30_v10/expanded_calibration_{mode}.csv'))) for mode in (0,1)]
  for m in range(1,10):
   st=time.perf_counter();e=np.fromfile(T/f'e{m}.events',E);x=feature(np.memmap(T/f'e{m}.features','f4','r').reshape(-1,60),e['reason']);a0=np.fromfile(P/f'input{m}.bin',R);nx=feature(np.memmap(T/f'e{m}.native','f4','r').reshape(-1,60),np.zeros(len(a0),'i4'));assert len(nx)==len(a0) and len(e)==len(x);assert not np.intersect1d(e['f'],a0['f']).size;assert np.all(e['f'][1:]>e['f'][:-1]);
   for reason in (1,2,3):
    k=e['reason']==reason;v=e['valid'][k]>0;Y=e['y'][k][v];forensics.append(dict(month=m,reason=reason,probes=int(k.sum()),strict=int(v.sum()),buy_positive=int((Y[:,0]>0).sum()),sell_positive=int((Y[:,1]>0).sum()),exclusive=int((np.sum(Y>0,axis=1)==1).sum()),both=int((np.sum(Y>0,axis=1)==2).sum()),best_net_cents=int(Y.max(1).sum(dtype='i8'))))
   if m>1:
    models=nm.fit();p=nm.pred(x,models)
    for k,h in enumerate(models):h.save_model(str(O/f'event_head_{m}_{k}.txt'))
   for mode in (0,1):
    a,b,base,z,lab,ct=v10.load(m,mode);parent,control,r44=parent_info(arc,m,mode);sc,cov=basepack(a,b,base,z,arc,mode,m);del z,ct,cov;assert np.array_equal(base[parent>=0],parent[parent>=0]);nth=float(cal40[mode][(cal40[mode].month==m)&(cal40[mode].model=='R40_coverage')].threshold.iloc[0]);no=np.full(len(a),-1,'i1');eo=np.full(len(e),-1,'i1');arr={'R40':(parent.copy(),eo.copy())};
    if m==1:
     for name in names:arr[name]=(parent.copy(),eo.copy())
     # Cold start January. Save Jan raw inputs only for February calibration, not scored as new policy.
     prev[mode]=(a,e,base,sc,nth,parent,None,None,None,None,nx,x)
    else:
     w=ac[mode].fit();es,score,raws,rawsc=policy(x,p,ac[mode],w);np.savez_compressed(O/f'event_actual_{mode}_{m}.npz',actual=w[0],perfect=w[1]);basecheck,_=merge_route(a,e,base,sc,nth,es,score,[np.inf]*3);assert np.array_equal(basecheck,parent),(mode,m,'union parent parity')
     old=prev[mode]
     if m==2:
      # Jan fallback native decisions; no Jan threshold (R40 schedule is inherited rather than scored).
      # Use February model on historical January event features for initial calibration. January native baseline is actual parent proposals, not recomputed from a nonexistent threshold.
      pa,pe,pb,ps,pth,pp,*_,pnx,px=old;ps=np.full((len(pa),2),-1.,'f4');ps[np.flatnonzero(pp>=0),pp[pp>=0]]=1.;pb=np.where(pp>=0,pp,pb).astype('i1');pth=0.;pep=nm.pred(px,models);pes,pescore,praw,prawsc=policy(px,pep,ac[mode],w);old=(pa,pe,pb,ps,pth,pp,pes,pescore,praw,prawsc)
     for name in names:
      kind='volume' if name=='R54_volume' else name;th=calibrate_union(old,kind);ss=raws if name=='R53_probe_union' else es;vs=rawsc if name=='R53_probe_union' else score;arr[name]=merge_route(a,e,base,sc,nth,ss,vs,[th]*3,name!='R50_clock');cal.append(dict(schedule=mode,month=m,model=name,event_threshold=th,prior_month=m-1,initial_in_sample_calibration=(m==2)))
      if m in (2,5,9):
       cut=int(a['f'][3999]);j=np.searchsorted(e['f'],cut,side='right');n1,e1=merge_route(a[:4000],e[:j],base[:4000],sc[:4000],nth,ss[:j],vs[:j],[th]*3,name!='R50_clock');assert np.array_equal(n1,arr[name][0][:4000]) and np.array_equal(e1,arr[name][1][:j]);qa.append(dict(schedule=mode,month=m,model=name,comparisons=4000+j))
     prev[mode]=(a,e,base,sc,nth,parent,es,score,raws,rawsc)
    # New executed history uses its own R51 choices, not simulated parallel actual trades. Positive-only perfect book uses selected opportunity anchors.
    nsel,esel=arr['R51_quality'];ac[mode].add(nx,a['y'],nsel,a['valid']>0,a['t'],a['dt'][-1],rng);ac[mode].add(x,e['y'],esel,e['valid']>0,e['t'],a['dt'][-1],rng)
    train.append(dict(schedule=mode,month=m,actual_buy=int(ac[mode].n[0]),actual_sell=int(ac[mode].n[1]),perfect=int(ac[mode].nv)))
    out={};
    for name,(no,eo) in arr.items():
     g=combined(a,e,no,eo);g.update(schedule=mode,month=m,model=name,native_retained=int(((no>=0)&(parent>=0)).sum()),native_added=int(((no>=0)&(parent<0)).sum()),native_removed=int(((no<0)&(parent>=0)).sum()));recs.append(g);pack_decision(out,name,no,eo);receipt.append(dict(schedule=mode,month=m,model=name,native_sha256=hashlib.sha256(no.tobytes()).hexdigest(),event_sha256=hashlib.sha256(eo.tobytes()).hexdigest()))
    np.savez_compressed(O/f'event_decisions_{mode}_{m}.npz',native_n=len(a),event_n=len(e),**out)
   k=a0['t']+32000<a0['dt'][-1];j=e['t']+32000<a0['dt'][-1];nm.add(nx[k],a0['y'][k],a0['valid'][k]>0,rng);nm.add(x[j],e['y'][j],e['valid'][j]>0,rng)
   print('event finished',m,len(e),'seconds',round(time.perf_counter()-st,2),flush=True)
   for f,r in [('event_monthly',recs),('event_calibration',cal),('event_qa',qa),('event_training',train),('event_forensics',forensics),('event_receipt',receipt)]:pd.DataFrame(r).to_csv(O/f'{f}.csv',index=False)
if __name__=='__main__':run_events()
