import os,sys,pathlib,ctypes as C,heapq,collections,json,hashlib
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT05'));import run05 as B
R,V,H,U=B.R,B.V,B.H,B.U;ptr=B.ptr;A=13;LAT=[0,250,1000];CUT=26500;W=[7000,14000,45000,180000];TAR=np.array([0,100,200,300,500,-1]*2)
L=C.CDLL(str(D/'arrival.so'));L.labels.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int]+[C.c_void_p]*16
# 16 pointers after N: off,ord,ref,req,fo,val,k,hit,arrival,geo,bf,bv,bk,wit,opt,optv

def prepare(q,f,s,r,ix):
 z=H.extract(q,f[ix],s[ix],False);ids=[];off=[0]
 for i in range(len(ix)):
  l,h=z['off'][i:i+2];o=z['o'][l:h];j=z['f'][i]+o;age=q['t'][j]-q['t'][z['f'][i]];x=z['x'][l:h,0];b=np.where(age<4000,age//250,16+(age-4000)//500);keep=np.r_[True,b[1:]!=b[:-1]] if len(b) else np.empty(0,bool)
  if len(b):
   for t in [0,1,2,3,5]:keep[1:]|=(x[1:]>=t)&(x[:-1]<t)
  keep|=o==r[ix[i]];ids.extend((l+np.flatnonzero(keep&(age<CUT))).tolist());off.append(len(ids))
 ids=np.array(ids,'i8');x=z['x'][ids];i=z['i'][ids];f=z['f'];s=z['s'];ord=np.ascontiguousarray(f[i]+z['o'][ids],'i4');off=np.array(off,'i4');rr=np.ascontiguousarray(r[ix],'i4');n=len(f);m=len(x);req=np.zeros((m,A),'i4');fo=np.full((m,A,3),-1,'i4');val=np.zeros_like(fo);k=np.zeros(fo.shape,'u1');hit=np.zeros_like(k);arr=np.full((m,A),-1,'i4');geo=np.zeros((m,16),'f4');bf=np.full((n,3),-1,'i4');bv=np.zeros_like(bf);bk=np.zeros(bf.shape,'u1');wit=np.full(n,-1,'i4');opt=wit.copy();optv=np.zeros(n,'i4')
 L.labels(ptr(q),len(q),ptr(f),ptr(s),n,*map(ptr,(off,ord,rr,req,fo,val,k,hit,arr,geo,bf,bv,bk,wit,opt,optv)))
 gr=2*s[i]+(x[:,0]>0);age=q['t'][ord]-q['t'][f[i]];trend=np.sign(x[:,24])*3+np.sign(x[:,36]);return dict(f=f,s=s,r=rr,ix=ix,x=x,i=i,off=off,ord=ord,gr=gr,age=age,trend=trend,req=req,fo=fo,val=val,k=k,hit=hit,arr=arr,geo=geo,bf=bf,bv=bv,bk=bk,wit=wit,opt=opt,optv=optv)

def base(z,geometry):
 x=U.basis(z['x']);return np.column_stack([x,np.tanh(z['geo'])]).astype('f4') if geometry else x

def teacher(q,z):
 i=z['i'];e=z['f']+z['r']+1;cash=np.where(z['s']==0,q['b'][e]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][e]-2);mask=(cash[i]>0)&(z['ord']<e[i]);X=base(z,True);y=(z['hit'].all(2)&(z['fo']<=e[i,None,None]).all(2)).astype('f4');y[:,0]=0;co=[];stats=[]
 for g in range(4):
  u=mask&(z['gr']==g);co.append(V.ridge(X[u],y[u]));stats.append(dict(group=g,observations=int(u.sum()),paths=len(np.unique(i[u])),high=int((cash[i[u]]>=200).sum()),target2_rate=float(y[u,9].mean()) if u.any() else 0))
 return np.array(co),stats

def tpred(z,t):
 X=base(z,True);out=np.empty((len(X),A),'f4')
 for g in range(4):
  u=z['gr']==g;out[u]=np.clip(X[u]@t[g],0,1)
 return out

