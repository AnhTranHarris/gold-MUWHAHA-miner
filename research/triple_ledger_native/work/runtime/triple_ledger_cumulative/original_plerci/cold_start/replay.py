from predict import *
import ctypes as C
NS=C.CDLL('/tmp/plerci_release/native_score.so');NS.score_heads.argtypes=[C.c_void_p]*6+[C.c_int,C.c_void_p]
class Flat:
 def __init__(self,heads,names,binary):
  nodes=[];roots=[];off=[0];constants=[]
  def walk(t):
   k=len(nodes);nodes.append(None)
   if 'leaf_value' in t:nodes[k]=[-1,0,0,0,t['leaf_value'],0]
   else:
    assert t['decision_type']=='<=';l=walk(t['left_child']);r=walk(t['right_child']);nodes[k]=[t['split_feature'],t['threshold'],l,r,0,t['default_left']]
   return k
  for h in heads:
   constants.append(h if isinstance(h,float) else 0.)
   if not isinstance(h,float):
    for t in h.dump_model()['tree_info']:roots.append(walk(t['tree_structure']))
   off.append(len(roots))
  self.n=np.asarray(nodes,'f8');self.r=np.asarray(roots,'i4');self.o=np.asarray(off,'i4');self.c=np.asarray(constants,'f8');self.b=np.asarray([h in binary for h in names],'u1');self.ptr=[v.ctypes.data for v in [self.n,self.r,self.o,self.c,self.b]]
 def __call__(self,x):
  x=np.ascontiguousarray(x,'f4');p=np.empty(len(self.c),'f8');NS.score_heads(*self.ptr,x.ctypes.data,len(p),p.ctypes.data);return p
class Fast(Predictor):
 def __init__(self,m):
  super().__init__(m);self.flat={k:Flat(v,CORE if k[1]=='base' else HEADS,BIN) for k,v in self.models.items()};self.sf=Flat(self.source,['recovery','loss'],{'recovery','loss'})
  # Source and native score parity against serialized LightGBM models.
  a=data(m);self.checks=0
  for k,flat in self.flat.items():
   act,v=k;t=a[a.act==act];X=t[BASE if v=='base' else ALL].to_numpy('f4')
   if len(X):
    X=X[np.linspace(0,len(X)-1,min(32,len(X)),dtype=int)];p=predict_heads(self.models[k],X);z=np.asarray([flat(x) for x in X]);assert np.allclose(z,p,atol=1e-10,rtol=1e-10);self.checks+=p.size
  X=a[SOURCE].to_numpy('f4');X=X[np.linspace(0,len(X)-1,32,dtype=int)];p=predict_heads(self.source,X);assert np.allclose(np.array([self.sf(x) for x in X]),p,atol=1e-10);self.checks+=p.size
  if self.parent is not None:
   from capital_model import K
   from model import H
   self.pflat={a:Flat(v[0],K,{'rescue','harm','alt_cliff','base_cliff'}) for a,v in self.parent.models.items()};self.dflat={a:Flat(v[0],H,set()) for a,v in self.parent.direct.models.items()}
   for a,f in self.pflat.items():
    X=self.parent.models[a][1]['X'][:32];assert np.allclose(np.asarray([f(x) for x in X]),self.parent.predict(a,X),atol=1e-10,rtol=1e-10);self.checks+=len(X)*len(K)
   for a,f in self.dflat.items():
    X=self.parent.direct.models[a][1]['X'][:32];assert np.allclose(np.asarray([f(x) for x in X]),self.parent.direct.predict(a,X),atol=1e-10,rtol=1e-10);self.checks+=len(X)*len(H)
 def parent_decision(self,act,x):
  if act not in self.pflat:return 0
  p=self.pflat[act](x);q=(p[9]>p[10] and p[6]>0 and p[1]>0 and p[2]>=-1e-9 and p[3]<=1e-9 and p[7]<=1e-9 and p[8]<=1e-9)
  if q:return act
  if act not in self.dflat or len(np.unique(self.parent.direct.models[act][1]['g']))<16:return 0
  p=self.dflat[act](x)
  if not (p[-1]>0 and p[0]>0 and p[3]>=-1e-9 and p[5]<=1e-9 and p[6]<=1e-9):return 0
  a,n,nd,lb=self.parent.direct.local(act,x)
  return act if n>=16 and nd>=4 and lb>0 and a[0]>0 and a[2]>=-1e-9 and a[3]>=-1e-9 and a[5]<=1e-9 and a[6]<=1e-9 else 0
 def predict(self,act,X,variant):
  if len(X)!=1:return super().predict(act,X,variant)
  p=self.flat[(act,variant)](X[0])[None]
  if variant=='regime':
   for i in [len(CORE),len(CORE)+len(TH)]:p[:,i:i+len(TH)]=np.minimum.accumulate(np.clip(p[:,i:i+len(TH)],0,1),axis=1)
  return p
 def choose(self,act,x,kind,parent=True):
  if parent and self.parent is not None:
   c=self.parent_decision(act,x[self.bidx].astype('f4'))
   if c:return c
  if kind=='control':return 0
  v='base' if kind=='base' else 'regime'
  if (act,v) not in self.models:return 0
  X=x[self.bidx if v=='base' else self.aidx].astype('f4');p=self.predict(act,X[None],v)[0]
  if not self.gate(p):return 0
  if kind in ['distribution','source','adaptive'] and (p[9]>1e-9 or np.any(p[len(CORE)+len(TH):]-p[len(CORE):len(CORE)+len(TH)]>1e-9)):return 0
  if kind in ['source','adaptive'] and act==1 and self.sf(x[self.sidx])[0]>.5 and p[8]<0:return 0
  if kind=='adaptive':
   a=self.local(act,X)
   if a is None:return 0
   y,n,nd=a
   if n<16 or nd<4 or not self.gate(y) or y[9]>0:return 0
  return act

