import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
import numpy as np,pandas as pd,ctypes as C,sys,time,pickle,hashlib
from pathlib import Path
from scipy.linalg import solve
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl17');V=Path('/tmp/aovl16');lib=C.CDLL(str(T/'engine.so'))
lib.route.argtypes=[C.c_int]+[C.c_void_p]*5+[C.c_int,C.c_int,C.c_void_p];lib.route.restype=None
lib.branch.argtypes=[C.c_int]+[C.c_void_p]*9;lib.branch.restype=None
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);assert D.itemsize==48
rng=np.random.default_rng(1701);A=rng.normal(0,.22,(156,32)).astype('f4');phase=rng.uniform(-np.pi,np.pi,32).astype('f4'); RATE=[.84130026,.80501099]
def load(m):
 r=np.fromfile(T/f'm{m}.rows',D);n=len(r);assert np.all(np.diff(r['f'])>0);x=np.column_stack([np.memmap(T/f'm{m}.feat','f4','r').reshape(n,72),np.memmap(T/f'm{m}.top','f4','r').reshape(n,84)]);p=np.full((n,2),-1,'i1');prior=np.load(V/f'input{m}.npz');i=np.searchsorted(r['f'],prior['f']);assert np.array_equal(r['f'][i],prior['f']);p[i]=prior['p'];y=np.ascontiguousarray(np.column_stack([r['valid'],r['y']]),dtype='i4');return dict(f=r['f'].copy(),dt=r['dt'].copy(),t=r['t'].copy(),p=p,y=y,x=x,pop=r['pop'].copy(),mask=r['mask'].copy(),pad=r['pad'].copy())
def basis(a,s,idx):
 x=a['x'][idx];u=np.tanh(x);own=u[:,s*24:(s+1)*24];top=u[:,72+s*42:72+(s+1)*42];opp=u[:,(1-s)*24:(2-s)*24];b=np.column_stack([own,top,opp,u[:,48:72],u[:,72+(1-s)*42:72+(2-s)*42]]).astype('f4');assert b.shape[1]==156
 # distinct ordered geometry, quadratic interactions and nonlinear random features
 inter=np.column_stack([own[:,[2,10,18]]*own[:,[3,11,19]],top[:,[0,14,28]]*top[:,[6,20,34]],top[:,[8,22,36]]*top[:,[9,23,37]],top[:,[4,18,32]]*top[:,[10,24,38]],own[:,[1,9,17]]*top[:,[0,14,28]],top[:,[0,14,28]]*top[:,[1,15,29]]]);pop=(a['pop'][idx,None]==np.arange(4)).astype('f4');return np.ascontiguousarray(np.column_stack([np.ones(len(x),'f4'),b,np.cos(b@A+phase),inter,pop]),dtype='f4')
def fit(X,Y,reg=250):
 G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1;return solve(G,(X.T@Y).astype('f8'),assume_a='pos').astype('f4')
def sample(i,n,r):return np.sort(r.choice(i,n,replace=False)) if len(i)>n else i
def route(a,p,sc,th,mode=0,allow=3):
 o=np.empty(len(p),'i1');v=[a['dt'],a['t'],np.ascontiguousarray(p),np.ascontiguousarray(sc),np.asarray(th,'f8')];lib.route(len(p),*[b.ctypes.data for b in v],mode,allow,o.ctypes.data);return o
def branch(a,p,sc,th):
 n=len(p);co=np.zeros((n,4),'f4');st=np.empty(n,'i4');o=np.empty(n,'i1');v=[a['dt'],a['t'],np.ascontiguousarray(p),np.ascontiguousarray(sc),np.asarray(th,'f8'),a['y'],co,st,o];lib.branch(n,*[b.ctypes.data for b in v]);return co,st,o
def grade(a,o):
 i=np.flatnonzero(o>=0);v=a['y'][i,0]>0;Y=a['y'][i,1+o[i]][v];return len(i),int((Y>0).sum()),int(Y.sum(dtype='i8'))
def stats(a,o,p):
 n,w,c=grade(a,o);i=np.flatnonzero(o>=0);s=o[i];v=a['y'][i,0]>0;Y=a['y'][i,1+s];g=dict(trades=n,wins=w,net_cents=c,strict=int(v.sum()),unknown=int((~v).sum()),losses=int((Y[v]<0).sum()),be=int((Y[v]==0).sum()),gross_profit=int(Y[v&(Y>0)].sum(dtype='i8')),gross_loss=int(Y[v&(Y<0)].sum(dtype='i8')),wins20=int((v&(Y>20)).sum()),regret=int((a['y'][i[v],1:3].max(1)-Y[v]).sum(dtype='i8')))
 for k,name in enumerate(['buy','sell']):b=s==k;g[name+'_trades']=int(b.sum());g[name+'_wins']=int((b&v&(Y>0)).sum());g[name+'_net']=int(Y[b&v].sum(dtype='i8'))
 add=(o>=0)&(p<0);rem=(o<0)&(p>=0);chg=(o>=0)&(p>=0)&(o!=p);valid=a['y'][:,0]>0;ix=np.flatnonzero(add&valid);rx=np.flatnonzero(rem&valid);cx=np.flatnonzero(chg&valid);av=a['y'][ix,1+o[ix]];rv=a['y'][rx,1+p[rx]];cv=a['y'][cx,1+o[cx]];pv=a['y'][cx,1+p[cx]];g.update(admitted=int(add.sum()),displaced=int(rem.sum()),changed=int(chg.sum()),rescued=int(((cv>0)&(pv<=0)).sum()),damaged=int(((cv<=0)&(pv>0)).sum()),admitted_net=int(av.sum(dtype='i8')),displaced_net=int(rv.sum(dtype='i8')),direction_delta=int((cv-pv).sum(dtype='i8')));assert c-grade(a,p)[2]==g['admitted_net']-g['displaced_net']+g['direction_delta'];return g
