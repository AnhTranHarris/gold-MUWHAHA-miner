"""WHATIF V4: fixed integrated historical policy, not autonomous or live EA.
Run on archived chronological Coinexx bid/ask ticks. No refit, no future labels in exit callbacks.
"""
import os,sys,pathlib,ctypes as C,hashlib
os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent; ROOT=pathlib.Path(os.getenv('HYBRIDGATE_ROOT','/mnt/data/plerci_integrated'))
sys.path.insert(0,str(ROOT/'plerci_release')); import release as L
np,pd,R,S=L.np,L.pd,L.R,L.S
from capital_model import Capital,K
from model import H,IDX
sys.path.insert(0,str(ROOT));from integrated_transport import Flat
LATS=[0,250,1000,-2]
# Use existing release engine; callback feature layout is original 45 fields, not the later experimental 60 fields.
R.S=S
class Runtime:
 def __init__(self,m):
  self.m=m; self.v=dict(np.load(ROOT/f'whatif_v3/execution_{m:02}.npz'));self.f=self.v['fill_ordinal'];self.s=self.v['correct_side'];self.q=R.qload(m);self.n=len(self.q)
  assert np.array_equal(self.q['t'][self.f],self.v['fill_ms']);assert np.all(np.diff(self.q['t'])>=0);assert np.all(self.q['a']>=self.q['b'])
  if m<9 and self.q['t'][-1]-self.q['t'][self.f[-1]]<31000:self.q=np.concatenate([self.q,R.qload(m+1)[:1]])
  self.times=np.ascontiguousarray(self.q['t']);self.z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));assert len(self.z['off7'])==len(self.f)+1
  if m>=2:
   self.a=dict(np.load(f'/tmp/plerci_next/next{m:02}.npz'));p=np.load(f'/tmp/plerci_seq/forecast{m:02}.npz') if m>=3 else None
   self.pred=np.ascontiguousarray(np.column_stack([self.a['pred'][:,0],p['joint'] if m>=3 else self.a['pred'][:,0][:,[0,1,51,52,53]]]),'f4');self.ep=np.load(f'/tmp/plerci_capital/pred_entry_{m:02}.npz')['pred'];self.chain=np.load(ROOT/f'plerci_seq/chain_table_{m:02}.npz')['reserve'] if m>=3 else np.full(108,1e9,'f4');self.model=dict(np.load(ROOT/f'plerci_cliff/model_{m:02}.npz')) if m>=4 else None
  else:
   self.a=dict(off=np.zeros(len(self.f)+1,'i4'),j=np.empty(0,'i4'),typ=np.empty(0,'i1'),prior_mean=0.,loss_weight=0.,gap_buffer=0.);self.pred=np.empty((0,65),'f4');self.ep=np.zeros((len(self.f),5),'f4');self.chain=np.full(108,1e9,'f4');self.model=None
  self.xp=np.zeros((1,5),'f4');self.errors=[];self.n_release=0;self.n_veto=0
  self.cap=Capital(min(m,5)) if m>=4 else None
  if self.cap:
   self.pflat={a:Flat(v[0],K,{'rescue','harm','alt_cliff','base_cliff'}) for a,v in self.cap.models.items()};self.dflat={a:Flat(v[0],H,set()) for a,v in self.cap.direct.models.items()};self.groups={a:len(np.unique(v[1]['g'])) for a,v in self.cap.direct.models.items()}
  self.dates=pd.to_datetime(self.v['fill_ms'],unit='ms').strftime('%Y-%m-%d');self.cohorts=[('month',0,len(self.f))]
  for typ,lab in [('day',self.dates),('week_fragment',pd.to_datetime(self.v['fill_ms'],unit='ms').to_period('W-SUN').astype(str))]:
   cuts=np.r_[0,np.flatnonzero(lab[1:]!=lab[:-1])+1,len(self.f)];self.cohorts.extend((typ,int(a),int(b)) for a,b in zip(cuts[:-1],cuts[1:]))
 def callback(self,ptr,n,stage):
  try:
   x=np.ctypeslib.as_array(ptr,shape=(n,));act=2 if x[41] else 1;x=x[IDX].astype('f4')
   if act not in self.pflat:return 0
   p=self.pflat[act](x);take=(p[9]>p[10] and p[6]>0 and p[1]>0 and p[2]>=-1e-9 and p[3]<=1e-9 and p[7]<=1e-9 and p[8]<=1e-9)
   if not take and act in self.dflat and self.groups[act]>=16:
    p=self.dflat[act](x)
    if p[-1]>0 and p[0]>0 and p[3]>=-1e-9 and p[5]<=1e-9 and p[6]<=1e-9:
     y,n,nd,lb=self.cap.direct.local(act,x);take=n>=16 and nd>=4 and lb>0 and y[0]>0 and y[2]>=-1e-9 and y[3]>=-1e-9 and y[5]<=1e-9 and y[6]<=1e-9
   if take:
    self.n_release+=act==1;self.n_veto+=act==2;return act
   return 0
  except Exception as e:self.errors.append(repr(e));return 0
 def run(self,lo,hi,lat,cap,policy,risk=1):
  self.errors=[];self.n_release=self.n_veto=0;S.configure_chain(self.chain.ctypes.data);ep=np.ascontiguousarray(self.ep[lo:hi]);S.configure_capital(ep.ctypes.data,self.xp.ctypes.data,int(policy=='V4' and self.m>=2));model=self.model if policy=='V4' and risk else None
  S.configure_cliff(*((model['nodes'].ctypes.data,model['roots'].ctypes.data,model['ends'].ctypes.data,6,0) if model is not None else (None,None,None,0,0)))
  cb=L.CB(self.callback) if policy=='V4' and risk and self.cap else None;S.configure_release(-1,-1,-1,0,2,C.cast(cb,C.c_void_p) if cb else None)
  end=len(self.q) if hi==len(self.f) and lo==0 else min(len(self.q),int(np.searchsorted(self.times,self.times[self.f[hi-1]]+31000,'right'))+1)
  # Matching risk-disabled cash comparison: V3 guard off; V4 guard on, never grant new entry when overdue.
  # For risk-enabled comparison, both use the overdue-position guard.
  st=R.init(cap);o=np.zeros((hi-lo,16),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8');z=self.z;a=self.a
  ptr=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']]
  mode=13 if policy=='V4' and self.m>=2 else 0;guard=int(risk or policy=='V4')
  S.stream(self.q.ctypes.data,end,self.n,self.f[lo:hi].ctypes.data,self.s[lo:hi].ctypes.data,hi-lo,*[x.ctypes.data for x in ptr],2,lat,risk,st.ctypes.data,o.ctypes.data,diag.ctypes.data,a['off'][lo:hi+1].ctypes.data,a['j'].ctypes.data,a['typ'].ctypes.data,self.pred.ctypes.data,float(a['prior_mean']),float(a['loss_weight']),float(a['gap_buffer']),mode,guard,int(self.f[lo]))
  assert not self.errors,self.errors;assert diag[17]==hi-lo and diag[18]==0 and (o[:,0]>0).all() and st[9]<=3
  u=o[:,14].astype(bool);ff=self.f[lo:hi][u];ss=self.s[lo:hi][u];jj=o[u,1];rq=o[u,2];rt=o[u,3];q=self.q;val=o[u,5];delay=R.delay_vector(q,ff,ss,lat)
  assert np.array_equal(val,np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert np.array_equal(o[u,4],q['t'][jj]);assert np.all(jj>ff);assert (q['t'][jj]>=rt+delay).all();assert (jj[rq>=0]>rq[rq>=0]).all();assert (q['t'][jj[rq<0]]>rt[rq<0]).all();assert (o[u,7]==(q['t'][jj]-q['t'][ff]>=30000)).all();prev=jj-1;assert np.all((prev<=rq)|(q['t'][prev]<rt+delay)|((rq<0)&(q['t'][prev]<=rt)))
  assert o[:,5].sum()==round(st[0]-cap*100);assert u.sum()+sum((o[:,0]==k).sum() for k in [2,3,4])==len(o)
  cash=val/100.;w=cash[cash>0];l=cash[cash<0];age=q['t'][jj]-q['t'][ff];late=o[u,7].astype(bool)
  rec=dict(scheduled=len(o),closed=int(u.sum()),wins=len(w),losses=len(l),breakeven=int((cash==0).sum()),gross_win=w.sum(),gross_loss=l.sum(),net=cash.sum(),avg_win=w.mean() if len(w) else np.nan,avg_loss=l.mean() if len(l) else np.nan,net_per_trade=cash.mean() if len(cash) else np.nan,late=int(late.sum()),gap=int(o[u,6].sum()),margin_reject=int((o[:,0]==3).sum()),capacity_reject=int((o[:,0]==2).sum()),risk_reject=int((o[:,0]==4).sum()),stopout=int(o[:,10].sum()),min_equity=st[2]/100,max_dd_pct=st[4],ending_balance=st[0]/100,early=int(diag[19]),deadline_entry_block=int(diag[20]),stale_watchdog=int(diag[22]),cliff_actions=S.cliff_actions(),cliff_actual=S.cliff_actual(),cliff_correct=S.cliff_correct(),release_count=self.n_release,veto_count=self.n_veto,hft07_commits=int(o[:,8].sum()),hft09_selected=int((o[:,9]>0).sum()),hft09_actual=int(diag[5]),hft09_corrective=int(diag[6]),sequence_authority=int(diag[7]),max_age_ms=int(age.max(initial=0)),late_net=float(cash[late].sum()),late_loss=float(cash[late&(cash<0)].sum()),fills_verified=int(u.sum()))
  return o,rec

def atomic_csv(df,path):
 p=path.with_suffix('.tmp');df.to_csv(p,index=False);os.replace(p,path)
def atomic_npz(path,**k):
 p=path.with_suffix('.tmp.npz');np.savez_compressed(p,**k);os.replace(p,path)
def main(m):
 a=Runtime(m);path=D/f'accounts_{m:02}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['period'],r['key'],r['latency'],r['policy'],r['capital'],r['risk']) for r in rows};periods=os.getenv('PERIODS','month,day,week_fragment').split(',');lats=[int(x) for x in os.getenv('LATS','0,250,1000,-2').split(',')];policies=os.getenv('POLICIES','V3,V4').split(',')
 for typ,lo,hi in a.cohorts:
  if typ not in periods:continue
  key=a.dates[lo];specs=[(100,1)] if typ!='month' else [(100,1),(500,1),(500,0)]
  for cap,risk in specs:
   for lat in lats:
    for policy in policies:
     k=(typ,key,lat,policy,cap,risk)
     if k in done:continue
     o,r=a.run(lo,hi,lat,cap,policy,risk);r.update(month=m,period=typ,key=key,latency=lat,policy=policy,capital=cap,risk=risk,lo=lo,hi=hi)
     if typ=='month':
      # Full original trade identity and executed receipts for independent economic grading.
      if policy=='V3' and risk==0 and lat>=0:assert np.array_equal(o[:,:15],a.v[f'hft07_hft09_{lat}']),(m,lat,'V3 receipt parity')
      atomic_npz(D/f'receipts_{m:02}_{policy}_{cap}_{risk}_{lat}.npz',o=o,fill_ordinal=a.f,side=a.s,fill_ms=a.v['fill_ms'])
      print('MONTH',m,policy,cap,risk,lat,r['net'],r['late'],r['closed'],flush=True)
     rows.append(r);done.add(k);atomic_csv(pd.DataFrame(rows),path)
  if typ!='month':print('COHORT',m,typ,key,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
