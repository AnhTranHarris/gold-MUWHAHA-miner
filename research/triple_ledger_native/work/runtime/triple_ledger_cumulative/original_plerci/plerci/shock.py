"""Third cycle: stress-inclusive labels, micro-event features, reserve-aware residual distributions."""
from budget import *
S=C.CDLL(str(T/'shock.so'));S.events.argtypes=L.events.argtypes;S.labels.argtypes=L.labels.argtypes;S.precontext.argtypes=[P,P,I,P]
STH=np.array([-50,-20,-10,-5,-3,-2,-1,-.5,0,.5,1,2,3,5,10,20,50],dtype='f4')
def stressdata(m):
 p=T/f'shock_events{m:02}.npz'
 if p.exists():return dict(np.load(p))
 q=qload(m);assert hashlib.file_digest((RAW/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==PIN[f'month{m:02}.bin'];v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];N=len(f);n=len(q);j=np.full((N,8),-1,'i4');typ=np.full((N,8),-1,'i1');X=np.empty((N,8,36),'f4');S.events(q.ctypes.data,n,f.ctypes.data,s.ctypes.data,N,j.ctypes.data,typ.ctypes.data,X.ctypes.data);mask=j>=0;off=np.r_[0,np.cumsum(mask.sum(1))].astype('i4');ids=np.repeat(np.arange(N,dtype='i4'),mask.sum(1));j=j[mask];typ=typ[mask];X=X[mask];g=np.empty((len(j),24),'f4');G.geom(q.ctypes.data,n,f.ctypes.data,s.ctypes.data,N,off.ctypes.data,j.ctypes.data,g.ctypes.data);pre=np.empty((N,18),'f4');S.precontext(q.ctypes.data,f.ctypes.data,N,pre.ctypes.data);y=np.zeros((len(j),11),'f4');valid=np.zeros(len(j),'u1');outs=[v[f'hft07_hft09_{l}'] for l in [0,250,1000]]
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]])
 S.labels(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,N,off.ctypes.data,j.ctypes.data,*[o.ctypes.data for o in outs],y.ctypes.data,valid.ctypes.data);assert np.isfinite(X).all() and np.isfinite(g).all() and np.isfinite(pre).all();assert (j>f[ids]).all();assert np.all(np.diff(j)[np.diff(ids)==0]>0)
 result=dict(off=off,i=ids,j=j,typ=typ,x=X,geo=g,y=y,valid=valid,pre=pre);atomic(p,**result);print('STRESS_EVENTS',m,N,len(j),int(valid.sum()),int(((y[:,10]>0)&(valid>0)).sum()),flush=True);return result
def role(t):return np.where(t>=6,3,roles(t)).astype('i1')
def wide(m,a):
 X,opp=features(m,a);q=qload(m);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];t=np.ascontiguousarray(q['t'][f]);now=np.ascontiguousarray(q['t'][a['j']]);# prior-market context only in X
 X=np.column_stack([X,a['pre'][a['i']]]).astype('f4');lo=np.searchsorted(f,a['j'],'right');hi=np.searchsorted(t,now+120000,'right');c=v['hft07_hft09_0'][:,5]/100.;prefix=np.r_[0.,np.cumsum(c)];future_value=np.maximum(0,prefix[hi]-prefix[lo]);return X,np.column_stack([opp,future_value]).astype('f4')
