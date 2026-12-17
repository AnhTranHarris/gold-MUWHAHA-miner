"""AOVL30 v12 matched-entry research. All labels retrospective, never inference inputs.
Train independent probe / actual / positive-only virtual models on earlier months;
calibrate switches on earlier out-of-fit predictions only. Jan/Feb calibrated fallback.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='2'
from pathlib import Path
import hashlib,zipfile,io,ctypes as C,time
import numpy as np,pandas as pd
from scipy.linalg import solve
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl12');P=Path('/tmp/aovl7');V=Path('/tmp/aovl11');A=O.parent/'AOVL30_v11_trajectory_opportunity_research.zip'
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);L=C.CDLL(str(T/'router.so'));F=L.adapt;F.restype=C.c_int;F.argtypes=[C.c_int]+[C.c_void_p]*10
rng=np.random.default_rng(5728)
def decode(z,k,n):return np.where(np.unpackbits(z[k+'_chosen'])[:n],np.unpackbits(z[k+'_sell'])[:n],-1).astype('i1')
def getparent(arc,m,mode,n,e):
 file=f'competitive_decisions_{mode}_{m}.npz' if mode==0 else f'event_decisions_{mode}_{m}.npz';k='R55_polarity' if mode==0 else 'R51_quality'
 with np.load(io.BytesIO(arc.read('AOVL30_v11/'+file)),allow_pickle=False) as z:return np.r_[decode(z,k+'_native',n),decode(z,k+'_event',e)]
def load(m,arc):
 a=np.fromfile(P/f'input{m}.bin',R);e=np.fromfile(V/f'e{m}.events',E);n=len(a);N=n+len(e);y=np.concatenate([a['y'],e['y']]);valid=np.r_[a['valid'],e['valid']].astype('i4');g=np.r_[np.zeros(n,'i4'),e['reason']];dt=np.r_[a['dt'],e['dt']];t=np.r_[a['t'],e['t']];f=np.r_[a['f'],e['f']];p=[getparent(arc,m,mode,n,len(e)) for mode in (0,1)];dc=np.concatenate([np.memmap(T/f'm{m}.native','f4','r').reshape(-1,2,80),np.memmap(T/f'm{m}.event','f4','r').reshape(-1,2,80)]);x=np.concatenate([np.memmap(V/f'e{m}.native','f4','r').reshape(-1,60),np.memmap(V/f'e{m}.features','f4','r').reshape(-1,60)]);assert len(dc)==N==len(x);assert np.isfinite(dc).all() and np.isfinite(x).all();return n,y,valid,g,dt,t,f,p,dc,x

def basis(dc,x,g,s):
 # BUY: acquisition-side geometry, bid recovery; SELL: distribution-side geometry, ask deterioration.
 v=dc[:,s,:];w=x.copy();
 if s:
  for h in range(4):
   j=h*12;w[:,[j,j+1]]=w[:,[j+1,j]];w[:,[j+3,j+4]]=-w[:,[j+4,j+3]];w[:,[j+8,j+9]]=w[:,[j+9,j+8]];w[:,[j+2,j+10]]*=-1
  w[:,[51,53,54,58,59]]*=-1;w[:,[53,54]]=w[:,[54,53]]
 k=v[:,:56].reshape(-1,2,4,7);d=k[:,:,:,0];ex=k[:,:,:,2];age=k[:,:,:,4];r=np.eye(4,dtype='f4')[g];
 if s==0:interaction=np.column_stack([d[:,0]*d[:,1],ex[:,0]*d[:,1],(age[:,1]-age[:,0])*d[:,0],w[:,[0,12,24,36]]*w[:,[2,14,26,38]]])
 else:interaction=np.column_stack([d[:,0]*d[:,1],ex[:,1]*d[:,0],(age[:,0]-age[:,1])*d[:,1],w[:,[1,13,25,37]]*w[:,[3,15,27,39]]])
 return np.ascontiguousarray(np.column_stack([np.ones(len(x),'f4'),np.tanh(2*v),np.tanh(2*w),r,interaction]),dtype='f4')

def fit(z,Y,reg=100.):
 a=(z.T@z).astype('f8');a.flat[::len(a)+1]+=reg;a[0,0]-=reg-1;return solve(a,z.T@Y,assume_a='pos').astype('f4')
def targ(y,s):
 v=y[:,s];u=y[:,1-s];return np.column_stack([v>0,np.arcsinh(v/100.),v>20,(v>0).astype('f4')-(u>0),np.tanh((v.astype('f4')-u)/100.)]).astype('f4')
def quality(p):return .65*np.clip(p[:,0],0,1)+.35*(.5+.5*np.tanh(p[:,1]))
def fitpred(z,history,g,s,mode):
 # independent side coefficients and structural local mixture; actual and perfect populations separate.
 h=history[-4:];X=np.concatenate([a['z'][s] for a in h]);Y=np.concatenate([a['y'] for a in h]);G=np.concatenate([a['g'] for a in h]);w=fit(X,targ(Y,s));pr=z@w;local=pr.copy();loc=[]
 for k in range(4):
  i=G==k;wk=fit(X[i],targ(Y[i],s),reg=180.) if i.sum()>500 else w;loc.append(wk);j=g==k;local[j]=.45*pr[j]+.55*(z[j]@wk)
 actualX=[];actualY=[];virtualX=[];virtualY=[]
 for a in h:
  b=a['books'][mode];i=b['s']==s;actualX.append(b['z'][s][i]);actualY.append(b['y'][i,s]);v=(b['y'].max(1)>0)&(b['y'][:,0]!=b['y'][:,1]);virtualX.append(b['z'][s][v]);virtualY.append((b['y'][v].argmax(1)==s).astype('f4'))
 ax=np.concatenate(actualX);ay=np.concatenate(actualY);vx=np.concatenate(virtualX);vy=np.concatenate(virtualY);wa=fit(ax,np.column_stack([ay>0,np.arcsinh(ay/100.),ay>20]).astype('f4'),reg=200.);wv=fit(vx,vy,reg=200.);ap=z@wa;vp=np.clip(z@wv,0,1)
 return pr,local,ap,vp,dict(probe=w,local=np.stack(loc),actual=wa,virtual=wv),[len(X),len(ax),len(vx)]

def adv(p0,p1):return (quality(p1)-quality(p0)).astype('f4')
def scorepack(pred):
 p0,p1=pred[0],pred[1];globald=adv(p0[0],p1[0]);locald=adv(p0[1],p1[1]);# direct paired contrast from separately learned side-specific target
 direct=.55*locald+.45*(.6*(p1[1][:,3]-p0[1][:,3])/2+.4*(p1[1][:,4]-p0[1][:,4])/2)
 dual=.70*locald+.20*adv(p0[2],p1[2])+.10*(p1[3]-p0[3]);return np.column_stack([globald,locald,direct,dual]).astype('f4'),np.column_stack([np.clip(p0[0][:,0],0,1),np.clip(p1[0][:,0],0,1)]).astype('f4')

def stats(y,v,o):
 i=np.flatnonzero(o>=0);k=v[i]>0;s=o[i];a=y[i,s][k];Y=y[i][k];ex=(Y>0).sum(1)==1;d=dict(trades=len(i),strict=int(k.sum()),unknown=int((~k).sum()),wins=int((a>0).sum()),losses=int((a<0).sum()),breakeven=int((a==0).sum()),net_cents=int(a.sum(dtype='i8')),gross_profit_cents=int(a[a>0].sum(dtype='i8')),gross_loss_cents=int(a[a<0].sum(dtype='i8')),regret_cents=int((Y.max(1)-a).sum(dtype='i8')),exclusive=int(ex.sum()),exclusive_correct=int((ex&(a>0)).sum()),wins20=int((a>20).sum()),net20=int((a-20).sum(dtype='i8')))
 for s0,name in enumerate(('buy','sell')):
  j=s==s0;b=j[k];d[name+'_trades']=int(j.sum());d[name+'_wins']=int((a[b]>0).sum());d[name+'_net_cents']=int(a[b].sum(dtype='i8'))
 return d

def calc(prev,allowed,ids,ctx=True):
 # Calibrate each structural context AND proposed parent direction using previous predictions, never current outcomes.
 y,v,g,base,sc=prev;out=np.full((4,2,2),np.inf,'f4');out[:,:,0]=0
 for k in range(4):
  for s in allowed:
   ii=np.flatnonzero((base==s)&(v>0)&(g==k if ctx else True));a=y[ii,s];b=y[ii,1-s];dw=(b>0).astype('i4')-(a>0);dc=b-a;best=(0,0)
   if len(ii)<200:continue
   for j in ids:
    z=sc[ii,j]*(1 if s==0 else -1);pos=z[z>0];
    if len(pos)<30:continue
    for th in np.unique(np.r_[0,np.quantile(pos,[.25,.5,.65,.8,.9,.95,.98])]):
     flip=z>th;wn=int(dw[flip].sum());cash=int(dc[flip].sum(dtype='i8'))
     if flip.sum()>=25 and wn>=0 and cash>=0 and (wn,cash)>best:best=(wn,cash);out[k,s]=j,th
 return out

def apply(base,sc,g,tbl):
 o=base.copy();i=np.flatnonzero(base>=0);s=base[i];j=tbl[g[i],s,0].astype('i4');th=tbl[g[i],s,1];z=sc[i,j];o[i[(z*(1-2*s)>th)]]=1-s[(z*(1-2*s)>th)];return o

def adaptive(base,sc,g,tbl,probs,y,v,dt,t,f,qa):
 i=np.flatnonzero(base>=0);i=i[np.argsort(f[i],kind='stable')];s=base[i];j=tbl[g[i],s,0].astype('i4');th=tbl[g[i],s,1];arr=[np.ascontiguousarray(a) for a in (dt[i],t[i],s,g[i],sc[i,j],probs[i],th,y[i],v[i])];out=np.empty(len(i),'i1');p=lambda a:C.c_void_p(a.ctypes.data);assert F(len(i),*(p(a) for a in arr),p(out))==len(i);k=min(5000,len(i));b=np.empty(k,'i1');assert F(k,*(p(a[:k]) for a in arr),p(b))==k;assert np.array_equal(b,out[:k]);qa.append(k);res=base.copy();res[i]=out;return res

def pack(o,n,tag,z):
 for k,a in [('native',o[:n]),('event',o[n:])]:z[tag+'_'+k+'_chosen']=np.packbits(a>=0);z[tag+'_'+k+'_sell']=np.packbits(a==1)

def main():
 hist=[];prev=[None,None];rows=[];pairs=[];train=[];cal=[];probe=[];qa=[];receipt=[];names=['parent','R57_buy','R58_sell','R59_formation','R60_dual','R61_competing','R62_streaming','raw_independent'];
 with zipfile.ZipFile(A) as arc:
  for m in range(1,10):
   st=time.perf_counter();n,y,v,g,dt,t,f,parents,dc,x=load(m,arc);end=max(dt);Z=[basis(dc,x,g,s) for s in (0,1)];del dc,x
   for mode,base in enumerate(parents):
    arr={name:base.copy() for name in names};tables={};q=[]
    if hist:
     predictions=[];models={}
     for s in (0,1):
      p0,p1,ap,vp,w,counts=fitpred(Z[s],hist,g,s,mode);predictions.append((p0,p1,ap,vp));models.update({f'{s}_{k}':a for k,a in w.items()});train.append(dict(month=m,schedule=mode,side=s,probe_rows=counts[0],actual_rows=counts[1],perfect_rows=counts[2]))
     sc,pr=scorepack(predictions);np.savez_compressed(O/f'heads_{mode}_{m}.npz',**models)
     good=v>0;direction=(sc[:,0]>0).astype('i1');z=stats(y,v,direction);z.update(month=m,schedule=mode,model='all_probe_independent');probe.append(z)
     arr['raw_independent']=np.where(base>=0,direction,-1).astype('i1')
     if prev[mode] is not None:
      for name,allowed,ids in [('R57_buy',(1,),(0,)),('R58_sell',(0,),(0,)),('R59_formation',(0,1),(1,2)),('R60_dual',(0,1),(3,)),('R61_competing',(0,1),(0,1,2,3))]:
       tbl=calc(prev[mode],allowed,ids);tables[name]=tbl;arr[name]=apply(base,sc,g,tbl)
       for k in range(4):
        for s in range(2):cal.append(dict(month=m,schedule=mode,model=name,group=k,side=s,expert=int(tbl[k,s,0]),threshold=tbl[k,s,1]))
      arr['R62_streaming']=adaptive(base,sc,g,tables['R61_competing'],pr,y,v,dt,t,f,q);qa.append(dict(month=m,schedule=mode,prefix=q[0]));np.savez_compressed(O/f'cal_{mode}_{m}.npz',**tables)
     # For next month calibration only earlier originally generated predictions, embargo boundary.
     k=(base>=0)&(t+32000<end);prev[mode]=(y[k].copy(),v[k].copy(),g[k].copy(),base[k].copy(),sc[k].copy())
    out={};
    for name,o in arr.items():
     assert np.array_equal(o>=0,base>=0);z=stats(y,v,o);z.update(month=m,schedule=mode,model=name);rows.append(z);pack(o,n,name,out);i=np.flatnonzero((base>=0)&(v>0));a=y[i,base[i]];b=y[i,o[i]];pairs.append(dict(month=m,schedule=mode,model=name,switched=int((o[i]!=base[i]).sum()),rescued=int(((a<=0)&(b>0)).sum()),damaged=int(((a>0)&(b<=0)).sum()),delta_cents=int((b-a).sum(dtype='i8'))));receipt.append(dict(month=m,schedule=mode,model=name,sha256=hashlib.sha256(o.tobytes()).hexdigest()))
    np.savez_compressed(O/f'decisions_{mode}_{m}.npz',native_n=n,event_n=len(y)-n,**out)
   # Sample from ALL matured strict native/event probes, stratified by formation. Books use selected parent executions only, not unexecuted probes.
   eligible=(v>0)&(t+32000<end);ii=np.concatenate([rng.choice(j,min(len(j),18000),False) for k in range(4) if len(j:=np.flatnonzero(eligible&(g==k)))]);h=dict(z=[z[ii].copy() for z in Z],y=y[ii].copy(),g=g[ii].copy(),books=[])
   for mode,base in enumerate(parents):
    j=np.flatnonzero(eligible&(base>=0));j=rng.choice(j,min(len(j),24000),False);h['books'].append(dict(z=[z[j].copy() for z in Z],y=y[j].copy(),s=base[j].copy()))
   hist.append(h);hist=hist[-4:];del Z
   for name,r in [('monthly',rows),('paired',pairs),('training',train),('calibration',cal),('probe',probe),('qa',qa),('decision_receipt',receipt)]:pd.DataFrame(r).to_csv(O/f'{name}.csv',index=False)
   print('month',m,'rows',len(y),'elapsed',round(time.perf_counter()-st,2),flush=True)
 x=pd.DataFrame(rows);assert len(x)==144
 for tag,a in [('all',x),('mar_sep',x[x.month>=3]),('jun_sep',x[x.month>=6])]:
  b=a.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();b['accuracy']=b.wins/b.trades;b['known_accuracy']=b.wins/b.strict;b['exclusive_accuracy']=b.exclusive_correct/b.exclusive;b.to_csv(O/f'{tag}.csv',index=False)
if __name__=='__main__':main()
