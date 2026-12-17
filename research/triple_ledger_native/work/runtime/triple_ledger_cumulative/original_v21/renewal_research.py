import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import numpy as np,pandas as pd,subprocess,sys
from research import load,metrics,route,offer,correction,correct,O,T,V20
N=972
MODELS=['R143_short','R144_long','R145_paired','R145_unrestricted','R145_full_compete','R146_wait','R146_forced_wait']

def scores(z):
 return np.column_stack([z[:,0]+.16*z[:,2]+.22*z[:,4]+.15*z[:,6]+.08*z[:,8],z[:,1]+.16*z[:,3]+.22*z[:,5]+.15*z[:,7]+.08*z[:,9]]).astype('f4')

def learn(hist,mode):
 # Each teaching sample is a PRIOR simulated policy decision, not an oracle-selected side.
 st=[]; ps=[]; diff=[]
 for z in hist:
  p=z['p'][:,mode];g=(p>=0)&z['v']&z['wv']&z['eligible']&z['embargo'];i=np.flatnonzero(g);s=p[i];a=z['y'][i,s];b=z['wy'][i,z['wside'][i]];st.append(z['state'][i]);ps.append(s);diff.append(np.column_stack([(b>0).astype('f4')-(a>0),np.clip((b-a)/100.,-12,12)]))
 if not st:return np.zeros((2,N,2),'f4')
 st=np.concatenate(st);ps=np.concatenate(ps);diff=np.concatenate(diff);res=np.zeros((2,N,2),'f4')
 for s in range(2):
  g=ps==s;state=st[g];y=diff[g]
  if not len(y):continue
  mean=y.mean(0);cn=np.bincount(state//12,minlength=N//12);cs=np.zeros((N//12,2));np.add.at(cs,state//12,y);cm=(cs+100*mean)/(cn[:,None]+100);n=np.bincount(state,minlength=N);sm=np.zeros((N,2));np.add.at(sm,state,y);res[s]=((sm+80*cm[np.arange(N)//12])/(n[:,None]+80)).astype('f4')
 return res

def main(m):
 r,p,q=load(m);n=len(r);f=r['f'];v=r['valid']>0;Y=r['y'];d=np.load(V20/f'decisions{m}.npz')['d'];assert np.array_equal(d[0],f-1);j=np.flatnonzero((p>=0).any(1));el=np.zeros((3,n),'u1');el[0]=(q['t'][f]-q['t'][d[0]]<=2000);ix=np.minimum(d[1]+1,len(q)-1);el[1]=(d[1]+1<len(q))&(q['t'][ix]-q['t'][d[1]]<=2000)&(q['t'][d[1]]-q['t'][d[0]]<=2000)
 y=np.zeros((3,n,2),'i4');vv=np.zeros((3,n),'?');y[0]=Y;vv[0]=v
 state=np.zeros(n,'u2');ws=state.copy();tab=np.zeros((2,N,14),'f4');a=np.zeros((n,3,2),'f4');wside=np.zeros(len(j),'i1');wy=np.zeros((len(j),2),'i4');wv=np.zeros(len(j),'?');hist=[];forecast=[]
 if m>=2:
  state=np.fromfile(T/f'renewal{m}.states','u2');ws=np.fromfile(T/f'renewal{m}.waitstates','u2');tab=np.fromfile(T/f'renewal{m}.table','f4').reshape(2,N,14);assert len(state)==len(ws)==n and state.max()<N and ws.max()<N
  np.savez_compressed(O/f'renewal_table{m}.npz',table=tab,state=state,waitstate=ws)
  tt=[tab[0],tab[1],tab.mean(0)];h=np.flatnonzero(v);truth=(Y[h]>0).astype('f4');truth4=np.column_stack([~truth[:,0].astype(bool)&~truth[:,1].astype(bool),(truth[:,0]>0)&(truth[:,1]==0),(truth[:,0]==0)&(truth[:,1]>0),(truth[:,0]>0)&(truth[:,1]>0)]).astype('f4')
  for k,z in enumerate(tt):
   a[:,k]=scores(z)[state];b=z[state[h]];joint=np.column_stack([np.maximum(0,1-b[:,4]-b[:,5]-b[:,12]),b[:,4],b[:,5],b[:,12]]);forecast.append(dict(month=m,model=['short','long','paired'][k],n=len(h),marginal_brier=float(np.square(b[:,:2]-truth).mean()),joint_brier=float(np.square(joint-truth4).sum(1).mean()),joint_logloss=float(-np.sum(truth4*np.log(np.maximum(joint,1e-8)),axis=1).mean()),coverage_brier=float(np.square(z[state,13]-v).mean()),sim_known=float(z[:,13].mean())))
  pd.DataFrame(forecast).to_csv(O/f'renewal_forecast_{m}.csv',index=False)
  wside=scores(tt[2])[ws[j]].argmax(1).astype('i1')
  # Reconstruct stage1 outcomes only at parent anchors, independently from raw quote stream.
  good=j[d[1,j]+1<len(q)];(d[1,good]+1).astype('i4').tofile(T/f'wait{m}.f');subprocess.run([str(T/'audit'),f'/tmp/aovl16/raw/month{m:02}.bin',str(T/f'wait{m}.f'),str(T/f'wait{m}.g')],check=True,stdout=subprocess.DEVNULL);g=np.fromfile(T/f'wait{m}.g','i4').reshape(-1,3);y[1,good]=g[:,1:];vv[1,good]=g[:,0]>0;wy=y[1,j];wv=vv[1,j]
  for k in range(max(2,m-2),m):hist.append(dict(np.load(O/f'renewal_pred{k}.npz')))
 prev=hist[-1] if hist else None;rows=[];cal=[];save={'f':f[j]};gates=np.zeros((len(j),2),'f4');thresholds=np.full((2,2,7),np.inf);stats=np.zeros((2,2,7,4),'i8');gate_models=[]
 for mode in range(2):
  par=p[:,mode];pj=par[j];base=route(q,d,el,offer(par));baseline=metrics(r,par,q,d,y,vv,*base,mode,'parent',m);rows.append(baseline);save[f'{mode}_parent']=base[0][j];variants={}
  for k,name in enumerate(MODELS[:3]):
   th=correction(prev['p'][:,mode],prev['y'],prev['v'],prev['sc'][:,k]) if prev is not None else [np.inf]*2;c=par.copy();c[j]=correct(pj,a[j,k],th);variants[name]=route(q,d,el,offer(c));cal.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]))
  c=par.copy();c[j]=np.where(pj>=0,a[j,2].argmax(1),-1) if m>=2 else pj;variants['R145_unrestricted']=route(q,d,el,offer(c));quality=a[:,2].max(1);direction=a[:,2].argmax(1);threshold=np.inf
  # Previous month replay selects new-candidate threshold only if it preserved all three primary grades.
  def select(typ):
   if prev is None:return np.inf
   best=(0,0);t=np.inf
   for k,(dn,dw,dc,da) in enumerate(prev['stats'][mode,typ]):
    if dn>=0 and dw>=0 and dc>=0 and da>=0 and (dw,dc)>best:best=(dw,dc);t=float(prev['thresholds'][mode,typ,k])
   return t
  def makefull(th):
   c=par.copy();mask=(par<0)&(quality>th)&(el[0]>0);c[mask]=direction[mask];return route(q,d,el,offer(c))
  def makewait(th):
   wait=(pj>=0)&(gates[:,mode]>th);c=offer(par);c[0,j[wait]]=-1;c[1,j[wait]]=wside[wait];return route(q,d,el,c)
  variants['R145_full_compete']=makefull(select(0));cal.append(dict(month=m,schedule=mode,model='R145_full_compete',buy=select(0),sell=select(0)))
  gm=learn(hist,mode);gate_models.append(gm);gates[:,mode]=gm[np.maximum(pj,0),state[j],0]+.25*gm[np.maximum(pj,0),state[j],1];variants['R146_wait']=makewait(select(1));cal.append(dict(month=m,schedule=mode,model='R146_wait',buy=select(1),sell=select(1)))
  # Forced timing control starts February, no model in January.
  c=offer(par);hit=pj>=0
  if m>=2:c[0,j[hit]]=-1;c[1,j[hit]]=wside[hit]
  variants['R146_forced_wait']=route(q,d,el,c)
  for name,(out,st) in variants.items():
   rows.append(metrics(r,par,q,d,y,vv,out,st,mode,name,m));key=f'{mode}_{name}';ii=np.flatnonzero(out>=0);save[key+'_i']=ii.astype('i4');save[key+'_s']=out[ii];save[key+'_k']=st[ii]
  if m>=2:
   pool=quality[(par<0)&(el[0]>0)];thresholds[mode,0]=np.quantile(pool,[.95,.98,.99,.995,.999,.9995,.9999]);pool=gates[pj>=0,mode];thresholds[mode,1]=np.maximum(0,np.quantile(pool,[.5,.75,.9,.95,.98,.995,.999]));
   for typ,fn in enumerate([makefull,makewait]):
    for k,th in enumerate(thresholds[mode,typ]):
     a0,b0=fn(th);rr=metrics(r,par,q,d,y,vv,a0,b0,mode,'grid',m);stats[mode,typ,k]=[rr['trades']-baseline['trades'],rr['wins']-baseline['wins'],rr['net_cents']-baseline['net_cents'],rr['wins']*baseline['trades']-baseline['wins']*rr['trades']]
 np.savez_compressed(O/f'renewal_decisions{m}.npz',**save);np.savez_compressed(O/f'renewal_pred{m}.npz',p=p[j],y=Y[j],v=v[j],state=state[j],sc=a[j],wv=wv,wy=wy,wside=wside,eligible=(el[0,j]>0)&(el[1,j]>0),embargo=q['t'][d[1,j]]<q['t'][-1]-35000,gates=gates,stats=stats,thresholds=thresholds,gate_models=np.stack(gate_models));pd.DataFrame(rows).to_csv(O/f'renewal_monthly_{m}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'renewal_calibration_{m}.csv',index=False);(O/f'renewal_done{m}').write_text('complete\n');print('renewal done',m,n,len(rows),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