def design(z,t,mode):
 X=base(z,mode>0);return np.column_stack([X,tpred(z,t)]).astype('f4') if mode==2 else X

def fit(z,t,mode):
 X=design(z,t,mode);co=[];known=z['k'].all(2).astype(bool);hit=z['hit'].all(2);v=z['val'].min(2)/100.;r=z['bv'][z['i']].min(1)/100.;bk=z['bk'][z['i']].all(1).astype(bool)
 for g in range(4):
  u=z['gr']==g;xx=X[u];c=np.zeros((X.shape[1],A,5),'f4')
  for a in range(A):
   k=known[u,a];Y=np.column_stack([np.clip(v[u,a],-15,15),hit[u,a],np.clip(v[u,a]-z['val'][u,0].min(1)/100,-15,15),(z['val'][u,a].min(1)>=200)]).astype('f4');c[:,a,:4]=V.ridge(xx[k],Y[k]);c[:,a,4]=V.ridge(xx,k[:,None].astype('f4'))[:,0]
  co.append(c)
 return np.array(co)

def predict(z,t,c,mode):
 X=design(z,t,mode);p=np.zeros((len(X),A,5),'f4')
 for g in range(4):
  u=z['gr']==g;p[u]=(X[u]@c[g].reshape(len(c[g]),-1)).reshape(-1,A,5)
 p[:,:,[1,3,4]]=np.clip(p[:,:,[1,3,4]],0,1);return p

def fitref(z,t):
 X=design(z,t,2);co=[];i=z['i'];r=z['r'][i];before=(r<=0)|(z['ord']<=z['f'][i]+r);known=z['bk'][i].all(1).astype(bool);y=np.clip(z['bv'][i].min(1)/100.,-15,15).astype('f4')
 for g in range(4):
  u=before&known&(z['gr']==g);co.append(V.ridge(X[u],y[u,None])[:,0])
 return np.array(co)
def predref(z,t,c):
 X=design(z,t,2);p=np.zeros(len(X),'f4')
 for g in range(4):
  u=z['gr']==g;p[u]=X[u]@c[g]
 return p

