"""Prior-month competing-event model, separate profit/loss authorities, original score projection."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,importlib.util,ctypes as C,numpy as np,pandas as pd,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent
def mod(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
q4=mod('race4q',B/'H06R4Q/run.py');p4=mod('trace4p',B/'H06R4P/trace.py');h=q4.h;f4=q4.f4;CF=q4.CF;LAT=q4.LAT;P=C.c_void_p;ptr=lambda a:a.ctypes.data
L=C.CDLL(str(D/'project.so'));L.project.argtypes=[P,C.c_int,P,C.c_int,P];W=pathlib.Path('/tmp/h06_work/4r');W.mkdir(exist_ok=True)
MODES=['economic','race','ledger_race','trace_race'];ROLES=['profit','loss'];INF=2**30

def ridge(x,y):
 x=np.column_stack([np.ones(len(x),'f4'),x]);a=x.T@x;a.flat[::len(a)+1]+=max(10,len(x)*.004);return np.linalg.solve(a,x.T@y).astype('f4')
def pred(x,w):return w[0]+x@w[1:]
def design(x):
 x=np.tanh(x/np.array([2,1,2,2,2,2,1,10,10,.5,1,2],'f4'));return np.column_stack([x,x[:,[0,2,3,4,5,6,9,10]]**2,x[:,0:1]*x[:,[1,4,5,6,7,8,9,10]]]).astype('f4')
def rawproj(q,ds):
 ds=np.ascontiguousarray(ds,'i4');out=np.empty((len(ds),140),'f4');L.project(ptr(q),len(q),ptr(ds),len(ds),ptr(out));return out

def trace(q,z,m):
 i=z['i'];result=np.zeros((len(i),16),'f4');
 with np.load(B/'H06R4P'/f'trace_{m}.npz') as t:
  ix=z['ix'];assert np.array_equal(t['f'][ix],z['f']) and np.array_equal(t['side'][ix],z['s']);active=~t['fallback'][ix];result[:,0]=active[i];result[:,1]=t['parent'][ix][i]<0;result[:,2]=(t['parent'][ix][i]>=0)&(t['parent'][ix][i]!=z['s'][i]);result[:,3]=t['capacity'][ix][i]/6.;
  if not active.any():return result,0
  a=np.flatnonzero(active[i]);k=i[a];sel=z['s'][k];j=ix[k];marg=t['margin'][j];orig=marg[np.arange(len(j)),sel];opp=marg[np.arange(len(j)),1-sel];result[a,4]=np.tanh(orig);result[a,5]=np.tanh(opp);result[a,6]=np.tanh(orig-opp);result[a,7]=np.tanh(t['actual'][j,sel,0]/3);result[a,8]=t['actual'][j,sel,1];result[a,9]=t['virtual'][j,sel];
  ds=z['f'][k]+z['off'][a];xx=rawproj(q,ds);st=t['capacity'][j].astype('i4');masks=t['masks'][j].astype('i4');scores=np.empty((len(a),2),'f4');actual=np.empty((len(a),2,2),'f4');virt=np.empty((len(a),2),'f4');O=p4.O
  with np.load(O/f'heads_1_{m}.npz') as w:p4.A=w['projection'];p4.phase=w['phase']
  with np.load(O/f'policy_heads_1_{m}.npz') as w:
   for s in (0,1):
    for lo in range(0,len(a),10000):
     sl=slice(lo,min(lo+10000,len(a)));bb=p4.basis({'x':xx[sl],'mask':masks[sl]},s);g=p4.statefeat(bb,st[sl])@w[f'direct{s}'];ac=bb@w[f'actual{s}'];vi=np.clip((bb@w[f'virtual{s}'])[:,0],0,1);actual[sl,s]=ac;virt[sl,s]=vi;scores[sl,s]=g[:,0]+4*(g[:,1]-.805011*g[:,2])-.15*g[:,3]+.25*(np.clip(ac[:,1],0,1)-.805011)+.10*np.clip(ac[:,0],-2,8)+.20*(vi-.5)-t['threshold'][s]
  v=scores[np.arange(len(a)),sel];o=scores[np.arange(len(a)),1-sel];result[a,10]=np.tanh(v);result[a,11]=np.tanh(o);result[a,12]=np.tanh(v-orig);result[a,13]=np.tanh((v-o)-(orig-opp));result[a,14]=actual[np.arange(len(a)),sel,1]-t['actual'][j,sel,1];result[a,15]=virt[np.arange(len(a)),sel]-t['virtual'][j,sel];
  check=np.arange(0,len(a),max(1,len(a)//40))[:40];cut=int(np.max(ds[check]))+1;np.testing.assert_array_equal(rawproj(q[:cut],ds[check]),xx[check]);return result,len(check)*140

def make(q,gap,m,c):
 with np.load(q4.W/f'{m}_{c}.npz') as a:z={k:a[k] for k in a.files}
 i,j=np.where(z['o']>0);z['i']=i.astype('i4');z['off']=z['o'][i,j];z['x']=z['x'][i,j];z['y']=z['y'][i,j];z['g']=(z['s'][i]*3+z['x'][:,11]).astype('i1');z['t']=q['t'][z['f']];z['basis']=design(z['x']);z['trace'],checks=trace(q,z,m) if c==1 else (np.zeros((len(i),16),'f4'),0)
 if c>0:
  diff=[];known=[];damage=[]
  for lat in LAT:
   v,k,_=h.grade(q,gap,z['f'][i],z['s'][i],z['off'],lat);b,bk,_=h.grade(q,gap,z['f'],z['s'],z['r'],lat);diff.append(v-b[i]);known.append(k&bk[i]);damage.append((b[i]>0)&(v<=0))
  z['delta']=np.min(diff,axis=0).clip(-1500,1500).astype('f4');z['known']=np.logical_and.reduce(known);z['damage']=np.logical_or.reduce(damage)
 return z,checks

def hazards(z,mask):
 # Fit all barrier/latency outcomes with explicit no-touch and unresolved categories; separate execution retention.
 co={}; y=z['y'];event=y[:,:,:,0];hot=np.eye(4,dtype='f4')[event];ret=(y[:,:,:,3]==1).astype('f4');cash=np.where(y[:,:,:,1]!=q4.NA,np.clip((y[:,:,:,1]-z['x'][:,0,None,None]*100)/200,-5,5),0).astype('f4');Y=np.concatenate([hot,ret[:,:,:,None],cash[:,:,:,None]],axis=3).reshape(len(y),-1)
 for g in range(6):
  k=np.flatnonzero(mask[z['i']]&(z['g']==g));
  if len(k)>=80:co[g]=ridge(z['basis'][k],Y[k]);
 return co

def hazardpred(z,co):
 out=np.zeros((len(z['i']),54),'f4');out.reshape(-1,3,3,6)[:,:,:,3]=1
 for g,w in co.items():
  ix=np.flatnonzero(z['g']==g);p=pred(z['basis'][ix],w).reshape(-1,3,3,6);p[:,:,:,:4]=np.maximum(p[:,:,:,:4],0);p[:,:,:,:4]/=np.maximum(p[:,:,:,:4].sum(axis=3,keepdims=True),1e-6);p[:,:,:,4]=np.clip(p[:,:,:,4],0,1);p[:,:,:,5]=np.clip(p[:,:,:,5],-5,5);out[ix]=p.reshape(-1,54)
 return out

def feats(z,mode,ap,sp):
 if mode=='economic':return z['basis']
 if mode=='race':return np.column_stack([z['basis'],ap])
 if mode=='ledger_race':return np.column_stack([z['basis'],ap,sp])
 return np.column_stack([z['basis'],ap,sp,z['trace']])
def fit(z,mode,ap,sp,mask):
 X=feats(z,mode,ap,sp);co={}
 for g in range(6):
  k=np.flatnonzero(mask[z['i']]&z['known']&(z['g']==g));
  if len(k)<80:continue
  Y=z['delta'][k]-(15 if g%3==2 else 75)*z['damage'][k];co[g]=ridge(X[k],Y)
 return co

def policy(z,mode,ap,sp,co):
 X=feats(z,mode,ap,sp);v=np.full(len(z['i']),-1e9,'f4');
 for g,w in co.items():
  k=z['g']==g;v[k]=pred(X[k],w)
 return v

def decide(z,p,th,role):
 r=z['r'];
 if th is None:return r.copy()
 valid=(p>th)&((z['g']%3==2) if role=='profit' else (z['g']%3!=2));rr=np.full(len(r),INF,'i4');np.minimum.at(rr,z['i'][valid],z['off'][valid]);return np.where(rr==INF,r,rr).astype('i4')
def score(q,gap,z,rr,mask,lat):return f4.score(q,gap,z['f'],z['s'],z['r'],rr,mask,lat)

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];cal=[];qa=[];gates={};co={};ah={};sh={};saved={};fore=[]
 if m>1:
  with np.load(W/f'primary_{m-1}.npz') as p:z={k:p[k] for k in p.files}
  with np.load(W/f'source_{m-1}.npz') as p:src={k:p[k] for k in p.files}
  days=np.unique(z['t']//86400000);a=days[int(.35*len(days))]*86400000;b=days[int(.65*len(days))]*86400000;ah=hazards(z,z['t']+32000<a);sh=hazards(src,src['t']+32000<a);ap=hazardpred(z,ah);sp=hazardpred(z,sh);fitmask=(z['t']>=a)&(z['t']+32000<b);cm=z['t']>=b;pq=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4')
  for mode in MODES:
   co[mode]=fit(z,mode,ap,sp,fitmask);p=policy(z,mode,ap,sp,co[mode]);
   for role in ROLES:
    key=mode+'_'+role;gates[key]=None;best=0
    for th in [0,10,25,50,100]:
     rr=decide(z,p,th,role);sc=[score(pq,pg,z,rr,cm,lat) for lat in LAT];v=min(x['delta_cents'] for x in sc);lost=max(x['lost_known'] for x in sc);cal.append(dict(month=m,policy=key,threshold=th,worst_delta=v,lost_known=lost,changed=sc[0]['changed']))
     if v>best and lost==0 and sc[0]['changed']>=20:best=v;gates[key]=th
  del z,src,pq,pg,ap,sp
 src,_=make(q,gap,m,0);np.savez(W/f'source_{m}.npz',**src);del src
 for c in range(1,5):
  z,checks=make(q,gap,m,c);n=len(z['f']);req={'reference':z['r']};qa.append(dict(month=m,config=CF[c-1],paths=n,events=len(z['i']),projection_prefix=checks))
  if m>1:
   ap=hazardpred(z,ah);sp=hazardpred(z,sh);Y=np.eye(4)[z['y'][:,:,:,0]]
   for nm,v in [('actual',ap),('source',sp)]:
    p=v.reshape(-1,3,3,6)[:,:,:,:4];fore.append(dict(month=m,config=CF[c-1],model=nm,n=int(np.prod(Y.shape[:3])),brier_sum=float(((p-Y)**2).sum())))
   for mode in MODES:
    if mode=='trace_race' and c!=1:continue
    p=policy(z,mode,ap,sp,co[mode]);
    for role in ROLES:
     key=mode+'_'+role;req[key]=decide(z,p,gates[key],role);req[key+'_shadow']=decide(z,p,0,role)
    a,b=req[mode+'_profit'],req[mode+'_loss'];r=z['r'];req[mode+'_combined']=np.where(a==r,b,np.where(b==r,a,np.minimum(a,b)))
  for key,rr in req.items():
   for lat in LAT:rows.append(dict(month=m,config=CF[c-1],policy=key,lat=lat,**score(q,gap,z,rr,np.ones(n,bool),lat)))
   saved[CF[c-1]+'_'+key]=rr
  saved[CF[c-1]+'_indices']=z['ix']
  if c==1:np.savez(W/f'primary_{m}.npz',**z)
  print(m,CF[c-1],n,len(z['i']),flush=True)
 for k,v in [('score',rows),('cal',cal),('qa',qa),('forecast',fore)]:pd.DataFrame(v).to_csv(D/f'{k}_{m}.csv',index=False)
 np.savez_compressed(D/f'decisions_{m}.npz',**saved);np.savez_compressed(D/f'models_{m}.npz',**{f'{mode}_{g}':w for mode,v in co.items() for g,w in v.items()},**{f'actual_h_{g}':w for g,w in ah.items()},**{f'source_h_{g}':w for g,w in sh.items()});(D/f'gates_{m}.json').write_text(json.dumps(gates));names=[f'{k}_{m}.csv' for k in ['score','cal','qa','forecast']]+[f'decisions_{m}.npz',f'models_{m}.npz',f'gates_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in names}));print('SEALED',m,gates,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
