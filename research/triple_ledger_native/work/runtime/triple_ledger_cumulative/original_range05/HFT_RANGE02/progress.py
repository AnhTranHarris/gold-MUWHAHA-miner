"""State-conditioned future target contracts. All training/calibration uses the preceding month.
No future crossing, outcome, quote availability, or reference-exit cash is an inference feature.
First authorized nomination commits to the target; strict reference remains fallback.
"""
import importlib.util as _iu
_ls=_iu.spec_from_file_location("range02local",str(__import__("pathlib").Path(__file__).with_name("local.py")));_lm=_iu.module_from_spec(_ls);_ls.loader.exec_module(_lm);globals().update({k:v for k,v in vars(_lm).items() if not k.startswith("_")})
MENU=np.array([1,2,4,6,7,8,9,10,11,12,14,16,17,18,19,20],dtype='i4')
LEVEL=R.TARGETS[MENU]+15*(MENU>=11)
CAND=np.array([R.TARGETS[x] for x in MENU]); DOUT=12
MODES=['native','ledger'];KIND=['cash','conversion','preserve'];TH=[0,.025,.05,.10,.20,.35,.60,1e6]

def design2(p,X,te,mode):
 # quote-native lifecycle + fast pre-entry geometry; ledger model adds matured local and positive teacher priors.
 if mode=='native': return p['x']
 return np.column_stack([X,te])

def data_action(p,z,ii,aa):
 ix=p['i'][ii];rr=z['req'][ix[:,None],0,MENU[aa][None,:]];base=z['req'][ix,0,0];v=z['y'][ix[:,None],0,MENU[aa][None,:]];k=z['k'][ix[:,None],0,MENU[aa][None,:]];b=p['base'][ii];bk=p['bk'][ii]
 cross=rr!=base[:,None];assert np.all(~cross|(rr>=p['a'][ii,None]));delta=(v-b[:,None,:])/100.;rob=delta.min(2);pos=v.min(2)>0;cv=(b.min(1)[:,None]<=0)&pos;lost5=(b.min(1)[:,None]>=500)&(v.min(2)<500);new5=(b.min(1)[:,None]<500)&(v.min(2)>=500);ok=(k&bk[:,None,:]).all(2);retain=(v>=CAND[aa][None,:,None]).all(2)
 Y=np.concatenate([delta,rob[:,:,None],np.maximum(rob,0)[:,:,None],np.maximum(-rob,0)[:,:,None],cross[:,:,None],(cross&retain)[:,:,None],cv[:,:,None],lost5[:,:,None],new5[:,:,None],pos[:,:,None]],axis=2).astype('f4');assert Y.shape[2]==DOUT
 return rr,v,k,Y,ok,cross

def fit2(p,z,X,te,fitmask):
 models={}
 for mode in MODES:
  xx=design2(p,X,te,mode);mm={}
  for s in [0,1]:
   for j in range(K):
    i=np.flatnonzero(fitmask&(p['side']==s)&(p['j']==j));a=np.flatnonzero(LEVEL>=A[j]);rr,v,k,y,ok,cross=data_action(p,z,i,a);u=ok.all(1);i=i[u];y=y[u];
    if len(i)<60: continue
    sc=StandardScaler().fit(xx[i]);xd=np.clip(sc.transform(xx[i]),-6,6).astype('f4');yt=y.reshape(len(i),-1);mo=Ridge(alpha=.06*len(i),solver='cholesky').fit(xd,yt);mm[s,j]=(sc,mo,a,len(i))
  models[mode]=mm
 return models

def forecasts2(p,X,te,models):
 out={}
 for mode,mm in models.items():
  xx=design2(p,X,te,mode);P=np.full((len(xx),len(MENU),DOUT),np.nan,'f4')
  for (s,j),(sc,mo,a,n) in mm.items():
   i=np.flatnonzero((p['side']==s)&(p['j']==j));P[i[:,None],a[None,:]]=mo.predict(np.clip(sc.transform(xx[i]),-6,6)).reshape(len(i),len(a),DOUT)
  out[mode]=P
 return out

