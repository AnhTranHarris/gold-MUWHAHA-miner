import os,sys,pathlib,json,hashlib,ctypes as C
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent.parent/'HFT03'));import run03 as A
V,H,R=A.V,A.H,A.R;ptr=A.ptr;P=A.P;I=A.I
L=C.CDLL(str(D/'exit.so'));L.labels.argtypes=[P,I,P,P,P,P,I]+[P]*5;L.replay.argtypes=[P,I,P,P,P,I,P,P,P,P,P,I]+[P]*9
NA=17;LAT=[0,250,1000];DUR=np.array([0,100,250,500,1000,2000,4000,2000,5000,8000,14000,30000,30000,30000,30000,30000,0]);F=np.r_[0:44,56:96];BOUND=np.array([100,250,500,1000,2000,4000,5000,8000,14000,21000]);
def basis(x):
 b=np.tanh(x[:,F]);return np.column_stack([np.ones(len(b)),b,b[:,:8]**2,b[:,0:1]*b[:,1:8]]).astype('f4')
def get(q,f,s,r,ix):
 z=H.extract(q,f[ix],s[ix],False);z['ix']=ix;z['original']=r[ix].copy();z['r']=np.full(len(ix),-1,'i4');z['ref']=z['r'].copy();z['ax']=np.zeros((len(ix),96),'f4');z['first']=np.zeros_like(z['ax']);z['valid']=np.zeros(len(ix),bool)
 for i in range(len(ix)):
  lo,hi=z['off'][i:i+2];oo=z['o'][lo:hi];age=q['t'][z['f'][i]+oo]-q['t'][z['f'][i]];j=np.flatnonzero((age>=24500)|((z['original'][i]>0)&(oo==z['original'][i])))
  if hi>lo:z['first'][i]=z['x'][lo]
  if len(j):z['ref'][i]=oo[j[0]]
  j=np.flatnonzero((age>=500)|((z['original'][i]>0)&(oo==z['original'][i])))
  if len(j):
   at=lo+j[0];z['r'][i]=z['o'][at];z['ax'][i]=z['x'][at];z['valid'][i]=True
 x=z['ax'];z['group']=np.ascontiguousarray(2*z['s']+(x[:,0]>0),'i4');z['trend']=np.ascontiguousarray(np.sign(x[:,24])*3+np.sign(x[:,36]),'i4');z['bin']=np.ascontiguousarray(np.clip(np.floor(x[:,0]*2),-6,6),'i4');return z

def labels(q,z):
 n=len(z['f']);req=np.full((n,NA),-1,'i4');fo=np.full((n,NA,3),-1,'i4');v=np.zeros_like(fo);k=np.zeros(fo.shape,'u1');w=np.full(n,-1,'i4');L.labels(ptr(q),len(q),ptr(z['f']),ptr(z['s']),ptr(z['r']),ptr(z['ref']),n,*map(ptr,(req,fo,v,k,w)));return req,fo,v,k,w

def teacher(q,g,m,cut):
 f,s,r=V.read(m,'source',q,g);ix=np.flatnonzero(q['t'][f]<cut-32000);ix=np.sort(np.random.default_rng(4100+m).choice(ix,min(3500,len(ix)),replace=False));z=H.extract(q,f[ix],s[ix],False);i=z['i'];rr=r[ix];end=f[ix]+rr+1;cash=np.where(s[ix]==0,q['b'][end]-q['a'][f[ix]]-2,q['b'][f[ix]]-q['a'][end]-2);age=q['t'][end[i]]-q['t'][z['f'][i]+z['o']];ok=(z['o']<=rr[i])&(z['o']%5==1)&(q['t'][end[i]]-q['t'][z['f'][i]]<30000)&(cash[i]>0);group=2*z['s'][i]+(z['x'][:,0]>0);b=np.searchsorted(BOUND,age,side='left');Y=np.column_stack([np.eye(11)[b],cash[i]>=100,cash[i]>=200,cash[i]>=300,cash[i]>=500,np.clip(cash[i]/100,0,15)]).astype('f4');co={};rows=[]
 for gr in range(4):
  u=np.flatnonzero(ok&(group==gr));co[gr]=V.ridge(basis(z['x'][u]),Y[u]);rows.append(dict(group=gr,paths=len(np.unique(i[u])),events=len(u),high=int((cash[i[u]]>=200).sum()),mean_remaining_ms=float(age[u].mean()) if len(u) else 0))
 return co,rows

