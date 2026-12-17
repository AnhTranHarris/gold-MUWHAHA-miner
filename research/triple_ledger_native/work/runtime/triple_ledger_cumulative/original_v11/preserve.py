"""Source-exact selected and perfect books for best balanced/broad candidates;
new event delayed-fill stress, independently graded across all saved decision streams.
"""
import os
os.environ['NUMBA_NUM_THREADS']='2'
from pathlib import Path
import numpy as np,pandas as pd
from numba import njit
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl11');P=Path('/tmp/aovl7');RAW=Path('/tmp/aovl2/raw');V8=Path('/tmp/aovl8');R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);B=np.dtype([('month','u1'),('population','u1'),('candidate','i4'),('entry_ordinal','i4'),('decision_ms','i8'),('entry_ms','i8'),('side','i1'),('valid','u1'),('exit_ordinal','i4'),('exit_ms','i8'),('net_cents','i4')])
@njit(cache=True)
def peak(t,b,a,f):
 h=t[f]+30000;k=f+1;gap=0;yb=-100000;ys=-100000;ib=-1;iss=-1
 while k<len(t) and t[k]<=h:
  gap=max(gap,t[k]-t[k-1]);v=b[k]-a[f]-2;w=b[f]-a[k]-2
  if v>yb:yb=v;ib=k
  if w>ys:ys=w;iss=k
  k+=1
 ok=k<len(t) and k>f+1 and max(gap,t[k]-t[k-1])<=2000
 return ok,yb,ys,ib,iss
@njit(cache=True)
def grade_peaks(t,b,a,f):
 z=np.empty((len(f),5),'i4')
 for i in range(len(f)):
  ok,yb,ys,ib,iss=peak(t,b,a,f[i]);z[i,0]=ok;z[i,1]=yb;z[i,2]=ys;z[i,3]=ib;z[i,4]=iss
 return z
@njit(cache=True)
def stress(t,b,a,dt,f):
 out=np.empty((len(f),3,3),'i4')
 for i in range(len(f)):
  for j,delay in enumerate((100,250,500)):
   k=f[i];target=dt[i]+delay
   while k<len(t) and t[k]<target:k+=1
   if k>=len(t) or t[k]-dt[i]>2000:out[i,j,0]=0;out[i,j,1:]=-100000;continue
   ok,yb,ys,_,_=peak(t,b,a,k);out[i,j,0]=ok;out[i,j,1]=yb;out[i,j,2]=ys
 return out

def decode(z,name,n):
 ch=np.unpackbits(z[name+'_chosen'])[:n].astype(bool);se=np.unpackbits(z[name+'_sell'])[:n].astype(bool);assert not (se&~ch).any();return np.where(ch,se,-1).astype('i1')
def addbook(ar,o,m,pop,q):
 i=np.flatnonzero(o>=0);s=o[i];v=ar['valid'][i]>0;peaks=grade_peaks(q['t'],q['b'],q['a'],ar['f'][i]);assert np.array_equal(peaks[:,0]>0,v);assert np.array_equal(peaks[v,1:3],ar['y'][i][v]);ex=peaks[np.arange(len(i)),3+s];net=peaks[np.arange(len(i)),1+s];b=np.empty(len(i),B);b['month']=m;b['population']=pop;b['candidate']=i;b['entry_ordinal']=ar['f'][i];b['decision_ms']=ar['dt'][i];b['entry_ms']=ar['t'][i];b['side']=s;b['valid']=v;b['exit_ordinal']=np.where(v,ex,-1);b['exit_ms']=np.where(v,q['t'][np.maximum(0,ex)],-1);b['net_cents']=np.where(v,net,-2147483648);y=peaks[:,1:3];k=v&(y.max(1)>0)&(y[:,0]!=y[:,1]);p=b[k].copy();best=y[k].argmax(1);ex=peaks[k][np.arange(k.sum()),3+best];p['side']=best;p['exit_ordinal']=ex;p['exit_ms']=q['t'][ex];p['net_cents']=y[k].max(1);return b,p

