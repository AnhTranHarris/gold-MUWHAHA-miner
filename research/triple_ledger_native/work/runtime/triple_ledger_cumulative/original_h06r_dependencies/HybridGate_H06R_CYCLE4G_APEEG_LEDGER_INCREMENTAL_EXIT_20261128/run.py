import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='1')
import pathlib,sys,ctypes as C,numpy as np,pandas as pd,json,lightgbm as lgb
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R4F'));import run as f4
h=f4.h;P=C.c_void_p;lib=C.CDLL(str(B/'H06R4'/'grid.so'));lib.make.argtypes=[P,C.c_int];lib.make.restype=P;lib.destroy.argtypes=[P];lib.scan.argtypes=[P,P,P,P,C.c_int,P,P,P,P,P,C.c_int];S,F=64,40;CF=f4.CF;LAT=f4.LAT;NA=h.NA;W=pathlib.Path('/tmp/h06_work/4g');W.mkdir(exist_ok=True);ptr=lambda a:a.ctypes.data;MODES=['tick','context','ledger'];ROLES=['harvest','loss','both'];INF=2**30

def extract(e,f,s,r=None):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.full(len(f),-1,'i4') if r is None else np.ascontiguousarray(r,'i4');x=np.zeros((len(f),S,F),'f4');o=np.full((len(f),S),-1,'i4');g=np.full((len(f),S),-1,'i1');dummy=np.zeros(1,'i4');lib.scan(e,ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(o),ptr(g),ptr(dummy),ptr(dummy),0);return x,o,g

def source(e,q,gap,m):
 f,s,exit=f4.ledger(m,q);r=exit-f-1;cash=np.where(s==0,q['b'][exit]-q['a'][f]-2,q['b'][f]-q['a'][exit]-2);valid=(r>0)&(q['t'][exit]-q['t'][f]<=30000)&(gap[exit]==gap[f]);ix=np.sort(np.random.default_rng(751600+m).choice(np.flatnonzero(valid),min(8000,valid.sum()),False));f,s,r,cash=f[ix],s[ix],r[ix],cash[ix];x,o,g=extract(e,f,s,r);i,j=np.where((o>0)&(o<=r[:,None])&(g%3==2));z=x[i,j];target=(o[i,j]==r[i])&(cash[i]>0);# only currently positive observed states; compare within same trade and also nonpositive outcomes.
 # store all positive-state pre-exit events, including exact source exit events. Fit balanced teacher using source data only.
 return dict(x=z,g=g[i,j],y=target.astype('i1'),times=q['t'][f[i]],source_rows=len(ix),positive_events=int(target.sum()))

def data(e,q,gap,m,c):
 z=h.load_entries(m,c);f=z['fill_ordinal'];s=z['side'];assert np.array_equal(q['t'][f],z['fill_ms']) and np.array_equal(q['b'][f],z['fill_bid_cents']) and np.array_equal(q['a'][f],z['fill_ask_cents']);r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');old=np.load(B/'H06R4F'/f'decisions_{m}.npz')[c+'_indices'];pool=np.setdiff1d(np.arange(len(f)),old,assume_unique=True);n=10000 if c==CF[0] else 3000;ix=np.sort(np.random.default_rng(761600+m+100*CF.index(c)).choice(pool,min(n,len(pool)),False));f,s,r=f[ix],s[ix],r[ix];x,o,g=extract(e,f,s);eligible=(o>0)&((r[:,None]<=0)|(o<r[:,None]));i,j=np.where(eligible);off=o[i,j];feat=x[i,j];grp=g[i,j];delta=[];known=[]
 for lat in LAT:
  v,k,_=h.grade(q,gap,f[i],s[i],off,lat);b,bk,_=h.grade(q,gap,f,s,r,lat);delta.append(v-b[i]);known.append(k&bk[i]);
 joint=np.logical_and.reduce(known);robust=np.min(np.column_stack(delta),axis=1);return dict(idx=ix,f=f,s=s,r=r,x=feat,g=grp,i=i.astype('i4'),o=off,delta=robust.astype('i4'),known=joint,times=q['t'][f],events=len(i)),(x,o,g)

def teacher_fit(z,cut):
 co=np.zeros((2,F,1),'f4');counts=[]
 for s in range(2):
  ix=np.flatnonzero((z['g']==s*3+2)&(z['times']+30000<cut));a=z['x'][ix];y=z['y'][ix];pos=y.sum();neg=len(y)-pos;counts.append((s,int(pos),int(neg)))
  if pos<20 or neg<20:continue
  w=np.where(y>0,.5/pos,.5/neg)*len(y);co[s]=f4.ridge(a*np.sqrt(w[:,None]),y*np.sqrt(w))
 return co,counts

def basis(x,g,mode,t):
 if mode=='tick':return x[:,:16]
 if mode=='context':return x
 p=np.empty((len(x),1),'f4');
 for s in range(2):
  a=g//3==s;p[a]=np.clip(x[a]@t[s],0,1)
 return np.column_stack([x,p])

def fit(z,t,mode,mask):
 models={};rows=[]
 for g in range(6):
  i=np.flatnonzero(mask[z['i']]&z['known']&(z['g']==g));# no invented cash for unresolved exits
  rows.append((g,len(i)))
  if len(i)<200:continue
  if len(i)>45000:i=np.random.default_rng(77000+g).choice(i,45000,False)
  xx=basis(z['x'][i],z['g'][i],mode,t);yy=np.clip(z['delta'][i],-1200,1200);model=lgb.LGBMRegressor(n_estimators=48,num_leaves=15,min_child_samples=100,learning_rate=.06,reg_lambda=10,verbosity=-1,n_jobs=2,random_state=77000+g);model.fit(xx,yy);models[g]=model.booster_
 return models,rows