def teachpred(x,g,tc):
 p=np.zeros((len(x),16),'f4')
 for gr in range(4):
  u=np.flatnonzero(g==gr);p[u]=basis(x[u])@tc[gr]
 p[:,:11]=np.maximum(0,p[:,:11]);p[:,:11]/=np.maximum(1e-6,p[:,:11].sum(1,keepdims=True));p[:,11:15]=np.clip(p[:,11:15],0,1);return p

def design(z,tc):
 x=z['ax'];g=z['group'];p=teachpred(x,g,tc);first=teachpred(z['first'],2*z['s']+(z['first'][:,0]>0),tc);return np.column_stack([basis(x),p,first,p-first]).astype('f4'),p

def fitmodel(q,z,lab,tc,mask):
 X,t=design(z,tc);r,fo,v,k,w=lab;models={}
 for gr in range(4):
  u=np.flatnonzero(mask&(z['group']==gr)&z['valid']);xx=X[u];c=np.zeros((X.shape[1],NA,7),'f4');cov=np.zeros((X.shape[1],NA),'f4')
  for a in range(NA):
   known=k[u,a].all(1)&k[u,16].all(1);d=(v[u,a]-v[u,16]).min(1)/100;gain=(v[u,a].min(1)>=200).astype(float)-(v[u,16].min(1)>=200);Y=np.column_stack([np.clip(d,-15,15),(v[u,a,0]-v[u,16,0])>=10,gain,np.clip(v[u,a].min(1)/100,-15,15),np.maximum(0,-d)*(v[u,16].min(1)>=200), ((v[u,16,0]>=np.array([100,200,300,500])[a-12]) if 12<=a<=15 else np.exp(-np.abs((q['t'][np.clip(fo[u,16,0],0,len(q)-1)]-q['t'][z['f'][u]+z['r'][u]])-DUR[a])/max(250.,DUR[a]*.3))),np.zeros(len(u))]).astype('f4');c[:,a]=V.ridge(xx[known],Y[known]);cov[:,a]=V.ridge(xx,known[:,None].astype('f4'))[:,0]
  models[gr]=(c,cov)
 return models

def pred(z,tc,models):
 X,t=design(z,tc);p=np.zeros((len(X),NA,7),'f4');
 for gr in range(4):
  u=np.flatnonzero(z['group']==gr);c,k=models[gr];v=(X[u]@c.reshape(len(c),-1)).reshape(-1,NA,7);p[u,:,0]=v[:,:,0];p[u,:,1]=np.clip(v[:,:,1],0,1);p[u,:,2]=np.clip(X[u]@k,0,1);p[u,:,4]=v[:,:,2];p[u,:,5]=v[:,:,4];p[u,:,6]=np.clip(v[:,:,5],0,1)
 # probability mass of nearby teacher exit-time bins; target contracts may close anywhere in their horizon.
 for a in range(NA-1):
  b=min(10,np.searchsorted(BOUND,DUR[a]));p[:,a,3]= (t[:,11] if a==12 else t[:,12] if a==13 else t[:,13] if a==14 else t[:,14]) if a>=12 else t[:,:b+1].sum(1) if a in [7,8] else t[:,max(0,b-1):min(11,b+2)].sum(1)
 return p

def replay(q,z,lab,p,gate,mode):
 n=len(z['f']);out=np.full(n,-1,'i4');a=np.zeros(n,'i1');conf=np.zeros(n,'f4');dg=np.zeros(4,'i8');gate=np.ascontiguousarray(gate,'f4');L.replay(ptr(q),len(q),ptr(z['f']),ptr(z['s']),ptr(z['r']),n,*map(ptr,(z['group'],z['trend'],z['bin'],p,gate)),mode,*map(ptr,(*lab,out,a,conf,dg)));return out,a,conf,dg

