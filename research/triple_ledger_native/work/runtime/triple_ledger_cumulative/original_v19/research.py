import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
import numpy as np,pandas as pd,ctypes as C,sys,time,subprocess
from pathlib import Path
from scipy.linalg import solve
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl19');P=Path('/tmp/aovl17');V=Path('/tmp/aovl16');lib=C.CDLL(str(T/'router.so'));lib.route.argtypes=[C.c_int]+[C.c_void_p]*7
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);S=np.dtype([('d','i4'),('f','i4'),('valid','i4'),('b','i4'),('s','i4'),('delta1','i4'),('delta5','i4'),('eligible','i4'),('x','f4',(72,))]);Q=np.dtype([('t','i8'),('b','i4'),('a','i4')]);assert S.itemsize==320
rng=np.random.default_rng(190121);A=rng.normal(0,.13,(78,24)).astype('f4');phase=rng.uniform(-np.pi,np.pi,24).astype('f4')
def load(m):
 r=np.fromfile(P/f'm{m}.rows',D);n=len(r);p=np.full((n,2),-1,'i1');a=np.load(V/f'input{m}.npz');i=np.searchsorted(r['f'],a['f']);assert np.array_equal(r['f'][i],a['f']);p[i]=a['p'];z=[np.memmap(T/f'm{m}.{k}',S,'r') for k in range(3)];assert all(len(s)==n for s in z);q=np.memmap(V/f'raw/month{m:02}.bin',Q,'r');d=np.ascontiguousarray(np.stack([s['d'] for s in z]));el=np.ascontiguousarray(np.stack([s['eligible'] for s in z]),dtype='u1');assert np.all(d[:,1:]>=d[:,:-1]);return r,p,z,q,d,el

def raw(r,z,i):
 x=np.asarray(z['x'][i]);return np.column_stack([x,(r['pop'][i,None]==np.arange(4)),np.sin(r['dt'][i]/86400000*2*np.pi),np.cos(r['dt'][i]/86400000*2*np.pi)]).astype('f4')
def basis(x,mu,sd):
 x=np.clip((x-mu)/sd,-6,6).astype('f4');u=np.tanh(x);inter=np.column_stack([u[:,[0,8,16,24,32]]*u[:,[2,10,18,26,34]],u[:,[1,9,17,25,33]]*u[:,[6,14,22,30,38]],u[:,[40,48,56]]*u[:,[41,49,57]],u[:,[43,51,59]]*u[:,[44,52,60]],u[:,[64,65,66]]*u[:,[40,41,42]]]);return np.ascontiguousarray(np.column_stack([np.ones(len(x),'f4'),u,np.cos(x@A+phase),inter]),dtype='f4')
def fit(B,Y,reg=350):
 G=(B.T@B).astype('f8');G.flat[::len(G)+1]+=reg;return solve(G,(B.T@Y).astype('f8'),assume_a='pos').astype('f4')
def sample(r,p,z,m,k):
 rng=np.random.default_rng(19000+100*m+k);valid=(z['valid']>0)&(z['eligible']>0)&(r['dt']<r['dt'][-1]-35000);i=np.flatnonzero(valid);j=np.flatnonzero(valid&(p>=0).any(1));i=np.unique(np.r_[rng.choice(i,min(42000,len(i)),False),rng.choice(j,min(28000,len(j)),False)]);return raw(r,z,i),np.column_stack([z['b'][i],z['s'][i],z['delta1'][i],z['delta5'][i]]),p[i]