def decide2(p,z,P,kind,th,mask=None):
 # Target arrival and executable capture probabilities are separate output heads. All chosen requests are reconstructed only AFTER nomination.
 direct=P[:,:,:3].min(2);score=direct.copy()
 if kind!='cash':score=score+.30*np.clip(P[:,:,8],0,1)-.5*np.clip(P[:,:,9],0,1)
 if kind=='preserve':score=score+.25*np.clip(P[:,:,10],0,1)-1.0*np.clip(P[:,:,9],0,1)
 good=np.isfinite(score)&(score>th)&(P[:,:,11]>.60)&(P[:,:,6]>.08)
 if kind=='preserve': good &= (P[:,:,9]<.08)
 if mask is not None:good&=mask[:,None]
 score=np.where(good,score,-np.inf);a=np.argmax(score,axis=1);u=np.flatnonzero(np.isfinite(score[np.arange(len(a)),a]));_,f=np.unique(p['i'][u],return_index=True);sel=u[f];aa=a[sel];r=z['req'][:,0,0].copy();r[p['i'][sel]]=z['req'][p['i'][sel],0,MENU[aa]];assert np.all((r[p['i'][sel]]==z['req'][p['i'][sel],0,0])|(r[p['i'][sel]]>=p['a'][sel]));return r,sel,aa

def evalnom(p,z,sel,aa):
 ii=p['i'][sel];v=z['y'][ii,0,MENU[aa]];k=z['k'][ii,0,MENU[aa]];b=p['base'][sel];bk=p['bk'][sel];ok=k&bk;d=((v-b)*ok).sum(0)/100.;lost=(bk&~k).sum(0);l5=((b>=500)&(v<500)&ok).sum(0);g5=((b<500)&(v>=500)&ok).sum(0);return d,lost,l5,g5