def replay(q,z,p,threshold=.15,prob=.25,mode=0,roles=(0,1),refpred=None):
 # priority queue at observed decision points; chosen contracts execute unless higher target progression is authorized.
 n=len(z['f']);row=np.full(n,-1,'i4');ac=np.full(n,-1,'i4');fo=z['bf'].copy();val=z['bv'].copy();k=z['bk'].copy();cf=np.zeros(n,'f4');reqout=np.full(n,-26501,'i4');progress=np.zeros(n,'i2');first=np.full(n,-1,'i4');firsta=first.copy();books=[collections.deque() for _ in range(4)];corr=[collections.deque() for _ in range(4)];pending=[];seq=0;stats=np.zeros(4,'i8');ev=[];t=q['t']
 for i in range(n):
  l,h=z['off'][i:i+2];r=z['r'][i];a=z['f'][i];br=a+r if r>0 and a+r<len(q) and t[a+r]-t[a]<CUT else -26501;reqout[i]=br
  if l<h:heapq.heappush(ev,(int(z['ord'][l]),i,l,-1))
 if threshold>=1e5:return dict(row=row,act=ac,fo=fo,val=val,k=k,cf=cf,req=reqout,progress=progress,stats=stats,firsta=firsta)
 def finish(i,h):
  nonlocal seq
  if h<0:return
  g=int(z['gr'][h]);anchor=int(z['ord'][h]);cash=int(val[i,0]);known=bool(k[i,0]);m=int(fo[i,0]);trend=float(z['trend'][h]);mark=float(z['x'][h,0]);age=int(z['age'][h]);rec=(trend,mark,age,cash,int(t[m]-t[anchor]) if known else 30000,known)
  # unresolved records mature only at full witness; never before exit outcome known
  if known or z['wit'][i]>=0:
   mat=m if known else int(z['wit'][i]);seq+=1;heapq.heappush(pending,(mat,seq,0,g,rec))
  if z['wit'][i]>=0 and z['opt'][i]>=anchor and known and z['optv'][i]>max(0,cash):
   j=int(z['opt'][i]);seq+=1;heapq.heappush(pending,(int(z['wit'][i]),seq,1,g,(trend,mark,age,int(z['optv'][i]),int(t[j]-t[anchor]),True)))
 while ev:
  j,i,h,comm=heapq.heappop(ev);g=int(z['gr'][h]);now=int(t[j]);mark=float(z['x'][h,0]);role=g%2
  while pending and pending[0][0]<j:
   mat,_,b,gg,rec=heapq.heappop(pending);(corr if b else books)[gg].append((int(t[mat]),rec));stats[b]+=1
  for book in (books[g],corr[g]):
   while book and now-book[0][0]>180000:book.popleft()
  if first[i]<0:first[i]=h
  # no change after reference signal unless a contract already committed. signal at this quote is observable.
  ref=z['r'][i];refdue=ref>0 and j>=z['f'][i]+ref
  target=np.r_[0,TAR].astype(float);target[6]=target[12]=mark*100+25
  cand=np.arange(1,A);valid=(target[cand]>mark*100+10)&(p[h,cand,4]>=.94)
  if role==1:valid&=target[cand]>=100
  else:valid&=(target[cand]<=100)|(target[cand]==mark*100+25)
  if mode>=4:
   # Proactive substantial target nomination, rather than generic earlier closure.
   if role==1:valid&=target[cand]>=200
   elif mode==5:valid&=False
   else:valid&=(target[cand]>=0)&(target[cand]<=100)
   # A target contract requires a genuine probability of arriving, not just a favorable terminal timer outcome.
   if comm<0 and not refdue:valid&=(p[h,cand,0]-refpred[h]>=threshold)
  if comm>=0:
   prev=float(TAR[(comm-1)%6]);valid&=target[cand]>max(mark*100+10,prev+10)
  # no fixed pre-exit comparison with hindsight reference cash; learn direct value versus immediate.
  pr=p[h,cand,1].copy();score=p[h,cand,0]-p[h,0,0]+.12*(p[h,cand,3]-p[h,0,3]);
  if mode in (1,2,3,4,6):
   # overlapping clocks, context-weighted realized exit distributions. Corrective positive-only supplies suggestions, not calibrated denominator.
   for wi,w in enumerate(W):
    weight=[.4,.3,.2,.1][wi];s0=np.zeros(12);sw=0.;c0=np.zeros(12);cw=0.
    for which,book in enumerate((books[g],corr[g])):
     if which and mode==1:continue
     for mt,rec in reversed(book):
      if now-mt>w:break
      tr,mk,ag,ca,dt,ok=rec;ww=np.exp(-abs(mk-mark))* (1 if tr==z['trend'][h] else .25)*np.exp(-abs(ag-z['age'][h])/5000)
      if not ok:continue
      succ=(ca>=target[cand])&(dt<=np.where(cand<=6,2000,26500-z['age'][h]))&(dt>=0)
      if which:cw+=ww;c0+=ww*succ
      else:sw+=ww;s0+=ww*succ
    if sw:pr+=weight*(s0-pr*sw)/(sw+12);stats[2]+=1
    if cw:score+=weight*.15*c0/(cw+12);stats[3]+=1
  score+=.08*(pr-p[h,cand,1]);valid&=(pr>=prob)&(score>=threshold)&(role in roles)
  if np.any(valid):
   a=int(cand[np.argmax(np.where(valid,score,-1e9))]);r=int(z['req'][h,a]);row[i]=h;ac[i]=a;cf[i]=pr[a-1];reqout[i]=r;fo[i]=z['fo'][h,a];val[i]=z['val'][h,a];k[i]=z['k'][h,a];
   if firsta[i]<0:firsta[i]=a
   if comm>=0:progress[i]+=1
   # mode 3/4: progression at actual observed crossing, not at hypothetical fill. Require new higher target.
   if mode in (3,4,5,6) and r>=0 and r>j and z['arr'][h,a]>=0:
    hh=int(np.searchsorted(z['ord'][z['off'][i]:z['off'][i+1]],r))+z['off'][i]
    if hh<z['off'][i+1] and z['ord'][hh]==r:heapq.heappush(ev,(r,i,hh,a));continue
   finish(i,h);continue
  if comm>=0:finish(i,int(row[i]));continue
  if refdue or h+1>=z['off'][i+1]:finish(i,first[i]);continue
  heapq.heappush(ev,(int(z['ord'][h+1]),i,h+1,-1))
 return dict(row=row,act=ac,fo=fo,val=val,k=k,cf=cf,req=reqout,progress=progress,stats=stats,firsta=firsta)