def train(m,k):
 hist=[np.load(T/f'train{h}_{k}.npz') for h in range(max(1,m-2),m)];x=np.concatenate([v['x'] for v in hist]);y=np.concatenate([v['y'] for v in hist]);p=np.concatenate([v['p'] for v in hist]);mu=x.mean(0);sd=np.maximum(x.std(0),.03);B=basis(x,mu,sd);w=y[:,:2]>0;heads=[];rr=np.random.default_rng(19200+m*3+k)
 # independent side heads; observed selected-side and positive-best-only targets masked to appropriate books
 for s in (0,1):
  own=y[:,s];opp=y[:,1-s];sg=1-2*s;tar=np.column_stack([w[:,s],np.clip(own/100,-4,12),w[:,s]&~w[:,1-s],own>opp,np.clip(sg*y[:,2]/200,-4,4),np.clip(sg*y[:,3]/200,-6,6),sg*y[:,2]>0,sg*y[:,3]>0]).astype('f4');W=fit(B,tar);ia=(p==s).any(1);iv=(p>=0).any(1)&(y[:,:2].max(1)>0);Ac=fit(B[ia],tar[ia,:2],500);Vi=fit(B[iv],((own[iv]>opp[iv])|((own[iv]==opp[iv])&(s==0))).astype('f4')[:,None],500)
  # matched contrastive cohorts: pairs of opposite exclusively profitable paths with matching formation, trend, volatility and quote intensity bins
  code=(np.argmax(x[:,72:76],1)*16+(x[:,16]>0)*8+(x[:,20]>np.median(x[:,20]))*4+(x[:,45]>0)*2+(x[:,46]>np.median(x[:,46]))).astype(int);dif=[]
  for c in np.unique(code):
   a=np.flatnonzero((code==c)&w[:,s]&~w[:,1-s]);b=np.flatnonzero((code==c)&w[:,1-s]&~w[:,s]);n=min(len(a),len(b),1500)
   if n: dif.append(B[rr.choice(a,n,False)]-B[rr.choice(b,n,False)])
  F=np.concatenate(dif);Co=fit(F,np.ones((len(F),1),'f4'),500);heads.append((W,Ac,Vi,Co,len(F)))
 np.savez_compressed(O/f'heads{m}_{k}.npz',mu=mu,sd=sd,A=A,phase=phase,**{f'{name}{s}':heads[s][j] for s in (0,1) for j,name in enumerate(['W','Ac','Vi','Co','pairs'])});return mu,sd,heads

def predict(r,z,model):
 mu,sd,heads=model;n=len(r);o=np.empty((n,6,2),'f4')
 for lo in range(0,n,50000):
  i=slice(lo,min(n,lo+50000));B=basis(raw(r,z,i),mu,sd)
  for s,(W,Ac,Vi,Co,_) in enumerate(heads):
   g=B@W;ac=B@Ac;vi=(B@Vi)[:,0];co=(B@Co)[:,0];o[i,:,s]=np.column_stack([g[:,0]+.12*g[:,1],.5*g[:,4]+.3*g[:,5]+.2*(g[:,6]+g[:,7]),.65*g[:,2]+.25*g[:,3]+.1*co,.55*g[:,0]+.20*g[:,3]+.15*vi+.10*ac[:,0],g[:,1]+3*g[:,0],g[:,0]])
 return o

def route(a,offers,pri):
 r,p,z,q,d,el=a;n=len(r);o=np.empty(n,'i1');st=np.empty(n,'i1');t=np.ascontiguousarray(q['t']);off=np.ascontiguousarray(offers,'i1');pr=np.ascontiguousarray(pri,'f4');lib.route(n,*[v.ctypes.data for v in (d,t,off,el,pr,o,st)]);return o,st

def metrics(a,o,st,parent,model,m,mode):
 r,p,z,q,d,el=a;i=np.flatnonzero(o>=0);side=o[i];g=np.empty(len(i),'i4');alt=g.copy();v=np.empty(len(i),bool);f=np.empty(len(i),'i4');dec=f.copy()
 for k in range(3):
  j=np.flatnonzero(st[i]==k);b=z[k][i[j]];g[j]=np.where(side[j]==0,b['b'],b['s']);alt[j]=np.where(side[j]==0,b['s'],b['b']);v[j]=b['valid']>0;f[j]=b['f'];dec[j]=b['d'];assert np.all(b['eligible']>0)
 w=v&(g>0);ex=v&((g>0)!=(alt>0));b=side==0;rec=dict(month=m,schedule=mode,model=model,trades=len(i),wins=int(w.sum()),net_cents=int(g[v].sum(dtype='i8')),strict=int(v.sum()),unknown=int((~v).sum()),losses=int((v&(g<0)).sum()),zero=int((v&(g==0)).sum()),gross_profit=int(g[w].sum(dtype='i8')),gross_loss=int(g[v&(g<0)].sum(dtype='i8')),exclusive=int(ex.sum()),exclusive_correct=int((ex&w).sum()),regret=int(np.maximum(alt[v]-g[v],0).sum(dtype='i8')),buy_trades=int(b.sum()),buy_wins=int((b&w).sum()),buy_net=int(g[b&v].sum(dtype='i8')),sell_trades=int((~b).sum()),sell_wins=int((~b&w).sum()),sell_net=int(g[~b&v].sum(dtype='i8')),stage1=int((st[i]==1).sum()),stage2=int((st[i]==2).sum()),new=int(((o>=0)&(parent<0)).sum()),lost=int(((o<0)&(parent>=0)).sum()),changed=int(((o>=0)&(parent>=0)&(o!=parent)).sum()))
 assert len(np.unique(f))==len(f);order=np.argsort(dec);ends=np.sort(q['t'][f]+30000);assert (np.arange(len(i))-np.searchsorted(ends,q['t'][dec[order]],'left')).max(initial=0)<3;return rec

