import run07 as A
import numpy as np,pandas as pd,json,sys,ctypes as C
D,R,V,P,B=A.D,A.R,A.V,A.P,A.B
L=C.CDLL(str(D/'temporal_next.so'));L.play.argtypes=A.L.play.argtypes
# independent latency-specific verified target capture; crossing before request horizon, fill strictly before 30s
# unlike previous hit7, fill need not occur inside the arrival forecast horizon.
def labels(z):
 h=(z['cross7'][:,:,None]>0)&(z['k7']>0)&(z['val7']>=A.tar[None,:,None]);h[:,0]=False;return h.astype('u1')
def fit(z,tc):
 X=A.design(z,tc,2);y=labels(z);co=[]
 for g in range(4):
  u=z['gr']==g;co.append(V.ridge(X[u],y[u].reshape(-1,A.A*3).astype('f4')).reshape(X.shape[1],A.A,3))
 return np.array(co)
def predict(z,tc,co):
 X=A.design(z,tc,2);p=np.zeros((len(X),A.A,3),'f4')
 for g in range(4):
  u=z['gr']==g;p[u]=(X[u]@co[g].reshape(X.shape[1],-1)).reshape(-1,A.A,3)
 return np.clip(p,0,1)
def calibrate(z,p):
 y=labels(z);tab=np.zeros((4,A.A,3,5),'f4');n=np.zeros_like(tab);bs=np.minimum(4,(p*5).astype('i1'))
 for g in range(4):
  u=z['gr']==g
  for a in range(1,A.A):
   for l in range(3):
    for b in range(5):
     k=u&(bs[:,a,l]==b);cnt=k.sum();n[g,a,l,b]=cnt;tab[g,a,l,b]=(y[k,a,l].sum()+20*p[k,a,l].mean())/(cnt+20) if cnt else (b+.5)/5
 return tab,n
def apply(z,p,tab):
 bs=np.minimum(4,(p*5).astype('i1'));p=tab[z['gr'][:,None,None],np.arange(A.A)[None,:,None],np.arange(3)[None,None,:],bs];p[:,0]=0;a=p[:,1:].reshape(-1,10,7,3);a[:]=np.maximum.accumulate(a,axis=2);return p

def replay(q,z,p,rp,gate,mode):
 # explicit engine selection, same original fill semantics; only verified-event labels differ.
 old=A.L;h=z['hit7'];z['hit7']=labels(z);A.L=L
 try:return A.replay(q,z,p,rp,gate,mode)
 finally:A.L=old;z['hit7']=h

