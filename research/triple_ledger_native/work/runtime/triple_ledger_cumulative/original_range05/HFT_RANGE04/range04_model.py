import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,hashlib,json,ctypes as C
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent; P=D.parent/'HFT_RANGE03';sys.path.insert(0,str(P));import menu as U;import models as M
A=15;K=30;LAT=[0,250,1000];rng=np.random.default_rng(4404);PROJ=(rng.normal(size=(239,48))/np.sqrt(239)).astype('f4'); L=C.CDLL(str(D/'adapt.so'));L.adaptive.argtypes=[C.c_void_p]*6+[C.c_int]+[C.c_void_p]*2;L.adaptive.restype=C.c_int;ptr=lambda a:a.ctypes.data

def features(a,s,teacher=False):
 z=a['sz' if teacher else 'z'][:,s];v=a['sfast' if teacher else 'fast'];x=np.ascontiguousarray(np.column_stack([z,np.tanh(v)]),'f4');h=np.tanh(2*x@PROJ);h2=h*h;return np.ascontiguousarray(np.column_stack([x,h,h2]),'f4')
def base(a,s):
 return np.ascontiguousarray(np.column_stack([features(a,s),a['s']==s,np.tanh(a['adv']),np.eye(4,dtype='f4')[a['g']]]),'f4')
def split(a):return M.split(a)
def labels(a,s):
 y=a['y'][:,s]/100.;ref=a['ref'][:,None,:]/100.;d=y-ref;v=y.min(2);r=ref.min(2);best=a['y'].min(3).reshape(len(y),K).argmax(1);return np.stack([d.min(2),np.minimum(y,0).min(2)-np.minimum(ref,0).min(2),v>0,v>=5,((best[:,None]==(np.arange(A)+s*A))&(v>0)),np.maximum(v,0)],2).astype('f4')
def solve(x,y,reg):return M.solve(x,y,reg)
def fit(hist):
 ix=[];c={};
 for m,a in enumerate(hist):
  tr,ca=split(a);valid=a['k'].all((1,2,3))&a['rk'].all(1);i=np.flatnonzero(tr&valid);rr=np.random.default_rng(5100+m);i=np.sort(rr.choice(i,min(24000,len(i)),replace=False));ix.append(i)
 for s in (0,1):
  x=np.concatenate([base(a,s)[i] for a,i in zip(hist,ix)]);y=np.concatenate([labels(a,s)[i] for a,i in zip(hist,ix)]).reshape(len(x),-1);g=np.concatenate([a['g'][i] for a,i in zip(hist,ix)]);orig=np.concatenate([a['s'][i] for a,i in zip(hist,ix)]);b=solve(x,y,.035);c[f'global{s}']=b;res=y-x@b
  for f in range(4):
   for si in range(2):
    k=(g==f)&(orig==si);n=k.sum();c[f'spec{s}_{f}_{si}']=solve(x[k],res[k],.12)*n/(n+1500) if n>=200 else np.zeros_like(b)
  tx=[];ty=[]
  for a in hist:
   _,ca=split(a);ii=np.flatnonzero(a['st']+32000<a['ts'][ca].min());sx=features(a,s,True)[ii];sv=a['sv'][ii];ss=a['ss'][ii];tx.append(sx);ty.append(np.column_stack([ss==s,((ss[:,None]==s)&(sv[:,None]>=U.TARGET[None,:]))]).astype('f4'))
  c[f'teacher{s}']=solve(np.concatenate(tx),np.concatenate(ty),.05)
 return c

def predict(a,c):
 p=[];pp=[];teachers=[]
 for s in (0,1):
  x=base(a,s);v=x@c[f'global{s}'];u=v.copy()
  for f in range(4):
   for si in range(2):
    k=(a['g']==f)&(a['s']==si);u[k]+=x[k]@c[f'spec{s}_{f}_{si}']
  p.append(v.reshape(-1,A,6));pp.append(u.reshape(-1,A,6));teachers.append(np.clip(features(a,s)@c[f'teacher{s}'],0,1))
 return np.concatenate(p,1),np.concatenate(pp,1),np.concatenate([z[:,1:]+.25*z[:,:1] for z in teachers],1)

def adapt(a,p,qa=False):
 n=len(a['s']);t=np.ascontiguousarray(a['ts'],'i8');mat=np.ascontiguousarray(a['time']+32000,'i8');assert np.all(np.diff(t)>=0) and np.all(np.diff(mat)>=0)
 # Fast 1s and 7s directional displacement, and 1s realized variation in native units. Coarse fallback same formation/side.
 trend=np.digitize(a['fast'][:,2+4*4],[-.12,.12]);vol=(a['fast'][:,4+4*4]>.25).astype('i4');g=np.ascontiguousarray((a['g']*2+a['s'])*6+trend*2+vol,'i4');valid=np.ascontiguousarray(a['k'].all((1,2,3))&a['rk'].all(1),'u1');lab=np.concatenate([labels(a,s) for s in (0,1)],1);d=np.ascontiguousarray(np.clip(lab[:,:,0]-p[:,:,0],-10,10),'f4');loss=np.ascontiguousarray(np.clip(lab[:,:,1]-p[:,:,1],-10,10),'f4');v=a['y'].min(3).reshape(n,K);best=np.ascontiguousarray(np.where(v.max(1)>0,v.argmax(1),-1),'i4');out=np.zeros((n,K,3),'f4');sup=np.zeros((n,4),'f4');args=[t,mat,g,valid,d,loss,best]
 # native function receives 7 pointers
 L.adaptive.argtypes=[C.c_void_p]*7+[C.c_int]+[C.c_void_p]*2
 j=L.adaptive(*[ptr(x) for x in args],n,ptr(out),ptr(sup));checks=0
 if qa:
  for i in np.random.default_rng(9400).choice(n,min(n,32),replace=False):
   for k,w in enumerate([7000,14000,45000,180000]):
    lo=np.searchsorted(mat,t[i]-w);hi=np.searchsorted(mat,t[i]);hi=min(hi,i);assert sup[i,k]==np.sum((g[lo:hi]==g[i])&valid[lo:hi].astype(bool));checks+=1
  for i in sorted(np.random.default_rng(9410).choice(n,min(n,5),replace=False)):
   o=np.zeros((i+1,K,3),'f4');s=np.zeros((i+1,4),'f4');L.adaptive(*[ptr(x) for x in args],i+1,ptr(o),ptr(s));np.testing.assert_array_equal(o[-1],out[i]);checks+=K*3
 return out,sup,j,checks

