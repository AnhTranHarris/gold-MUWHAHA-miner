import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='2'
import numpy as np,pandas as pd,ctypes as C,sys,hashlib,time
from pathlib import Path
from scipy.linalg import solve
O=Path(__file__).resolve().parent; T=Path('/tmp/aovl15'); P=T/'sealed/AOVL30_v14'; B=Path('/tmp/aovl14')
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')],align=True)
lib=C.CDLL(str(T/'router.so'));route0=lib.route;route0.restype=C.c_int;route0.argtypes=[C.c_int]+[C.c_void_p]*8+[C.c_int,C.c_int,C.c_void_p];counter=lib.counter;counter.argtypes=[C.c_int]+[C.c_void_p]*7;counter.restype=None
# cfg: score, sides, competition mode, eligibility (new-only, reversal-rich incl v13, all), objective
CFG=[('R85_buy',0,1,0,0,'quality'),('R86_sell',0,2,0,0,'quality'),('R87_failure',1,3,0,1,'quality'),('R88_counter',2,3,1,1,'quality'),('R88_cash',3,3,1,1,'cash'),('R89_unified',2,3,2,2,'quality'),('R89_volume',2,3,2,2,'volume'),('R89_cash',3,3,2,2,'cash')]
def load(m):
 a=np.fromfile(B/f'm{m}.rows',D);x=np.memmap(B/f'm{m}.feat','f4','r').reshape(-1,72);top=np.memmap(T/f'm{m}.top','f4','r').reshape(-1,84);p=[];adv=[]
 for mode in (0,1):
  with np.load(P/f'decisions_{mode}_{m}.npz') as z:
   assert len(a)==int(z['n']);un=lambda k:np.where(np.unpackbits(z[k+'_chosen'])[:len(a)],np.unpackbits(z[k+'_sell'])[:len(a)],-1).astype('i1');p.append(un('parent'));adv.append(un('R81_sell' if mode==0 else 'R80_buy'))
 return a,x,top,p,adv

def features(x,z,a,ix,s):
 # Side-specific own and confirming trajectory, original multiscale exhaustion state, interactions.
 u=np.tanh(x[ix]); w=np.tanh(z[ix,s*42:(s+1)*42]); oth=np.tanh(z[ix,(1-s)*42:(2-s)*42]); own=u[:,s*24:(s+1)*24]; rec=own[:,[2,10,18]];conf=own[:,[3,11,19]];dep=own[:,[1,9,17]];f=w[:,[0,14,28]];g=w[:,[1,15,29]];r=w[:,[8,22,36]];h=w[:,[9,23,37]];pop=a['pop'][ix];bits=((a['mask'][ix,None]>>(np.arange(6)+6*s))&1).astype('f4');pastbits=((a['pad'][ix,None]>>np.arange(6))&1).astype('f4');return np.ascontiguousarray(np.column_stack([np.ones(len(ix),'f4'),u,w,oth[:,[0,1,4,8,9,10,14,15,18,22,23,24,28,29,32,36,37,38]],bits,pastbits,pop[:,None]==np.arange(4),rec*conf,dep*rec,f*g,f*r,f*h,w[:,[10,24,38]]*g,rec*f,g*conf]),dtype='f4')
def fit(X,Y,r=180):
 G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=r;G[0,0]-=r-1;return solve(G,X.T@Y,assume_a='pos').astype('f4')
def labels(a,i,s):
 y=a['y'][i,s].astype('f4');opp=a['y'][i,1-s];v=a['valid'][i]>0;return np.column_stack([v&(y>0),v&(y>20),np.where(v,np.arcsinh(y/100),0),v&(y<0),v&(y>0)&(opp<=0),v&(y>0)&(y>opp),v]).astype('f4')
def ca(a,p):
 o=np.zeros((len(a),3),'f4');v=[a['dt'],a['t'],a['f'],p,a['valid'],a['y'],o];v=[np.ascontiguousarray(x) for x in v];counter(len(a),*[x.ctypes.data for x in v]);return v[-1]
