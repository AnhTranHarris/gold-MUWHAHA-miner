import run06 as A
import numpy as np,pandas as pd,ctypes as C,json,sys
D,R,V,U,H,B=A.D,A.R,A.V,A.U,A.H,A.B;A0=A.A;ptr=A.ptr;LAT=A.LAT
L=C.CDLL(str(D/'progress.so'));L.play.argtypes=[C.c_void_p,C.c_int]+[C.c_void_p]*24+[C.c_int]+[C.c_void_p]*9
# after N: f,s,off,ord,ref,grp,x,trend,age,p,rp,req,fo,val,k,arr,bf,bv,bk,wit,opt,optv,gate =23 pointers (correct below)
L.play.argtypes=[C.c_void_p,C.c_int]+[C.c_void_p]*23+[C.c_int]+[C.c_void_p]*9

def fitmix(z,t,kind):
 X=A.design(z,t,kind);co=[];known=z['k'].all(2).astype(bool);cross=z['arr']>=0;v=z['val'].min(2)/100.;hit=z['hit'].all(2);attempt=cross|known
 for g in range(4):
  u=z['gr']==g;xx=X[u];c=np.zeros((X.shape[1],A0,6),'f4')
  for a in range(A0):
   k=known[u,a];cr=cross[u,a];at=attempt[u,a];y=v[u,a];c[:,a,0]=V.ridge(xx[k],np.clip(y[k],-15,15).astype('f4')[:,None])[:,0]
   # verified capture on attempted population, unresolved is not asserted successful. separate coverage.
   c[:,a,1]=V.ridge(xx,hit[u,a,None].astype('f4'))[:,0];c[:,a,2]=V.ridge(xx,k[:,None].astype('f4'))[:,0]
   c[:,a,3]=V.ridge(xx[at],cr[at,None].astype('f4'))[:,0]
   c[:,a,4]=V.ridge(xx[k&cr],np.clip(y[k&cr],-15,15).astype('f4')[:,None])[:,0]
   c[:,a,5]=V.ridge(xx[k&~cr],np.clip(y[k&~cr],-15,15).astype('f4')[:,None])[:,0]
  co.append(c)
 # separate time-to-arrival model conditional on observed crossing; log1p to tame tail, no mean imputation for no arrival
 ti=[]
 for g in range(4):
  u=z['gr']==g;xx=X[u];c=np.zeros((X.shape[1],A0),'f4')
  for a in range(1,A0):
   k=cross[u,a];c[:,a]=V.ridge(xx[k],np.log1p(z['arr'][u,a][k]).astype('f4')[:,None])[:,0]
  ti.append(c)
 return np.array(co),np.array(ti)

def predict(z,t,c,ti,kind):
 X=A.design(z,t,kind);p=np.zeros((len(X),A0,6),'f4');tm=np.zeros((len(X),A0),'f4')
 for g in range(4):
  u=z['gr']==g;p[u]=(X[u]@c[g].reshape(len(c[g]),-1)).reshape(-1,A0,6);tm[u]=np.expm1(np.clip(X[u]@ti[g],0,np.log1p(26500)))
 pc=np.clip(p[:,:,3],0,1);p[:,:,1]=np.minimum(pc,np.clip(p[:,:,1],0,1));p[:,:,2]=np.clip(p[:,:,2],0,1);p[:,:,5]=pc*p[:,:,4]+(1-pc)*p[:,:,5];p[:,:,5]=np.where(np.arange(A0)==0,p[:,:,0],p[:,:,5]);p[:,:,3]=tm;p[:,:,4]=pc;return np.ascontiguousarray(p)

def calibrate(z,p):
 tab=np.zeros((4,A0,5),'f4');n=np.zeros_like(tab);y=z['hit'].all(2)
 for g in range(4):
  for a in range(A0):
   for b in range(5):
    u=(z['gr']==g)&(np.minimum(4,(p[:,a,1]*5).astype(int))==b);count=u.sum();n[g,a,b]=count;tab[g,a,b]=(y[u,a].sum()+20*p[u,a,1].mean() if count else 0)/(count+20) if count else (b+.5)/5
 return tab,n

def apply(z,p,tab):
 p=p.copy();b=np.minimum(4,(p[:,:,1]*5).astype(int));p[:,:,1]=np.minimum(p[:,:,4],tab[z['gr'][:,None],np.arange(A0)[None,:],b]);return p

def replay(q,z,p,rp,gate,mode):
 n=len(z['f']);row=np.full(n,-1,'i4');ac=row.copy();fo=z['bf'].copy();val=z['bv'].copy();k=z['bk'].copy();cf=np.zeros(n,'f4');progress=np.zeros(n,'i4');stats=np.zeros(4,'i8');r=z['r'];f=z['f'];rr=f+np.maximum(r,0);safe=np.minimum(rr,len(q)-1);req=np.where((r>0)&(rr<len(q))&(q['t'][safe]-q['t'][f]<26500),rr,-26501).astype('i4')
 gr=np.ascontiguousarray(z['gr'],'i4');tr=np.ascontiguousarray(z['trend'],'f4');age=np.ascontiguousarray(z['age'],'i4');gate=np.ascontiguousarray(gate,'f4');rp=np.ascontiguousarray(rp,'f4');x=np.ascontiguousarray(z['x'],'f4');p=np.ascontiguousarray(p,'f4');L.play(ptr(q),n,*map(ptr,(f,z['s'],z['off'],z['ord'],r,gr,x,tr,age,p,rp,z['req'],z['fo'],z['val'],z['k'],z['arr'],z['bf'],z['bv'],z['bk'],z['wit'],z['opt'],z['optv'],gate)),mode,*map(ptr,(row,ac,req,fo,val,k,cf,progress,stats)))
 return dict(row=row,act=ac,fo=fo,val=val,k=k,cf=cf,req=req,progress=progress,stats=stats)

