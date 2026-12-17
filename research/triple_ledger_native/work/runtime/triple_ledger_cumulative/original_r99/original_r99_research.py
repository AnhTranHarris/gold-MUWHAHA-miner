import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='2'
import numpy as np,pandas as pd,ctypes as C,sys,hashlib,time,pickle
from pathlib import Path
from scipy.linalg import solve
from lightgbm import LGBMRegressor
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl16');lib=C.CDLL(str(T/'competition.so'));lib.counter.argtypes=[C.c_int]+[C.c_void_p]*6;lib.counter.restype=None;lib.route.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_int,C.c_void_p];lib.route.restype=C.c_int
rng=np.random.default_rng(1624);A=rng.normal(0,.15,(158,48)).astype('f4');phase=rng.uniform(-np.pi,np.pi,48).astype('f4')
RATE=[.8413,.805011]; CFG=[('R93_buy',0,1,'quality'),('R94_sell',0,2,'quality'),('R93_94_both',0,3,'quality'),('R95_buy',1,1,'quality'),('R95_sell',1,2,'quality'),('R95_direct',1,3,'quality'),('R95_tree',2,3,'quality'),('R96_books',3,3,'quality'),('R97_joint',3,3,'quality'),('R97_volume',3,3,'volume'),('R97_cash',4,3,'cash')]

def load(m):
 with np.load(T/f'input{m}.npz') as z:a={k:np.ascontiguousarray(z[k]) for k in ['f','mask','p','dt','t']}
 a['y']=np.fromfile(T/f'y{m}.bin','i4').reshape(-1,5);a['x']=np.fromfile(T/f'x{m}.bin','f4').reshape(-1,140);return a

def basis(a,s):
 # Nonlinear random Fourier map plus side-specific cross-scale interactions.
 x=a['x'];u=np.tanh(x/np.where(np.arange(140)<4,3,2).astype('f4'));sign=1 if s==0 else -1
 own=((a['mask'][:,s,None]>>np.arange(9))&1).astype('f4');opp=((a['mask'][:,1-s,None]>>np.arange(9))&1).astype('f4');b=np.ascontiguousarray(np.column_stack([u,own,opp]),dtype='f4');h=np.cos(b@A+phase).astype('f4');j=4+17*np.arange(8);g=np.column_stack([u[:,j+s]*u[:,j+4+s]*sign,u[:,j+8]*u[:,j+9]*sign,u[:,j+11]*u[:,j+13],u[:,j+s]*u[:,j+12]*sign]);return np.ascontiguousarray(np.column_stack([np.ones(len(x),'f4'),b,h,g]),dtype='f4')