def run(m):
 p=data(m);z=prep(m);X,cm,fm,te=cached(m);q=R.raw(m);gg=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];base=z['y'][:,0,0];bk=z['k'][:,0,0];req={'strict':z['req'][:,0,0]};rows=[];gates={};fore=[];attrib=[]
 if m>1:
  pp=data(m-1);zz=prep(m-1);px,pc,pf,pt=cached(m-1);days=np.unique(zz['ts']//86400000);cut=int(days[max(1,int(.65*len(days)))])*86400000;mo=fit2(pp,zz,px,pt,pp['ts']<cut-32000);prior=forecasts2(pp,px,pt,mo);cal=pp['ts']>=cut
  for mode,PR in prior.items():
   for kind in KIND:
    best=0;chosen=1e6
    for th in TH:
     _,ss,aa=decide2(pp,zz,PR,kind,th,cal);delta,lost,l5,g5=evalnom(pp,zz,ss,aa);objective=float(np.min(delta-2*lost));valid=(kind!='preserve' or (g5>=l5).all())
     if valid and objective>best:best=objective;chosen=th
     rows.append(dict(policy=mode+'_'+kind,threshold=th,selected=len(ss),d0=delta[0],d250=delta[1],d1000=delta[2],lost=int(lost.sum()),lost5=int(l5.sum()),gain5=int(g5.sum()),valid=bool(valid),objective=objective))
    gates[mode+'_'+kind]=chosen
  joblib.dump(mo,D/f'progress_models_{m}.joblib',compress=3);pred=forecasts2(p,X,te,mo)
  for mode,P0 in pred.items():
   # Report full actual predicted-arrival and executable-target retention separately by tier/target.
   for j in range(K):
    ii=np.flatnonzero(p['j']==j);aa=np.flatnonzero(LEVEL>=A[j]);rr,v,k,y,ok,cross=data_action(p,z,ii,aa);pp0=P0[ii[:,None],aa[None,:]]
    for h,a in enumerate(aa):
     u=ok[:,h]&np.isfinite(pp0[:,h,0]);pr=pp0[u,h];yt=y[u,h];fore.append(dict(mode=mode,anchor=A[j],target=CAND[a],cushion=int(MENU[a]>=11),n=int(u.sum()),arrival_actual=float(yt[:,6].sum()),arrival_pred=float(np.clip(pr[:,6],0,1).sum()),arrival_brier=float(np.square(np.clip(pr[:,6],0,1)-yt[:,6]).sum()),capture_actual=float(yt[:,7].sum()),capture_pred=float(np.clip(pr[:,7],0,1).sum()),capture_brier=float(np.square(np.clip(pr[:,7],0,1)-yt[:,7]).sum())))
   for kind in KIND:
    name=mode+'_'+kind;r,sel,aa=decide2(p,z,P0,kind,gates[name]);req[name]=r
    for j in range(K):
     u=p['j'][sel]==j;delta,lost,l5,g5=evalnom(p,z,sel[u],aa[u]);attrib.append(dict(policy=name,anchor=A[j],selected=int(u.sum()),later_target=int((LEVEL[aa[u]]>A[j]).sum()),nominal=delta[0],stress250=delta[1],stress1000=delta[2],lost5=int(l5[0]),gained5=int(g5[0])))
 else:
  for mode in MODES:
   for kind in KIND:req[mode+'_'+kind]=req['strict']
 pd.DataFrame(rows).to_csv(D/f'progress_cal_{m}.csv',index=False);pd.DataFrame(fore).to_csv(D/f'progress_forecast_{m}.csv',index=False);pd.DataFrame(attrib).to_csv(D/f'progress_attrib_{m}.csv',index=False);np.savez_compressed(D/f'progress_requests_{m}.npz',**req);out=[];period=[];b=z['ts']//1800000;blocks=np.unique(b);ini=b<blocks[max(1,len(blocks)//4)];check=0
 for name,r in req.items():
  v,k,e,late=R.grade(q,gg,z['f'],z['s'],r);assert not late.any();check+=3*len(r)
  for l,lat in enumerate(R.LAT):
   vv=v[:,l];known=k[:,l];ts=q['t'][e[:,l]];pair=known&bk[:,l]
   for pop,mask in [('full',np.ones(len(r),bool)),('initial',ini),('wide',~ini)]:
    u=known&mask;w=u&(vv>0);lo=u&(vv<0);cc=mask&pair;out.append(dict(month=m,policy=name,lat=lat,pop=pop,n=int(mask.sum()),known=int(u.sum()),unresolved=int((mask&~known).sum()),late=0,cash=int(vv[u].sum()),wins=int(w.sum()),losses=int(lo.sum()),grosswin=int(vv[w].sum()),grossloss=int(vv[lo].sum()),delta=int((vv-base[:,l])[cc].sum()),lost=int((mask&bk[:,l]&~known).sum()),new=int((mask&~bk[:,l]&known).sum()),changed=int((mask&(r!=req['strict'])).sum()),rescue=int((cc&(base[:,l]<=0)&(vv>0)).sum()),damage=int((cc&(base[:,l]>0)&(vv<=0)).sum()),tier2=int((u&(vv>=200)).sum()),tier5=int((u&(vv>=500)).sum()),lost5=int((cc&(base[:,l]>=500)&(vv<500)).sum()),maxfill=int((ts[u]-z['ts'][u]).max())))
   df=pd.DataFrame(dict(ts=pd.to_datetime(ts[known],unit='ms'),v=vv[known],side=z['s'][known]));df['month']=df.ts.dt.to_period('M').astype(str);df['week']=df.ts.dt.to_period('W-SUN').dt.start_time;df['day']=df.ts.dt.floor('D');df['hour']=df.ts.dt.floor('h');df['win']=(df.v>0).astype(int);df['loss']=(df.v<0).astype(int);df['gw']=df.v.clip(lower=0);df['gl']=df.v.clip(upper=0)
   for grain in ['month','week','day','hour']:
    aa=df.groupby([grain,'side']).agg(trades=('v','size'),wins=('win','sum'),losses=('loss','sum'),grosswin=('gw','sum'),grossloss=('gl','sum'),cash=('v','sum')).reset_index().rename(columns={grain:'period'});aa.insert(0,'grain',grain);aa.insert(0,'lat',lat);aa.insert(0,'policy',name);period.append(aa)
 pd.DataFrame(out).to_csv(D/f'progress_score_{m}.csv',index=False);pd.concat(period).to_csv(D/f'progress_period_{m}.csv.gz',index=False,compression='gzip');(D/f'progress_done_{m}.json').write_text(json.dumps(dict(month=m,gates=gates,regrades=check,hash=hashlib.file_digest((D/f'progress_requests_{m}.npz').open('rb'),'sha256').hexdigest())));print('progress',m,[(a,int(g.cash.iloc[0]),int(g.delta.iloc[0]),int(g.changed.iloc[0])) for a,g in pd.DataFrame(out).query('pop=="full" and lat==0').groupby('policy')],flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
