import os,sys,pathlib,ctypes as C,json,hashlib,time
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW='/tmp/ddei07raw')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;PARENT=D.parent/'HFT02';sys.path.insert(0,str(PARENT));import develop as V
H,R=V.H,V.R;L=C.CDLL(str(D/'action.so'));P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
L.policy3.argtypes=[P,I,P,P,I,P,P,P,P,P,P,P,P,P,I,P,P]
# Trend relative to selected side; neutral deadband, observable fast and 1s move.
def context(q,z,volcut):
 x=z['x'];f=x[:,24];m=x[:,36];t=np.where((abs(f)<.05)&(abs(m)<.05),4,np.where((f>=.05)&(m>=.05),0,np.where((f<=-.05)&(m<=-.05),1,np.where((f>=.05)&(m<=-.05),2,np.where((f<=-.05)&(m>=.05),3,5))))).astype('i1');v=(x[:,10]>=volcut).astype('i1');hour=(q['t'][z['f'][z['i']]+z['o']]//3600000)%24;s=np.searchsorted([7,12,17],hour,side='right').astype('i1');return t,v,s

def load(m):
 with np.load(PARENT/f'model_{m}.npz') as a:tc={g:a[f't_{g}'] for g in range(4)};models={(k,g):tuple(a[f'{k}_{g}_{i}'] for i in range(2)) for k in ['slow','fast','teacher'] for g in range(4)}
 return tc,models,json.loads((PARENT/f'gate_{m}.json').read_text())
def forecasts(z,tc,models):
 n=len(z['x']);score=np.full((n,10),-100,'f4');cash=np.zeros((n,10),'f4');prob=np.zeros((n,10),'f4');kout=np.zeros((n,10),'f4');tar=np.zeros((n,10),'i2');gr=V.groups(z);mark=z['x'][:,0];mc=np.rint(mark*100).astype('i4');tar[:]=np.column_stack([np.maximum(0,mc+25),np.zeros(n),np.full(n,50),np.full(n,100),np.full(n,200),np.full(n,300),mc+50,mc+100,np.maximum(0,mc+25),np.maximum(50,mc+25)]).clip(-30000,30000).astype('i2')
 for g in range(4):
  ix=np.flatnonzero(gr==g);co,cov=models['teacher',g]
  for st in range(0,len(ix),10000):
   u=ix[st:st+10000];X=V.design(z['x'][u],'teacher',g,tc);p=(X@co.reshape(len(co),-1)).reshape(-1,10,3,8);k=(X@cov).reshape(-1,10,3);pr=np.clip(p[...,1:7],0,1);pr[...,:4]=np.minimum.accumulate(pr[...,:4],axis=-1);pr[...,4:]=np.minimum.accumulate(pr[...,4:],axis=-1);val=.2*pr[...,0]+pr[...,1]+pr[...,2]+pr[...,3]-.5*pr[...,4]-.5*pr[...,5];vv=(.8*p[...,0]+.2*(val-mark[u,None,None])).min(2);score[u]=np.where(k.min(2)>=.9,vv,-100);cash[u]=p[...,0].min(2);kout[u]=k.min(2)
   # Linear interpolation of archived marginal payoff heads, not an exact target calibration.
   pp=pr.min(2);kn=np.stack([1-pp[...,5],1-pp[...,4],pp[...,0],pp[...,1],pp[...,2],pp[...,3]],-1);kn=np.minimum.accumulate(kn,axis=-1);a=tar[u]/100.;pr0=np.zeros_like(a)
   for l,(low,high) in enumerate(zip([-1,-.5,0,1,2],[-.5,0,1,2,3])):
    mask=(a>=low)&(a<high);pr0=np.where(mask,kn[...,l]+(kn[...,l+1]-kn[...,l])*np.clip((a-low)/(high-low),0,1),pr0)
   prob[u]=np.where(a>=3,kn[...,5],np.where(a<-1,kn[...,0],pr0))
 return score,cash,prob,kout,tar

def stats(q,z,tc,models,volcut):
 b,c,p,k,tar=forecasts(z,tc,models);t,v,s=context(q,z,volcut);g=V.groups(z);y=z['y'].astype('f4');known=z['k'][:,1:].all(2)&z['k'][:,:1].all(2);delta=(y[:,1:]-y[:,:1]).min(2)/100;success=(y[:,1:]>=tar[:,:,None]).all(2);rd=np.clip(delta-c,-5,5);rp=success-p;mask=z['o']%4==1;out=np.zeros((4,13,10,3),'f4');
 for group in range(4):
  for j,cond in enumerate([np.ones(len(g),bool)]+[t==a for a in range(6)]+[v==a for a in range(2)]+[s==a for a in range(4)]):
   w=known&((g==group)&cond&mask)[:,None];n=w.sum(0);out[group,j,:,0]=(rd*w).sum(0)/(n+40);out[group,j,:,1]=(rp*w).sum(0)/(n+40);out[group,j,:,2]=n
 return out

def scores(q,z,tc,models,volcut,st):
 b,c,p,k,tar=forecasts(z,tc,models);t,v,s=context(q,z,volcut);g=V.groups(z);glob=st[g,0];adj=.5*st[g,1+t]+.25*st[g,7+v]+.25*st[g,9+s];# hierarchical context correction, uncertainty shrinkage in each cell
 corr=adj[:,:,0];pr=np.clip(p+adj[:,:,1],0,1);reg=np.where(b<-90,b,b+.65*corr+.20*(pr-p));return [np.ascontiguousarray(a) for a in (b,reg,pr,tar,t,v)]
def replay(q,z,b,p,tar,t,v,thr,mode):
 rr=np.full(len(z['f']),-1,'i4');diag=np.zeros(12,'i8');th=np.ascontiguousarray(np.broadcast_to(thr,(4,)),'f4');L.policy3(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(rr),ptr(z['off']),ptr(z['o']),ptr(z['x']),ptr(b),ptr(p),ptr(tar),ptr(t),ptr(v),ptr(th),mode,ptr(rr),ptr(diag));return rr,diag

def fit(m):
 q=R.raw(m-1);g=V.gap(q);tc,models,gate=load(m);f,s,r=V.read(m-1,R.CF[0],q,g);ix=V.sample(m-1,0,len(f))[0];days=np.unique(q['t'][f[ix]]//86400000);start=days[int(len(days)*.70)]*86400000;mid=days[max(int(len(days)*.70)+1,int(len(days)*.85))]*86400000;sel=ix[q['t'][f[ix]]>=start];z=V.make(q,f,s,r,sel,True);volcut=float(np.median(z['x'][:,10]));train=H.subset(z,np.flatnonzero(q['t'][z['f']]<mid-32000));cal=H.subset(z,np.flatnonzero(q['t'][z['f']]>=mid));st=stats(q,train,tc,models,volcut);b,reg,p,tar,t,v=scores(q,cal,tc,models,volcut,st);rows=[];gates={}
 for mode,name in [(0,'regime'),(1,'actual'),(2,'dual')]:
  best=-1e30
  for th in [-.10,0,.10,gate['teacher_matrix']]:
   rr,d=replay(q,cal,reg,p,tar,t,v,th,mode);ss=[H.score(q,g,cal,rr,l) for l in V.LAT];value=min(a['delta']-100*a['lost'] for a in ss);rows.append(dict(policy=name,th=th,objective=value,n=len(rr)))
   if value>best:best=value;gates[name]=th
 np.savez_compressed(D/f'fit_{m}.npz',st=st,volcut=volcut);(D/f'gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False)
 # Source-ledger evidence for contextual target learning, no fit on evaluation month.
 f,s,r=V.read(m-1,'source',q,g);ix=V.sample(m-1,4,len(f))[0];src=V.make(q,f,s,r,ix,False);tr,vo,se=context(q,src,volcut);final=R.grade(q,g,src['f'],src['s'],src['r'],0)[0];age=q['t'][src['f'][src['i']]+src['o']]-q['t'][src['f'][src['i']]];first=np.r_[True,src['i'][1:]!=src['i'][:-1]];rows=[]
 for h in [250,500,1000]:
  ii=np.flatnonzero((age>=h)&(src['o']<=src['r'][src['i']]));_,j=np.unique(src['i'][ii],return_index=True);ii=ii[j];
  for k in range(6):
   for side in [0,1]:
    u=ii[(tr[ii]==k)&(src['s'][src['i'][ii]]==side)];a=final[src['i'][u]];rows.append(dict(month=m-1,h=h,trend=k,side=side,n=len(a),large=int((a>=200).sum()),loss=int((a<=0).sum()),cash=int(a.sum())))
 pd.DataFrame(rows).to_csv(D/f'teacher_{m-1}.csv',index=False);print('FIT',m,len(train['f']),len(cal['f']),gates,flush=True)

def block(q,f,m,ci,stage):
 ts=q['t'][f];b=ts//1800000;u,n=np.unique(b,return_counts=True);rng=np.random.default_rng(36103+m*17+ci);order=rng.permutation(len(u));chosen=[];cnt=0;lo=0;hi=400 if ci==0 else 250
 for k in order:
  chosen.append(u[k]);cnt+=n[k]
  if cnt>=hi:break
 if stage=='initial':return np.flatnonzero(np.isin(b,chosen)),np.array(chosen)
 excluded=set(chosen);chosen=[];cnt=0;hi=2200 if ci==0 else 700
 for k in order:
  if u[k] in excluded:continue
  chosen.append(u[k]);cnt+=n[k]
  if cnt>=hi:break
 return np.flatnonzero(np.isin(b,chosen)),np.array(chosen)

def evaluate(m,ci,stage):
 q=R.raw(m);g=V.gap(q);tc,models,old=load(m);co=R.CF[ci];f,s,r=V.read(m,co,q,g);ix,blocks=block(q,f,m,ci,stage);z=V.make(q,f,s,r,ix,True);a=np.load(D/f'fit_{m}.npz');gate=json.loads((D/f'gate_{m}.json').read_text());b,reg,p,tar,t,v=scores(q,z,tc,models,float(a['volcut']),a['st']);pol={};dg={};pol['reference']=z['r'];pol['hft02'],dg['hft02']=replay(q,z,b,p,tar,t,v,old['teacher_matrix'],0);# original decision parity
 pred=V.predict(z,tc,models);np.testing.assert_array_equal(pol['hft02'],V.replay(q,z,pred,'teacher_matrix',old['teacher_matrix']));
 for mode,name in [(0,'regime'),(1,'actual'),(2,'dual')]:pol[name],dg[name]=replay(q,z,reg,p,tar,t,v,gate[name],mode)
 rows=[];atr=[];qa=0
 for name,rr in pol.items():
  for lat in V.LAT:rows.append(dict(month=m,config=co,stage=stage,policy=name,lat=lat,blocks=len(blocks),events=len(z['x']),actual_records=int(dg.get(name,np.zeros(12))[0]),corrective_records=int(dg.get(name,np.zeros(12))[1]),actual_seen=int(dg.get(name,np.zeros(12))[2]),corrective_seen=int(dg.get(name,np.zeros(12))[3]),**H.score(q,g,z,rr,lat)))
  # absolute profit tiers and smallest-loss metrics, attribution by entry trend context
  cash,known=R.grade(q,g,z['f'],z['s'],rr,0);base,bk=R.grade(q,g,z['f'],z['s'],z['r'],0);first=z['off'][:-1];valid=np.diff(z['off'])>0;ent=np.full(len(rr),-1);ent[valid]=t[first[valid]]
  for k in range(-1,6):
   u=ent==k;cc=known&u;common=cc&bk;atr.append(dict(month=m,config=co,stage=stage,policy=name,trend=k,n=int(u.sum()),known=int(cc.sum()),wins=int((cc&(cash>0)).sum()),large=int((cc&(cash>=200)).sum()),grosswin=int(cash[cc&(cash>0)].sum()),grossloss=int(cash[cc&(cash<=0)].sum()),lossn=int((cc&(cash<=0)).sum()),delta=int((cash-base)[common].sum())))
 # independently truncate observed quote sequence and compare exact feature rows
 for j in np.random.default_rng(m+ci).choice(len(z['f']),min(12,len(z['f'])),replace=False):
  lo,hi=z['off'][j:j+2];
  if hi==lo:continue
  row=(lo+hi)//2;at=z['f'][j]+z['o'][row];zz=H.extract(q[:at+1],z['f'][j:j+1],z['s'][j:j+1],False);np.testing.assert_array_equal(zz['x'][-1],z['x'][row]);qa+=96
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).to_csv(D/f'score_{tag}.csv',index=False);pd.DataFrame(atr).to_csv(D/f'attribution_{tag}.csv',index=False);np.savez_compressed(D/f'req_{tag}.npz',ix=ix,blocks=blocks,**pol);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),prefix=qa,parity=len(ix),hash=hashlib.sha256((D/f'req_{tag}.npz').read_bytes()).hexdigest())));print('EVAL',tag,len(ix),len(z['x']),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fit(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),sys.argv[3])
