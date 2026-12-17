import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.environ.get('DDEI_RAW','/tmp/ddei07raw'))
import sys,pathlib,ctypes as C,io,zipfile,json,hashlib
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'DDEI07'));import run as A
R=A.R;P=C.c_void_p;ptr=lambda a:a.ctypes.data
L=C.CDLL(str(D/'engine.so'));L.extract.argtypes=[P,C.c_int,P,P,C.c_int]+[P]*7
K=8;DIMS=46;H=3;LL=3;YD=14;AGES=np.array([1,3,5,8,12,18,24,28]);LEVEL=np.array([25,50,100,200]);LAT=R.LAT;FAMS=['cash_dp','reserve_dp','entry_dp','ledger_dp'];W=R.W/'11';W.mkdir(exist_ok=True)

def trace(m,c,f,s):
 # Exact historical entry features, no future outcomes. Unknown trace explicitly marked.
 out=np.zeros((len(f),19),'f4');out[:,0]=0
 if c not in ['R99 broad','R61 broad']:return out
 with zipfile.ZipFile(next(B.glob('HybridGate_H06R_CYCLE4P_4S*zip'))) as z:
  with np.load(io.BytesIO(z.read(f'H06R4P/trace_{m}.npz'))) as t:unified=c=='R99 broad' and not t['fallback'][0];
  if unified:
   with np.load(io.BytesIO(z.read(f'H06R4P/trace_{m}.npz'))) as t:
    idx=np.searchsorted(t['f'],f);assert np.array_equal(t['f'][idx],f) and np.array_equal(t['side'][idx],s);j=np.arange(len(f));x=t['margin'][idx];out[:,0]=1;out[:,1]=1;out[:,2]=t['capacity'][idx]/6;out[:,3]=(t['parent'][idx]==s);out[:,4]=(t['parent'][idx]<0);out[:,5:7]=np.column_stack((x[j,s],x[j,1-s]));out[:,7:9]=t['actual'][idx,s,:];out[:,9:11]=t['actual'][idx,1-s,:];out[:,11]=t['virtual'][idx,s];out[:,12]=t['virtual'][idx,1-s];return np.nan_to_num(np.clip(out,-8,8))
 with zipfile.ZipFile(next(B.glob('HybridGate_H06R_CYCLE4T_R61*zip'))) as z:
  with np.load(io.BytesIO(z.read(f'H06R4T/trace_{m}.npz'))) as t:
   idx=np.searchsorted(t['f'],f);assert np.array_equal(t['f'][idx],f) and np.array_equal(t['side'][idx],s);out[:,0]=1;out[:,2]=t['population'][idx];out[:,3]=(t['base'][idx]==s);out[:,4]=t['expert'][idx]/4.;out[:,5:9]=t['score'][idx]*(1-2*s[:,None]);out[:,9:11]=t['prob'][idx];out[:,11]=t['margin'][idx];out[:,12]=np.isfinite(t['margin'][idx]);out[np.arange(len(f)),13+t['formation'][idx]]=1;out[:,17]=np.isfinite(t['score'][idx]).all(1);out[:,18]=1
 return np.nan_to_num(np.clip(out,-8,8))

def scan(q,f,s):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');n=len(f);x=np.zeros((n,K,DIMS),'f4');o=np.full((n,K),-1,'i4');v=np.zeros((n,K,LL),'i4');k=np.zeros((n,K,LL),'i1');y=np.zeros((n,K,H,LL,YD),'i4');yk=np.zeros((n,K,H,LL),'i1');rel=np.full(n,9,'i1');L.extract(ptr(q),len(q),ptr(f),ptr(s),n,*map(ptr,(x,o,v,k,y,yk,rel)));return x,o,v,k.astype(bool),y,yk.astype(bool),rel

def make(m,c,q,gap,f,s,r,ix):
 f=f[ix];s=s[ix];r=r[ix];x,o,v,k,y,yk,rel=scan(q,f,s);t=trace(m,c,f,s);base=[];bk=[]
 for l in LAT:
  a,b=R.grade(q,gap,f,s,r,l);base.append(a);bk.append(b)
 return dict(f=f,s=s,r=r,ix=ix,x=x,o=o,v=v,k=k,y=y,yk=yk,rel=rel,trace=t,base=np.stack(base,1),bk=np.stack(bk,1),time=q['t'][f])

def source_or_frozen(m,c,q,gap):
 if c=='source':return R.source(m,q,gap)
 f,s,r=R.frozen(m,c,q);d=R.load_entries(m,c);assert np.array_equal(q['b'][f],d['fill_bid_cents']) and np.array_equal(q['a'][f],d['fill_ask_cents']);return f,s,r,len(f)