def eligible(a,kind):
 e=((a['mask']&63)>0).astype('i4')+2*((a['mask']>>6)>0).astype('i4');# v13 reversals represented by old formation mask, not all v13 probes
 old=a['pad'];rev=((old&1)>0).astype('i4')+2*((old&8)>0).astype('i4');
 if kind==0:return np.where(a['pop']==3,e,0).astype('i4')
 if kind==1:return np.where(a['pop']==3,e,np.where(a['pop']==2,rev,0)).astype('i4')
 return np.where(a['pop']==3,e,3).astype('i4')
def route(a,p,elig,sc,cost,th,allow,mode):
 o=np.empty(len(a),'i1');v=[a['dt'],a['t'],a['f'],p,elig,sc,cost,np.array(th,'f8')];v=[np.ascontiguousarray(x) for x in v];n=route0(len(a),*[x.ctypes.data for x in v],allow,mode,o.ctypes.data);assert n==(o>=0).sum();return o
def stat(a,o,p):
 i=np.flatnonzero(o>=0);s=o[i];v=a['valid'][i]>0;y=a['y'][i,s];Y=y[v];g=dict(trades=len(i),wins=int((Y>0).sum()),strict=int(v.sum()),unknown=int((~v).sum()),losses=int((Y<0).sum()),be=int((Y==0).sum()),net_cents=int(Y.sum(dtype='i8')),gross_profit=int(Y[Y>0].sum(dtype='i8')),gross_loss=int(Y[Y<0].sum(dtype='i8')),wins20=int((Y>20).sum()),regret=int((a['y'][i][v].max(1)-Y).sum(dtype='i8')))
 for k,name in [(0,'buy'),(1,'sell')]:j=s==k;g[name+'_trades']=int(j.sum());g[name+'_wins']=int((j&v&(y>0)).sum());g[name+'_net']=int(y[j&v].sum(dtype='i8'))
 add=np.flatnonzero((p<0)&(o>=0));rem=np.flatnonzero((p>=0)&(o<0));av=a['valid'][add]>0;rv=a['valid'][rem]>0;g.update(admitted=len(add),displaced=len(rem),admitted_net=int(a['y'][add,o[add]][av].sum(dtype='i8')),displaced_net=int(a['y'][rem,p[rem]][rv].sum(dtype='i8')),changed=int(((p>=0)&(o>=0)&(p!=o)).sum()))
 return g
def sample(i,n,r):return r.choice(i,n,False) if len(i)>n else i
# previous three months only, >= 125s boundary embargo for 90s counterfactual plus exit horizon
# deterministic sampled training; per schedule book is actual selected policy, virtual contains unique positive best sides only.
def hist(a,x,z,p,own,m,mode):
 r=np.random.default_rng(150000+m*2+mode);ok=a['dt']+125000<a['dt'][-1];co=ca(a,p);out=[];e=eligible(a,1)
 for s in (0,1):
  trig=(e&(1<<s))>0;i=np.concatenate([sample(np.flatnonzero(ok&trig),24000,r),sample(np.flatnonzero(ok&~trig),16000,r)]);ac=sample(np.flatnonzero(ok&(own==s)),12000,r);vi=sample(np.flatnonzero(ok&(own>=0)&(a['valid']>0)&(a['y'].max(1)>0)&(a['y'][:,0]!=a['y'][:,1])),16000,r);out.append((features(x,z,a,i,s),labels(a,i,s),features(x,z,a,ac,s),labels(a,ac,s)[:,:3],features(x,z,a,vi,s),(a['y'][vi].argmax(1)==s).astype('f4')[:,None]))
 cs=[]
 for k in (1,2,3):
  i=sample(np.flatnonzero(ok&(co[:,0]==k)&(p<0)&(a['t']-a['dt']<=2000)),18000,r);cx=np.column_stack([np.ones(len(i),'f4'),np.tanh(x[i]),np.tanh(z[i])]);cy=np.column_stack([np.arcsinh(co[i,1]/100),co[i,2]]).astype('f4');cs.append((cx,cy))
 return out,cs

