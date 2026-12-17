"""Shadow teacher population: full WU06 native entry source evidence and original
HFT source menus. No new runtime authority. Label population isolated from source.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import sys,json,ctypes as C,time
D=Path(__file__).resolve().parent;W=D.parent;sys.path[:0]=[str(W/'c55_wu06'),str(W/'hold_wu01'),str(W/'runtime/triple_ledger_cumulative')]
from native_bridge import load,native_context,R
from hold_port import cache_hft,A,M
import numpy as np
from collections import Counter
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);NA=np.iinfo('i4').min
P=C.c_void_p;I=C.c_int;lib=C.CDLL(str(D/'teacher.so'))
for key in ('entry_teacher','contract_teacher','shape'):
 fn=getattr(lib,key);fn.argtypes=[P,I,P,I,P]+([P] if key=='entry_teacher' else []);fn.restype=None
def ptr(a):return a.ctypes.data
def shape(q,fsj):
 a=np.ascontiguousarray(fsj,'i4');o=np.empty((len(a),20),'f4');lib.shape(ptr(q),len(q),ptr(a),len(a),ptr(o));return o
def teach_entry(q,f):
 f=np.ascontiguousarray(f,'i4');o=np.empty((len(f),2,7),'i4');r=np.empty(len(f),'i4');lib.entry_teacher(ptr(q),len(q),ptr(f),len(f),ptr(o),ptr(r));return o,r
def teach_contract(q,identity):
 identity=np.ascontiguousarray(identity,'i4');o=np.empty((len(identity),12),'i4');lib.contract_teacher(ptr(q),len(q),ptr(identity),len(identity),ptr(o));return o
def projection(z):
 # Every original numeric block enters a deterministic signed projection and
 # its energy summary. This is a new additive specialist, not a replacement for
 # the original full callback or its exact-context inference.
 f,b=native_context(z);out=[];i=0
 for k,(name,n) in enumerate(b.items()):
  x=f[:,i:i+n];i+=n;rng=np.random.default_rng(550201+k)
  w=rng.choice(np.array([-1,1],'f4'),size=(n,8))/np.sqrt(8)
  out.append(np.column_stack([x@w,np.linalg.norm(x,axis=1),np.mean(x,axis=1)*np.sqrt(n)]))
 assert i==f.shape[1] and len(b)==17
 return np.ascontiguousarray(np.concatenate(out,axis=1),'f4')
def prep_side(x,s):return np.column_stack([x,np.asarray(s,'f4'),1-2*np.asarray(s,'f4')]).astype('f4')
def action_features(fam,a):
 if fam==7:
  t=[0,100,200,300,500][(a-1)//14] if a else 0;h=[250,500,1000,2000,5000,10000,30000][(a-1)%7] if a else 26500
  return [float(a)/70,t/100,h/1000,float(((a-1)//7)%2) if a else 0,0]
 t=[0,0,0,0,0,300,300,500,500,700,700,1000,1000][a];h=[500,2000,5000,10000][a-1] if 1<=a<=4 else (26500 if a>=5 else 0)
 return [a/12,t/100,h/1000,float(a>=5 and (a-5)%2!=0),1]
def menus(q,f,ss,m):
 pre,mod,pm,m9=A.prefix(q),dict(np.load(A.D/f'model_{m}.npz')),dict(np.load(A.D/f'persist_model_{m}.npz')),dict(np.load(M.D/f'model_{m}.npz'))
 return cache_hft(q,f,ss,m,True,(pre,mod,pm,m9))
def build_rows(q,f,ss,z,context_idx,ctx,base,limit_anchors=True):
 # Native menu forecasts are source-exact for every received anchor. To bound
 # correlated training rows, keep the first anchor in each predeclared age band.
 # The live shadow callback scores every observed anchor, not just these.
 identities=[];scores=[];groups=[];chosen=[];xs=[];group=0;start=time.monotonic()
 for i,(a,s) in enumerate(zip(f,ss)):
  for fam in (7,9):
   l,h=z[f'off{fam}'][i:i+2];prev=-1
   for idx in range(l,h):
    j=int(z[f'j{fam}'][idx]);age=int(q['t'][j]-q['t'][a]);band=np.searchsorted([3000,7000,15000,20000,25000],age,side='right')
    if limit_anchors and band==prev:continue
    prev=band
    if fam==7:
     b,e=z['h7off'][idx:idx+2];act=z['h7act'][b:e];p=z['h7pred'][b:e];fixed=int(z['ch7'][idx,0])
     # retain full source eligibility; the fixed comparator is within candidates or 0.
     prob=np.r_[0,p[:,2]];scr=np.r_[0,p[:,0]];scr1=np.r_[0,p[:,1]];trend=np.full(len(act)+1,z['h7trend'][idx]/4)
    else:
     act=np.flatnonzero(z['mask9'][idx]);act=act[act>0];score=z['score9'][idx,act];fixed=int(act[np.argmax(score)]) if len(act) and score.max()>=.15 else 0
     prob=np.r_[0,z['pred9'][idx,act]];scr=np.r_[0,score];scr1=scr.copy();trend=np.zeros(len(act)+1)
    if not len(act):continue
    act=np.r_[0,act].astype('i4');assert fixed in act
    n=len(act);identities.extend((int(a),int(s),j,fam,int(ac)) for ac in act);groups.extend([group]*n);chosen.extend(act==fixed)
    scores.extend(np.column_stack([scr,scr1,prob,trend]))
    c=context_idx[i];x=np.r_[ctx[c],float(s),float(base[c]==s)];xs.extend([x]*n);group+=1
 # Dynamic shape is calculated on only the physically available prefix.
 ii=np.asarray(identities,'i4').reshape(-1,5);score=np.asarray(scores,'f4').reshape(-1,4);g=np.asarray(groups,'i4');fixed=np.asarray(chosen,bool)
 if len(ii)==0:return dict(identity=ii,X=np.empty((0,ctx.shape[1]+31),'f4'),group=g,fixed=fixed,source=score,y=np.empty((0,12),'i4'))
 # shape repeated by contract, compute once per event.
 first=np.r_[0,np.flatnonzero(np.diff(g))+1];sh=shape(q,ii[first,:3])[g]
 action=np.asarray([action_features(f,int(a)) for f,a in ii[:,3:]],'f4')
 X=np.column_stack([np.asarray(xs,'f4'),np.arcsinh(sh),score,action]).astype('f4')
 Y=teach_contract(q,ii);valid=(Y[:,8]>=0)
 # Complete group required: do not favour an action which happens to have complete evidence.
 missing=np.unique(g[~valid]);keep=~np.isin(g,missing);ii=ii[keep];X=X[keep];g=g[keep];fixed=fixed[keep];score=score[keep];Y=Y[keep]
 return dict(identity=ii,X=X,group=g,fixed=fixed,source=score,y=Y)
def setup(m):
 paths={1:'c55_wu03',2:'c55_wu04',3:'c55_wu04',4:'c55_wu04',5:'c55_wu06',6:'c55_wu06'}
 path=W/paths[m]/f'm{m:02}_fast';j=json.load(open(path/'progress.json'));z=load(path);meta=z['meta'];ctx=projection(z);n=j['received_quotes']
 q=np.memmap(W/'runtime/tl_range05_scratch/raw'/f'month{m:02}.bin',QT,'r')[:n]
 f=meta[:,1].astype('i4')+1;base=meta[:,6].astype('i4');assert np.array_equal(q['t'][f-1],meta[:,2])
 r=np.fromfile(path/'matured_dollar_time.bin',R);assert (r['ready']<r['observed']).all() and (r['observed']<n).all()
 book=np.zeros((len(f),3,2),bool);act=np.full((len(f),2),np.nan,'f4')
 for a in r:
  i=int(a['tid'])//2;b=int(a['book']);s=int(a['side']);assert f[i]==a['fill'];book[i,b,s]=True
  if b==0:act[i,s]=a['cash']
 assert np.max(np.sum(book[:,0],axis=1))<=1
 yy,ready=teach_entry(q,f);valid=(ready>=0)&(yy[:,0,0]!=NA)&(yy[:,1,0]!=NA)&book[:,1:].all(axis=(1,2))
 # Parent Actual must be known on the selected side for entry-economic grade.
 matched=valid&np.isin(base,[0,1])&book[np.arange(len(f)),0,np.clip(base,0,1)]
 return q,meta,f,base,ctx,book,act,yy,ready,valid,matched
def extract(m):
 st=time.monotonic()
 q,meta,f,base,ctx,book,act,yy,ready,valid,matched=setup(m)
 np.savez_compressed(D/f'entry_m{m:02}.npz',meta=meta,fill=f,base=base,X=ctx,book=book,actual=act,teacher=yy,ready=ready,valid=valid,matched=matched)
 out=dict(month=m,quotes=len(q),offers=len(f),paired=int(valid.sum()),actual_matched=int(matched.sum()),teacher_high_dollar=int(((yy[:,:,0].max(1)>=150)&valid).sum()),original_entry_blocks=17)
 if m>=2:
  # Two virtual sides for each matured native offer. The executed side is marked
  # separately; never confer Actual outcomes on the unexecuted side.
  ids=np.flatnonzero(valid);ff=np.repeat(f[ids],2);ss=np.tile(np.array([0,1],'i1'),len(ids));ix=np.repeat(ids,2)
  z=menus(q,ff,ss,m);x=build_rows(q,ff,ss,z,ix,ctx,base)
  np.savez_compressed(D/f'hold_m{m:02}.npz',**x)
  n=len(x['identity']);out.update(hold_contract_rows=n,hold_anchors=len(np.unique(x['group'])),hold_virtual_fills=len(ids),hold7=int((x['identity'][:,3]==7).sum()),hold9=int((x['identity'][:,3]==9).sum()),feature_width=x['X'].shape[1])
 out['elapsed_s']=time.monotonic()-st
 (D/f'data_m{m:02}.json').write_text(json.dumps(out,indent=2));print(out,flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:] or range(1,7)):extract(m)