books={0:[],1:[]};perfect={0:[],1:[]};sr=[];qa=[];rng=np.random.default_rng(1190)
for m in range(1,10):
 q=np.memmap(RAW/f'month{m:02}.bin',Q,'r');a=np.fromfile(P/f'input{m}.bin',R);e=np.fromfile(T/f'e{m}.events',E);nd=np.memmap(V8/f'm{m}.stress','i4','r').reshape(-1,3,3);ed=stress(q['t'],q['b'],q['a'],e['dt'],e['f']);assert len(ed)==len(e)
 # Independent scalar (vectorized NumPy) stress on 100 random event paths per month.
 ts=np.array(q['t']);
 for i in rng.choice(len(e),100,False):
  for j,d in enumerate((100,250,500)):
   f=max(int(e['f'][i]),int(np.searchsorted(ts,e['dt'][i]+d,side='left')));ok=False
   if f<len(ts) and ts[f]-e['dt'][i]<=2000:
    end=np.searchsorted(ts,ts[f]+30000,side='right');ok=end<len(ts) and end>f+1 and np.max(np.diff(ts[f:end+1]))<=2000
    if ok:assert np.array_equal(ed[i,j,1:],[int(q['b'][f+1:end].max())-int(q['a'][f])-2,int(q['b'][f])-int(q['a'][f+1:end].min())-2])
   assert bool(ed[i,j,0])==ok;qa.append(dict(month=m,event=int(i),delay=d,valid=int(ok)))
 for mode in (0,1):
  for fn in (f'decisions_{mode}_{m}.npz',f'event_decisions_{mode}_{m}.npz',f'competitive_decisions_{mode}_{m}.npz'):
   with np.load(O/fn,allow_pickle=False) as z:
    is_event='native_n' in z.files;names=[k[:-14] if is_event else k[:-7] for k in z.files if k.endswith('_native_chosen' if is_event else '_chosen')]
    for name in names:
     if is_event and name=='R40':continue
     o=decode(z,name+'_native' if is_event else name,len(a));p=decode(z,name+'_event',len(e)) if is_event else np.full(len(e),-1,'i1');tr=int((o>=0).sum()+(p>=0).sum());
     for j,delay in enumerate((100,250,500)):
      strict=wins=net=0
      for ar,sel,lab in ((a,o,nd),(e,p,ed)):
       i=np.flatnonzero(sel>=0);k=lab[i,j,0]>0;v=lab[i,j,1+sel[i]];strict+=int(k.sum());wins+=int((k&(v>0)).sum());net+=int(v[k].sum(dtype='i8'))
      sr.append(dict(schedule=mode,month=m,model=name,scenario=f'delay_{delay}ms',trades=tr,strict=strict,wins=wins,net_cents=net))
     for cost in (10,20):
      strict=wins=net=0
      for ar,sel in ((a,o),(e,p)):
       i=np.flatnonzero((sel>=0)&(ar['valid']>0));v=ar['y'][i,sel[i]];strict+=len(i);wins+=int((v>cost).sum());net+=int((v-cost).sum(dtype='i8'))
      sr.append(dict(schedule=mode,month=m,model=name,scenario=f'extra_{cost}c',trades=tr,strict=strict,wins=wins,net_cents=net))
     if (mode==0 and name=='R55_polarity') or (mode==1 and name=='R51_quality'):
      for ar,sel,pop in ((a,o,0),(e,p,1)):
       bb,pp=addbook(ar,sel,m,pop,q);books[mode].append(bb);perfect[mode].append(pp)
 print('preserved',m,flush=True)
r=pd.DataFrame(sr);r.to_csv(O/'stress_monthly.csv',index=False);g=r.groupby(['schedule','model','scenario']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g.to_csv(O/'stress_all.csv',index=False);pd.DataFrame(qa).to_csv(O/'stress_scalar_qa.csv',index=False);rr=[]
for mode in (0,1):
 b=np.concatenate(books[mode]);p=np.concatenate(perfect[mode]);b=b[np.lexsort((b['entry_ordinal'],b['month']))];p=p[np.lexsort((p['entry_ordinal'],p['month']))];assert len(np.unique(np.stack([b['month'],b['entry_ordinal']],1),axis=0))==len(b);name='R55_balanced' if mode==0 else 'R51_broad';np.savez_compressed(O/f'{name}_actual.npz',rows=b);np.savez_compressed(O/f'{name}_perfect.npz',rows=p);rr.append(dict(schedule=mode,model=name,actual=len(b),strict=int(b['valid'].sum()),actual_net_cents=int(b['net_cents'][b['valid']>0].sum(dtype='i8')),perfect=len(p),perfect_net_cents=int(p['net_cents'].sum(dtype='i8'))))
pd.DataFrame(rr).to_csv(O/'book_receipt.csv',index=False)
