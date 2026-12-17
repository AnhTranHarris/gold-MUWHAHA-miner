"""Closed-loop shadow opportunity state. No actual trading; no historical target state in inference.
Train on prior source-generated admissions, with causal quote-path state through current decision only.
"""
from research import *
from sequence import Stream
from role import roles
from sklearn.metrics import roc_auc_score
NSTATIC=15; NST=12
@nb.njit(cache=True)
def state_features(qt,b,a,i,fill,prior_side,side):
 x=np.zeros(NST,np.float32)
 if fill<0 or fill>i:return x
 age=qt[i]-qt[fill]
 if age>90000:return x
 entry=a[fill] if prior_side==1 else b[fill];mx=-1e9;mn=1e9;imax=fill;imin=fill;end=fill;first=0
 for j in range(fill,i+1):
  v=b[j]-entry if prior_side==1 else entry-a[j]
  if v>mx:mx=v;imax=j
  if v<mn:mn=v;imin=j
  if first==0 and v>=100:first=1
  elif first==0 and v<=-100:first=-1
  end=j
  if qt[j]-qt[fill]>=30000:break
 v=b[end]-entry if prior_side==1 else entry-a[end]
 x[0]=1.;x[1]=np.log1p(age/1000.);x[2]=prior_side*side;x[3]=min(15.,max(-15.,v/100.));x[4]=min(15.,max(-15.,mx/100.));x[5]=min(15.,max(-15.,mn/100.));x[6]=first;x[7]=np.log1p((qt[end]-qt[imax])/1000.);x[8]=np.log1p((qt[end]-qt[imin])/1000.);x[9]=(1. if age<=30000 else 0.);x[10]=min(15.,max(-15.,(v-mx)/100.));x[11]=min(15.,max(-15.,(v-mn)/100.));return x
@nb.njit(cache=True)
def fixed_state(qt,b,a,ordinals,fo,fs,side):
 z=np.empty((len(ordinals),NST),np.float32);j=-1
 for i,o in enumerate(ordinals):
  while j+1<len(fo) and fo[j+1]<=o:j+=1
  z[i]=state_features(qt,b,a,o,fo[j] if j>=0 else -1,fs[j] if j>=0 else 1,side)
 return z

def static(c,ix,j):
 t=c.t[ix];a,age=c.asof(t,c.ft,c.p);r,ra=c.asof(t,c.rt,c.rp);l,la=c.asof(t,c.lt,c.lp);ar=np.arange(len(ix));return np.ascontiguousarray(np.column_stack([a[ar,:,j],a[ar,:,1-j],r[ar,j],r[ar,1-j],r[ar,j+2],r[ar,3-j],r[:,4],l[ar,j],l[ar,1-j],np.log1p(age),np.log1p(la)]),dtype='f4')

def source(m):
 c=Stream(m);q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a']);ord=np.searchsorted(t,c.t);fills=np.searchsorted(t,c.t,side='right');assert np.array_equal(t[ord],c.t) and np.array_equal(t[fills],c.f);return c,t,b,a,ord,fills