def fit_shock(m):
 p=T/f'shock{m:02}.npz'
 if p.exists():return
 a,b=stressdata(m),stressdata(m-1);A,af=wide(m,a);B,bf=wide(m-1,b);valid=b['valid'].astype(bool);y=b['y'];hold=y[:,3:6];close=y[:,:3];gain=(close-hold).mean(1);benefit=(np.minimum(close,0)-np.minimum(hold,0)).mean(1);mark=b['x'][:,2];# condition CDF on current observed liquidation value
 holdres=hold-mark[:,None];closeres=close-mark[:,None];dist=np.column_stack([y[:,6],y[:,7],(hold<0).mean(1),((close-hold)>0).mean(1),y[:,8],hold.mean(1),close.mean(1),(holdres[:,:,None]<STH).mean(1),(closeres[:,:,None]<STH).mean(1),bf,y[:,10]]).astype('f4');assert dist.shape[1]==46
 # reserve calibrated from preceding-month 99th-percentile expected shortfall of actual negative outcomes incl. quote gaps
 v=np.load(V/f'execution_{m-1:02}.npz');loss=np.concatenate([-v[f'hft07_hft09_{l}'][:,5]/100. for l in [0,250,1000]]);loss=loss[loss>0];var=np.quantile(loss,.99);buffer=float(loss[loss>=var].mean());gaploss=np.concatenate([-v[f'hft07_hft09_{l}'][(v[f'hft07_hft09_{l}'][:,5]<0)&(v[f'hft07_hft09_{l}'][:,6]>0),5]/100. for l in [0,250,1000]]);gapvar=np.quantile(gaploss,.99);gapbuffer=float(gaploss[gaploss>=gapvar].mean());lossweight,rate,surplus,gap=budget(m-1);pred=np.zeros((len(a['j']),1,48),'f4');metrics=[]
 for r in range(4):
  for side in range(2):
   tr=valid&(role(b['typ'])==r)&(b['x'][:,16]==side);te=(role(a['typ'])==r)&(a['x'][:,16]==side);ids=b['i'][tr];w=1/np.bincount(ids)[ids];w*=len(w)/w.sum();X=B[tr];Z=A[te];prefix=f'shock_m{m:02}_r{r}_s{side}';assert len(X)>100 and len(Z)>0
   for col,target in enumerate([gain,benefit]):
    model=lgb_fit(X,target[tr],w,rounds=36);model.save_model(str(D/f'{prefix}_head{col}.txt'));pred[te,0,col]=model.predict(Z,num_threads=3).astype('f4')
   # explicit joint tail and quote-impairment partition: no future fields in X
   risk=y[:,6]+np.maximum(0,-hold.mean(1))*.25+y[:,10]+np.abs(closeres).mean(1)*.1
   model=lgb_fit(X,risk[tr],w,rounds=16);model.save_model(str(D/f'{prefix}_partition.txt'));lt=model.predict(X,pred_leaf=True,num_threads=3);le=model.predict(Z,pred_leaf=True,num_threads=3);dt=dist[tr];mu=np.average(dt,axis=0,weights=w);pr=np.zeros((len(Z),dt.shape[1]),'f4');tabs={}
   for k in range(lt.shape[1]):
    idx=lt[:,k].astype('i4');ix=le[:,k].astype('i4');nn=max(idx.max(),ix.max())+1;count=np.bincount(idx,weights=w,minlength=nn);tab=np.column_stack([(np.bincount(idx,weights=w*dt[:,z],minlength=nn)+20*mu[z])/(count+20) for z in range(dt.shape[1])]).astype('f4');pr+=tab[ix]/lt.shape[1];tabs[str(k)]=tab
   pred[te,0,2:]=pr;np.savez_compressed(D/f'{prefix}_leaf.npz',**tabs);sel=te&a['valid'].astype(bool);yy=a['y'][sel];p0=pred[sel,0];dg=(yy[:,:3]-yy[:,3:6]).mean(1);bl=(np.minimum(yy[:,:3],0)-np.minimum(yy[:,3:6],0)).mean(1);metrics.append(dict(month=m,role=r,side=side,train=len(X),valid=int(sel.sum()),gain_mae=np.abs(p0[:,0]-dg).mean(),gain_bias=(p0[:,0]-dg).mean(),benefit_mae=np.abs(p0[:,1]-bl).mean(),gap_brier=((p0[:,47]-yy[:,10])**2).mean(),gap_observed=yy[:,10].mean(),gap_forecast=p0[:,47].mean(),capital_value_mae=np.abs(p0[:,46]-af[sel,3]).mean(),loss_weight=lossweight,capital_buffer=buffer,gap_buffer=gapbuffer,cash_gate=int(((p0[:,0]>0)&(p0[:,1]>0)).sum()),budget_gate=int(((p0[:,1]>0)&(p0[:,0]+lossweight*p0[:,1]>0)).sum())))
   print('SHOCK_ROLE',m,r,side,len(X),len(Z),flush=True)
 assert np.all(np.diff(pred[:,0,9:26],axis=1)>=-1e-6) and np.all(np.diff(pred[:,0,26:43],axis=1)>=-1e-6)
 atomic(p,off=a['off'],j=a['j'],typ=a['typ'],pred=pred,prior_mean=np.array(rate),loss_weight=np.array(lossweight),buffer=np.array(buffer),gap_buffer=np.array(gapbuffer));pd.DataFrame(metrics).to_csv(D/f'shock_cal_{m:02}.csv',index=False);print('SHOCK_DONE',m,buffer,flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):fit_shock(m)