def score(q,z,o):
 out=[];sel=o['act']>=0
 for l in range(3):
  k=o['k'][:,l].astype(bool);bk=z['bk'][:,l].astype(bool);v=o['val'][:,l];b=z['bv'][:,l];u=k&bk;age=q['t'][np.maximum(o['fo'][:,l],0)]-q['t'][z['f']];out.append(dict(lat=LAT[l],n=len(k),known=int(k.sum()),baseknown=int(bk.sum()),cash=int(v[k].sum()),base=int(b[bk].sum()),delta=int((v-b)[u].sum()),lost=int((bk&~k).sum()),new=int((~bk&k).sum()),large=int((k&(v>=200)).sum()),large_lost=int((u&(b>=200)&(v<200)).sum()),large_gain=int((u&(b<200)&(v>=200)).sum()),grosswin=int(v[k&(v>0)].sum()),grossloss=int(v[k&(v<=0)].sum()),selected=int(sel.sum()),progress=int(o['progress'].sum()),late=int((k&(age>=30000)).sum()),maxfill=int(age[k].max()) if k.any() else 0,actual=int(o['stats'][0]),corrective=int(o['stats'][1]),actual_matches=int(o['stats'][2]),corrective_matches=int(o['stats'][3])))
 return out

def alloc(q,f,m,ci,stage):
 b=q['t'][f]//1800000;pool=np.arange(len(f));used=[]
 if ci==0:
  for name in ['HFT04/window/req','HFT05/req','HFT05/proposal_req']:
   folder,pre=name.rsplit('/',1)
   for p in (D.parent/folder).glob(f'{pre}_{m}_0_*.npz' if pre=='req' else f'{pre}_{m}_*.npz'):
    with np.load(p) as z:
     if 'ix' in z:used.extend(np.unique(b[z['ix']]).tolist())
  pool=pool[~np.isin(b,used)]
 bs=np.unique(b[pool]);rng=np.random.default_rng(60600+m*11+ci);order=rng.permutation(bs);p=0;out=[]
 for lim in [350,1100,2300]:
  a=[];n=0
  while p<len(order) and n<lim:
   w=order[p];p+=1;a.append(w);n+=int((b[pool]==w).sum())
  out.append(pool[np.isin(b[pool],a)])
 return out[stage]