def statefeat(B,st):
 st=np.broadcast_to(st,(len(B),));one=(st[:,None]==np.arange(7)).astype('f4');nf=np.where(st==6,2,st//3);f=(nf[:,None]==np.arange(3)).astype('f4');return np.ascontiguousarray(np.column_stack([B,one,(f[:,:,None]*B[:,None,[1,3,4,7,11,19,25,30,39,49,52,60,70,80,100,120,140]]).reshape(len(B),-1)]),dtype='f4')
def history(a,p,own,co,st,m,mode):
 r=np.random.default_rng(17000+100*mode+m);v=a['y'][:,0]>0;Y=a['y'][:,1:3].astype('f4');w=v[:,None]&(Y>0);known=np.where(v[:,None],Y,0)/100;end=(a['dt']<a['dt'][-1]-125000)&(a['t']-a['dt']<=2000);out=[]
 for s in (0,1):
  # independently stratify by actual formation population; no future selection in live scoring
  ix=np.concatenate([sample(np.flatnonzero(end&(a['pop']==k)),6000,r) for k in range(4)]);ac=sample(np.flatnonzero(end&(own==s)),10000,r);vi=sample(np.flatnonzero(end&(own>=0)&v&(Y.max(1)>0)&(Y[:,0]!=Y[:,1])),12000,r);br=np.concatenate([sample(np.flatnonzero(end&(st>=0)&(a['pop']==k)),5000,r) for k in range(4)]);tar=np.column_stack([w[ix,s],known[ix,s],w[ix,s].astype('f4')-w[ix,1-s],np.clip(known[ix,s]-known[ix,1-s],-10,10),w[ix,s]&~w[ix,1-s],v[ix]&(Y[ix,s]>20)]).astype('f4');gain=np.column_stack([known[br,s]-co[br,0]/100,w[br,s].astype('f4')-co[br,1],1-co[br,2],(~v[br]).astype('f4')-co[br,3]]).astype('f4');out.append((basis(a,s,ix),tar,basis(a,s,ac),np.column_stack([w[ac,s],known[ac,s]]).astype('f4'),basis(a,s,vi),(Y[vi].argmax(1)==s).astype('f4')[:,None],statefeat(basis(a,s,br),st[br]),gain))
 return out
# independent heads: structural target, actual chosen book, perfect positive-only book, policy-conditioned incremental contribution.
def predict(a,H,mode,m):
 n=len(a['f']);sc=np.zeros((3,n,7,2),'f4');corr=np.zeros((n,2),'f4');heads={};rt=RATE[mode]
 for s in (0,1):
  h=[i[s] for i in H];cat=lambda k:np.concatenate([j[k] for j in h]);W=fit(cat(0),cat(1));Ac=fit(cat(2),cat(3),300);Vi=fit(cat(4),cat(5),300);G=fit(cat(6),cat(7),300);heads.update({f'struct{s}':W,f'actual{s}':Ac,f'virtual{s}':Vi,f'value{s}':G})
  for lo in range(0,n,40000):
   ix=slice(lo,min(n,lo+40000));B=basis(a,s,ix);g=B@W;ac=B@Ac;vi=np.clip((B@Vi)[:,0],0,1);corr[ix,s]=g[:,2]+.25*g[:,3]+.1*(vi-.5);quality=g[:,1]+4*(g[:,0]-rt)+.35*g[:,5]+.25*(g[:,4]-.5)+.2*(vi-.5)+.25*(ac[:,0]-rt);sc[0,ix,:,s]=quality[:,None];
   for st in range(7):
    v=statefeat(B,st)@G;sc[1,ix,st,s]=v[:,0]+4*(v[:,1]-rt*v[:,2])-.15*v[:,3]+.15*(vi-.5)+.15*(ac[:,0]-rt);sc[2,ix,st,s]=v[:,0]+.35*(v[:,1]-rt*v[:,2])-.1*v[:,3]
 np.savez_compressed(O/f'heads_{mode}_{m}.npz',**heads,A=A,phase=phase);return sc,corr
CFG=[('R101_buy',0,0,1,'quality'),('R102_sell',0,0,2,'quality'),('R103_joint_struct',0,0,3,'quality'),('R104_direct',1,0,3,'quality'),('R104_unified',1,1,3,'quality'),('R105_volume',1,0,3,'volume'),('R105_cash',2,1,3,'cash')]
def cal(a,p,sc,cfg):
 name,k,mode,allow,obj=cfg;base=grade(a,p);z=sc[k];qs=(.5,.8,.93,.98,.997);th=[np.quantile(z[(p<0) if mode==0 else np.ones(len(p),bool),6,s],qs).tolist()+[np.inf] for s in (0,1)];pairs=[(i,i) for i in range(5)]+[(2,3),(3,2)] if allow==3 else [(i,5) if allow==1 else (5,i) for i in range(5)];best=None;bt=None
 for i,j in pairs:
  t=[th[0][i],th[1][j]];o=route(a,p,z,t,mode,allow);n,w,c=grade(a,o)
  if obj=='quality':
   if n<base[0] or w*base[0]<base[1]*n or c<base[2]:continue
   key=(c,w)
  elif obj=='volume':key=(-abs(n-base[0]*1.04),c)
  else:key=(c,w)
  if best is None or key>best:best=key;bt=t
 return bt
def corr_cal(a,p,c,s):
 best=None;bt=np.inf;base=grade(a,p);j=p==1-s
 for t in np.quantile(c[j,s],[.5,.8,.95,.99,.999]):
  o=p.copy();o[j&(c[:,s]>t)]=s;n,w,y=grade(a,o)
  if w>=base[1] and y>=base[2] and (best is None or (w,y)>best):best=(w,y);bt=float(t)
 return bt

def main():
 m=int(sys.argv[1]);H=[[],[]] if m==1 else pickle.load(open(T/f'hist{m-1}.pkl','rb'));a=load(m);start=time.perf_counter();rows=[];calrows=[];qa=[];rec=[]
 for mode in (0,1):
  p=a['p'][:,mode].copy();n=len(p);zero=np.zeros((n,7,2),'f4');assert np.array_equal(route(a,p,zero,[np.inf,np.inf]),p);cur=predict(a,H[mode],mode,m) if H[mode] else None;out={'parent':p};btvol=None
  if m>=3:
   prev=load(m-1);pp=prev['p'][:,mode];z=np.load(T/f'pred_{mode}_{m-1}.npz');psc=z['sc'];pc=z['corr'];
  for cfg in CFG:
   name,k,um,al,obj=cfg;bt=cal(prev,pp,psc,cfg) if m>=3 else None;o=p.copy() if bt is None else route(a,p,cur[0][k],bt,um,al);out[name]=o;calrows.append(dict(month=m,schedule=mode,model=name,buy=bt[0] if bt else np.nan,sell=bt[1] if bt else np.nan,fallback=bt is None));
   if name=='R105_volume':btvol=bt
   if bt is not None:
    cut=min(n,20000);sa={k:v[:cut] for k,v in a.items()};assert np.array_equal(route(sa,p[:cut],cur[0][k,:cut],bt,um,al),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,rows=cut))
  for s,name in [(0,'R101_buy_correction'),(1,'R102_sell_correction')]:
   th=corr_cal(prev,pp,pc,s) if m>=3 else np.inf;o=p.copy();
   if cur is not None:o[(p==1-s)&(cur[1][:,s]>th)]=s
   out[name]=o;calrows.append(dict(month=m,schedule=mode,model=name,buy=th if s==0 else np.inf,sell=th if s==1 else np.inf,fallback=not np.isfinite(th)))
  # Branch teacher follows full-population policy, not just frozen parent; exact route parity before fitting next month.
  sc=cur[0][1] if btvol is not None else zero;th=btvol if btvol is not None else [np.inf]*2;co,st,own=branch(a,p,sc,th);assert np.array_equal(own,out['R105_volume']);rec.append(dict(month=m,schedule=mode,candidates=n,available=int(((st>=0)&(a['t']-a['dt']<=2000)).sum()),nonzero=int((co[:,0]!=0).sum()),policy_trades=int((own>=0).sum())))
  H[mode].append(history(a,p,own,co,st,m,mode));H[mode]=H[mode][-3:];save={'f':a['f']}
  for name,o in out.items():
   i=np.flatnonzero(o>=0);ends=np.sort(a['t'][i]+30000);assert (np.arange(len(i))-np.searchsorted(ends,a['dt'][i],'left')).max(initial=0)<3;g=stats(a,o,p);g.update(month=m,schedule=mode,model=name);rows.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1)
  np.savez_compressed(O/f'decisions_{mode}_{m}.npz',**save)
  if cur is not None:np.savez(T/f'pred_{mode}_{m}.npz',sc=cur[0],corr=cur[1]);
  if m>=3:del prev,psc,pc,z
  print(m,mode,'done',round(time.perf_counter()-start,2),flush=True)
 for name,data in [('monthly',rows),('calibration',calrows),('qa',qa),('branch_receipt',rec)]:pd.DataFrame(data).to_csv(O/f'{name}_{m}.csv',index=False)
 with open(T/f'hist{m}.tmp','wb') as f:pickle.dump(H,f,protocol=5)
 os.replace(T/f'hist{m}.tmp',T/f'hist{m}.pkl');
 if m>1:(T/f'hist{m-1}.pkl').unlink(missing_ok=True)
if __name__=='__main__':main()
