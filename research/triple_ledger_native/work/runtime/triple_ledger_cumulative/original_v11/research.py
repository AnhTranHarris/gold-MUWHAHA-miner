"""V11: ordered trajectories, convolution pools, transition grammar, exemplar retrieval,
prequential disagreement correction, independent matured selected-action and perfect memories.
No future-path labels in static inference. January fallback. Full corpus evaluation.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='2'
import sys,ctypes as C,hashlib,zipfile,io,time
from pathlib import Path
import numpy as np,pandas as pd
from scipy.linalg import solve
from scipy.special import expit
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl11');V10=O.parent/'AOVL30_v10';sys.path.insert(0,str(V10))
import importlib.util
spec=importlib.util.spec_from_file_location('v10research',V10/'research.py');v10=importlib.util.module_from_spec(spec);spec.loader.exec_module(v10)
R=v10.R;U=v10.U;P=Path('/tmp/aovl7');V10T=Path('/tmp/aovl10');V8T=Path('/tmp/aovl8');RAW=Path('/tmp/aovl2/raw');ARC=O.parent/'AOVL30_v10_competitive_entry_research.zip'
L=C.CDLL(str(T/'router.so'));ad=L.admission;ad.restype=C.c_int;ad.argtypes=[C.c_int]+[C.c_void_p]*4+[C.c_double,C.c_void_p];ada=L.adaptive;ada.restype=C.c_int;ada.argtypes=[C.c_int]+[C.c_void_p]*10+[C.c_double,C.c_double,C.c_int,C.c_void_p]
def ptr(x):return C.c_void_p(x.ctypes.data)
def route(a,side,score,th):
 arr=[np.ascontiguousarray(x) for x in (a['dt'],a['t'],side,score)];out=np.empty(len(a),'i1');n=ad(len(a),*(ptr(x) for x in arr),float(th),ptr(out));assert n==int((out>=0).sum());return out

def adaptive(a,side,parent,score,win,cash,adv,codes,th,fl,matched):
 arr=[np.ascontiguousarray(x) for x in (a['dt'],a['t'],side,parent,score,win,cash,adv,codes,a['y'],a['valid'])];out=np.empty(len(a),'i1');n=ada(len(a),*(ptr(x) for x in arr),float(th),float(fl),int(matched),ptr(out));assert n==int((out>=0).sum());return out
# adaptive has eleven pointer arguments, including validity.
ada.argtypes=[C.c_int]+[C.c_void_p]*11+[C.c_double,C.c_double,C.c_int,C.c_void_p]

def read(z,nm):return v10.unpack(z,nm)
def parent_info(arc,m,mode):
 with np.load(io.BytesIO(arc.read(f'AOVL30_v10/expanded_decisions_{mode}_{m}.npz')),allow_pickle=False) as z:parent=read(z,'R40_coverage')
 with np.load(io.BytesIO(arc.read(f'AOVL30_v10/decisions_{mode}_{m}.npz')),allow_pickle=False) as z:control=read(z,'parent')
 with np.load(io.BytesIO(arc.read(f'AOVL30_v10/corrected_decisions_{mode}_{m}.npz')),allow_pickle=False) as z:r44=read(z,'R44_joint')
 return parent,control,r44

def basis(x):
 # Fixed, bounded basis: ordered signed increments, deterministic conv pools, Hellinger transition features.
 return np.column_stack([np.ones(len(x),'f4'),np.tanh(3*x[:,:192]),np.tanh(2*x[:,192:320]),np.sqrt(np.maximum(x[:,320:],0))*2]).astype('f4')
def traj(x):
 z=x[:,:192].reshape(-1,8,8,3);return np.column_stack([z[:,:,:,:2].reshape(-1,128)*3,z[:,:,:,2].mean(2)*.7]).astype('f4')
def targets(y):return np.column_stack([y>0,np.arcsinh(y/100.),y>20]).astype('f4')
class RidgeBook:
 def __init__(self,d):self.g=np.zeros((d,d));self.h=np.zeros((d,6));self.ag=np.zeros((2,d,d));self.ah=np.zeros((2,d,3));self.vg=np.zeros((d,d));self.vh=np.zeros((d,2));self.nn=0;self.na=np.zeros(2,'i8');self.nv=0
 def add(self,z,y,actualz,actualy,s):
  t=targets(y);self.g+=z.T@z;self.h+=z.T@t;self.nn+=len(z)
  for j in range(2):
   k=s==j;x=actualz[k];v=actualy[k,j];self.ag[j]+=x.T@x;self.ah[j]+=x.T@np.column_stack([v>0,np.arcsinh(v/100.),v>20]);self.na[j]+=len(x)
  k=(actualy.max(1)>0)&(actualy[:,0]!=actualy[:,1]);x=actualz[k];v=actualy[k].argmax(1);self.vg+=x.T@x;self.vh+=x.T@np.column_stack([v==0,v==1]);self.nv+=len(x)
 def fit(self):
  def f(g,h):r=np.eye(len(g))*120.;r[0,0]=1.;return solve(g+r,h,assume_a='pos').astype('f4')
  return f(self.g,self.h),np.stack([f(self.ag[j],self.ah[j]) for j in range(2)]),f(self.vg,self.vh)
 def predict(self,z,w):
  n,a,v=w;return z@n,np.column_stack([z@a[0],z@a[1]])[:,[0,3,1,4,2,5]],z@v
class Grammar:
 # Dirichlet-smoothed class conditional transition distributions; probabilities from normalized counts.
 def __init__(self):self.n=np.zeros((5,2));self.c=np.zeros((5,2,50))
 def upd(self,g,y,k):
  for v in (0,1):self.n[k,v]+=(y==v).sum();self.c[k,v]+=g[y==v].sum(0,dtype='f8')
 def add(self,g,y,a,ay,s):
  for j in (0,1):self.upd(g,(y[:,j]>0).astype('i1'),j);k=s==j;self.upd(a[k],(ay[k,j]>0).astype('i1'),2+j)
  k=(ay.max(1)>0)&(ay[:,0]!=ay[:,1]);self.upd(a[k],ay[k].argmax(1),4)
 def coef(self):
  f=(self.c+2)/(self.c+2).reshape(5,2,2,25).sum(3).repeat(25,axis=2);w=np.log(f[:,1]/f[:,0])*6;prior=np.log((self.n[:,1]+20)/(self.n[:,0]+20));return w.astype('f4'),prior.astype('f4')
 def pred(self,g,w,p):return expit(g@w.T+p).astype('f4')
class Analog:
 # Exact RBF distance on a compact, sampled historical trajectory library. No synthetic centroids.
 def __init__(self):self.native=[];self.actual=[]
 def add(self,x,y,a,ay,s,rng):
  i=rng.choice(len(x),min(96,len(x)),False);j=rng.choice(len(a),min(128,len(a)),False);self.native.append((x[i].copy(),y[i].copy()));self.actual.append((a[j].copy(),ay[j].copy(),s[j].copy()))
 def fit(self):
  nx,ny=map(np.concatenate,zip(*self.native[-4:]));ax,ay,side=map(np.concatenate,zip(*self.actual[-4:]));x=np.concatenate([nx,ax]).astype('f4');n=len(nx);k=len(x);y=np.zeros((k,18),'f4');
  # native both-side labels; actual selected-side labels; perfect-only direction votes; separate normalizers.
  y[:n,:6]=targets(ny);y[:n,14]=1
  for j in (0,1):
   ix=n+np.flatnonzero(side==j);v=ay[side==j,j];y[ix,6+3*j:9+3*j]=np.column_stack([v>0,np.arcsinh(v/100.),v>20]);y[ix,15+j]=1
  g=(ay.max(1)>0)&(ay[:,0]!=ay[:,1]);ix=n+np.flatnonzero(g);y[ix,12]=(ay[g].argmax(1)==0);y[ix,13]=(ay[g].argmax(1)==1);y[ix,17]=1
  d=(x*x).sum(1);dist=np.maximum(0,d[:,None]+d[None,:]-2*x@x.T);temp=max(.025,float(np.median(dist))*.18);return x,y,d.astype('f4'),temp
 def pred(self,q,fit):
  x,y,d,temp=fit;out=np.empty((len(q),14),'f4')
  for l in range(0,len(q),2048):
   p=q[l:l+2048];dist=np.maximum(0,(p*p).sum(1)[:,None]+d[None,:]-2*p@x.T);w=np.exp(-np.minimum(80,(dist-dist.min(1)[:,None])/temp)).astype('f4');v=w@y
   for cols,norm in [(slice(0,6),14),(slice(6,9),15),(slice(9,12),16),(slice(12,14),17)]:v[:,cols]/=np.maximum(v[:,norm,None],1e-12)
   out[l:l+len(p)]=v[:,:14]
  return out[:,:6],out[:,6:12][:,[0,3,1,4,2,5]],out[:,12:14]

def bundle(n,a,v):
 # separate native, actual selected-action and perfect-positive contributions.
 n=n.copy();a=a.copy();v=v.copy();n[:,0:2]=np.clip(n[:,0:2],0,1);n[:,4:6]=np.clip(n[:,4:6],0,1);a[:,0:2]=np.clip(a[:,0:2],0,1);a[:,4:6]=np.clip(a[:,4:6],0,1);v=np.clip(v,0,1)
 d=.50*(n[:,1]-n[:,0])+.22*np.tanh(n[:,3]-n[:,2])+.16*(a[:,1]-a[:,0])+.07*np.tanh(a[:,3]-a[:,2])+.05*(v[:,1]-v[:,0]);return n,a,v,d.astype('f4')

def switch_score(d,s):return d*(1-2*s)
def threshold(prev,p,kind=0):
 a,parent,s=prev;res=np.full(2,np.inf)
 for j in (0,1):
  ix=np.flatnonzero((parent==j)&(a['valid']>0)&(a['t']+32000<a['dt'][-1]));u=p[ix];v=a['y'][ix,j];w=a['y'][ix,1-j];dw=(w>0).astype('i4')-(v>0);dc=w-v;best=(0,0)
  if not len(ix):continue
  for th in np.unique(np.r_[0,np.quantile(u,[.25,.4,.5,.6,.7,.8,.9,.95,.98]),np.inf]):
   if th<0:continue
   k=u>th;win=int(dw[k].sum());cash=int(dc[k].sum(dtype='i8'));tup=(win,cash) if kind==0 else (cash,win)
   if win>=0 and cash>=0 and tup>best:res[j]=th;best=tup
 return res

def flip(s,p,t):return np.where(p>t[s],1-s,s).astype('i1')
def calib(a,s,sc,target):
 lo=float(sc.min())-.1;hi=float(sc.max())+.1;best=(10**9,hi)
 for _ in range(15):
  th=(lo+hi)/2;o=route(a,s,sc,th);n=int((o>=0).sum());err=abs(n-target)
  if err<best[0]:best=(err,th)
  if n>target:lo=th
  else:hi=th
 return best[1]

def basepack(a,b,base,z,arc,mode,m):
 with np.load(io.BytesIO(arc.read(f'AOVL30_v10/coeff_{mode}_{m}.npz')),allow_pickle=False) as f:coef=f['native'],f['actual'],f['perfect']
 # only required v10 cash score, mathematically exact equivalent to scores()[1].
 w,wa,wv=coef;n=len(a);p=(z@w[:,:16]).reshape(n,2,8);p[:,:,:3]=np.minimum.accumulate(np.clip(p[:,:,:3],0,1),axis=2);p[:,:,3:5]=np.clip(p[:,:,3:5],0,1);p[:,:,5]=np.clip(p[:,:,5],0,1);p[:,:,7]=np.clip(p[:,:,7],0,1);pr=p[:,:,0];cash=.30*pr+.20*p[:,:,1]+.16*p[:,:,2]+.16*p[:,:,3]+.12*np.tanh(p[:,:,6])+.06*p[:,:,7];sc=.68*a['p'][:,1:3]+.32*cash;cov=np.fromfile(V10T/f'm{m}.coverage','f4');sc*=.8+.2*cov[:,None];return sc.astype('f4'),cov

def metafeat(a,b,s,ds,ng,ag,vg,an,aa,av,gg):
 # Only pre-execution features. Meta head receives separate opinions and their interactions, not future outcomes.
 d=np.column_stack([ds,b['score'],b['actual'],b['virt'],a['p'],ng[:,:2],ag[:,:2],vg,an[:,:2],aa[:,:2],av,gg]).astype('f4');d=np.tanh(d);return np.column_stack([np.ones(len(s),'f4'),d,d*d,d[:,:4]*d[:,[4]]]).astype('f4')
class Meta:
 def __init__(self):self.G=None;self.H=None;self.N=np.zeros(2,'i8')
 def add(self,z,a,s,parent,ds,rng):
  if self.G is None:self.G=np.zeros((2,z.shape[1],z.shape[1]));self.H=np.zeros((2,z.shape[1],2))
  for j in (0,1):
   # Focus on cases with at least one disagreeing specialist; keep historical selected-side failures and successes.
   k=(parent==j)&(a['valid']>0)&(a['t']+32000<a['dt'][-1])&np.any(ds*(1-2*j)>0,axis=1);i=np.flatnonzero(k);i=rng.choice(i,min(len(i),8000),False);x=z[i];u=a['y'][i,j];v=a['y'][i,1-j];self.G[j]+=x.T@x;self.H[j]+=x.T@np.column_stack([(v>0).astype(int)-(u>0),np.tanh((v-u)/100.)]);self.N[j]+=len(i)
 def fit(self):
  if self.G is None:return None
  return np.stack([solve(self.G[j]+np.eye(len(self.G[j]))*150,self.H[j],assume_a='pos').astype('f4') for j in (0,1)])
 def predict(self,z,s,w):
  p=np.zeros(len(s),'f4')
  if w is None:return p
  for j in (0,1):
   k=s==j;p[k]=(z[k]@w[j])@np.array([.6,.4],'f4')
  return p

def codes_for(x):
 # Fixed deterministic projection hashes of ordered trajectory segments, 4 independent 8-bit keys.
 rng=np.random.default_rng(4911);w=rng.choice(np.array([-1,1],'f4'),(x.shape[1],32));sign=(x@w>0).reshape(-1,4,8);return (sign*np.array([1,2,4,8,16,32,64,128],'u2')).sum(2,dtype='u2')

def grade(a,o,lab):
 r=v10.grade(a,o,lab);ix=np.flatnonzero((o>=0)&(a['valid']>0));v=a['y'][ix,o[ix]];r['exclusive']=int((np.sum(a['y'][ix]>0,axis=1)==1).sum());r['exclusive_correct']=int(((np.sum(a['y'][ix]>0,axis=1)==1)&(v>0)).sum());r['regret_cents']=int((a['y'][ix].max(1)-v).sum(dtype='i8'));return r

def run(mode):
 rng=np.random.default_rng(11000+mode);book=RidgeBook(371);gram=Grammar();analog=Analog();meta=Meta();prev=None;rec=[];cal=[];qa=[];train=[];paired=[];stress=[];receipt=[]
 with zipfile.ZipFile(ARC) as arc:
  cal40=pd.read_csv(io.BytesIO(arc.read(f'AOVL30_v10/expanded_calibration_{mode}.csv')));oldreceipt=pd.read_csv(io.BytesIO(arc.read('AOVL30_v10/decision_receipt.csv')))
  for m in range(1,10):
   start=time.perf_counter();a,b,base,z10,lab,ct=v10.load(m,mode);n=len(a);parent,control,r44=parent_info(arc,m,mode);del ct
   # R40 selected direction equals base, verify exact saved admission before changing anything.
   assert np.array_equal(base[parent>=0],parent[parent>=0]);sc,cov=basepack(a,b,base,z10,arc,mode,m);del z10
   if m>1:
    th40=float(cal40[(cal40.month==m)&(cal40.model=='R40_coverage')].threshold.iloc[0]);assert np.array_equal(route(a,base,sc,th40),parent),(mode,m,'parent parity')
   x=np.memmap(T/f'm{m}.feat','f4','r').reshape(n,370);z=basis(x);tr=traj(x);g=np.array(x[:,320:]);assert np.isfinite(z).all();cd=codes_for(tr)
   models={};scores={};directions={};arr={'R19_R23':control,'R40':parent,'R44':r44}
   if m==1:
    for nm in ('R45_shape','R45_grammar','R46_analog','R47_disagree','R47_consensus','R48_joint','R48_expanded','R49_adaptive_matched','R49_adaptive_joint'):arr[nm]=parent.copy()
    nn=np.zeros((n,6),'f4');aa=nn.copy();vv=np.zeros((n,2),'f4');nd=ad0=gd=np.zeros(n,'f4');an=nn.copy();aact=aa.copy();av=vv.copy();gg=np.full((n,5),.5,'f4');md=np.zeros(n,'f4');cons=np.zeros(n,'f4');q=nn.copy();newsc=sc.copy();jointside=base;ds=np.zeros((n,3),'f4')
   else:
    w=book.fit();gw,gp=gram.coef();bank=analog.fit();mw=meta.fit();nn,aa,vv,nd=bundle(*book.predict(z,w));an,aact,av,ad0=bundle(*analog.pred(tr,bank));gg=gram.pred(g,gw,gp);gd=(.60*(gg[:,1]-gg[:,0])+.30*(gg[:,3]-gg[:,2])+.10*(2*gg[:,4]-1)).astype('f4');ds=np.column_stack([nd,gd,ad0]).astype('f4');mz=metafeat(a,b,base,ds,nn,aa,vv,an,aact,av,gg);md=meta.predict(mz,base,mw);cons=(.45*nd+.15*gd+.40*ad0).astype('f4');q=.65*nn+.35*an
    np.savez_compressed(O/f'model_{mode}_{m}.npz',native=w[0],actual=w[1],perfect=w[2],grammar_w=gw,grammar_prior=gp,analog_x=bank[0],analog_y=bank[1],analog_norm=bank[2],analog_temp=bank[3],meta=np.zeros((0,)) if mw is None else mw)
    pp,prevscores,prevsc,prevside,prevwin,prevcash,prevcode,prevadv=prev
    for nm,p in [('R45_shape',switch_score(nd,base)),('R45_grammar',switch_score(gd,base)),('R46_analog',switch_score(ad0,base)),('R47_disagree',md),('R47_consensus',switch_score(cons,base))]:
     th=threshold(pp,prevscores[nm]) if m>2 else np.full(2,np.inf);s=flip(base,p,th);arr[nm]=np.where(parent>=0,s,-1).astype('i1');scores[nm]=p;directions[nm]=s;cal.append(dict(schedule=mode,month=m,model=nm,buy_flip=th[0],sell_flip=th[1],admission=np.nan))
    # Fusion: retain R40 admission authority; use new distribution and separate correction heads.
    jointside=directions['R47_disagree'];val=.48*np.clip(q[:,:2],0,1)+.32*np.clip(q[:,4:6],0,1)+.20*(.5+.5*np.tanh(q[:,2:4]));newsc=(.92*sc+.08*val*(.8+.2*cov[:,None])).astype('f4');win=np.clip(q[:,:2],0,1).astype('f4');cash=q[:,2:4].astype('f4')
    for nm,mult in [('R48_joint',1.),('R48_expanded',1.025)]:
     th=calib(pp[0],prevside,prevsc,int((pp[1]>=0).sum()*mult));arr[nm]=route(a,jointside,newsc,th);cal.append(dict(schedule=mode,month=m,model=nm,admission=th))
     if m in (2,5,9):
      k=4000;assert np.array_equal(arr[nm][:k],route(a[:k],jointside[:k],newsc[:k],th));qa.append(dict(schedule=mode,month=m,model=nm,comparisons=k))
    # R49 widens historical evidence to intra-month matured own selected trades; coarse trajectory hashes.
    # Fixed threshold from prior prequential consensus, with side-independent maximum to protect rare cells.
    ths=threshold(pp,prevscores['R47_consensus']) if m>2 else np.full(2,np.inf);fl=float(np.min(ths));fl=max(.025,fl) if np.isfinite(fl) else .075
    th=calib(pp[0],prevside,prevsc,int((pp[1]>=0).sum()));
    for nm,matched in [('R49_adaptive_matched',1),('R49_adaptive_joint',0)]:
     arr[nm]=adaptive(a,base,parent,newsc,win,cash,cons,cd,th,fl,matched);cal.append(dict(schedule=mode,month=m,model=nm,buy_flip=fl,sell_flip=fl,admission=th));
     if m in (2,5,9):
      k=4000;mut=a[:k].copy();mut['y'][mut['t']+32000>mut['dt'][-1]]=999999;mut['valid'][mut['t']+32000>mut['dt'][-1]]=1;assert np.array_equal(arr[nm][:k],adaptive(mut,base[:k],parent[:k],newsc[:k],win[:k],cash[:k],cons[:k],cd[:k],th,fl,matched));qa.append(dict(schedule=mode,month=m,model=nm,comparisons=k))
   # Full grade on unchanged oracle, all unknown rows counted separately.
   for nm,o in arr.items():
    r=grade(a,o,lab);r.update(schedule=mode,month=m,model=nm,new=int(((o>=0)&(parent<0)).sum()),removed=int(((o<0)&(parent>=0)).sum()));rec.append(r);ix=np.flatnonzero((o>=0)&(parent>=0)&(a['valid']>0));v=a['y'][ix,o[ix]];p=a['y'][ix,parent[ix]];paired.append(dict(schedule=mode,month=m,model=nm,matched=len(ix),switched=int((o[ix]!=parent[ix]).sum()),rescued=int(((v>0)&(p<=0)).sum()),damaged=int(((v<=0)&(p>0)).sum()),delta_cents=int((v-p).sum(dtype='i8'))));receipt.append(dict(schedule=mode,month=m,model=nm,n=n,sha256=hashlib.sha256(o.tobytes()).hexdigest()))
    ix=np.flatnonzero(o>=0);s=o[ix];ok=a['valid'][ix]>0;v=a['y'][ix,s];d=np.memmap(V8T/f'm{m}.stress','i4','r').reshape(n,3,3)
    for k,delay in enumerate((100,250,500)):
     known=d[ix,k,0]>0;w=d[ix,k,1+s];stress.append(dict(schedule=mode,month=m,model=nm,scenario=f'delay_{delay}ms',trades=len(ix),strict=int(known.sum()),wins=int((known&(w>0)).sum()),net_cents=int(w[known].sum(dtype='i8'))))
    for cost in (10,20):stress.append(dict(schedule=mode,month=m,model=nm,scenario=f'extra_{cost}c',trades=len(ix),strict=int(ok.sum()),wins=int((ok&(v>cost)).sum()),net_cents=int((v[ok]-cost).sum(dtype='i8'))))
   out={};
   for nm,o in arr.items():out[nm+'_chosen']=np.packbits(o>=0);out[nm+'_sell']=np.packbits(o==1)
   np.savez_compressed(O/f'decisions_{mode}_{m}.npz',n=n,**out)
   # Store original prequential predictions for next-month authority calibration; no refitted historical scores.
   prevscores={'R45_shape':switch_score(nd,base),'R45_grammar':switch_score(gd,base),'R46_analog':switch_score(ad0,base),'R47_disagree':md,'R47_consensus':switch_score(cons,base)};prev=((a,parent,base),prevscores,newsc,jointside,q[:,:2].copy(),q[:,2:4].copy(),cd,cons)
   elig=(a['valid']>0)&(a['t']+32000<a['dt'][-1]);i=np.flatnonzero(elig);i=np.sort(rng.choice(i,min(14000,len(i)),False));j=np.flatnonzero(elig&(parent>=0));j=np.sort(rng.choice(j,min(12000,len(j)),False));y=a['y'];book.add(z[i],y[i],z[j],y[j],parent[j]);gram.add(g[i],y[i],g[j],y[j],parent[j]);analog.add(tr[i],y[i],tr[j],y[j],parent[j],rng)
   if m>1:meta.add(mz,a,base,parent,ds,rng)
   train.append(dict(schedule=mode,month=m,native_rows=len(i),actual_rows=len(j),perfect_rows=int(((y[j].max(1)>0)&(y[j,0]!=y[j,1])).sum()),meta_buy=int(meta.N[0]),meta_sell=int(meta.N[1]),seconds=time.perf_counter()-start));
   for fn,rs in [('monthly',rec),('calibration',cal),('qa',qa),('training',train),('paired',paired),('stress',stress),('receipt',receipt)]:pd.DataFrame(rs).to_csv(O/f'{fn}_{mode}.csv',index=False)
   print('finished',mode,m,n,'seconds',round(time.perf_counter()-start,2),flush=True)
   del z,tr,g,x
if __name__=='__main__':run(int(sys.argv[1]))