def predict(a,x,z,H,loaded=None):
 n=len(a);pr=np.empty((4,n,2),'f4');cost=np.empty((n,3),'f4');coeff={};Ws=[]
 for s in (0,1):
  h=[j[0][s] for j in H];cat=lambda k:np.concatenate([j[k] for j in h]);W,A,V=(loaded[f'global_{s}'],loaded[f'actual_{s}'],loaded[f'perfect_{s}']) if loaded is not None else (fit(cat(0),cat(1)),fit(cat(2),cat(3),260),fit(cat(4),cat(5),260));coeff.update({f'global_{s}':W,f'actual_{s}':A,f'perfect_{s}':V});Ws.append((W,A,V))
 for k in range(3):
  h=[j[1][k] for j in H];coeff[f'cost{k}']=loaded[f'cost{k}'] if loaded is not None else fit(np.concatenate([j[0] for j in h]),np.concatenate([j[1] for j in h]),260)
 for lo in range(0,n,50000):
  i=np.arange(lo,min(lo+50000,n));b=np.column_stack([np.ones(len(i),'f4'),np.tanh(x[i]),np.tanh(z[i])]);
  for k in range(3):
   cp=b@coeff[f'cost{k}'];cost[i,k]=np.clip(.026*cp[:,0]+.025*cp[:,1],-.02,.12)
  for s,(W,A,V) in enumerate(Ws):
   F=features(x,z,a,i,s);P=F@W;ac=F@A;v=np.clip((F@V)[:,0],0,1);w=np.clip(P[:,0],0,1);m=np.clip(P[:,1],0,1);cash=.5+.5*np.tanh(P[:,2]);failure=np.clip(P[:,3],0,1);exclusive=np.clip(P[:,4],0,1);best=np.clip(P[:,5],0,1);a0=np.clip(ac[:,0],0,1);a1=.5+.5*np.tanh(ac[:,2]);pr[0,i,s]=.68*w+.17*m+.15*cash;pr[1,i,s]=.57*w+.18*m+.18*cash-.04*failure+.07*exclusive;pr[2,i,s]=.55*w+.15*m+.12*cash+.07*a0+.04*a1+.04*v+.03*best;pr[3,i,s]=.39*w+.17*m+.33*cash+.06*a1+.05*v
 return pr,cost,coeff

def calibrate(a,p,pr,cost,cfg):
 name,k,allow,mode,kind,obj=cfg;e=eligible(a,kind);sc=pr[k];base=stat(a,p,p);qs=[.75,.90,.97,.995,1.01] if kind!=2 else [.55,.72,.85,.94,.985,1.01];th=[]
 for s in (0,1):
  ii=((e&(1<<s))>0)&(p<0);th.append([float(np.quantile(sc[ii,s],q)) if q<1 and ii.any() else np.inf for q in qs]);
 # unified with infinite thresholds cannot preserve parent, explicit fallback sentinel
 best=None;bt=None;L=len(qs);pairs=[(j,j) for j in range(L-1)]+[(1,2),(2,1),(2,3),(3,2)] if allow==3 else [(j,L-1) if allow==1 else (L-1,j) for j in range(L-1)]
 for i,j in pairs:
  t=(th[0][i],th[1][j]);o=route(a,p,e,sc,cost,t,allow,mode);idx=np.flatnonzero(o>=0);Y=a['y'][idx,o[idx]][a['valid'][idx]>0];n=len(idx);win=int((Y>0).sum());cash=int(Y.sum(dtype='i8'))
  if obj=='quality':
   if n<base['trades'] or win*base['trades']<base['wins']*n or cash<base['net_cents']:continue
   key=(cash-base['net_cents'],win-base['wins'])
  elif obj=='volume':key=(-abs(n-base['trades']*1.06),cash)
  else:key=(cash,win)
  if best is None or key>best:best=key;bt=t
 return bt