def fitmonth(m):
 q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);pre=A.prefix(q);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.60,.77]];mod=np.load(D/f'model_{m}.npz');tc=mod['teacher'];rng=np.random.default_rng(7170+m)
 pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(1400,len(pool)),False));z=A.prepare(q,f,s,r,ix,pre);co=fit(z,tc);del z
 ix=B.pick(q,f,np.flatnonzero((q['t'][f]>=b)&(q['t'][f]<c-32000)),650,7171+m);z=A.prepare(q,f,s,r,ix,pre);tab,n=calibrate(z,predict(z,tc,co));del z
 ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=c),900,7172+m);z=A.prepare(q,f,s,r,ix,pre);p,rp=A.predict(z,tc,mod['2_co'],mod['2_ref'],2);p=A.apply(z,p,mod['2_tab']);pp=apply(z,predict(z,tc,co),tab);p[:,:,1]=pp@np.array([.45,.35,.20],'f4');p=np.ascontiguousarray(p);gates={};rows=[]
 for mode in [4,5,6]:
  gg=[1e6,1.1,1e6,1.1]
  for role in [0,1]:
   best=0
   for th,pr in [(.05,.15),(.15,.25),(.30,.35),(.50,.45)]:
    gate=[1e6,1.1,1e6,1.1];gate[role*2:role*2+2]=[th,pr];o=replay(q,z,p,rp,gate,mode);sc=P.score(q,z,o);worst=min(x['delta'] for x in sc);rows.append(dict(mode=mode,role=role,th=th,pr=pr,worst=worst,**sc[0]));
    if worst>best and sc[0]['selected']>=5 and max(x['lost'] for x in sc)==0 and all(x['large_lost']<=x['large_gain']+2 for x in sc):best=worst;gg[role*2:role*2+2]=[th,pr]
  gates[str(mode)]=gg
 np.savez_compressed(D/f'persist_model_{m}.npz',co=co,tab=tab,n=n);(D/f'persist_gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'persist_cal_{m}.csv',index=False);print('PERSIST FIT',m,gates,flush=True)

def ev(m,ci,stage):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);ix=A.alloc(q,f,m,ci,stage);pre=A.prefix(q);z=A.prepare(q,f,s,r,ix,pre);mod=np.load(D/f'model_{m}.npz');tc=mod['teacher'];p,rp=A.predict(z,tc,mod['2_co'],mod['2_ref'],2);p=A.apply(z,p,mod['2_tab']);model=np.load(D/f'persist_model_{m}.npz');pp=apply(z,predict(z,tc,model['co']),model['tab']);p2=p.copy();p2[:,:,1]=pp@np.array([.45,.35,.20],'f4');p2=np.ascontiguousarray(p2);gates=json.loads((D/f'persist_gate_{m}.json').read_text());rows=[];out={'ix':ix};qa=0;og=json.loads((D/f'gate_{m}.json').read_text());
 for nm,pr,gate,mode,fn in [('prior_ledger',p,og['ledger'],0,A.replay),('prior_cushion',p,og['cushion'],1,A.replay),('persist',p2,gates['4'],4,replay),('persist_actual',p2,gates['5'],5,replay),('persist_dual',p2,gates['6'],6,replay),('persist_fixed_profit',p2,[1e6,1.1,.30,.35],4,replay),('prior_fixed_profit',p,[1e6,1.1,.30,.35],1,A.replay)]:
  o=fn(q,z,pr,rp,gate,mode);rows.extend(dict(policy=nm,**x) for x in P.score(q,z,o));out[nm]=o['req'];out[nm+'_act']=o['act'];out[nm+'_progress']=o['progress'];qa+=A.grade(q,g,z,o)
 old=np.load(P.D/f'model_{m}.npz');op=P.predict(z,old['teacher'],old['co2'],2);rr=P.predref(z,old['teacher'],old['refco']);o=A.CH.fast_replay(q,z,op,.30,.35,5,refpred=rr);rows.extend(dict(policy='HFT06_fixed',**x) for x in P.score(q,z,o));out['HFT06_fixed']=o['req'];qa+=A.grade(q,g,z,o)
 y=labels(z);fore=[]
 for k in range(1,5):
  for c in range(2):
   for h in range(A.H):
    a=1+(k*2+c)*7+h;u=(z['age']<5000)&(z['x'][:,0]*100<A.T[k]);
    for l,lat in enumerate(A.LAT):
     yy=y[u,a,l];pr=pp[u,a,l];cr=z['cross7'][u,a].astype(bool);k0=z['k7'][u,a,l].astype(bool);fore.append(dict(target=A.T[k],cushion=c*15,horizon=A.HZ[h],lat=lat,n=len(pr),hit=int(yy.sum()),pred=float(pr.sum()),brier=float(((pr-yy)**2).sum()),cross=int(cr.sum()),known_cross=int((cr&k0).sum()),observed_hit=int((cr&k0&yy.astype(bool)).sum())))
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage).to_csv(D/f'persist_score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'persist_forecast_{tag}.csv',index=False);np.savez_compressed(D/f'persist_req_{tag}.npz',**out);(D/f'persist_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),grade_checks=qa,sha=R.sha(D/f'persist_req_{tag}.npz'))));print('PERSIST EVAL',tag,len(ix),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else ev(m,int(sys.argv[2]),int(sys.argv[3]))
