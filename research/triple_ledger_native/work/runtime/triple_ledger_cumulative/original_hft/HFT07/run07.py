import os,sys,pathlib,json,ctypes as C
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',H06_RAW=os.getenv('H06_RAW','/tmp/ddei07raw'),H06_WORK=os.getenv('H06_WORK','/tmp/ddeiwork'))
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT06'));import run06 as P
import challenge06 as CH
R,V,B=P.R,P.V,P.B;ptr=P.ptr;L=C.CDLL(str(D/'temporal.so'));Q=C.c_void_p;I=C.c_int
L.surface.argtypes=[Q,I,Q,Q,I]+[Q]*14
L.play.argtypes=[Q,I]+[Q]*21+[I]+[Q]*9
K=5;H=7;A=71;T=np.array([0,100,200,300,500]);HZ=np.array([250,500,1000,2000,5000,10000,30000]);LAT=[0,250,1000];tar=np.r_[0,np.repeat(T,14)];hz=np.r_[0,np.tile(HZ,10)];cush=np.r_[0,np.tile(np.repeat([0,15],7),5)]
def prefix(q):
 t=q['t'];mid=(q['b'].astype('f8')+q['a'])*.005;d=np.diff(mid);start=np.maximum.accumulate(np.r_[0,np.where(np.diff(t)>2000,np.arange(1,len(t)),0)]).astype('i4');return np.r_[0.,np.cumsum(np.abs(d))],np.r_[0.,np.cumsum(d*d)],start
def prepare(q,f,s,r,ix,pre,source=False):
 z=P.prepare(q,f,s,r,ix);n=len(z['x']);req=np.zeros((n,A),'i4');fo=np.full((n,A,3),-1,'i4');val=np.zeros_like(fo);known=np.zeros(fo.shape,'u1');hit=np.zeros_like(known);cross=np.zeros((n,A),'u1');obs=np.zeros_like(cross);geo=np.zeros((n,20),'f4');rec=np.ascontiguousarray(z['f']+z['r']+1,'i4') if source else None
 L.surface(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(ix),*map(ptr,(z['off'],z['ord'])),ptr(rec) if source else None,*map(ptr,(*pre,req,fo,val,known,cross,obs,hit,geo)))
 z.update(req7=req,fo7=fo,val7=val,k7=known,hit7=hit,cross7=cross,obs7=obs,geo7=geo);return z
def basis(z,geom):
 x=P.U.basis(z['x']);age=z['age'].astype('f4')/26500;x=np.column_stack([x,age,age**2])
 if geom:
  g=z['geo7'].reshape(-1,4,5);d=g[:,:,0];eff=g[:,:,1];v=np.log1p(g[:,:,2]);rv=np.log1p(g[:,:,3]);geomx=np.column_stack([np.tanh(d),eff,np.tanh(v),np.tanh(rv),g[:,:,4],np.tanh(np.diff(d,axis=1)),np.diff(eff,axis=1),np.tanh(np.diff(v,axis=1))]);x=np.column_stack([x,geomx])
 return np.ascontiguousarray(x,'f4')
def fitteacher(q,z):
 X=basis(z,True);i=z['i'];e=z['f']+z['r']+1;v=np.where(z['s']==0,q['b'][e]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][e]-2);u=(v[i]>0)&(z['ord']<e[i]);Y=z['hit7'].all(2).astype('f4');c=[]
 for g in range(4):
  m=u&(z['gr']==g);c.append(V.ridge(X[m],Y[m]))
 return np.array(c),int(u.sum())
def design(z,tc,kind):
 X=basis(z,kind>0)
 if kind==2:
  p=np.zeros((len(X),A),'f4')
  for g in range(4):
   u=z['gr']==g;p[u]=np.clip(X[u]@tc[g],0,1)
  ix=np.array([1+k*14+h for k in range(5) for h in [1,3,4,5,6]]);X=np.column_stack([X,p[:,ix]])
 return np.ascontiguousarray(X,'f4')
def fit(z,tc,kind):
 X=design(z,tc,kind);known=z['k7'].all(2);hit=z['hit7'].all(2);cv=z['val7'].min(2)/100.;co=[];ref=[];fitn=[]
 for g in range(4):
  u=z['gr']==g;xx=X[u];c=np.zeros((X.shape[1],A,5),'f4');allk=known[u].all(1);obs=z['obs7'][u,1:].all(1);i=z['i'][u];bk=z['bk'][i].all(1);v=cv[u]
  c[:,:,0]=V.ridge(xx[allk],np.clip(v[allk],-15,15).astype('f4'));c[:,:,1]=V.ridge(xx,hit[u].astype('f4'));c[:,:,2]=V.ridge(xx[obs],z['cross7'][u][obs].astype('f4'));c[:,:,3]=V.ridge(xx,known[u].astype('f4'));c[:,:,4]=V.ridge(xx[allk],np.clip(np.maximum(0,v[allk,0,None]-v[allk]),0,15).astype('f4'));co.append(c)
  ref.append(V.ridge(xx[bk],np.clip(z['bv'][i[bk]].min(1)/100.,-15,15).astype('f4')[:,None])[:,0]);fitn.append([int(u.sum()),int(allk.sum()),int(obs.sum())])
 return np.array(co),np.array(ref),fitn