def indices(m,ci,n):
 old=np.r_[*A.choose_indices(m,ci,n),R.sample(m,ci,n,'fit'),R.sample(m,ci,n,'wide')];av=np.setdiff1d(np.arange(n),old);p=np.random.default_rng(111100+m*100+ci).permutation(av);a=5000 if ci==0 else 2500 if ci==4 else 0;b=1800 if ci==0 else 1000 if ci==4 else 600;c=5000 if ci==0 else 2500 if ci==4 else 1800;return [np.sort(p[:a]),np.sort(p[a:a+b]),np.sort(p[a+b:a+b+c])]

def rawfeat(z,k,ix,fam):
 a=z['x'][ix,k,:12] if fam=='cash_dp' else z['x'][ix,k];a=np.tanh(a).astype('f4');
 if fam=='entry_dp':a=np.column_stack((a,np.tanh(z['trace'][ix]))).astype('f4')
 return A.basis(a)
# Conditional marginal survival functions of executable reserve/risk and race order (no claim of joint distribution).
def targets(y):
 g=y[...,0]/100.;a=y[...,1]/100.;return np.concatenate((np.minimum(g,15)[...,None],np.minimum(a,15)[...,None],g[...,None]>=LEVEL/100.,a[...,None]>=LEVEL/100.,y[...,2:6]==1,y[...,2:6]==-1),axis=-1).astype('f4')
FD=18

def fit_fore(z,k,side,mask,fam,pre=False):
 # three horizons x 3 latency, independently fit on observed covered labels.
 ix=np.flatnonzero(mask&(z['s']==side)&(z['o'][:,k]>0));
 if pre:ix=ix[z['o'][ix,k]<z['r'][ix]]
 X=rawfeat(z,k,ix,fam);out=[];Y=targets(z['y'][ix,k]);
 for h in range(H):
  for l in range(LL):
   v=z['yk'][ix,k,h,l];out.append(A.ridge(X[v],Y[v,h,l]))
 return np.stack(out)

def forepred(z,k,ix,fam,coef):
 X=rawfeat(z,k,ix,fam);a=np.stack([X@w for w in coef],axis=1).reshape(-1,H,LL,FD);a[...,:2]=np.clip(a[...,:2],0,15);a[...,2:]=np.clip(a[...,2:],0,1)
 for j in (2,6,10,14):a[...,j:j+4]=np.minimum.accumulate(a[...,j:j+4],axis=-1)
 return a

def basis(z,k,ix,fam,heads,teacher):
 X=rawfeat(z,k,ix,fam)
 if fam=='cash_dp':return X
 a=forepred(z,k,ix,fam,heads);# forecasts are fixed earlier segment, three horizons, nominal + 1s
 p=a[:,:,[0,2],:].reshape(len(ix),H*2*FD);p=np.tanh(p)
 if fam=='ledger_dp':
  b=forepred(z,k,ix,'reserve_dp',teacher);p=np.column_stack((p,np.tanh(b[:,:,[0,2],:].reshape(len(ix),H*2*FD))))
 return np.column_stack((X,p)).astype('f4')