def statefeat(B,st):
 st=np.broadcast_to(st,(len(B),));one=(st[:,None]==np.arange(7)).astype('f4');nf=np.where(st==6,2,st//3);f=(nf[:,None]==np.arange(3)).astype('f4');return np.ascontiguousarray(np.column_stack([B,one,(f[:,:,None]*B[:,None,[1,2,5,6,8,9,10,12,15,17,22,23,26,27,30,38,40,45,54,72,89,104,121,138]]).reshape(len(B),-1)]),dtype='f4')

def fit(X,Y,r=110):
 G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=r;G[0,0]-=r-1;return solve(G,(X.T@Y).astype('f8'),assume_a='pos').astype('f4')

def sample(i,n,r):return np.sort(r.choice(i,n,replace=False)) if len(i)>n else i

def counter(a,p):
 out=np.zeros((len(p),4),'f4');st=np.empty(len(p),'i4');v=[a['dt'],a['t'],np.ascontiguousarray(p),a['y'],out,st];lib.counter(len(p),*[b.ctypes.data for b in v]);return out,st

def history(a,p,own,m,mode):
 r=np.random.default_rng(16000+m+100*mode);v=a['y'][:,0]>0;Y=a['y'][:,1:3].astype('f4');known=np.where(v[:,None],Y,0)/100;wins=v[:,None]&(Y>0);c,st=counter(a,p);end=a['dt']<a['dt'][-1]-125000;hist=[]
 for s in (0,1):
  B=basis(a,s);i=sample(np.flatnonzero(end&(p==1-s)),18000,r);j=sample(np.flatnonzero(end&(p<0)&(st>=0)&(a['t']-a['dt']<=2000)),18000,r);k=sample(np.flatnonzero(end&(own==s)),16000,r);l=sample(np.flatnonzero(end&(own>=0)&v&(Y.max(1)>0)&(Y[:,0]!=Y[:,1])),20000,r)
  dy=np.column_stack([known[i,s]-known[i,1-s],wins[i,s].astype('f4')-wins[i,1-s].astype('f4')]);gain=np.column_stack([known[j,s]-c[j,0]/100,wins[j,s].astype('f4')-c[j,1],1-c[j,2],(~v[j]).astype('f4')-c[j,3]]);ac=np.column_stack([known[k,s],wins[k,s]]).astype('f4');vi=(Y[l].argmax(1)==s).astype('f4')[:,None];# the virtual book only holds one positive superior outcome; model labels are membership indicators
  hist.append((B[i],dy.astype('f4'),statefeat(B[j],st[j]),gain.astype('f4'),B[k],ac,B[l],vi))
 return hist

def prediction(a,H,mode,m):
 p=a['p'][:,mode];n=len(p);corr=np.empty((n,2),'f4');scores=np.zeros((4,n,7,2),'f4');models={};tree_models={};rt=RATE[mode]
 for s in (0,1):
  h=[i[s] for i in H];cat=lambda k:np.concatenate([j[k] for j in h]);X,Y=cat(0),cat(1);W=fit(X,Y);B=basis(a,s);d=B@W;corr[:,s]=d[:,0]+3*d[:,1];X,Y=cat(2),cat(3);assert len(X)>0;D=fit(X,Y,180);A0=fit(cat(4),cat(5),220);V=fit(cat(6),cat(7),220);models.update({f'corr{s}':W,f'direct{s}':D,f'actual{s}':A0,f'virtual{s}':V});# distinct tree learner directly predicts combined economic advantage
  target=np.clip(Y[:,0],-20,20)+4*(Y[:,1]-rt*Y[:,2])-.15*Y[:,3];tree=LGBMRegressor(n_estimators=38,num_leaves=23,learning_rate=.075,min_child_samples=140,reg_lambda=8,n_jobs=2,verbosity=-1,random_state=1600+s);tree.fit(X,target);tree_models[f'tree{s}']=tree.booster_.model_to_string();ac=B@A0;vi=np.clip((B@V)[:,0],0,1);j=np.flatnonzero(p<0);# only predict admission alternatives; parent's direction correction is separate
  for st in range(7):
   F=statefeat(B[j],st);g=F@D;quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];scores[0,j,st,s]=quality;scores[1,j,st,s]=tree.booster_.predict(F,num_threads=2);scores[2,j,st,s]=quality+.30*(np.clip(ac[j,1],0,1)-rt)+.12*np.clip(ac[j,0],-2,8)+.25*(vi[j]-.5);scores[3,j,st,s]=g[:,0]+.3*(g[:,1]-rt*g[:,2])-.1*g[:,3]
 np.savez_compressed(O/f'heads_{mode}_{m}.npz',**models,projection=A,phase=phase)
 for k,v in tree_models.items():(O/f'{k}_{mode}_{m}.txt').write_text(v)
 return corr,scores

def route(a,p,score,th,allowed,sourceonly=1):
 out=np.empty(len(p),'i1');v=[a['dt'],a['t'],np.ascontiguousarray(p),a['mask'],np.ascontiguousarray(score),np.array(th,'f8')];n=lib.route(len(p),*[b.ctypes.data for b in v],allowed,sourceonly,out.ctypes.data);assert n==(out>=0).sum();return out