def predict(z,tc,co,ref,kind):
 X=design(z,tc,kind);p=np.zeros((len(X),A,5),'f4');rp=np.zeros(len(X),'f4')
 for g in range(4):
  u=z['gr']==g;p[u]=(X[u]@co[g].reshape(len(co[g]),-1)).reshape(-1,A,5);rp[u]=X[u]@ref[g]
 p[:,:,1:4]=np.clip(p[:,:,1:4],0,1);return p,rp
def calibrate(z,p):
 out=np.zeros((4,A,5),'f4');counts=np.zeros_like(out);y=z['hit7'].all(2);bs=np.minimum(4,(p[:,:,1]*5).astype(int))
 for g in range(4):
  u=z['gr']==g
  for a in range(A):
   for b in range(5):
    k=u&(bs[:,a]==b);n=k.sum();counts[g,a,b]=n;out[g,a,b]=(y[k,a].sum()+20*p[k,a,1].mean())/(n+20) if n else (b+.5)/5
 return out,counts
def apply(z,p,tab):
 p=p.copy();bs=np.minimum(4,(p[:,:,1]*5).astype(int));p[:,:,1]=tab[z['gr'][:,None],np.arange(A)[None,:],bs];a=p[:,1:,1].reshape(-1,10,7);a[:]=np.maximum.accumulate(a,axis=2);b=p[:,1:,2].reshape(-1,10,7);b[:]=np.maximum.accumulate(b,axis=2);p[:,:,1]=np.minimum(p[:,:,1],p[:,:,3]);a[:]=np.minimum.accumulate(a[:,:,::-1],axis=2)[:,:,::-1];return np.ascontiguousarray(p,'f4')
def replay(q,z,p,rp,gate,mode):
 n=len(z['f']);row=np.full(n,-1,'i4');ac=row.copy();fo=z['bf'].copy();val=z['bv'].copy();k=z['bk'].copy();cf=np.zeros(n,'f4');prog=np.zeros(n,'i4');stats=np.zeros(4,'i8');r=z['r'];f=z['f'];rr=f+np.maximum(r,0);safe=np.minimum(rr,len(q)-1);req=np.where((r>0)&(rr<len(q))&(q['t'][safe]-q['t'][f]<26500),rr,-26501).astype('i4')
 args=(f,z['off'],z['ord'],r,np.ascontiguousarray(z['gr'],'i4'),z['x'],np.ascontiguousarray(z['trend'],'f4'),np.ascontiguousarray(z['age'],'i4'),p,np.ascontiguousarray(rp,'f4'),z['req7'],z['fo7'],z['val7'],z['k7'],z['cross7'],z['hit7'],z['bf'],z['bv'],z['bk'],z['wit'],np.ascontiguousarray(gate,'f4'))
 L.play(ptr(q),n,*map(ptr,args),mode,*map(ptr,(row,ac,req,fo,val,k,cf,prog,stats)))
 return dict(row=row,act=ac,req=req,fo=fo,val=val,k=k,cf=cf,progress=prog,stats=stats)