def main():
 import pickle
 begin=int(sys.argv[1]) if len(sys.argv)>2 else 1;end=int(sys.argv[-1]) if len(sys.argv)>1 else 9; H=[[],[]];prev=[None,None];rows=[];cal=[];qa=[];receipts=[];start=time.perf_counter()
 if begin>1:
  for name,r in [('monthly',rows),('calibration',cal),('qa',qa),('training',receipts)]:
   d=pd.read_csv(O/f'{name}.csv');r.extend(d[d.month<begin].to_dict('records'))
  cp=T/f'history_{begin-1}.pkl'
  if cp.exists():
   with open(cp,'rb') as f:H,prev=pickle.load(f)
  else:
   for m in range(max(1,begin-3),begin):
    a,x,z,ps,adv=load(m)
    for mode,p in enumerate(ps):
     if m==begin-1 and m>1:
      with np.load(O/f'heads_{mode}_{m}.npz') as zc:pr,cost,_=predict(a,x,z,[],zc)
      prev[mode]=(a,p,pr,cost)
     with np.load(O/f'decisions_{mode}_{m}.npz') as d:own=np.where(np.unpackbits(d['R88_counter_chosen'])[:len(a)],np.unpackbits(d['R88_counter_sell'])[:len(a)],-1).astype('i1')
     H[mode].append(hist(a,x,z,p,own,m,mode))
 for m in range(begin,end+1):
  st=time.perf_counter();a,x,z,ps,adv=load(m)
  for mode,p in enumerate(ps):
   out={'parent':p,'v14_specialist':adv[mode]};zero=np.zeros((len(a),2),'f4');zc=np.zeros((len(a),3),'f4');assert np.array_equal(route(a,p,eligible(a,0),zero,zc,[np.inf]*2,3,0),p)
   if m>1:pr,cost,c=predict(a,x,z,H[mode]);np.savez_compressed(O/f'heads_{mode}_{m}.npz',**c)
   for cfg in CFG:
    name,k,allow,cm,kind,obj=cfg;bt=None if prev[mode] is None else calibrate(*prev[mode],cfg)
    if bt is None:o=p.copy()
    else:
     e=eligible(a,kind);o=route(a,p,e,pr[k],cost,bt,allow,cm);cut=12000;assert np.array_equal(route(a[:cut],p[:cut],e[:cut],pr[k,:cut],cost[:cut],bt,allow,cm),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,prefix=cut))
    out[name]=o;cal.append(dict(month=m,schedule=mode,model=name,buy=bt[0] if bt is not None else np.nan,sell=bt[1] if bt is not None else np.nan,fallback=bt is None))
   # use own executed ledger from actual R88 decisions for subsequent months, never current outcomes
   h=hist(a,x,z,p,out['R88_counter'],m,mode);H[mode].append(h);H[mode]=H[mode][-3:];receipts.append(dict(month=m,schedule=mode,buy_train=len(h[0][0][0]),sell_train=len(h[0][1][0]),actual_buy=len(h[0][0][2]),actual_sell=len(h[0][1][2]),perfect=len(h[0][0][4]),cost1=len(h[1][0][0]),cost2=len(h[1][1][0]),cost3=len(h[1][2][0])))
   if m>1:prev[mode]=(a,p,pr,cost)
   save={}
   for name,o in out.items():
    idx=np.flatnonzero(o>=0);assert len(idx)==np.unique(a['f'][idx]).size;ends=np.sort(a['t'][idx]+30000);assert (np.arange(len(idx))-np.searchsorted(ends,a['dt'][idx],'left')).max(initial=0)<3;g=stat(a,o,p);g.update(month=m,schedule=mode,model=name,digest=hashlib.sha256(o.tobytes()).hexdigest());rows.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1)
   np.savez_compressed(O/f'decisions_{mode}_{m}.npz',n=len(a),**save)
  for name,r in [('monthly',rows),('calibration',cal),('qa',qa),('training',receipts)]:pd.DataFrame(r,columns=['month','schedule','model','prefix'] if name=='qa' else None).to_csv(O/f'{name}.csv',index=False)
  with open(T/f'history_{m}.pkl.tmp','wb') as f:pickle.dump((H,prev),f,protocol=5)
  os.replace(T/f'history_{m}.pkl.tmp',T/f'history_{m}.pkl')
  if (T/f'history_{m-1}.pkl').exists():(T/f'history_{m-1}.pkl').unlink()
  print(m,len(a),round(time.perf_counter()-st,2),round(time.perf_counter()-start,2),flush=True)
if __name__=='__main__':main()
