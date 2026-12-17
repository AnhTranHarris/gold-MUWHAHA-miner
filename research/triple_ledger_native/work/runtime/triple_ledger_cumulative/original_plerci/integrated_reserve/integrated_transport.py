"""Full-account chronological test of preserved PLERCI-35, additive research only.
The online callback consumes current features only; historical rows must mature before the forward month.
"""
import os,sys,pathlib,ctypes as C,time
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='1',HYBRIDGATE_COMPACT='1')
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D/'plerci_cold'))
from features import activate,L,R,np,pd,LATS
sys.path.insert(0,'/mnt/data/plerci_uncertainty')
import transport as T
from study import load,gate,valid
from policy_model import Conditional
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

class RuntimeTransport:
 def __init__(self,m,view):
  cutoff=int(pd.Timestamp(f'2026-{m:02}-01',tz='UTC').timestamp()*1000)
  tr=pd.concat([load(T.A/f'enriched_{k:02}.csv') for k in range(2,min(m,6))]+[load(T.A/'stress_enriched.csv')],ignore_index=True)
  tr=tr[tr.maturity<cutoff];assert len(tr) and tr.maturity.max()<cutoff
  self.models={};self.cols=np.array(T.VIEWS[view]);self.view=view;self.n=len(tr);self.cutoff=cutoff;self.max_maturity=int(tr.maturity.max())
  for act in (1,2):
   for side in (0,1):
    a=tr[(tr.act==act)&(tr.x0==side)]
    if len(a)>=16:self.models[act,side]=T.Transport(a,view)
  self.queries=0
 def predict(self,x,act):
  b=self.models.get((act,int(x[0])))
  if b is None:return None
  z=(x[self.cols]-b.c)/b.s;k=min(256,b.n);ds,ix=b.tree.query(z,k=k,workers=1);ds=np.ascontiguousarray(ds/np.sqrt(len(self.cols)),dtype='f8');ix=np.ascontiguousarray(ix,dtype='i4');out=np.empty(23,'f8');T.lib.transport(ix.ctypes.data,ds.ctypes.data,k,b.g.ctypes.data,b.d.ctypes.data,b.Y.ctypes.data,32,float(x[7]),out.ctypes.data);self.queries+=1;return out

def run(m,periods,lo_day=0,hi_day=999):
 activate();a=L.Replay(m);model=RuntimeTransport(m,'transport');local=RuntimeTransport(m,'transport_local');policies=os.getenv('POLICIES','control,transport,transport_local').split(',');conditional=Conditional(m) if any(k in policies for k in ['policy','sequence']) else None
 parent=None
 if m>=4:
  # Use exact preserved PLERCI-27 native-model evaluator, with its April or May frozen model.
  from capital_model import Capital,K
  from model import H,IDX
  # Native tree inference copied from original cold replay, without rebuilding unrelated cold model.
  cap=Capital(min(m,5));pflat={act:Flat(v[0],K,{'rescue','harm','alt_cliff','base_cliff'}) for act,v in cap.models.items()};dflat={act:Flat(v[0],H,set()) for act,v in cap.direct.models.items()}
  def parent(x,act):
   x=x[IDX].astype('f4')
   if act not in pflat:return 0
   p=pflat[act](x)
   if p[9]>p[10] and p[6]>0 and p[1]>0 and p[2]>=-1e-9 and p[3]<=1e-9 and p[7]<=1e-9 and p[8]<=1e-9:return act
   if act not in dflat or len(np.unique(cap.direct.models[act][1]['g']))<16:return 0
   p=dflat[act](x)
   if not(p[-1]>0 and p[0]>0 and p[3]>=-1e-9 and p[5]<=1e-9 and p[6]<=1e-9):return 0
   y,n,nd,lb=cap.direct.local(act,x)
   return act if n>=16 and nd>=4 and lb>0 and y[0]>0 and y[2]>=-1e-9 and y[3]>=-1e-9 and y[5]<=1e-9 and y[6]<=1e-9 else 0
 path=D/f'integrated_{m:02}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['period'],r['key'],r['latency'],r['kind']) for r in rows};p=D/'plerci_capital/fresh_03_admission.csv' if m==3 else D/'plerci_release/cooperative_accounts.csv';old=pd.read_csv(p);old=old[old.month==m].set_index(['period','key','latency']);errors=[]
 cohorts=[v for v in a.cohorts if v[0] in periods];cohorts=cohorts[lo_day:hi_day]
 for typ,lo,hi in cohorts:
  key=a.dates[lo];
  for lat in LATS:
   if all((typ,key,lat,k) in done for k in policies):continue
   def cb(kind,counts):
    def f(ptr,n,stage):
     try:
      x=np.ctypeslib.as_array(ptr,shape=(n,));act=2 if x[41] else 1
      if parent is not None and parent(x,act):counts[0]+=1;return act
      if kind=='control':return 0
      if kind in ('policy','sequence'):
       p=conditional.predict(x,act);take=conditional.gate(p,kind=='sequence')
      else:
       p=(model if kind=='transport' else local).predict(x,act);take=p is not None and bool(gate(p[None])[0])
      if take:counts[act]+=1;return act
      return 0
     except Exception as ex:errors.append(repr(ex));return 0
    return f
   counts=[0,0,0];b,br,_=a.run(lo,hi,lat,callback=cb('control',counts),max_changes=2)
   assert not errors,errors
   if (typ,key,lat) in old.index:
    ref=old.loc[(typ,key,lat)];assert abs(br['net']-ref.net)<1e-6 and br['late']==ref.late and br['closed']==ref.closed and abs(br['min_equity']-ref.min_equity)<1e-6,(m,key,lat,br['net'],ref.net,br['min_equity'],ref.min_equity)
   else:raise RuntimeError(('missing archived control',typ,key,lat))
   for k in policies:
    if (typ,key,lat,k) in done:continue
    n=[0,0,0]
    if k=='control':o,r=b,br;n=counts
    else:o,r,_=a.run(lo,hi,lat,callback=cb(k,n),max_changes=2)
    assert not errors,errors
    rows.append(dict(month=m,period=typ,key=key,latency=lat,kind=k,base_net=br['net'],base_equity=br['min_equity'],base_loss=br['gross_loss'],base_late=br['late'],parent_actions=n[0],new_release=n[1],new_veto=n[2],changed_receipts=int((o!=b).any(1).sum()),parity_control_rows=len(b),support_rows=model.n,support_max_maturity=model.max_maturity,**r));done.add((typ,key,lat,k))
   tmp=path.with_suffix('.tmp');pd.DataFrame(rows).to_csv(tmp,index=False);os.replace(tmp,path)
  print('COMPLETE',m,typ,key,'queries',model.queries,local.queries,flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2].split(','),int(sys.argv[3]) if len(sys.argv)>3 else 0,int(sys.argv[4]) if len(sys.argv)>4 else 999)
