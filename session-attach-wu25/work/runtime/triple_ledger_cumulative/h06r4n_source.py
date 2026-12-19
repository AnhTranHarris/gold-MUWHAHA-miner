"""Exact 4N source reproduction. Archived models immutable; no fitting."""
import ctypes as C,json,zipfile,io
from types import SimpleNamespace
import numpy as np,pandas as pd
from h06r4u_pretraining import W,H,DEP,CF,LAT,NA,ro,sha,ptr,gaps,immutable_npz,original_defs,verify_oracle,freeze,f4
from h06r4c_pretraining import H06R4CSource
D=W/'original_h06r_cycle4n'; A=10;F=32
L=C.CDLL(str(W/'h06r4n_original.so'));P=C.c_void_p;L.scan.argtypes=[P,C.c_int,P,P,C.c_int,P,P,P,C.c_int];L.scan.restype=None
hh=SimpleNamespace(f4=f4,**original_defs(next(DEP.glob('*CYCLE4H*'))/'H06R4H/run.py',('ridge','pred'),(),dict(np=np)))
h=SimpleNamespace(grade=H['grade'])
N=original_defs(D/'run.py',('scan','feature','data','target','base','teacher','design','train','predict','decide','score','atlas'),('MODES','ROLES','AGES'),dict(np=np,L=L,ptr=ptr,A=A,F=F,NA=NA,h=h,hh=hh,LAT=LAT))
MODES=N['MODES'];ROLES=N['ROLES'];AGES=N['AGES']
class HypothesisSource(H06R4CSource):
 def __init__(self,raw,month):
  super().__init__(raw,month);self.gap=gaps(self.q);self.bank={};self.teacher={};self.gates=json.loads((D/f'gates_{month}.json').read_text());self.cache={}
  for n,w in immutable_npz(D/f'models_{month}.npz').items():
   mode,g=n.rsplit('_',1);(self.teacher if mode=='teacher' else self.bank.setdefault(mode,{}))[int(g)]=w
  if self.received_only:
   from received_quote_input import verify_model_assets
   verify_model_assets(D,month,[f'models_{month}.npz',f'gates_{month}.json'])
  else:
   for n,hash_ in json.loads((D/f'complete_{month}.json').read_text()).items():assert sha(D/n)==hash_
 def sample(self,c):
  if c in self.cache:return self.cache[c]
  if c=='source':
   verify_oracle(self.month);f,s,e=f4.ledger(self.month,self.q);valid=(e>f+1)&(self.q['t'][e]-self.q['t'][f]<=30000)&(self.gap[e]==self.gap[f]);sx=np.flatnonzero(valid);ix=np.sort(np.random.default_rng(844220+self.month).choice(sx,min(5000,len(sx)),False));z,_=N['feature'](self.q,f[ix],s[ix],e[ix]-f[ix]-1);z['total_source']=len(f);z['eligible_source']=len(sx)
  else:
   f,s,_=self.schedule(c);r=immutable_npz(W/'original_h06r_cycle4c'/f'decisions_{self.month}.npz')[c].astype('i4');old=[]
   with np.load(next(DEP.glob('*CYCLE4G*'))/f'decisions_{self.month}.npz') as p:old.extend(p[c+'_indices'])
   with zipfile.ZipFile(next(D.glob('*CYCLE4L*.zip'))) as a:
    name=next(n for n in a.namelist() if n.endswith(f'/decisions_{self.month}.npz') or n==f'decisions_{self.month}.npz')
    with np.load(io.BytesIO(a.read(name))) as p:old.extend(p[c+'_indices'])
   pool=np.setdiff1d(np.arange(len(f)),np.array(old));n=6000 if c==CF[0] else 2000;ix=np.sort(np.random.default_rng(844200+self.month+100*CF.index(c)).choice(pool,n,False));z,_=N['data'](self.q,self.gap,f[ix],s[ix],r[ix]);np.testing.assert_array_equal(ix,immutable_npz(D/f'decisions_{self.month}.npz')[c+'_indices'])
  z['indices']=ix;self.cache[c]=z;return z
 def requests(self,z):
  req={'reference':z['r']}
  for mode in MODES:
   if mode not in self.bank:continue
   p=N['predict'](z,mode,self.bank[mode],self.teacher)
   for role in ROLES:
    key=mode+'_'+role;req[key]=N['decide'](z,p,self.gates[key],role);req[key+'_shadow']=N['decide'](z,p,0,role)
   a,b,r=req[mode+'_profit'],req[mode+'_loss'],z['r'];req[mode+'_combined']=np.where(a==r,b,np.where(b==r,a,np.minimum(a,b)))
  return req
 def verify(self):
  src=self.sample('source');at=N['atlas'](src,self.month,'source sample');rows=[];qa=[];checks=0;arch=immutable_npz(D/f'decisions_{self.month}.npz')
  for c in CF:
   z=self.sample(c);f,s,r=z['f'],z['s'],z['r'];x,o,_=N['scan'](self.q,f,s);ids=np.arange(0,len(f),max(1,len(f)//32));cut=int(f[ids[len(ids)//2]])+25;ids=ids[f[ids]<cut];xp,op,_=N['scan'](self.q[:cut],f[ids],s[ids],False);ok=op>0;np.testing.assert_array_equal(op[ok],o[ids][ok]);np.testing.assert_array_equal(xp[ok],x[ids][ok]);qa.append(dict(month=self.month,config=c,paths=len(f),events=len(z['i']),joint=int(z['joint'].sum()),prefix_checks=int(ok.sum())*F,source_rows=src['total_source'],source_sample=len(src['f'])));at+=N['atlas'](z,self.month,c)
   for name,rr in self.requests(z).items():
    np.testing.assert_array_equal(rr,arch[c+'_'+name]);checks+=len(rr)
    for lat in LAT:rows.append(dict(month=self.month,config=c,policy=name,lat=lat,**N['score'](self.q,self.gap,z,rr,np.ones(len(f),bool),lat)))
  for name,data in [('qa',qa),('atlas',at),('score',rows)]:pd.testing.assert_frame_equal(pd.DataFrame(data),pd.read_csv(D/f'{name}_{self.month}.csv'),check_dtype=False)
  return dict(month=self.month,paths=sum(x['paths'] for x in qa),source_sample=len(src['f']),source_eligible=src['eligible_source'],events=sum(x['events'] for x in qa),joint=sum(x['joint'] for x in qa),prefix=sum(x['prefix_checks'] for x in qa),request_checks=checks,score_rows=len(rows),atlas_rows=len(at),fit_called=False)
 def verify_fold(self,prior):
  assert self.month==prior.month+1
  z=prior.sample(CF[0]);src=prior.sample('source');days=np.unique(z['t']//86400000);early=days[int(.35*len(days))]*86400000;cut=days[int(.65*len(days))]*86400000;fm=(z['t']>=early)&(z['t']+32000<cut);cm=z['t']>=cut
  import inspect
  inspect.signature(N['teacher']).bind(src,early);jobs=0
  for g in range(6):
   ix=np.flatnonzero((src['t'][src['i']]+32000<early)&(src['g']==g)&(src['y'][:,0]!=NA));ix=ix if len(ix)<=40000 else np.random.default_rng(4200+g).choice(ix,40000,False);X=N['base'](src['x'][ix],'dehv');Y=N['target'](src)[ix];inspect.signature(hh.ridge).bind(X,Y);assert np.isfinite(X).all();assert (g in self.teacher)==(len(ix)>=100);jobs+=1
  rows=[];gates={}
  for mode in MODES:
   co=self.bank[mode];inspect.signature(N['train']).bind(z,fm,mode,self.teacher)
   for g in range(6):
    ix=np.flatnonzero(fm[z['i']]&z['joint']&(z['g']==g));ix=ix if len(ix)<=40000 else np.random.default_rng(4290+g).choice(ix,40000,False);X=N['design'](z,ix,mode,self.teacher);Y=np.column_stack([z['delta'][ix].clip(-1500,1500)-(20 if g%3==2 else 100)*z['damage'][ix],z['damage'][ix]]).astype('f4');inspect.signature(hh.ridge).bind(X,Y);assert np.isfinite(X).all() and (g in co)==(len(ix)>=100);jobs+=1
   p=N['predict'](z,mode,co,self.teacher)
   for role in ROLES:
    key=mode+'_'+role;best=0;gates[key]=None
    for th in (0,10,25,50):
     rr=N['decide'](z,p,th,role);sc=[N['score'](prior.q,prior.gap,z,rr,cm,l) for l in LAT];v=min(x['delta_cents'] for x in sc);lost=max(x['lost_known'] for x in sc);rows.append(dict(month=self.month,policy=key,threshold=th,worst_delta=v,lost_known=lost,changed=sc[0]['changed']))
     if v>best and lost==0 and sc[0]['changed']>=30:best=v;gates[key]=th
  pd.testing.assert_frame_equal(pd.DataFrame(rows),pd.read_csv(D/f'cal_{self.month}.csv'),check_dtype=False);assert gates==self.gates
  return dict(month=self.month,fit_argument_groups=jobs,calibration_rows=len(rows),teacher_heads=len(self.teacher),model_heads=sum(map(len,self.bank.values())),fit_called=False)