def fit():
 rng=np.random.default_rng(3046);X=[];Y=[];WG=[];stat=[]
 for m in M:
  c,t,b,a,ord,fills=source(m);r=c.a;lp=R/(f'proposals_free_{m:02}.csv.gz' if m>=5 else f'proposals_c_1000_{m:02}.csv.gz');d=pd.read_csv(lp).sort_values('fill_time_msc');fo=np.searchsorted(t,d.fill_time_msc.to_numpy());fs=d.side.to_numpy('i1');assert np.array_equal(t[fo],d.fill_time_msc.to_numpy());mask=(c.t//DAY%5!=0)&(c.f//DAY%5!=0)&(c.t%DAY>=5000)&(c.f%DAY<DAY-5000);_,dist=near(c.f,r);p,_=c.asof(c.t,c.ft,c.p);top=p.max((1,2))>=np.quantile(p.max((1,2))[mask],.94)
  for j,s in enumerate((1,-1)):
   z=np.flatnonzero(r[:,4]==s);k,distance=near(c.f,r[z]);gid=z[k];h=distance<=1000;cnt=np.bincount(gid[h],minlength=len(r));pr=np.where(h,.45,np.where(dist<=4000,.12,np.where(top,.06,.004)));ix=np.flatnonzero(mask&(rng.random(len(c.t))<pr));v=static(c,ix,j);assert v.shape[1]==NSTATIC;st=fixed_state(t,b,a,ord[ix],fo,fs,s);X.append(np.column_stack([v,st]));Y.append(h[ix].astype('i1'));WG.append((1/pr[ix]*np.where(h[ix],1/np.maximum(cnt[gid[ix]],1),1)).astype('f4'));stat.append(dict(month=m,side=s,rows=len(ix),positives=int(h[ix].sum()),observed_prior=int((st[:,0]>0).sum())));print('shadow train',stat[-1],flush=True)
 x=np.concatenate(X);del X;y=np.concatenate(Y);w=np.concatenate(WG);params=dict(objective='binary',learning_rate=.1,num_leaves=31,max_depth=7,min_data_in_leaf=70,max_bin=63,num_threads=4,verbosity=-1,seed=3046,lambda_l2=5,deterministic=True,force_col_wise=True)
 for state in (False,True):
  model=lgb.train(params,lgb.Dataset(x if state else x[:,:NSTATIC],label=y,weight=w),num_boost_round=48);model.save_model(str(R/f'shadow_{int(state)}.lgb'))
 pd.DataFrame(stat).to_csv(R/'shadow_fit.csv',index=False)

def flatten(mod):
 f=[];th=[];left=[];right=[];val=[];roots=[]
 def node(z):
  i=len(f);f.append(-1);th.append(0.);left.append(-1);right.append(-1);val.append(0.)
  if 'leaf_value' in z:val[i]=z['leaf_value'];return i
  assert z['decision_type']=='<=';f[i]=z['split_feature'];th[i]=float(z['threshold']);left[i]=node(z['left_child']);right[i]=node(z['right_child']);return i
 for tr in mod.dump_model()['tree_info']:roots.append(node(tr['tree_structure']))
 return (np.array(roots,'i4'),np.array(f,'i4'),np.array(th,'f8'),np.array(left,'i4'),np.array(right,'i4'),np.array(val,'f8'))
@nb.njit(cache=True)
def infer(x,roots,f,th,left,right,val):
 p=0.
 for r in roots:
  k=r
  while f[k]>=0:k=left[k] if x[f[k]]<=th[k] else right[k]
  p+=val[k]
 return 1/(1+np.exp(-min(35.,max(-35.,p))))
@nb.njit(cache=True)
def closed_loop(qt,b,a,t,ord,fills,static0,static1,base,nostate,threshold,weight,cd,forest,mask):
 n=len(t);idx=np.empty(n,np.int32);sides=np.empty(n,np.int8);values=np.empty(n,np.float32);num=0;last=-10**15;fill=-1;prior=1;xx=np.empty(NSTATIC+NST,np.float32);deep=0;prevday=-1
 for i in range(n):
  if not mask[i]:continue
  day=t[i]//DAY
  if day!=prevday:fill=-1;last=-10**15;prevday=day
  if t[i]-last<cd:continue
  # Exact bounded-modulation pruning: no candidate below threshold/2 can pass this policy.
  if max(base[i,0],base[i,1])*2<threshold:continue
  v=np.empty(2,np.float32)
  for j in range(2):
   side=1 if j==0 else -1;xx[:NSTATIC]=static0[i] if j==0 else static1[i];xx[NSTATIC:]=state_features(qt,b,a,ord[i],fill,prior,side);p=infer(xx,*forest);ratio=p/max(1e-7,nostate[i,j]);v[j]=base[i,j]*min(2.,max(.5,ratio**weight))
  deep+=1;j=0 if v[0]>=v[1] else 1
  if v[j]>=threshold:
   idx[num]=i;sides[num]=1 if j==0 else -1;values[num]=v[j];num+=1;last=t[i];fill=fills[i];prior=1 if j==0 else -1
 return idx[:num],sides[:num],values[:num],deep

def prepare(m):
 c,t,b,a,ord,fills=source(m);z=np.load(W/f'calibrated{m:02}.npz');assert np.array_equal(c.t,z['t']);base=z['p'][:,:,1].copy();ix=np.arange(len(c.t));static0=static(c,ix,0);static1=static(c,ix,1);no=lgb.Booster(model_file=str(R/'shadow_0.lgb'));p=np.column_stack([no.predict(static0,num_threads=4),no.predict(static1,num_threads=4)]).astype('f4');np.savez(W/f'shadow_input{m:02}.npz',t=c.t,f=c.f,ord=ord,fills=fills,s0=static0,s1=static1,base=base,no=p);print('shadow prepared',m,len(ix),flush=True)

def evaluate():
 mod=lgb.Booster(model_file=str(R/'shadow_1.lgb'));forest=flatten(mod);cfg=json.loads((R/'calibration_selected.json').read_text());th0=cfg['threshold'];rows=[];selrows=[];configs=[(w,th0*k) for w in (.5,1.) for k in (.9,1.,1.1)]
 # Verify compiled evaluator against original LightGBM on actual observed state-feature rows.
 q=np.memmap(Q/'month05.bin',DT,mode='r');t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a']);z=np.load(W/'shadow_input05.npz');ix=np.arange(2000);st=fixed_state(t,b,a,z['ord'][ix],z['fills'][ix[::50]],np.ones(len(ix[::50]),'i1'),1);xx=np.column_stack([z['s0'][ix],st]);native=np.array([infer(x,*forest) for x in xx]);err=float(np.max(abs(native-mod.predict(xx))));assert err<1e-7;print('shadow inference parity',len(xx),err,flush=True);(R/'shadow_native_qa.json').write_text(json.dumps(dict(rows=len(xx),max_error=err),indent=2))
 for m in range(5,10):
  q=np.memmap(Q/f'month{m:02}.bin',DT,mode='r');qt=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a']);z=np.load(W/f'shadow_input{m:02}.npz');t=z['t'];f=z['f'];ord=z['ord'];fills=z['fills'];s0=z['s0'];s1=z['s1'];base=z['base'];no=z['no'];r=ref(m);ac=r[r[:,2]//DAY%5==0];calmask=cal(t,f);allmask=np.ones(len(t),np.bool_)
  for w,th in configs:
   j,side,score,deep=closed_loop(qt,b,a,t,ord,fills,s0,s1,base,no,th,w,1500,forest,allmask);jc,sc,_,_=closed_loop(qt,b,a,t,ord,fills,s0,s1,base,no,th,w,1500,forest,calmask);mp=match(f[j],side,r);mc=match(f[jc],sc,ac);row=dict(month=m,weight=w,threshold=th,reference=len(r),proposals=len(j),correct=int((mp>=0).sum()),cal_reference=len(ac),cal_proposals=len(jc),cal_correct=int((mc>=0).sum()),deep=deep);rows.append(row);print('shadow policy',row,flush=True)
   pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=side,score=score,target_id=np.where(mp>=0,r[np.maximum(mp,0),0],-1))).to_csv(W/f'shadow_{w}_{th:.9f}_{m:02}.csv.gz',index=False,compression='gzip')
 d=pd.DataFrame(rows);d.to_csv(R/'shadow_eval.csv',index=False);g=d.groupby(['weight','threshold'])[['reference','proposals','correct','cal_reference','cal_proposals','cal_correct','deep']].sum();ok=g[(g.cal_proposals>=.95*g.cal_reference)&(g.cal_proposals<=1.15*g.cal_reference)];print(g.to_string(),flush=True)
 if ok.empty:print('shadow rejected: calibration volume out of bounds');return
 w,th=ok.cal_correct.idxmax();rec={k:int(v) for k,v in g.loc[w,th].items()};rec.update(weight=float(w),threshold=float(th));(R/'shadow_selected.json').write_text(json.dumps(rec,indent=2));import shutil
 for m in range(5,10):shutil.copyfile(W/f'shadow_{w}_{th:.9f}_{m:02}.csv.gz',R/f'proposals_shadow_{m:02}.csv.gz')
 print('shadow selected',rec,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':fit()
 elif sys.argv[1]=='prepare':prepare(int(sys.argv[2]))
 else:evaluate()
