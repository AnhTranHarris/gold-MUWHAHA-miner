"""Independent reversal specialists plus a learned capacity shadow cost. Replay never uses oracle at decision.
Parent's earlier rejected candidate rows are reconsidered only by new-model independent admission, not original parent regeneration.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
import numpy as np,pandas as pd,ctypes as C,hashlib,time,sys
from pathlib import Path
from scipy.linalg import solve
from collections import deque
O=Path(__file__).resolve().parent; T=Path('/tmp/aovl14');P=T/'sealed/AOVL30_v13'
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')],align=True)
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);rng=np.random.default_rng(14080)
R=C.CDLL(str(T/'router.so')).route;R.restype=C.c_int;R.argtypes=[C.c_int]+[C.c_void_p]*9+[C.c_int,C.c_int,C.c_void_p]
# independent nonlinear side basis: own state first, other side as contextual evidence.
def basis(x,mask,s):
 v=np.array(x,'f4',copy=True);b=v[:,s*24:(s+1)*24];other=v[:,(1-s)*24:(2-s)*24];u=np.tanh(b);z=np.tanh(v[:,48:]);own=(mask>>(6*s))&63;bits=((own[:,None]>>np.arange(6))&1).astype('f4');rec=u[:,[2,10,18]];conf=u[:,[3,11,19]];dep=u[:,[1,9,17]];age=u[:,[5,13,21]];flow=z[:,[0,4,8]] if s==0 else -z[:,[1,5,9]];interaction=np.column_stack([rec*conf,dep*rec,rec*age,conf*flow,rec[:,0]*rec[:,1],rec[:,1]*rec[:,2],conf[:,0]*conf[:,2],u[:,[0,8,16]]*dep]);return np.ascontiguousarray(np.column_stack([np.ones(len(v),'f4'),u,np.tanh(other),z,bits,rec**2,conf**2,interaction]),dtype='f4')
def fit(x,y,reg=160):
 if len(x)<100:return np.zeros((x.shape[1],y.shape[1]),'f4')
 g=(x.T@x).astype('f8');g.flat[::len(g)+1]+=reg;g[0,0]-=reg-1;return solve(g,x.T@y,assume_a='pos').astype('f4')
def smp(i,n):return rng.choice(i,n,False) if len(i)>n else i

def load(m):
 a=np.fromfile(T/f'm{m}.rows',D);x=np.memmap(T/f'm{m}.feat','f4','r').reshape(-1,72);old=a['pop']!=3;idx=np.flatnonzero(old);assert np.array_equal(a['idx'][idx],np.arange(len(idx)));p=[];prior=[]
 for mode in (0,1):
  with np.load(P/f'decisions_{mode}_{m}.npz') as z:
   def unpack(key):
    o=np.full(len(a),-1,'i1');o[idx]=np.where(np.unpackbits(z[key+'_chosen'])[:len(idx)],np.unpackbits(z[key+'_sell'])[:len(idx)],-1);return o
   p.append(unpack('parent'));prior.append(unpack('R75_volume'))
 return a,x,p,prior

def labels(a,s):
 y=a['y'][:,s].astype('f4');v=a['valid']>0;opp=a['y'][:,1-s];return np.column_stack([v&(y>0),v&(y>20),np.where(v,np.arcsinh(y/100),0),v&(y<0),v,np.where(v,np.tanh((y-opp)/100),0)]).astype('f4')
# Offline marginal cost proxy: first subsequent parent arrival that fills its third slot.
# No future parent offer, occupancy or grade appears in features/inference.
def shadow(a,p):
 ix=np.flatnonzero(p>=0);dt=a['dt'][ix];ends=np.sort(a['t'][ix]+30000);full=ix[np.arange(len(ix))-np.searchsorted(ends,dt,'left')==2];u=np.searchsorted(a['dt'][full],a['dt'],'right');j=full[np.minimum(u,len(full)-1)] if len(full) else np.zeros(len(a),'i8');ok=(u<len(full))&(a['dt'][j]<=a['t']+30000)&(a['valid'][j]>0);y=a['y'][j,np.maximum(p[j],0)];return np.column_stack([np.where(ok,np.maximum(0,np.arcsinh(y/100)),0),ok&(y>0)]).astype('f4')
def history(a,x,p,own):
 valid=a['dt']+35000<a['dt'][-1];h=[]
 for s in (0,1):
  trig=((a['mask']>>(6*s))&63)>0;ids=np.concatenate([smp(np.flatnonzero(valid&trig&(a['pop']==3)),30000),smp(np.flatnonzero(valid&(~trig|(a['pop']!=3))),22000)]);ac=smp(np.flatnonzero(valid&(own==s)),12000);vi=smp(np.flatnonzero(valid&(own>=0)&(a['valid']>0)&(a['y'].max(1)>0)&(a['y'][:,0]!=a['y'][:,1])),12000);h.append((basis(x[ids],a['mask'][ids],s),labels(a,s)[ids],basis(x[ac],a['mask'][ac],s),labels(a,s)[ac,:3],basis(x[vi],a['mask'][vi],s),(a['y'][vi].argmax(1)==s).astype('f4')[:,None]))
 i=smp(np.flatnonzero(valid),40000);costx=np.column_stack([np.ones(len(i),'f4'),np.tanh(x[i])]);return h,(costx,shadow(a,p)[i])
def predict(a,x,hist):
 n=len(a);o=np.empty((n,2,5),'f4');coef={};
 for s in (0,1):
  h=[r[0][s] for r in hist[-3:]];cat=lambda k:np.concatenate([r[k] for r in h]);z=basis(x,a['mask'],s);W=fit(cat(0),cat(1));A=fit(cat(2),cat(3),250);V=fit(cat(4),cat(5),250);pred=z@W;ac=z@A;vir=np.clip((z@V)[:,0],0,1);w=np.clip(pred[:,0],0,1);cash=np.tanh(pred[:,2]);margin=np.clip(pred[:,1],0,1);risk=np.clip(pred[:,3],0,1);quality=.68*w+.18*margin+.14*(.5+.5*cash);dual=.85*quality+.12*(.8*np.clip(ac[:,0],0,1)+.2*(.5+.5*np.tanh(ac[:,2])))+.03*vir;failure=.62*w+.20*margin+.14*(.5+.5*cash)-.04*risk;economic=.43*w+.19*margin+.38*(.5+.5*cash);o[:,s,:]=np.column_stack([quality,failure,dual,economic,w]);coef.update({f'{s}_global':W,f'{s}_actual':A,f'{s}_virtual':V});del z
 c=fit(np.concatenate([r[1][0] for r in hist[-3:]]),np.concatenate([r[1][1] for r in hist[-3:]]),250);cost=np.clip(np.column_stack([np.ones(n,'f4'),np.tanh(x)])@c,0,3);cost=np.ascontiguousarray(.045*cost[:,0]+.035*cost[:,1],dtype='f4');coef['shadow']=c;return o,cost,coef

def elig(a,wide):
 e=((a['mask']&63)>0).astype('i4')+2*((a['mask']>>6)>0).astype('i4');return np.where((a['pop']==3),e,3 if wide else 0).astype('i4')
def route(a,p,sc,cost,win,threshold,allowed,comp,wide):
 out=np.empty(len(a),'i1');args=[a['dt'],a['t'],a['f'],p,elig(a,wide),sc,cost,win,np.array(threshold,'f8')];args=[np.ascontiguousarray(j) for j in args];r=R(len(a),*[j.ctypes.data for j in args],allowed,comp,out.ctypes.data);assert r==(out>=0).sum();return out

def stats(a,o,p):
 i=np.flatnonzero(o>=0);s=o[i];ok=a['valid'][i]>0;y=a['y'][i,s];Y=y[ok];new=a['pop'][i]==3;ret=p[i]>=0;g=dict(trades=len(i),strict=int(ok.sum()),wins=int((Y>0).sum()),losses=int((Y<0).sum()),be=int((Y==0).sum()),unknown=int((~ok).sum()),net_cents=int(Y.sum(dtype='i8')),gross_profit=int(Y[Y>0].sum(dtype='i8')),gross_loss=int(Y[Y<0].sum(dtype='i8')),wins20=int((Y>20).sum()),net20=int((Y-20).sum(dtype='i8')),regret=int((a['y'][i][ok].max(1)-Y).sum(dtype='i8')),new_trades=int(new.sum()),new_wins=int((new&ok&(y>0)).sum()),new_net=int(y[new&ok].sum(dtype='i8')),reconsidered=int((~new&~ret).sum()),parent_displaced=int(((p>=0)&(o<0)).sum()),parent_displaced_net=int(a['y'][np.flatnonzero((p>=0)&(o<0)&(a['valid']>0)),p[(p>=0)&(o<0)&(a['valid']>0)]].sum(dtype='i8')))
 for side,n in enumerate(['buy','sell']):
  b=s==side;g[n+'_trades']=int(b.sum());g[n+'_wins']=int((b&ok&(y>0)).sum());g[n+'_net']=int(y[b&ok].sum(dtype='i8'))
 return g
CFG=[('R80_buy',0,1,0,False,'quality'),('R81_sell',0,2,0,False,'quality'),('R82_failure',1,3,0,False,'quality'),('R83_shadow',2,3,1,False,'quality'),('R84_joint',2,3,1,True,'quality'),('R84_volume',2,3,1,True,'volume'),('R84_cash',3,3,1,True,'cash'),('R83_reserve',3,3,2,False,'quality')]
def calibrate(a,p,pr,cost,cfg):
 _,k,allow,comp,wide,obj=cfg;sc=pr[:,:,k];e=elig(a,wide);q=[.70,.85,.93,.97,.99,.997,1.01] if wide else [.50,.70,.85,.93,.97,.99,1.01];v=[]
 for s in (0,1):
  j=((e&(1<<s))>0)&(p<0);v.append([float(np.quantile(sc[j,s],z)) if z<1 and j.any() else np.inf for z in q]);
 b=stats(a,p,p);best=None;th=(np.inf,np.inf);pairs=[(i,i) for i in range(len(q))]+[(2,4),(4,2),(3,5),(5,3)]
 if allow==1:pairs=[(i,6) for i in range(7)]
 if allow==2:pairs=[(6,i) for i in range(7)]
 for i,j in pairs:
  t=(v[0][i],v[1][j]);o=route(a,p,sc,cost,pr[:,:,4],t,allow,comp,wide);ix=np.flatnonzero(o>=0);Y=a['y'][ix,o[ix]][a['valid'][ix]>0];n=len(ix);wins=int((Y>0).sum());cash=int(Y.sum(dtype='i8'));acc=wins/max(1,n)
  if obj=='quality':
   if n<b['trades'] or acc<b['wins']/b['trades'] or cash<b['net_cents']:continue
   val=(wins-b['wins'],cash-b['net_cents'])
  elif obj=='volume':val=(-abs(n-b['trades']*1.08),cash)
  else:val=(cash,wins)
  if best is None or val>best:best=val;th=t
 return th

def run():
 hist=[[],[]];prev=[None,None];rows=[];cal=[];qa=[];forensic=[];train=[]
 start=int(sys.argv[1]) if len(sys.argv)>1 else 1;stop=int(sys.argv[2]) if len(sys.argv)>2 else 9
 if start>1:
  for name,r in [('monthly',rows),('calibration',cal),('qa',qa),('forensics',forensic),('training',train)]:
   d=pd.read_csv(O/f'{name}.csv');r.extend(d[d.month<start].to_dict('records'))
  for m in range(1,start):
   a,x,parents,prior=load(m)
   for mode in (0,1):
    p=parents[mode]
    if m==start-1 and m>1:
     pr,cost,_=predict(a,x,hist[mode]);prev[mode]=(a,p,pr,cost)
    with np.load(O/f'decisions_{mode}_{m}.npz') as z:own=np.where(np.unpackbits(z['R84_joint_chosen'])[:len(a)],np.unpackbits(z['R84_joint_sell'])[:len(a)],-1).astype('i1')
    hist[mode].append(history(a,x,p,own));hist[mode]=hist[mode][-3:]
 for m in range(start,stop+1):
  st=time.perf_counter();a,x,parents,prior=load(m);isnew=a['pop']==3
  for s in (0,1):
   bit=(a['mask']>>(6*s))&63
   for f,jj in [('early',(bit&7)>0),('confirmed',(bit&56)>0)]:
    j=isnew&jj;v=j&(a['valid']>0);Y=a['y'][v,s];forensic.append(dict(month=m,side=s,stage=f,probes=int(j.sum()),strict=int(v.sum()),wins=int((Y>0).sum()),net=int(Y.sum(dtype='i8'))))
  for mode in (0,1):
   p=parents[mode];zero=np.zeros((len(a),2),'f4');zc=np.zeros(len(a),'f4');assert np.array_equal(route(a,p,zero,zc,zero,[np.inf]*2,3,0,False),p)
   out={'parent':p,'R75_control':prior[mode]}
   if m>1:pr,cost,co=predict(a,x,hist[mode]);np.savez_compressed(O/f'heads_{mode}_{m}.npz',**co)
   for cfg in CFG:
    name,k,allow,comp,wide,obj=cfg
    if prev[mode] is None:th=(np.inf,np.inf);o=p.copy()
    else:
     th=calibrate(*prev[mode],cfg);o=route(a,p,pr[:,:,k],cost,pr[:,:,4],th,allow,comp,wide);cut=10000;assert np.array_equal(route(a[:cut],p[:cut],pr[:cut,:,k],cost[:cut],pr[:cut,:,4],th,allow,comp,wide),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,prefix=cut))
    out[name]=o;cal.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]));
   h=history(a,x,p,out['R84_joint']);hist[mode].append(h);hist[mode]=hist[mode][-3:];train.append(dict(month=m,schedule=mode,buy_probes=len(h[0][0][0]),sell_probes=len(h[0][1][0]),buy_actual=len(h[0][0][2]),sell_actual=len(h[0][1][2]),perfect=len(h[0][0][4]),shadow_rows=len(h[1][0])))
   if m>1:prev[mode]=(a,p,pr,cost)
   save={}
   for name,o in out.items():
    g=stats(a,o,p);g.update(month=m,schedule=mode,model=name,digest=hashlib.sha256(o.tobytes()).hexdigest());rows.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1)
   np.savez_compressed(O/f'decisions_{mode}_{m}.npz',n=len(a),**save)
  for name,r in [('monthly',rows),('calibration',cal),('qa',qa),('forensics',forensic),('training',train)]:pd.DataFrame(r).to_csv(O/f'{name}.csv',index=False)
  print(m,len(a),round(time.perf_counter()-st,2),flush=True)
if __name__=='__main__':run()