MODES=[('native',0,0),('geometry',1,0),('ledger',2,0),('cushion',2,1),('actual',2,2),('dual',2,3)]
def fitmonth(m):
 q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);pre=prefix(q);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.60,.77]];sf,ss,sr=V.read(m-1,'source',q,g);rng=np.random.default_rng(7070+m);pool=np.flatnonzero(q['t'][sf]<a-32000);ix=np.sort(rng.choice(pool,min(800,len(pool)),False));z=prepare(q,sf,ss,sr,ix,pre,True);tc,tn=fitteacher(q,z);del z
 pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(1400,len(pool)),False));z=prepare(q,f,s,r,ix,pre);co={i:fit(z,tc,i) for i in range(3)};del z
 ix=B.pick(q,f,np.flatnonzero((q['t'][f]>=b)&(q['t'][f]<c-32000)),650,7071+m);z=prepare(q,f,s,r,ix,pre);tabs={i:calibrate(z,predict(z,tc,*co[i][:2],i)[0]) for i in range(3)};del z
 ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=c),900,7072+m);z=prepare(q,f,s,r,ix,pre);pred={i:predict(z,tc,*co[i][:2],i) for i in range(3)};pred={i:(apply(z,p,tabs[i][0]),rp) for i,(p,rp) in pred.items()};gates={};rows=[]
 for nm,ki,mode in MODES:
  gg=[1e6,1.1,1e6,1.1];p,rp=pred[ki]
  for role in (0,1):
   best=0
   for th,pr in [(.05,.10),(.15,.20),(.30,.35),(.50,.45)]:
    gate=[1e6,1.1,1e6,1.1];gate[role*2:role*2+2]=[th,pr];o=replay(q,z,p,rp,gate,mode);sc=P.score(q,z,o);worst=min(x['delta'] for x in sc);rows.append(dict(policy=nm,role=role,th=th,pr=pr,worst=worst,**sc[0]));
    if worst>best and sc[0]['selected']>=5 and max(x['lost'] for x in sc)==0 and all(x['large_lost']<=x['large_gain']+2 for x in sc):best=worst;gg[role*2:role*2+2]=[th,pr]
  gates[nm]=gg
 np.savez_compressed(D/f'model_{m}.npz',teacher=tc,**{f'{i}_{key}':v for i in range(3) for key,v in zip(['co','ref','tab','count'],(*co[i][:2],*tabs[i]))});(D/f'gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);(D/f'fit_{m}.json').write_text(json.dumps(dict(teacher_rows=tn,fitn={i:co[i][2] for i in co})));print('FIT',m,gates,flush=True)
def alloc(q,f,m,ci,stage):
 b=q['t'][f]//1800000;used=[]
 if ci==0:
  for folder,pattern in [('HFT04/window',f'req_{m}_0_*.npz'),('HFT05',f'req_{m}_*.npz'),('HFT05',f'proposal_req_{m}_*.npz'),('HFT06',f'req_{m}_0_*.npz'),('HFT06',f'progress_req_{m}_0_*.npz')]:
   for p in (D.parent/folder).glob(pattern):
    with np.load(p) as z:
     if 'ix' in z:used.extend(np.unique(b[z['ix']]).tolist())
 pool=np.flatnonzero(~np.isin(b,used));ix=B.pick(q,f,pool,400,70710+m+ci*100);pool=pool[~np.isin(b[pool],np.unique(b[ix]))];iy=B.pick(q,f,pool,1400,70720+m+ci*100);pool=pool[~np.isin(b[pool],np.unique(b[iy]))];return ix if stage==0 else iy if stage==1 else B.pick(q,f,pool,2800,70730+m+ci*100)
def grade(q,g,z,o):
 req=o['req'];tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][z['f']]-req-1);st=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'));checks=0
 for l,lat in enumerate(LAT):
  e=np.maximum(st,np.searchsorted(q['t'],rt+lat));ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][z['f']];ok=(e<len(q))&(g[ee]==g[z['f']])&(age<30000);v=np.where(z['s']==0,q['b'][ee]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][ee]-2);np.testing.assert_array_equal(ok,o['k'][:,l].astype(bool));np.testing.assert_array_equal(v[ok],o['val'][ok,l]);checks+=len(e)
 return checks
def ev(m,ci,stage):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);ix=alloc(q,f,m,ci,stage);pre=prefix(q);z=prepare(q,f,s,r,ix,pre);mod=np.load(D/f'model_{m}.npz');tc=mod['teacher'];pred={i:predict(z,tc,mod[f'{i}_co'],mod[f'{i}_ref'],i) for i in range(3)};gates=json.loads((D/f'gate_{m}.json').read_text());pred={i:(apply(z,p,mod[f'{i}_tab']),rp) for i,(p,rp) in pred.items()};rows=[];fore=[];out={'ix':ix};qa=0
 for nm,ki,mode in MODES+[('fixed_temporal',2,1),('fixed_dual',2,3)]:
  gate=gates.get(nm,[1e6,1.1,.30,.35]);p,rp=pred[ki];o=replay(q,z,p,rp,gate,mode);rows.extend(dict(policy=nm,**x) for x in P.score(q,z,o));out[nm]=o['req'];out[nm+'_act']=o['act'];out[nm+'_progress']=o['progress'];qa+=grade(q,g,z,o)
 old=np.load(P.D/f'model_{m}.npz');op=P.predict(z,old['teacher'],old['co2'],2);rp=P.predref(z,old['teacher'],old['refco']);o=CH.fast_replay(q,z,op,.30,.35,5,refpred=rp);rows.extend(dict(policy='HFT06_fixed',**x) for x in P.score(q,z,o));out['HFT06_fixed']=o['req'];qa+=grade(q,g,z,o)
 for ki,(p,rp) in pred.items():
  for k in range(1,5):
   for c in range(2):
    for h in range(H):
     a=1+(k*2+c)*H+h;u=(z['age']<5000)&(z['x'][:,0]*100<T[k]);hit=z['hit7'][u,a].all(1);pr=p[u,a,1];obs=z['obs7'][u,a].astype(bool);cr=z['cross7'][u,a].astype(bool);pc=p[u,a,2];fore.append(dict(kind=ki,target=T[k],cushion=c*15,horizon=HZ[h],n=len(pr),hit=int(hit.sum()),pred=float(pr.sum()),brier=float(((pr-hit)**2).sum()),obs=int(obs.sum()),cross=int(cr[obs].sum()),cross_brier=float(((pc[obs]-cr[obs])**2).sum())))
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage).to_csv(D/f'score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'forecast_{tag}.csv',index=False);np.savez_compressed(D/f'req_{tag}.npz',**out);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),grade_checks=qa,sha=R.sha(D/f'req_{tag}.npz'))));print('EVAL',tag,len(ix),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else ev(m,int(sys.argv[2]),int(sys.argv[3]))