def strictgrade(q,g,z,r,lat):
 f=z['f'];rr=f+np.maximum(r,0);safe=np.clip(rr,0,len(q)-1);e=np.maximum(rr+1,np.searchsorted(q['t'],q['t'][safe]+lat)) if lat else rr+1;ee=np.clip(e,0,len(q)-1);age=q['t'][ee]-q['t'][f];ok=(r>0)&(e<len(q))&(g[ee]==g[f]);k=ok&(age<30000);v=np.where(z['s']==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2);return v,k,ok&(age>=30000),age

def score(q,g,z,r,lat):
 b,bk,bl,ba=strictgrade(q,g,z,z['ref'],lat);v,k,late,age=strictgrade(q,g,z,r,lat);common=bk&k;return dict(n=len(r),known=int(k.sum()),cash=int(v[k].sum()),delta=int((v-b)[common].sum()),lost=int((bk&~k).sum()),new=int((~bk&k).sum()),late=int(late.sum()),no_request=int((r<=0).sum()),max_fill_ms=int(age[k].max()) if k.any() else 0,win=int((k&(v>0)).sum()),large=int((k&(v>=200)).sum()),large_lost=int((common&(b>=200)&(v<200)).sum()),large_gain=int((common&(b<200)&(v>=200)).sum()),grosswin=int(v[k&(v>0)].sum()),grossloss=int(v[k&(v<=0)].sum()),changed=int((r!=z['ref']).sum()))

def blocks(q,f,m,ci,stage):
 b=q['t'][f]//1800000;u,n=np.unique(b,return_counts=True);order=np.random.default_rng(140400+m*19+ci).permutation(len(u));chosen=[];result=[];j=0
 for lim in [450,1800,4000]:
  out=[];total=0
  while j<len(order) and total<lim:
   k=order[j];j+=1;out.append(u[k]);total+=n[k]
  result.append(np.array(out,dtype='i8'))
 bb=result[stage];return np.flatnonzero(np.isin(b,bb)),bb