def grade(a,o):
 i=np.flatnonzero(o>=0);s=o[i];v=a['y'][i,0]>0;Y=a['y'][i,1+s];z=Y[v];return len(i),int((z>0).sum()),int(z.sum(dtype='i8'))

def correction(a,p,c,th,allowed):
 out=p.copy();
 for s in (0,1):
  if allowed&(1<<s):out[(p==1-s)&(c[:,s]>th[s])]=s
 return out

def ths(a,p,score,allowed,kind):
 out=[]
 for s in (0,1):
  z=score[(p==1-s),s] if kind==0 else score[(p<0)&(a['mask'][:,s]>0),:,s].ravel();out.append([float(np.quantile(z,q)) for q in (.50,.75,.90,.97,.995)] if len(z) else [np.inf]*5)
 return out

def select(a,p,c,scores,cfg,pcorr=None):
 name,k,allow,obj=cfg;score=c if k==0 else scores[k-1];th=ths(a,p,score,allow,k);base=grade(a,p);best=None;bt=None
 pairs=[(i,i) for i in range(5)]+[(2,3),(3,2),(1,2),(2,1)] if allow==3 else [(i,5) if allow==1 else (5,i) for i in range(5)];
 if obj=='cash':pairs=[(0,0),(1,1),(2,2),(3,3),(-1,-1)]
 for l,r in pairs:
  t=[th[s][v] if 0<=v<5 else np.inf if v==5 else 0. for s,v in enumerate((l,r))];
  if k==0:o=correction(a,p,c,t,allow)
  else:o=route(a,pcorr if name=='R97_joint' and pcorr is not None else p,score,t,allow,0 if name in ('R97_joint','R97_cash') else 1)
  n,w,y=grade(a,o)
  if obj=='quality':
   if n<base[0] or w*base[0]<base[1]*n or y<base[2]:continue
   key=(y-base[2],w-base[1])
  elif obj=='volume':key=(-abs(n-base[0]*1.025),y)
  else:key=(y,w)
  if best is None or key>best:best=key;bt=t
 return bt

def stats(a,o,p):
 i=np.flatnonzero(o>=0);s=o[i];v=a['y'][i,0]>0;Y=a['y'][i,1+s];z=Y[v];n,w,c=grade(a,o);g=dict(trades=n,wins=w,strict=int(v.sum()),unknown=int((~v).sum()),losses=int((z<0).sum()),be=int((z==0).sum()),net_cents=c,gross_profit=int(z[z>0].sum(dtype='i8')),gross_loss=int(z[z<0].sum(dtype='i8')),wins20=int((z>20).sum()),regret=int((a['y'][i[v],1:3].max(1)-z).sum(dtype='i8')))
 for j,name in ((0,'buy'),(1,'sell')):k=s==j;g[name+'_trades']=int(k.sum());g[name+'_wins']=int((k&v&(Y>0)).sum());g[name+'_net']=int(Y[k&v].sum(dtype='i8'))
 add=(o>=0)&(p<0);rem=(o<0)&(p>=0);chg=(o>=0)&(p>=0)&(o!=p);valid=a['y'][:,0]>0;ix=np.flatnonzero(add&valid);rx=np.flatnonzero(rem&valid);cx=np.flatnonzero(chg&valid);av=a['y'][ix,1+o[ix]];rv=a['y'][rx,1+p[rx]];cv=a['y'][cx,1+o[cx]];pv=a['y'][cx,1+p[cx]];g.update(admitted=int(add.sum()),displaced=int(rem.sum()),changed=int(chg.sum()),rescued=int(((cv>0)&(pv<=0)).sum()),damaged=int(((cv<=0)&(pv>0)).sum()),admitted_net=int(av.sum(dtype='i8')),displaced_net=int(rv.sum(dtype='i8')),direction_delta=int((cv-pv).sum(dtype='i8')));assert c-grade(a,p)[2]==g['admitted_net']-g['displaced_net']+g['direction_delta'];return g