def scores(a,c,qa=False):
 p,u,teacher=predict(a,c);hist,support,mature,checks=adapt(a,u,qa);# shadow residual vs offline predictions, positive correction kept separate
 def joint(x):return x[:,:,0]+.75*x[:,:,1]+.15*np.clip(x[:,:,4],0,1)
 out={'global_cash':p[:,:,0],'formation_cash':u[:,:,0],'formation_economic':joint(u),'ledger_economic':joint(u)+.20*teacher,'matured_shadow':joint(u)+.35*(hist[:,:,0]+.75*hist[:,:,1]),'dual_transition':joint(u)+.20*teacher+.35*(hist[:,:,0]+.75*hist[:,:,1])+.15*hist[:,:,2]}
 return out,dict(n=len(a['s']),matured=int(mature),prefix_checks=checks,support=[int((support[:,i]>0).sum()) for i in range(4)])

def nominate(a,scores):
 i=np.arange(len(scores));sel=scores.argmax(1);return sel,scores[i,sel]
def cal(a,pred,strict):
 sel,score=pred;i=np.arange(len(sel));v=a['y'][i,sel//A,sel%A];k=a['k'][i,sel//A,sel%A].all(1)&a['rk'].all(1);ref=a['ref'];_,ca=split(a);delta=v-ref;ls=np.minimum(v,0)-np.minimum(ref,0);tab=np.full((4,2),np.inf,'f4');rows=[]
 for g in range(4):
  for s in range(2):
   mask=ca&k&(a['g']==g)&(a['s']==s);best=0
   for th in [0,.025,.05,.1,.2,.35,.5,.75,1,1.5,2,3,5]:
    use=mask&(score>th);n=use.sum();d=delta[use].sum(0);l=ls[use].sum(0);tail=(v[use]>=500).sum(0)-(ref[use]>=500).sum(0);obj=d.min()
    if n>=25 and obj>best and (not strict or ((l>=0).all() and (tail>=0).all())):tab[g,s]=th;best=obj
   rows.append(dict(group=g,side=s,n=int(mask.sum()),threshold=float(tab[g,s]),cal_worst=int(best)))
 return tab,rows

def grade(m,a,pol):
 # parent exact grading and contract verification, writes only to new stage directory
 U.D=D;U.grade(m,a,pol)

def run(m):
 a=U.load(m);n=len(a['s']);i=np.arange(n);fallback=(a['s'].copy(),a['rq'].copy(),np.full(n,-1,'i2'));pol={'strict':fallback};names=['global_cash','formation_cash','formation_economic','ledger_economic','matured_shadow','dual_transition'];qa={};co={};cr=[]
 # Preserve previous challenger separately (not a nomination from this model).
 z=np.load(P/'menu'/f'decisions_{m}.npz');assert np.array_equal(z['f'],a['f']);pol['range03_cash']=(z['menu3_cash_side'],z['menu3_cash_request'],z['menu3_cash_nomination']);z.close()
 if m>1:
  old=U.load(m-1);hist=[U.load(j) if j!=m-1 else old for j in range(max(1,m-3),m)];c=fit(hist);oldscore,_=scores(old,c);now,qa=scores(a,c,True)
  for name in names:
   for strict in ([False,True] if name in ('formation_economic','ledger_economic','dual_transition') else [False]):
    tag=name+('_loss_preserve' if strict else '');tab,rr=cal(old,nominate(old,oldscore[name]),strict);choice,score=nominate(a,now[name]);use=score>tab[a['g'],a['s']];side=np.where(use,choice//A,a['s']).astype('i1');req=np.where(use,a['req'][i,choice//A,choice%A],a['rq']).astype('i4');pol[tag]=(side,req,np.where(use,choice,-1).astype('i2'));co[tag+'_threshold']=tab
    for row in rr:row.update(month=m,model=tag);cr.append(row)
  # Explicit unconditional ranking challenge; no filtering / no hindsight.
  choice,score=nominate(a,now['formation_economic']);pol['unrestricted_rank']=(np.where(score>0,choice//A,a['s']).astype('i1'),np.where(score>0,a['req'][i,choice//A,choice%A],a['rq']).astype('i4'),np.where(score>0,choice,-1).astype('i2'))
  co.update(c);np.savez_compressed(D/f'fit_{m}.npz',**co);pd.DataFrame(cr).to_csv(D/f'cal_{m}.csv',index=False)
 else:
  for name in names:
   pol[name]=fallback
   if name in ('formation_economic','ledger_economic','dual_transition'):pol[name+'_loss_preserve']=fallback
  pol['unrestricted_rank']=fallback
 grade(m,a,pol);(D/f'qa_{m}.json').write_text(json.dumps(qa));files=[D/'menu'/f'{k}_{m}.{e}' for k,e in [('score','csv'),('decisions','npz'),('period','csv.gz'),('side','csv'),('qa','csv')]]; (D/f'done_{m}.json').write_text(json.dumps({str(f.relative_to(D)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files}));print('SEALED',m,qa,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