def predict(z,t,mode,models):
 out=np.full(len(z['g']),-1e9,'f4')
 for g,model in models.items():
  ix=np.flatnonzero(z['g']==g);out[ix]=model.predict(basis(z['x'][ix],z['g'][ix],mode,t),num_threads=2)
 return out

def decision(z,p,th,role):
 r=z['r'].copy();out=np.full(len(r),INF,'i4');mask=p>th
 if role=='harvest':mask&=z['g']%3==2
 if role=='loss':mask&=z['g']%3!=2
 np.minimum.at(out,z['i'][mask],z['o'][mask]);return np.where(out<INF,out,r)

def score(q,gap,z,rr,mask,lat):return f4.score(q,gap,z['f'],z['s'],z['r'],rr,mask,lat)

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');e=lib.make(ptr(q),len(q));sd=source(e,q,gap,m);np.savez(W/f'source_{m}.npz',**sd);models={};gates={};cal=[];fits=[];teachers=[];tc=np.zeros((2,F,1),'f4')
 if m>1:
  with np.load(W/f'data_{m-1}.npz') as a:z={k:a[k] for k in a.files}
  times=z['times'];ud=np.unique(times//86400000);early=ud[int(.35*len(ud))]*86400000;split=ud[int(.65*len(ud))]*86400000;fm=(times>=early)&(times+30000<split);cm=times>=split
  with np.load(W/f'source_{m-1}.npz') as a:tc,counts=teacher_fit(a,early)
  teachers=[dict(month=m,side=s,positive=p,negative=n) for s,p,n in counts];pq=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4')
  for mode in MODES:
   models[mode],ct=fit(z,tc,mode,fm);fits.extend([dict(month=m,mode=mode,group=g,n=n) for g,n in ct]);p=predict(z,tc,mode,models[mode]);
   for role in ROLES:
    key=mode+'_'+role;gates[key]=None;best=0
    for th in [0,10,25,50]:
     rr=decision(z,p,th,role);ss=[score(pq,pg,z,rr,cm,lat) for lat in LAT];worst=min(x['delta_cents'] for x in ss);lost=max(x['lost_known'] for x in ss);cal.append(dict(month=m,policy=key,threshold=th,worst_delta=worst,nominal_delta=ss[0]['delta_cents'],changed=ss[0]['changed'],lost_known=lost));
     if worst>best and lost==0 and ss[0]['changed']>=30:best=worst;gates[key]=th
  del z,pq,pg
 rows=[];saved={};qa=[]
 for c in CF:
  z,full=data(e,q,gap,m,c);x,o,g=full;ix=np.arange(0,len(z['f']),max(1,len(z['f'])//40));cut=int(z['f'][ix[len(ix)//2]])+50;ix=ix[z['f'][ix]<cut];ee=lib.make(ptr(q[:cut]),cut);xp,op,gp=extract(ee,z['f'][ix],z['s'][ix]);lib.destroy(ee);mask=op>0;np.testing.assert_array_equal(op[mask],o[ix][mask]);np.testing.assert_array_equal(xp[mask],x[ix][mask]);np.testing.assert_array_equal(gp[mask],g[ix][mask]);qa.append(dict(month=m,config=c,prefix_checks=int(mask.sum())*F,events=z['events'],known_joint=int(z['known'].sum())))
  reqs={'reference':z['r']};
  for mode,model in models.items():
   p=predict(z,tc,mode,model)
   for role in ROLES:
    key=mode+'_'+role;reqs[key+'_shadow']=decision(z,p,0,role);reqs[key+'_gated']=z['r'] if gates[key] is None else decision(z,p,gates[key],role)
  for name,rr in reqs.items():
   for lat in LAT:rows.append(dict(month=m,config=c,policy=name,latency=lat,**score(q,gap,z,rr,np.ones(len(rr),bool),lat)))
   saved[c+'_'+name]=rr
  saved[c+'_indices']=z['idx'];
  if c==CF[0]:np.savez(W/f'data_{m}.npz',**z)
  print(m,c,len(z['r']),z['events'],flush=True)
 lib.destroy(e);names=[]
 for k,v in [('score',rows),('cal',cal),('fit',fits),('teacher',teachers),('qa',qa)]:
  name=f'{k}_{m}.csv';pd.DataFrame(v).to_csv(D/name,index=False);names.append(name)
 for name,v in [(f'gates_{m}.json',gates),(f'models_{m}.json',{mode:{str(g):mod.model_to_string() for g,mod in mods.items()} for mode,mods in models.items()})]:
  (D/name).write_text(json.dumps(v));names.append(name)
 name=f'teacher_{m}.npz';np.savez_compressed(D/name,teacher=tc);names.append(name);name=f'decisions_{m}.npz';np.savez_compressed(D/name,**saved);names.append(name);(D/f'complete_{m}.json').write_text(json.dumps(dict(month=m,files={n:h.sha(D/n) for n in names},source_rows=int(sd['source_rows']),source_positive_events=int(sd['positive_events'])),indent=2));print('SEALED',m,gates,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