def run(m,kinds,periods=('day',)):
 activate();a=Replay(m);mod=Fast(m);daydata=data(m);p=D/f'daily{m:02}.csv';rows=pd.read_csv(p).to_dict('records') if p.exists() else [];done={(r['period'],r['key'],int(r['latency']),r['kind']) for r in rows};prior=pd.read_csv(D.parent/'plerci_cliff/control_03.csv') if m==3 else pd.read_csv(D.parent/'plerci_release/cooperative_accounts.csv').query('month==@m');prior=prior.set_index(['period','key','latency']);
 for typ,lo,hi in a.cohorts:
  if typ not in periods:continue
  key=a.dates[lo]; day=int(a.times[a.f[lo]]//86400000)
  if 'adaptive' in kinds:mod.configure_day(day,daydata)
  for lat in LATS:
   if all((typ,key,lat,k) in done for k in kinds):continue
   b0,br0,bv=a.run(lo,hi,lat,collect=1);orig,old=a.simulate(lo,hi,0 if m==3 else 6,lat);assert np.array_equal(b0,orig)
   errors=[];choices=[]
   def callback(kind):
    def cb(ptr,n,stage):
     try:
      x=np.ctypeslib.as_array(ptr,shape=(n,)).copy();act=2 if x[41] else 1;c=mod.choose(act,x,kind)
      if c:choices.append((c,stage))
      return c
     except Exception as exc:errors.append(repr(exc));return 0
    return cb
   b,br,bv2=(a.run(lo,hi,lat,callback=callback('control'),max_changes=2) if m>=4 and len(bv) else (b0,br0,bv));assert not errors,errors
   z=prior.loc[(typ,key,lat)];assert abs(br['net']-z.net)<1e-6 and br['late']==z.late and abs(br['min_equity']-z.min_equity)<1e-6,(m,key,lat,br['net'],z.net)
   for k in kinds:
    if (typ,key,lat,k) in done:continue
    choices=[];o,r,v=a.run(lo,hi,lat,callback=callback(k),max_changes=2) if len(bv) else (b,br,bv);assert not errors,errors
    rows.append(dict(month=m,period=typ,key=key,latency=lat,kind=k,base_net=br['net'],base_equity=br['min_equity'],base_late=br['late'],base_loss=br['gross_loss'],base_closed=br['closed'],changes=int((o!=b).any(1).sum()),control_parity=len(b),release_count=sum(c[0]==1 for c in choices),veto_count=sum(c[0]==2 for c in choices),native_checks=mod.checks,**r))
   tmp=p.with_suffix('.tmp');pd.DataFrame(rows).to_csv(tmp,index=False);os.replace(tmp,p)
  print('DAY',m,typ,key,flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2].split(','),tuple(sys.argv[3].split(',')) if len(sys.argv)>3 else ('day',))