MODES=[('direct',0,0),('mixture',0,1),('ledger',2,1),('actual',2,2),('dual',2,3)]
def fitmonth(m):
 q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.60,.77]];sf,ss,sr=V.read(m-1,'source',q,g);rng=np.random.default_rng(m+606);pool=np.flatnonzero(q['t'][sf]<a-32000);ix=np.sort(rng.choice(pool,min(700,len(pool)),False));z=A.prepare(q,sf,ss,sr,ix);tc,_=A.teacher(q,z);del z
 pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(1300,len(pool)),False));z=A.prepare(q,f,s,r,ix);co={i:fitmix(z,tc,i) for i in (0,2)};rc=A.fitref(z,tc);del z
 ix=B.pick(q,f,np.flatnonzero((q['t'][f]>=b)&(q['t'][f]<c-32000)),650,m+6061);z=A.prepare(q,f,s,r,ix);tabs={i:calibrate(z,predict(z,tc,*co[i],i)) for i in (0,2)};del z
 ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=c),1100,m+6062);z=A.prepare(q,f,s,r,ix);p={i:apply(z,predict(z,tc,*co[i],i),tabs[i][0]) for i in (0,2)};rp=A.predref(z,tc,rc);gate={};rows=[]
 for nm,ki,mode in MODES:
  gg=[1e6,1.1,1e6,1.1]
  for role in (0,1):
   best=0
   for th,pr in [(0.03,.08),(.10,.15),(.20,.25),(.30,.35),(.5,.45)]:
    tmp=[1e6,1.1,1e6,1.1];tmp[role*2:role*2+2]=[th,pr];o=replay(q,z,p[ki],rp,tmp,mode);ss=A.score(q,z,o);w=min(a['delta'] for a in ss);rows.append(dict(policy=nm,role=role,th=th,prob=pr,worst=w,**ss[0]));
    if w>best and ss[0]['selected']>=5 and max(a['lost'] for a in ss)==0 and all(a['large_lost']<=a['large_gain']+2 for a in ss):best=w;gg[role*2:role*2+2]=[th,pr]
  gate[nm]=gg
 np.savez_compressed(D/f'progress_model_{m}.npz',teacher=tc,rc=rc,**{f'{i}_{key}':v for i in (0,2) for key,v in zip(['co','ti','tab','n'],(*co[i],*tabs[i]))});(D/f'progress_gate_{m}.json').write_text(json.dumps(gate));pd.DataFrame(rows).to_csv(D/f'progress_cal_{m}.csv',index=False);print('PROGRESS FIT',m,gate,flush=True)

def ev(m,ci,stage):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);ix=A.alloc(q,f,m,ci,stage);z=A.prepare(q,f,s,r,ix);mod=np.load(D/f'progress_model_{m}.npz');tc=mod['teacher'];p={i:apply(z,predict(z,tc,mod[f'{i}_co'],mod[f'{i}_ti'],i),mod[f'{i}_tab']) for i in (0,2)};rp=A.predref(z,tc,mod['rc']);gate=json.loads((D/f'progress_gate_{m}.json').read_text());rows=[];out={'ix':ix};fore=[];qa=0
 for nm,ki,mode in MODES+[('dual_challenge',2,3)]:
  gg=gate.get(nm,[.30,.35,.30,.35]);o=replay(q,z,p[ki],rp,gg,mode);ss=A.score(q,z,o);rows.extend(dict(policy=nm,**x) for x in ss);out[nm]=o['req'];out[nm+'_act']=o['act'];out[nm+'_progress']=o['progress'];out[nm+'_conf']=o['cf'];req=o['req'];tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][z['f']]-req-1);start=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'))
  for li,l in enumerate(LAT):
   e=np.maximum(start,np.searchsorted(q['t'],rt+l));ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][z['f']];ok=(e<len(q))&(g[ee]==g[z['f']])&(age<30000);v=np.where(z['s']==0,q['b'][ee]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][ee]-2);assert ss[li]['known']==ok.sum() and ss[li]['cash']==v[ok].sum();qa+=1
 for ki,nm in [(0,'actual'),(2,'ledger')]:
  for a in [2,3,4,5,8,9,10,11]:
   u=(z['age']<5000)&(z['x'][:,0]*100<A.TAR[a-1]);hit=z['hit'][u,a].all(1);pr=p[ki][u,a,1];cr=z['arr'][u,a]>=0;tm=p[ki][u,a,3];actual=z['arr'][u,a];fore.append(dict(policy=nm,action=a,n=len(hit),verified=int(hit.sum()),observed_cross=int(cr.sum()),unknown=int((~z['k'][u,a].all(1)).sum()),pred=float(pr.sum()),brier=float(((pr-hit)**2).sum()),arrival_abs_error=float(np.abs(tm[cr]-actual[cr]).sum())))
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage).to_csv(D/f'progress_score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'progress_forecast_{tag}.csv',index=False);np.savez_compressed(D/f'progress_req_{tag}.npz',**out);(D/f'progress_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),checks=qa,sha=R.sha(D/f'progress_req_{tag}.npz'))));print('PROGRESS EVAL',tag,len(ix),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else ev(m,int(sys.argv[2]),int(sys.argv[3]))