def main():
 begin=int(sys.argv[1]);end=int(sys.argv[2]);H=[[],[]];prev=[None,None];rows=[];cal=[];qa=[];tr=[]
 if begin>1:
  with open(T/f'checkpoint{begin-1}.pkl','rb') as f:H,prev=pickle.load(f)
  for name,acc in [('monthly',rows),('calibration',cal),('router_qa',qa),('training',tr)]:acc.extend(pd.read_csv(O/f'{name}.csv').to_dict('records'))
 for m in range(begin,end+1):
  start=time.perf_counter();a=load(m)
  for mode in (0,1):
   p=a['p'][:,mode].copy();empty=np.zeros((len(p),7,2),'f4');assert np.array_equal(route(a,p,empty,[np.inf]*2,3),p);out={'parent':p};cur=prediction(a,H[mode],mode,m) if H[mode] else None;ct=None;prevcorr=None
   for cfg in CFG:
    name,k,allow,obj=cfg;t=None if prev[mode] is None else select(*prev[mode],cfg,pcorr=prevcorr)
    if name=='R93_94_both':
     ct=t
     if prev[mode] is not None:prevcorr=prev[mode][1] if t is None else correction(prev[mode][0],prev[mode][1],prev[mode][2],t,3)
    if t is None or cur is None:o=p.copy()
    elif k==0:o=correction(a,p,cur[0],t,allow)
    else:
     pp=out['R93_94_both'] if name=='R97_joint' else p;src=0 if name in ('R97_joint','R97_cash') else 1;o=route(a,pp,cur[1][k-1],t,allow,src);cut=min(len(p),10000);sa={x:v[:cut] for x,v in a.items()};assert np.array_equal(route(sa,pp[:cut],cur[1][k-1,:cut],t,allow,src),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,rows=cut))
    out[name]=o;cal.append(dict(month=m,schedule=mode,model=name,buy=t[0] if t is not None else np.nan,sell=t[1] if t is not None else np.nan,fallback=t is None))
   # Preserve independently generated prior actual and perfect books, not both directions as executions.
   own=out['R95_direct'];hist=history(a,p,own,m,mode);H[mode].append(hist);H[mode]=H[mode][-3:];tr.append(dict(month=m,schedule=mode,correction_buy=len(hist[0][0]),correction_sell=len(hist[1][0]),direct_buy=len(hist[0][2]),direct_sell=len(hist[1][2]),actual_buy=len(hist[0][4]),actual_sell=len(hist[1][4]),virtual=len(hist[0][6])))
   if cur is not None:prev[mode]=(a,p,*cur)
   save={'f':a['f']}
   for name,o in out.items():
    ix=np.flatnonzero(o>=0);ends=np.sort(a['t'][ix]+30000);assert (np.arange(len(ix))-np.searchsorted(ends,a['dt'][ix],'left')).max(initial=0)<3;g=stats(a,o,p);g.update(month=m,schedule=mode,model=name,digest=hashlib.sha256(o.tobytes()).hexdigest());rows.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1)
   np.savez_compressed(O/f'decisions_{mode}_{m}.npz',**save)
  for name,acc,cols in [('monthly',rows,None),('calibration',cal,None),('router_qa',qa,['month','schedule','model','rows']),('training',tr,None)]:pd.DataFrame(acc,columns=cols).to_csv(O/f'{name}.csv',index=False)
  with open(T/f'checkpoint{m}.tmp','wb') as f:pickle.dump((H,prev),f,protocol=5)
  os.replace(T/f'checkpoint{m}.tmp',T/f'checkpoint{m}.pkl');(T/f'checkpoint{m-1}.pkl').unlink(missing_ok=True);print('month',m,'seconds',round(time.perf_counter()-start,2),flush=True)
if __name__=='__main__':main()