def offers1(p,s,k):
 o=np.full((3,len(p)),-1,'i1');o[k]=s;return o

def corr_cal(z,p,scores,k):
 y=np.column_stack([z['b'],z['s']]);v=(z['valid']>0)&(z['eligible']>0);out=[]
 for s in (0,1):
  j=np.flatnonzero((p==1-s)&v);diff=scores[j,k,s]-scores[j,k,1-s];ww=(y[j,s]>0).astype('i4')-(y[j,1-s]>0);cash=y[j,s].astype('i8')-y[j,1-s];best=(0,0);th=np.inf
  for t in np.unique(np.quantile(diff,[0,.25,.5,.7,.85,.95,.98,.995,.999])):
   hit=diff>max(t,0);w=int(ww[hit].sum());c=int(cash[hit].sum());
   if hit.sum()>=20 and w>=0 and c>=0 and (w,c)>best:best=(w,c);th=max(t,0.)
  out.append(th)
 return out

def correct(p,sc,k,th):
 o=p.copy();d=sc[:,k,0]-sc[:,k,1];o[(p==1)&(d>th[0])]=0;o[(p==0)&(-d>th[1])]=1;return o

def waitfit(m,mode,k,r,z,p):
 # train on prior month's out-of-month generated stage predictions and subsequently completed outcomes, never current labels
 if m<3:return None
 h=np.load(T/f'gate{m-1}_{mode}_{k}.npz');x=h['x'];y=h['y'];mu=x.mean(0);sd=np.maximum(x.std(0),.03);B=basis(x,mu,sd);W=fit(B,y,500);np.savez_compressed(O/f'wait{m}_{mode}_{k}.npz',mu=mu,sd=sd,W=W);n=len(r);out=np.zeros((n,2),'f4');i=np.flatnonzero(p>=0);out[i]=basis(raw(r,z,i),mu,sd)@W;return out

def gatetrain(r,z,p,sc,m,mode,k):
 i=np.flatnonzero((p>=0)&(z[0]['valid']>0)&(z[k]['valid']>0)&(z[k]['eligible']>0)&(r['dt']<r['dt'][-1]-36000));side=np.argmax(sc[k][i,0,:],1);y0=np.where(p[i]==0,z[0]['b'][i],z[0]['s'][i]);yk=np.where(side==0,z[k]['b'][i],z[k]['s'][i]);y=np.column_stack([(yk>0).astype('f4')-(y0>0),np.clip((yk-y0)/100,-8,8)]).astype('f4');np.savez(T/f'gate{m}_{mode}_{k}.npz',x=raw(r,z[0],i),y=y)