def run(m):
 q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);days=np.unique(q['t'][f]//86400000);a,b=[days[int(len(days)*x)]*86400000 for x in [.30,.72]];sf,ss,sr=V.read(m-1,'source',q,g);rng=np.random.default_rng(m+606);pool=np.flatnonzero(q['t'][sf]<a-32000);ix=np.sort(rng.choice(pool,min(700,len(pool)),False));z=prepare(q,sf,ss,sr,ix);tc,teach=teacher(q,z);pd.DataFrame(teach).to_csv(D/f'teacher_{m}.csv',index=False);del z
 pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(1100,len(pool)),False));z=prepare(q,f,s,r,ix);co=[fit(z,tc,i) for i in range(3)];refco=fitref(z,tc);del z
 ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=b),800,m+606);z=prepare(q,f,s,r,ix);pred=[predict(z,tc,co[i],i) for i in range(3)];gates={};rows=[];rp=predref(z,tc,refco)
 for nm,k,mode in [('native',0,0),('geometry',1,0),('ledger',2,0),('dual',2,2),('progression',2,3),('target_profit',2,5),('target_dual',2,4)]:
  best=0;chosen=[1e6,1.1];p=pred[k]
  for th,pr in [(0.05,.15),(.15,.25),(.30,.35)]:
   o=replay(q,z,p,th,pr,mode,refpred=rp);sc=score(q,z,o);worst=min(x['delta'] for x in sc);rows.append(dict(policy=nm,threshold=th,prob=pr,worst=worst,**sc[0]));
   if worst>best and max(x['lost'] for x in sc)==0 and sc[0]['selected']>=5 and sc[0]['large_lost']<=sc[0]['large_gain']+2:best=worst;chosen=[th,pr]
  gates[nm]=chosen
 np.savez_compressed(D/f'model_{m}.npz',teacher=tc,refco=refco,**{f'co{i}':c for i,c in enumerate(co)});(D/f'gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);print('FIT',m,gates,flush=True)

def evaluate(m,ci,st):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);ix=alloc(q,f,m,ci,st);z=prepare(q,f,s,r,ix);mod=np.load(D/f'model_{m}.npz');tc=mod['teacher'];p=[predict(z,tc,mod[f'co{i}'],i) for i in range(3)];gates=json.loads((D/f'gate_{m}.json').read_text());rows=[];out={'ix':ix};fore=[];rp=predref(z,tc,mod['refco'])
 for nm,ki,mode in [('native',0,0),('geometry',1,0),('ledger',2,0),('dual',2,2),('progression',2,3),('target_profit',2,5),('target_dual',2,4),('challenge_target',2,5),('challenge_dual',2,4)]:
  gg=gates.get(nm,[.30,.35]);o=replay(q,z,p[ki],*gg,mode,refpred=rp);rows.extend(dict(policy=nm,**x) for x in score(q,z,o));out[nm]=o['req'];out[nm+'_act']=o['act'];out[nm+'_progress']=o['progress'];out[nm+'_conf']=o['cf']
 # independent prospective target forecasts on common observed first-passage rows (all paths, not selected actions)
 for ki,nm in enumerate(['native','geometry','ledger']):
  for a in [2,3,4,5,8,9,10,11]:
   u=z['k'][:,a].all(1).astype(bool)&(z['age']<5000)&(z['x'][:,0]*100<TAR[a-1]);v=z['hit'][u,a].all(1);pr=p[ki][u,a,1];fore.append(dict(policy=nm,action=a,n=len(v),success=int(v.sum()),pred=float(pr.sum()),brier=float(((pr-v)**2).sum())))
 # check strict timer baseline and candidate requests with independent vector oracle including unknowns
 qa=0
 for nm in ['native','geometry','ledger','dual','progression','target_profit','target_dual','challenge_target','challenge_dual']:
  req=out[nm];tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][z['f']]-req-1);start=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'))
  for l in LAT:
   e=np.maximum(start,np.searchsorted(q['t'],rt+l));ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][z['f']];ok=(e<len(q))&(g[ee]==g[z['f']])&(age<30000);v=np.where(z['s']==0,q['b'][ee]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][ee]-2);rr=next(x for x in rows if x['policy']==nm and x['lat']==l);assert rr['known']==ok.sum() and rr['cash']==v[ok].sum(),(nm,l,rr['known'],ok.sum(),rr['cash'],v[ok].sum());qa+=1
 tag=f'{m}_{ci}_{st}';pd.DataFrame(rows).assign(month=m,ci=ci,stage=st).to_csv(D/f'score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=st).to_csv(D/f'forecast_{tag}.csv',index=False);np.savez_compressed(D/f'req_{tag}.npz',**out);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),grade_checks=qa,sha=R.sha(D/f'req_{tag}.npz'))));print('EVAL',tag,len(ix),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);run(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]))
