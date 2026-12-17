"""R69-R74: independent transition clocks. All new candidate outcomes are labels only.
Parent accepted decisions are treated as causal offers; no re-admission of their rejected offers.
Models fit strictly on preceding months, initial two months use parent only (no past prequential calibration).
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='2'
from pathlib import Path
import ctypes as C, time, hashlib, json
import numpy as np,pandas as pd
from scipy.linalg import solve
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl13');P=T/'sealed/AOVL30_v12'
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')],align=True)
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);assert D.itemsize==48
L=C.CDLL(str(T/'router.so'));R=L.route;R.restype=C.c_int;R.argtypes=[C.c_int]+[C.c_void_p]*11+[C.c_int,C.c_int,C.c_void_p]
rng=np.random.default_rng(69072)
def load(m):
 a=np.fromfile(T/f'm{m}.rows',D);x=np.memmap(T/f'm{m}.feat','f4','r').reshape(-1,52);assert len(a)==len(x);assert np.all(np.diff(a['f'])>=0);parent=[]
 for mode in (0,1):
  fn=f'path_decisions_0_{m}.npz' if mode==0 else f'decisions_1_{m}.npz';key='R64_exclusive' if mode==0 else 'R61_competing';o=np.full(len(a),-1,'i1')
  with np.load(P/fn) as z:
   for pop,s in enumerate(('native','event')):
    idx=np.flatnonzero(a['pop']==pop);n=len(idx);p=np.where(np.unpackbits(z[key+'_'+s+'_chosen'])[:n],np.unpackbits(z[key+'_'+s+'_sell'])[:n],-1).astype('i1');assert np.array_equal(a['idx'][idx],np.arange(n));o[idx]=p
  parent.append(o)
 return a,x,parent

def form(mask,s):
 z=(mask>>(3*s))&7;return np.where(z&1,0,np.where(z&2,1,np.where(z&4,2,3)))
def basis(x,mask,s):
 # independent BUY acquisition geometry and SELL sale geometry, separate nonlinear bases.
 z=np.array(x,dtype='f4',copy=True);f=form(mask,s);r=np.eye(4,dtype='f4')[f];
 if s:
  for h in range(4):
   j=h*8;z[:,[j,j+1]]=z[:,[j+1,j]];z[:,[j+2,j+3]]=-z[:,[j+3,j+2]];z[:,[j+6,j+7]]=z[:,[j+7,j+6]]
  for h in range(3):
   j=32+h*4;z[:,[j,j+1]]=-z[:,[j+1,j]]
  z[:,[46,47]]=z[:,[47,46]];z[:,[48,49]]=z[:,[49,48]]
 z=np.tanh(z);h=z[:,[0,8,16,24]];j=z[:,[2,10,18,26]] if not s else z[:,[3,11,19,27]]
 # side-specific interactions: acquisition location / recovery vs distribution location / deterioration.
 extra=np.column_stack([h*j,z[:,48]*h[:,0],z[:,49]*h[:,1],z[:,44]*z[:,45],z[:,32]*z[:,36],z[:,33]*z[:,37],z[:,46]*z[:,48],z[:,47]*z[:,49]])
 return np.ascontiguousarray(np.column_stack([np.ones(len(z),'f4'),z,z[:,[0,1,8,9,16,17,24,25,32,33,36,37,44,45,46,47,48,49]]**2,r,extra]),dtype='f4')
def fit(x,y,reg=120):
 G=(x.T@x).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1;return solve(G,x.T@y,assume_a='pos').astype('f4')
def sample(i,n):return rng.choice(i,min(n,len(i)),False) if len(i)>n else i

def targets(a,s):
 y=a['y'][:,s];v=a['valid']>0;opp=a['y'][:,1-s];return np.column_stack([y>0,y>20,np.arcsinh(y/100.),(y>0).astype('f4')-(opp>0),np.tanh((y.astype('f4')-opp)/100.)]).astype('f4')

def neighbor(a,s):
 # Offline relative entry quality: compare to preceding and succeeding eligible candidate within 3 sec.
 # This label is never a live feature; requires complete outcomes for both anchors.
 valid=a['valid']>0;idx=np.flatnonzero(valid & (a['pop']==2)&(((a['mask']>>(3*s))&7)>0));v=np.full(len(a),0.,'f4');known=np.zeros(len(a),bool);t=a['dt'][idx];y=a['y'][idx,s].astype('f4');prev=np.r_[False,np.diff(t)<=3000];nxt=np.r_[np.diff(t)<=3000,False];base=np.maximum(np.where(prev,np.roll(y,1),-1e6),np.where(nxt,np.roll(y,-1),-1e6));j=prev|nxt;v[idx[j]]=np.tanh((y[j]-base[j])/100.);known[idx[j]]=True;return v,known

def history(a,x,o):
 end=a['dt'][-1];mature=a['t']+32000<end;h=[]
 for s in (0,1):
  # balanced sampling by formation; independent trigger population, not just inherited entries.
  f=form(a['mask'],s);isnew=a['pop']==2;valid=(a['valid']>0)&mature;ids=np.concatenate([sample(np.flatnonzero(valid&isnew&(f==k)),10000 if k==2 else 5000) for k in range(3)]);ic=sample(np.flatnonzero(isnew&(f!=3)&mature),22000);ia=sample(np.flatnonzero(valid&(o==s)),14000);iv=sample(np.flatnonzero(valid&(o>=0)&(a['y'].max(1)>0)&(a['y'][:,0]!=a['y'][:,1])),14000);nv,nk=neighbor(a,s);inn=sample(np.flatnonzero(nk&mature),12000)
  h.append(dict(z=basis(x[ids],a['mask'][ids],s),y=targets(a[ids],s),f=f[ids],covz=basis(x[ic],a['mask'][ic],s),covy=(a['valid'][ic]>0).astype('f4'),az=basis(x[ia],a['mask'][ia],s),ay=targets(a[ia],s)[:,:3],vz=basis(x[iv],a['mask'][iv],s),vy=(a['y'][iv].argmax(1)==s).astype('f4'),nz=basis(x[inn],a['mask'][inn],s),ny=nv[inn]))
 return h

def predict(a,x,hist):
 n=len(a);out=np.empty((n,2,8),'f4');coeff={};
 for s in (0,1):
  h=[k[s] for k in hist[-4:]];cat=lambda k:np.concatenate([i[k] for i in h]);z=basis(x,a['mask'],s);X=cat('z');Y=cat('y');f=cat('f');W=fit(X,Y);p=z@W;local=p.copy();ls=[];ff=form(a['mask'],s)
  for k in range(3):
   j=f==k;wk=fit(X[j],Y[j],220) if j.sum()>100 else W;ls.append(wk);i=ff==k;local[i]=.45*p[i]+.55*(z[i]@wk)
  wc=fit(cat('covz'),cat('covy'));wa=fit(cat('az'),cat('ay'),220);wv=fit(cat('vz'),cat('vy'),220);wn=fit(cat('nz'),cat('ny'),220) if len(cat('nz'))>100 else np.zeros(z.shape[1],'f4');ac=z@wa;virt=np.clip(z@wv,0,1);nei=z@wn;cov=np.clip(z@wc,0,1)
  def quality(t):return .58*np.clip(t[:,0],0,1)+.20*np.clip(t[:,1],0,1)+.22*(.5+.5*np.tanh(t[:,2]))
  base=quality(p)*(.65+.35*cov);loc=quality(local)*(.65+.35*cov);dual=(.82*quality(local)+.14*quality(ac)+.04*virt)*(.65+.35*cov);comp=(.90*quality(local)+.10*(.5+.5*np.tanh(nei)))*(.65+.35*cov)
  out[:,s,:]=np.column_stack([base,loc,dual,comp,np.clip(local[:,0],0,1),local[:,2],cov,nei]);coeff.update({f'{s}_{k}':v for k,v in dict(global_w=W,local=np.stack(ls),coverage=wc,actual=wa,virtual=wv,neighbor=wn).items()});del z,X,Y
 return out,coeff

def route(a,p,score,win,cash,th,allow,adapt):
 mask=np.where(a['pop']==2,a['mask'],0).astype('i4');o=np.empty(len(a),'i1');args=[a['dt'],a['t'],a['f'],p,mask,score,win,cash,a['valid'],a['y']];args=[np.ascontiguousarray(k) for k in args];th=np.asarray(th,'f8');r=R(len(a),*[k.ctypes.data for k in args],th.ctypes.data,int(allow),int(adapt),o.ctypes.data);assert r==int((o>=0).sum());return o

def stats(a,o):
 j=np.flatnonzero(o>=0);s=o[j];v=a['valid'][j]>0;y=a['y'][j,s];Y=y[v];out=dict(trades=len(j),strict=int(v.sum()),unknown=int((~v).sum()),wins=int((Y>0).sum()),losses=int((Y<0).sum()),breakeven=int((Y==0).sum()),net_cents=int(Y.sum(dtype='i8')),gross_profit_cents=int(Y[Y>0].sum(dtype='i8')),gross_loss_cents=int(Y[Y<0].sum(dtype='i8')),wins20=int((Y>20).sum()),net20=int((Y-20).sum(dtype='i8')),regret_cents=int((a['y'][j][v].max(1)-Y).sum(dtype='i8')),exclusive=int(((a['y'][j][v]>0).sum(1)==1).sum()),exclusive_correct=int((((a['y'][j][v]>0).sum(1)==1)&(Y>0)).sum()),new_trades=int((a['pop'][j]==2).sum()),new_wins=int(((a['pop'][j]==2)&v&(y>0)).sum()),new_net_cents=int(y[(a['pop'][j]==2)&v].sum(dtype='i8')))
 for k,n in enumerate(('buy','sell')):
  b=s==k;out[n+'_trades']=int(b.sum());out[n+'_wins']=int((b&v&(y>0)).sum());out[n+'_net_cents']=int(y[b&v].sum(dtype='i8'))
 return out
CONFIG=[('R69_buy',0,1,0,'quality'),('R70_sell',0,2,0,'quality'),('R71_local',1,3,0,'quality'),('R72_dual',2,3,0,'quality'),('R73_neighbor',3,3,0,'quality'),('R74_online',2,3,1,'quality'),('R75_volume',2,3,0,'volume'),('R76_cash',2,3,0,'cash')]
def faststats(a,o):
 j=np.flatnonzero(o>=0);v=a["valid"][j]>0;y=a["y"][j,o[j]][v];return dict(trades=len(j),wins=int((y>0).sum()),net_cents=int(y.sum(dtype="i8")))

def getth(a,p,pr,cfg):
 name,k,allow,adapt,objective=cfg;score=pr[:,:,k];win=pr[:,:,4];cash=pr[:,:,5];b=faststats(a,p);best=None;bestth=(np.inf,np.inf)
 # Quantile pairs preserve independent BUY and SELL thresholds; asymmetry examined instead of common cut.
 quant=[.45,.65,.80,.90,.95,.98,.995,1.01];vals=[]
 for s in (0,1):
  i=(a['pop']==2)&(((a['mask']>>(3*s))&7)>0);v=score[i,s];vals.append([float(np.quantile(v,q)) if q<=1 and len(v) else np.inf for q in quant])
 pairs=[(q,q) for q in range(8)]+[(i,j) for i,j in ((3,4),(4,3),(4,5),(5,4),(2,4),(4,2),(5,6),(6,5))];
 if allow==1:pairs=[(i,7) for i in range(8)]
 if allow==2:pairs=[(7,i) for i in range(8)]
 for i,j in pairs:
  th=(vals[0][i],vals[1][j]);o=route(a,p,score,win,cash,th,allow,adapt);g=faststats(a,o);acc=g['wins']/max(1,g['trades']);ba=b['wins']/b['trades'];
  if objective=='quality':
   if g['trades']<b['trades'] or acc+1e-12<ba or g['net_cents']<b['net_cents']:continue
   value=(g['wins']-b['wins'],g['net_cents']-b['net_cents'])
  elif objective=='volume':value=(-abs(g['trades']-int(b['trades']*1.12)),g['net_cents'])
  else:value=(g['net_cents'],g['wins'])
  if best is None or value>best:best=value;bestth=th
 return bestth

def run():
 import sys
 start=int(sys.argv[1]) if len(sys.argv)>1 else 1; stop=int(sys.argv[2]) if len(sys.argv)>2 else 9
 hist=[[],[]];prev=[None,None];rows=[];cal=[];qa=[];receipt=[];training=[];forensics=[]
 if start>1:
  for name,records in [("monthly",rows),("calibration",cal),("router_qa",qa),("decision_receipt",receipt),("training",training),("formation_forensics",forensics)]:
   d=pd.read_csv(O/f"{name}.csv");records.extend(d[d.month<start].to_dict("records"))
  for m in range(1,start):
   a,x,parents=load(m)
   for mode in (0,1):
    if m==start-1 and m>1:
     pr,_=predict(a,x,hist[mode]);prev[mode]=(a,parents[mode],pr)
    with np.load(O/f"decisions_{mode}_{m}.npz") as z:o=np.where(np.unpackbits(z["R72_dual_chosen"])[:len(a)],np.unpackbits(z["R72_dual_sell"])[:len(a)],-1).astype("i1")
    hist[mode].append(history(a,x,o));hist[mode]=hist[mode][-4:]
  print("resumed",start,flush=True)
 for m in range(start,stop+1):
  st=time.perf_counter();a,x,parents=load(m);new=a['pop']==2;assert len(np.unique(a['f'][new]))==new.sum();assert not np.intersect1d(a['f'][new],a['f'][~new]).size
  for s in (0,1):
   f=form(a['mask'],s)
   for k in range(3):
    i=new&(f==k);v=i&(a['valid']>0);y=a['y'][v,s];forensics.append(dict(month=m,side=s,formation=k,probes=int(i.sum()),strict=int(v.sum()),wins=int((y>0).sum()),net_cents=int(y.sum(dtype='i8')),exclusive_correct=int(((y>0)&(a['y'][v,1-s]<=0)).sum())))
  for mode in (0,1):
   p=parents[mode];out={'parent':p};zero=np.zeros((len(a),2),'f4');chk=route(a,p,zero,zero,zero,[np.inf]*2,3,0);assert np.array_equal(chk,p),(m,mode,'parent capacity parity')
   if m>1:
    pr,w=predict(a,x,hist[mode]);np.savez_compressed(O/f'heads_{mode}_{m}.npz',**w);assert np.isfinite(pr).all();
   for cfg in CONFIG:
    name,k,allow,adapt,obj=cfg
    if prev[mode] is None:th=(np.inf,np.inf);o=p.copy()
    else:
     th=getth(*prev[mode],cfg);o=route(a,p,pr[:,:,k],pr[:,:,4],pr[:,:,5],th,allow,adapt)
     cut=min(12000,len(a));z=route(a[:cut],p[:cut],pr[:cut,:,k],pr[:cut,:,4],pr[:cut,:,5],th,allow,adapt);assert np.array_equal(z,o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,prefix=cut))
    out[name]=o;cal.append(dict(month=m,schedule=mode,model=name,buy_threshold=th[0],sell_threshold=th[1]));
   # Preserve one own-history stream for subsequent dual-ledger training, not other challenger trades.
   h=history(a,x,out['R72_dual']);hist[mode].append(h);hist[mode]=hist[mode][-4:];training.extend(dict(month=m,schedule=mode,side=s,probes=len(h[s]['z']),actual=len(h[s]['az']),perfect=len(h[s]['vz']),neighbor=len(h[s]['nz'])) for s in (0,1))
   if m>1:prev[mode]=(a,p,pr)
   save={}
   for name,o in out.items():
    g=stats(a,o);g.update(month=m,schedule=mode,model=name,parent_removed=int(((p>=0)&(o<0)).sum()),parent_retained=int(((p>=0)&(o>=0)).sum()));rows.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1);receipt.append(dict(month=m,schedule=mode,model=name,sha256=hashlib.sha256(o.tobytes()).hexdigest()));
   np.savez_compressed(O/f'decisions_{mode}_{m}.npz',n=len(a),**save)
  print(m,len(a),round(time.perf_counter()-st,1),flush=True)
  for name,records in [('monthly',rows),('calibration',cal),('router_qa',qa),('decision_receipt',receipt),('training',training),('formation_forensics',forensics)]:pd.DataFrame(records).to_csv(O/f'{name}.csv',index=False)
 d=pd.DataFrame(rows)
 for name,k in [('all',d),('mar_sep',d[d.month>=3]),('jun_sep',d[d.month>=6])]:
  g=k.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g['known_accuracy']=g.wins/g.strict;g['exclusive_accuracy']=g.exclusive_correct/g.exclusive;g['net_per_trade']=g.net_cents/g.trades/100;g.to_csv(O/f'{name}.csv',index=False)
if __name__=='__main__':run()