def fit(m):
 q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.65,.82]];tc,ts=teacher(q,g,m-1,a);pd.DataFrame(ts).to_csv(D/f'teacher_{m}.csv',index=False)
 pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(np.random.default_rng(401+m).choice(pool,min(6500,len(pool)),replace=False));z=get(q,f,s,r,ix);lab=labels(q,z);model=fitmodel(q,z,lab,tc,np.ones(len(ix),bool))
 # Separate probability calibration subset: empirical bin shrinkage on robust outcome.
 pool=np.flatnonzero((q['t'][f]>=b)&(q['t'][f]<c-32000));ix=np.sort(np.random.default_rng(402+m).choice(pool,min(2500,len(pool)),replace=False));cal=get(q,f,s,r,ix);lb=labels(q,cal);p=pred(cal,tc,model);tab=np.zeros((4,NA,5),'f4');counts=np.zeros_like(tab);truth=(lb[2][:,:,0]-lb[2][:,16:17,0])>=10;known=lb[3].all(2)&lb[3][:,16:17].all(2)
 for gr in range(4):
  for ac in range(NA):
   for bb in range(5):
    u=(cal['group']==gr)&known[:,ac]&(np.minimum(4,(p[:,ac,1]*5).astype(int))==bb);counts[gr,ac,bb]=u.sum();tab[gr,ac,bb]=(truth[u,ac].sum()+20*(bb+.5)/5)/(u.sum()+20)
 pool=np.flatnonzero(q['t'][f]>=c);b0=q['t'][f]//1800000;uu=np.unique(b0[pool]);rng=np.random.default_rng(403+m);bs=[];n=0
 for v in rng.permutation(uu):
  bs.append(v);n+=(b0==v).sum()
  if n>=3000:break
 ix=np.flatnonzero(np.isin(b0,bs));cal=get(q,f,s,r,ix);lb=labels(q,cal);p=applycal(cal,pred(cal,tc,model),tab);gates={};rows=[]
 for mode in range(4):
  # independent profitable and nonpositive gates; no forced participation
  gg=[1e6]*4
  for role in [0,1]:
   best=0
   for t in [0,.10,.25,.5]:
    gate=[t if i%2==role else 1e6 for i in range(4)];rr,ac,cf,dg=replay(q,cal,lb,p,gate,mode);ss=[score(q,g,cal,rr,l) for l in LAT];v=min(s['delta'] for s in ss);changed=ss[0]['changed'];rows.append(dict(mode=mode,role=role,threshold=t,worst=v,changed=changed,loss=max(s['lost'] for s in ss),large=ss[0]['large_lost']-ss[0]['large_gain']))
    if changed>=5 and v>best and max(s['lost'] for s in ss)==0 and ss[0]['large_lost']<=ss[0]['large_gain']+2:best=v;gg[role]=gg[role+2]=t
  gates[str(mode)]=gg
 np.savez_compressed(D/f'model_{m}.npz',**{f't{gr}':tc[gr] for gr in tc},**{f'm{gr}_{j}':v for gr,ar in model.items() for j,v in enumerate(ar)},tab=tab,counts=counts);(D/f'gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);print('FIT',m,gates,flush=True)

def applycal(z,p,tab):
 b=np.minimum(4,(p[:,:,1]*5).astype(int));p[:,:,1]=tab[z['group'][:,None],np.arange(NA)[None,:],b];return np.ascontiguousarray(p,'f4')

def evaluate(m,ci,st):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);ix,bb=blocks(q,f,m,ci,st);z=get(q,f,s,r,ix);lb=labels(q,z);mod=np.load(D/f'model_{m}.npz');tc={gr:mod[f't{gr}'] for gr in range(4)};co={gr:tuple(mod[f'm{gr}_{j}'] for j in range(2)) for gr in range(4)};p=applycal(z,pred(z,tc,co),mod['tab']);gate=json.loads((D/f'gate_{m}.json').read_text());out={'original':z['original'],'strict_reference':z['ref']};rows=[];qa=0;pc=0
 for mode,name in enumerate(['cash','teacher','actual','dual']):
  rr,ac,cf,dg=replay(q,z,lb,p,gate[str(mode)],mode);out[name]=rr;out[name+'_action']=ac;out[name+'_confidence']=cf
  for l in LAT:rows.append(dict(policy=name,lat=l,actual_records=int(dg[0]),corrective_records=int(dg[1]),actual_clock_hits=int(dg[2]),corrective_clock_hits=int(dg[3]),**score(q,g,z,rr,l)))
 for name in ['original','strict_reference']:
  for l in LAT:rows.append(dict(policy=name,lat=l,**score(q,g,z,out[name],l)))
 # verify exact prefix at anchors and independent executable fills including strict deadline.
 for i in np.random.default_rng(m*31+ci+st).choice(np.flatnonzero(z['valid']),min(20,z['valid'].sum()),replace=False):
  f0=z['f'][i];j=f0+z['r'][i];zz=H.extract(q[:j+1],z['f'][i:i+1],z['s'][i:i+1],False);np.testing.assert_array_equal(zz['x'][-1],z['ax'][i]);pc+=96
  for a in range(NA):
   for li,l in enumerate(LAT):
    vv,kk,ll,age=strictgrade(q,g,{'f':z['f'][i:i+1],'s':z['s'][i:i+1]},lb[0][i:i+1,a],l);assert bool(kk[0])==bool(lb[3][i,a,li]);assert not kk[0] or vv[0]==lb[2][i,a,li];qa+=1
 # reliability of selected extension confidence only, versus nominal realized ≥10c improvement
 for name in ['teacher','actual','dual']:
  ac=out[name+'_action'];rr=out[name];v,k,_,_=strictgrade(q,g,z,rr,0);b,bk,_,_=strictgrade(q,g,z,z['ref'],0);u=(ac!=16)&k&bk;conf=out[name+'_confidence'];out[name+'_conftruth']=((v-b)>=10)&u;out[name+'_confknown']=u
 tag=f'{m}_{ci}_{st}';pd.DataFrame(rows).assign(month=m,ci=ci,stage=st).to_csv(D/f'score_{tag}.csv',index=False);np.savez_compressed(D/f'req_{tag}.npz',ix=ix,blocks=bb,**out);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),prefix=pc,fill_checks=qa,hash=hashlib.sha256((D/f'req_{tag}.npz').read_bytes()).hexdigest())));print('EVAL',tag,len(ix),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fit(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]))