def run(m):
 a=load(m);r,p,z,q,d,el=a;n=len(r);start=time.time();sc=[];preds=None
 if m>=2:
  for k in range(3):sc.append(predict(r,z[k],train(m,k)))
  np.savez(T/f'scores{m}.npz',**{f's{k}':v for k,v in enumerate(sc)})
 if m>=3:prev=load(m-1);pr,pp,pz,*_=prev;ps=np.load(T/f'scores{m-1}.npz');ps=[ps[f's{k}'] for k in range(3)]
 rows=[];cal=[];pri=np.ones((3,n),'f4');save={'f':r['f'],'d':d};qa=[]
 for mode in (0,1):
  parent=p[:,mode];base=offers1(parent,parent,0);o,st=route(a,base,pri);assert np.array_equal(o,parent);out={'parent':(o,st)}
  for col,name in [(0,'R121_proxy'),(1,'R122_innovation'),(2,'R123_contrastive'),(3,'R123_dualbook')]:
   th=corr_cal(pz[0],pp[:,mode],ps[0],col) if m>=3 else [np.inf]*2;c=correct(parent,sc[0],col,th) if m>=2 else parent.copy();out[name]=route(a,offers1(parent,c,0),pri);cal.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]));
  if m>=2:
   c=parent.copy();i=c>=0;c[i]=np.argmax(sc[0][i,0,:],1);out['R121_unrestricted']=route(a,offers1(parent,c,0),pri)
  else:out['R121_unrestricted']=out['parent']
  for k in (1,2):
   th=corr_cal(pz[k],pp[:,mode],ps[k],0) if m>=3 else [np.inf]*2;c=correct(parent,sc[k],0,th) if m>=2 else parent.copy();out[f'R124_delay{k}_same']=route(a,offers1(parent,parent,k),pri);out[f'R124_delay{k}_correct']=route(a,offers1(parent,c,k),pri)
   # unrestricted stage direction at identical delayed entry positions, same scheduler (direction-independent)
   sel=parent.copy();i=sel>=0
   if m>=2:sel[i]=np.argmax(sc[k][i,0,:],1)
   out[f'R124_delay{k}_independent']=route(a,offers1(parent,sel,k),pri)
   g=waitfit(m,mode,k,r,z[0],parent);gate=np.full(n,-np.inf,'f4') if g is None else g[:,0]+.25*g[:,1];np.save(T/f'waitscore{m}_{mode}_{k}.npy',gate)
   # prior generated gate scores and independent later direction; calibrate full rescheduled paths
   best=None;bt=np.inf
   if m>=4:
    pg=np.load(T/f'waitscore{m-1}_{mode}_{k}.npy');p0=pp[:,mode];pi=np.ones((3,len(p0)),'f4');pbase=metrics(prev,*route(prev,offers1(p0,p0,0),pi),p0,'base',m-1,mode);pc=p0.copy();ix=pc>=0;pc[ix]=np.argmax(ps[k][ix,0,:],1)
    for t in np.unique(np.quantile(pg[ix],[.5,.75,.9,.97,.99,.999])):
     f=offers1(p0,p0,0);wait=ix&(pg>max(0,t));f[0,wait]=-1;f[k,wait]=pc[wait];rec=metrics(prev,*route(prev,f,pi),p0,'cal',m-1,mode)
     if rec['trades']>=pbase['trades'] and rec['wins']*pbase['trades']>=pbase['wins']*rec['trades'] and rec['net_cents']>=pbase['net_cents'] and (best is None or (rec['net_cents'],rec['wins'])>best):best=(rec['net_cents'],rec['wins']);bt=max(t,0.)
   f=base.copy();wait=(parent>=0)&(gate>bt);f[0,wait]=-1;f[k,wait]=sel[wait];out[f'R124_selective{k}']=route(a,f,pri);cal.append(dict(month=m,schedule=mode,model=f'R124_selective{k}',buy=bt,sell=bt,wait=int(wait.sum())))
   if m>=2:gatetrain(r,z,parent,sc,m,mode,k)
  # Full population stage0 and stage1 opportunities; prior generated scores calibrate quality or volume. Parent offer remains priority at its original decision.
  for name,objective in [('R125_quality','quality'),('R125_volume','volume')]:
   bt=np.inf;best=None
   def make(pa,ss,t):
    f=np.full((3,len(pa)),-1,'i1');pr=np.zeros_like(f,dtype='f4');f[0]=pa;pr[0,pa>=0]=1e6
    for k in (0,1):
     val=ss[k][:,4,:];s=val.argmax(1).astype('i1');v=val.max(1);i=(pa<0)&(v>t);f[k,i]=s[i];pr[k,i]=v[i]
    return f,pr
   if m>=3:
    p0=pp[:,mode];pi=np.ones((3,len(p0)),'f4');pbase=metrics(prev,*route(prev,offers1(p0,p0,0),pi),p0,'base',m-1,mode);vals=np.concatenate([ps[k][p0<0,4,:].max(1) for k in (0,1)]);
    for t in np.quantile(vals,[.8,.9,.95,.98,.99,.997,.999]):
     rec=metrics(prev,*route(prev,*make(p0,ps,t)),p0,'cal',m-1,mode)
     if objective=='quality' and (rec['trades']<pbase['trades'] or rec['wins']*pbase['trades']<pbase['wins']*rec['trades'] or rec['net_cents']<pbase['net_cents']):continue
     key=(rec['net_cents'],rec['wins']) if objective=='quality' else (-abs(rec['trades']-pbase['trades']*1.04),rec['net_cents'])
     if best is None or key>best:best=key;bt=float(t)
   out[name]=route(a,*make(parent,sc,bt)) if m>=2 else out['parent'];cal.append(dict(month=m,schedule=mode,model=name,buy=bt,sell=bt))
  for name,(o,st) in out.items():
   rec=metrics(a,o,st,parent,name,m,mode);rows.append(rec);i=np.flatnonzero(o>=0);save[f'{mode}_{name}_i']=i.astype('i4');save[f'{mode}_{name}_s']=o[i];save[f'{mode}_{name}_k']=st[i];
  print(m,mode,'done',round(time.time()-start,1),flush=True)
 for k in range(3):x,y,pp=sample(r,p,z[k],m,k);np.savez(T/f'train{m}_{k}.npz',x=x,y=y,p=pp)
 pd.DataFrame(rows).to_csv(O/f'monthly_{m}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'calibration_{m}.csv',index=False);np.savez_compressed(O/f'decisions{m}.npz',**save);(O/f'done{m}').write_text(str(n));print('complete',m,round(time.time()-start,1),flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