def fit(z,src):
 days=np.unique(z['time']//86400000);c1=days[max(1,int(len(days)*.35))]*86400000;c2=days[max(2,int(len(days)*.70))]*86400000;early=z['time']<c1-32000;train=(z['time']>=c1)&(z['time']<c2-32000);teachers={};heads={};mods={}
 for k in range(K):
  for s in (0,1):
   teachers[k,s]=fit_fore(src,k,s,src['time']<c1-32000,'reserve_dp',True)
   for fam in FAMS[1:]:heads[fam,k,s]=fit_fore(z,k,s,early,fam)
 # backwards fitted policy, close vs continuation to next observed landmark; no reference action used in fitting.
 for fam in FAMS:
  vnext=np.zeros((len(z['f']),LL),'i4');knext=np.zeros_like(vnext,bool)
  for k in range(K-1,-1,-1):
   seen=z['o'][:,k]>0;close=np.ones(len(z['f']),bool)
   if k<K-1:
    for s in (0,1):
     ix=np.flatnonzero(seen&train&(z['s']==s));X=basis(z,k,ix,fam,heads.get((fam,k,s)),teachers[k,s]);both=z['k'][ix,k].all(1)&knext[ix].all(1);dv=(vnext[ix]-z['v'][ix,k])/100.;Y=np.column_stack((np.clip(dv,-15,15),np.clip(np.minimum(dv,0),-15,0),(dv<-.5).astype('f4')));co=A.ridge(X[both],Y[both].astype('f4'));ck=A.ridge(X,knext[ix].all(1)[:,None].astype('f4'));mods[fam,k,s]=(co,ck)
     v=X@co;cov=np.clip((X@ck).ravel(),0,1);benefit=v[:,:3].min(1)
     if fam!='cash_dp':benefit+=.20*np.minimum(v[:,3:6].min(1),0)-.10*np.clip(v[:,6:9].max(1),0,1)
     close[ix]=~((benefit>0)&(cov>=.90))
   # Only training rows matter to recursive targets. Missing observation preserves next later observed action.
   j=seen&close;vnext[j]=z['v'][j,k];knext[j]=z['k'][j,k]
 return heads,teachers,mods,int(c2)

def predict(z,fam,heads,teachers,mods):
 val=np.full((len(z['f']),K),-1e6,'f4');cv=np.zeros_like(val);forecast=[]
 for k in range(K-1):
  for s in (0,1):
   ix=np.flatnonzero((z['s']==s)&(z['o'][:,k]>0));X=basis(z,k,ix,fam,heads.get((fam,k,s)),teachers[k,s]);co,ck=mods[fam,k,s];v=X@co;cov=np.clip((X@ck).ravel(),0,1);benefit=v[:,:3].min(1)
   if fam!='cash_dp':benefit+=.20*np.minimum(v[:,3:6].min(1),0)-.10*np.clip(v[:,6:9].max(1),0,1)
   val[ix,k]=benefit;cv[ix,k]=cov
   if fam!='cash_dp':
    p=forepred(z,k,ix,fam,heads[fam,k,s]);y=targets(z['y'][ix,k]);mask=z['yk'][ix,k];
    # aggregated by horizon, latency and target type; record squared forecast errors for binary events.
    for h in range(H):
     for l in range(LL):
      ok=mask[:,h,l];d=p[ok,h,l]-y[ok,h,l];forecast.append(dict(age=int(AGES[k]),side=s,h=h,lat=LAT[l],n=int(ok.sum()),reserve_abs=float(np.abs(d[:,:2]).sum()),tail_sq=float((d[:,2:10]**2).sum()),race_sq=float((d[:,10:18]**2).sum())))
 return val,cv,forecast

def action(z,val,cv,thr,overlay=True):
 seen=z['o']>0;role=z['x'][:,:,0]>0
 if overlay:
  # Pre-reference intervention only; absence of future execution does not suppress request.
  close=seen&((z['r'][:,None]<=0)|(z['o']<z['r'][:,None]))&(cv>=.90)&(-val>np.where(role,thr[1],thr[0]));close[:,-1]=False;idx=np.argmax(close,axis=1);return np.where(close.any(1),z['o'][np.arange(len(idx)),idx],z['r']).astype('i4')
 close=seen&((val<=np.where(role,thr[1],thr[0]))|(cv<.90));close[:,-1]=seen[:,-1];idx=np.argmax(close,axis=1);return np.where(close.any(1),z['o'][np.arange(len(idx)),idx],-1).astype('i4')

def score(q,gap,z,r,mask,lat):
 return R.score(q,gap,{**z,'rel':np.where(z['rel']==9,0,z['rel'])},r,mask,lat)

def calibrate(q,gap,z,heads,teachers,mods,cut):
 mask=z['time']>=cut;gates={};rows=[]
 for fam in FAMS:
  v,c,_=predict(z,fam,heads,teachers,mods);g=[]
  for role in (0,1):
   best=0;bt=1e6
   for t in [0,.10,.25,.50,1.]:
    a=[1e6]*2;a[role]=t;r=action(z,v,c,a);sc=[score(q,gap,z,r,mask,l) for l in LAT];worst=min(x['delta'] for x in sc);lost=max(x['lost'] for x in sc);sup=min(x['sup_delta'] for x in sc);n=sc[0]['changes'];rows.append(dict(model=fam,role=role,t=t,worst=worst,sup=sup,lost=lost,n=n));
    if n>=20 and lost==0 and worst>best:best=worst;bt=t
   g.append(bt)
  gates[fam]=g
  # independently calibrated preservation gate, same fitted directional policy
  gb=[]
  for role in (0,1):
   allowed=[a for a in rows if a['model']==fam and a['role']==role and a['n']>=20 and a['lost']==0 and a['sup']>=0 and a['worst']>0]
   gb.append(max(allowed,key=lambda a:a['worst'])['t'] if allowed else 1e6)
  gates[fam+'_preserve']=gb
 return gates,rows

def qa(q,gap,z):
 rng=np.random.default_rng(11);n=0;ec=0;yc=0
 for a in rng.choice(len(z['f']),min(12,len(z['f'])),replace=False):
  f=int(z['f'][a]);s=int(z['s'][a])
  for k in rng.choice(K,2,replace=False):
   o=int(z['o'][a,k]);
   if o<0:continue
   at=f+o;xx,oo,*_=scan(q[:at+1],z['f'][a:a+1],z['s'][a:a+1]);assert oo[0,k]==o;np.testing.assert_array_equal(xx[0,k],z['x'][a,k]);n+=DIMS
   for l,lat in enumerate(LAT):
    v,ok=R.grade(q,gap,np.array([f]),np.array([s]),np.array([o]),lat);assert ok[0]==z['k'][a,k,l];ec+=1
    if ok[0]:assert v[0]==z['v'][a,k,l]
    for h in range(H):
     if not z['yk'][a,k,h,l]:continue
     limit=min(q['t'][f]+30000,q['t'][at]+[2000,5000,30000][h]);end=np.searchsorted(q['t'],limit,side='right');req=np.arange(at,end-1)-f;vv,known=R.grade(q,gap,np.full(len(req),f),np.full(len(req),s),req,lat);ex=np.maximum(req+f+1,np.searchsorted(q['t'],q['t'][req+f]+lat));known&=ex<end;assert known[0];vv=vv[known];dv=vv-vv[0];y=z['y'][a,k,h,l];assert y[0]==dv.max() and y[1]==-dv.min();yc+=2
     for b,bar in enumerate(LEVEL):
      hit=np.flatnonzero(np.abs(dv)>=bar);assert y[2+b]==(np.sign(dv[hit[0]]) if len(hit) else 0);yc+=1
 return n,ec,yc

def main(m):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];fo=[];qa_rows=[];cal=[];dec={};heads={};teacher={};mods={};gates={}
 if m>1:
  with np.load(W/f'fit_{m-1}.npz') as a:z={k:a[k] for k in a.files}
  with np.load(W/f'src_{m-1}.npz') as a:src={k:a[k] for k in a.files}
  heads,teacher,mods,cut=fit(z,src);pq=R.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4');gates,cal=calibrate(pq,pg,z,heads,teacher,mods,cut);del z,src,pq,pg
 for ci,c in enumerate(R.CF+['source']):
  f,s,r,nver=source_or_frozen(m,c,q,gap)
  for kind,ix in zip(['fit','initial','wide'],indices(m,ci,len(f))):
   if len(ix)==0 or (m==1 and kind!='fit'):continue
   z=make(m,c,q,gap,f,s,r,ix);n,ec,yc=qa(q,gap,z);qa_rows.append(dict(month=m,config=c,kind=kind,n=len(ix),events=int((z['o']>0).sum()),prefix=n,execution=ec,labels=yc,verified=nver,strict=int((z['rel']!=9).sum()),label_surfaces=int(z['yk'].sum())))
   if kind=='fit':np.savez(W/(('src' if c=='source' else 'fit')+f'_{m}.npz'),**z);continue
   if c=='source':continue
   mask=np.ones(len(ix),bool);pol={'reference':z['r']}
   for fam in FAMS:
    v,cv,fr=predict(z,fam,heads,teacher,mods);fo.extend(dict(month=m,config=c,kind=kind,model=fam,**a) for a in fr);a,b=gates[fam];pol[fam+'_profit']=action(z,v,cv,[1e6,b]);pol[fam+'_loss']=action(z,v,cv,[a,1e6]);pol[fam+'_combined']=action(z,v,cv,[a,b]);pol[fam+'_standalone']=action(z,v,cv,[0,0],False);a,b=gates[fam+'_preserve'];pol[fam+'_preserve_profit']=action(z,v,cv,[1e6,b]);pol[fam+'_preserve_loss']=action(z,v,cv,[a,1e6]);pol[fam+'_preserve_combined']=action(z,v,cv,[a,b])
   for name,rr in pol.items():
    for lat in LAT:rows.append(dict(month=m,config=c,kind=kind,policy=name,lat=lat,**score(q,gap,z,rr,mask,lat)))
    if name!='reference':jj=np.flatnonzero(rr!=z['r']);dec[c+'_'+kind+'_'+name+'_ix']=ix[jj];dec[c+'_'+kind+'_'+name+'_r']=rr[jj]
   print(m,c,kind,len(ix),flush=True)
 for name,d in [('score',rows),('forecast',fo),('qa',qa_rows),('cal',cal)]:pd.DataFrame(d).to_csv(D/f'{name}_{m}.csv',index=False)
 (D/f'gates_{m}.json').write_text(json.dumps(gates));np.savez_compressed(D/f'decisions_{m}.npz',**dec);np.savez_compressed(D/f'models_{m}.npz',**{f'head_{f}_{k}_{s}':v for (f,k,s),v in heads.items()},**{f'teacher_{k}_{s}':v for (k,s),v in teacher.items()},**{f'model_{f}_{k}_{s}_{j}':a for (f,k,s),v in mods.items() for j,a in enumerate(v)});files=[D/f'{name}_{m}.{ext}' for name,ext in [('score','csv'),('forecast','csv'),('qa','csv'),('cal','csv'),('gates','json'),('decisions','npz'),('models','npz')]];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
