"""Isolated native account branches, common clock and original reserve metrics.
Not active book balances; no independent ledger provenance is asserted.
"""
import ctypes as C, hashlib,json
from types import SimpleNamespace
from plerci_reserve_connection import W,qload,paired_teacher_arguments,defs,np,pd,ptr,P,I,L
from plerci_cliff_connection import delay_vector
F=C.c_double
lib=C.CDLL(str(W/'engine_aovl_plerci_cliff_observer.so'))
def B(name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
begin=B('hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P);advance=B('hg_event_advance',[P,I]);finish=B('hg_event_finish',[P]);read=B('hg_event_read',[P,P,P,P]);free=B('hg_event_free',[P],None);rd=B('hg_plerci_read',[P,I,L,P,P]);cnt=B('hg_plerci_count',[P]);CB=C.CFUNCTYPE(I,C.POINTER(F),I,I)
metrics=defs(W/'original_plerci/plerci_release/widen.py',fn=('metrics',),env=dict(np=np))['metrics']
# Original stress_atlas.py substitutes actual starting capital in the same formula.
import inspect
src=inspect.getsource(metrics).replace('def metrics(','def stress_metrics(').replace('cum=100+np.cumsum(cash)','cum=a.cap+np.cumsum(cash)');ns={'np':np};exec(src,ns);stress_metrics=ns['stress_metrics']
KEYS='net gross_loss min_equity access restored negative late closed terminal_reserve parent_cash parent_reserve parent_cliff chain_cliff chain_min_reserve chain_count chain_deficit subsequent_admitted subsequent_margin_reject no_later_admission parent_late parent_gap'.split()
class NativeAccountBranches:
 def __init__(self,month,q,z,e):
  self.month,self.q,self.z,self.e=month,q,z,e;self.f=z['f'];self.s=z['s'];self.ch=z['chosen'];assert np.array_equal(self.f[::2],self.f[1::2]);self.times=q['t'][self.f[::2]];self.bank=dict(np.load(W/f'original_plerci/plerci_cliff/model_{month:02}.npz'))
 def run(self,lo,hi,lat,cap,target=None):
  q,z,e=self.q,self.z,self.e;l,r=2*lo,2*hi;f=self.f[l:r];s=self.s[l:r];N=len(f);ch=self.ch[lo:hi];scores=np.zeros((len(ch),14),'f4');th=np.zeros(2,'f8');xp=np.zeros((1,5),'f4');st=np.array([cap*100,cap*100,cap*100,0,0,cap*100,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;d=np.zeros(36,'i8');end=int(np.searchsorted(q['t'],max(int(self.times[lo]+300000),int(self.times[hi-1]+32000)),'right'));assert end<len(q)
  B('configure_leverage',[F],None)(50.);B('configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ('h7off','h7act','h7trend','h7pred')],3);B('configure_chain',[P],None)(ptr(e['chain']));B('configure_capital',[P,P,I],None)(ptr(e['ep'][l:r]),ptr(xp),1)
  bank=self.bank;B('configure_cliff',[P,P,P,I,I],None)(*[ptr(bank[k]) for k in ('nodes','roots','ends')],6,0);cb=CB(lambda x,n,stage:-1);B('configure_release',[I,I,I,I,I,P],None)(*(target or (-1,-1,-1)),0,int(target is not None),C.cast(cb,P))
  a=[z['off7'][l:r+1],z['j7'],z['ch7'],z['off9'][l:r+1],z['j9'],z['score9'],z['pred9'],z['mask9']];b=[e['off'][l:r+1],e['j'],e['kind'],e['p']];h=begin(ptr(q),end,end,ptr(f),ptr(s),N,*map(ptr,a),2,lat,1,ptr(st),ptr(out),ptr(d),*map(ptr,b),0.,float(e['weight']),float(e['buffer']),13,1,int(f[0]));assert h
  try:
   assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(ch),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);assert B('hg_hft_lifecycle_enable',[P])(h);assert B('hg_plerci_enable',[P])(h);assert advance(h,end) and finish(h) and read(h,ptr(st),ptr(out),ptr(d));m=np.empty(12,'i8');v=np.empty(60,'f8');events=[]
   for k in range(cnt(h)):
    if rd(h,k,end-1,ptr(m),ptr(v)) and m[0]==6:events.append((m.copy(),v.copy()))
   assert out[:,5].sum()==round(st[0]-cap*100)
   # Optional observation-only native book export. All prior branch callers
   # leave this unset; it cannot alter the account or branch policy.
   sink=getattr(self,'book_journal_sink',None)
   if sink is not None:
    nb=B('dl41_count',[P])(h);dual=np.empty((nb,23),'i8');loss=np.empty_like(dual)
    assert B('dl41_read',[P,P,I])(h,ptr(dual),nb) and B('ml_read',[P,P,I])(h,ptr(loss),nb)
    sink(q[:end],f.copy(),s.copy(),out.copy(),dual,loss)
   ix=2*np.arange(len(ch))+ch;assert not out[np.setdiff1d(np.arange(N),ix),14].any();o=out[ix];u=o[:,14]>0;cash=o[:,5]/100.;j=o[u,1];ff=f[ix][u];ss=s[ix][u];assert np.array_equal(o[u,5],np.where(ss,q['b'][ff]-q['a'][j]-2,q['b'][j]-q['a'][ff]-2)*o[u,16]);assert np.all(j>ff)
   r=dict(net=float(cash.sum()),gross_loss=float(np.minimum(cash,0).sum()),min_equity=float(st[2]/100),late=int(o[:,7].sum()),closed=int(u.sum()),ending_balance=float(st[0]/100));return o,r,events,ix,end
  finally:free(h)
 def paired(self,lo,lat,cap):
  hi=int(np.searchsorted(self.times,self.times[lo]+300000,'left'));assert hi>lo
  b,br,events,ix,end=self.run(lo,hi,lat,cap);sel=[]
  if not events:return [],0
  vv=np.stack([v for m,v in events]);reject=vv[:,41]==0;role=vv[:,3]>0;age=vv[:,1];mark=vv[:,2]
  for mask in (~reject,reject&~role&(age<1),reject&role&(mark<0),reject&~role&(age>=3),reject&role&(age>=7),reject&(age>=14)):
   for k in np.flatnonzero(mask):
    if k not in sel:sel.append(int(k));break
   if len(sel)>=5:break
  rows=[];q=self.q;ff=self.f[2*lo:2*hi][ix];
  def outcome(o,r,maturity):
   j=int(np.searchsorted(q['t'],maturity,'right')-1);need=(q['a'][j]/50.+q['a'][j]-q['b'][j]+2)/100.;res=r['ending_balance']-need;return dict(terminal_reserve=res,access=int(res>=0),restored=int(res>=float(self.e['buffer'])),negative=int(r['net']<0),**r)
  ctx=SimpleNamespace(q=q,f=ff,cap=cap,outcome=outcome)
  for k in sorted(sel):
   m,v=events[k];tid,j,take=int(m[1]),int(m[4]),int(v[41]);act=2 if take else 1;i=int(np.flatnonzero(ix==tid)[0]);o,r,ev,_,_=self.run(lo,hi,lat,cap,(tid,j,act));assert sum(int(a[7])==act and int(a[1])==tid and int(a[4])==j for a,x in ev)==1
   done=(b[:,14]>0)&(b[:,1]<=j);assert np.array_equal(done,(o[:,14]>0)&(o[:,1]<=j)) and np.array_equal(b[done],o[done]);assert np.array_equal(o[ff<j,0],b[ff<j,0]);
   if not(b[i,14] and o[i,14]) or np.any((b[:,0]==1)&(b[:,14]==0)) or np.any((o[:,0]==1)&(o[:,14]==0)):continue
   mat=max(int(self.times[lo]+300000),int(b[b[:,14]>0,4].max()),int(o[o[:,14]>0,4].max()));assert mat<=q['t'][end-1]
   B0=stress_metrics(ctx,b,br,0,len(ff),i,mat);A=stress_metrics(ctx,o,r,0,len(ff),i,mat);row=dict(month=self.month,start=lo,first_id=lo+i,latency=lat,ord=j,ms=int(q['t'][j]),maturity=mat,take=take,act=act,prefix=int(done.sum()),start_capital=cap,evidence_origin='isolated-native-paired-account-reference',**{f'x{n}':float(x) for n,x in enumerate(v)})
   for key in KEYS:row['base_'+key]=B0[key];row['alt_'+key]=A[key];row['d_'+key]=A[key]-B0[key]
   rows.append(row)
  return rows,len(events)
if __name__=='__main__':
 month=4;q=qload(month)[:35116];z=dict(np.load(W/f'original_hft/forecast_fixture_{month}.npz'));e=dict(np.load(W/f'original_plerci/forecast_{month}.npz'));a=NativeAccountBranches(month,q,z,e);natural=[];stress=[];runs=[]
 for lo in np.r_[0,np.flatnonzero(np.diff(a.times//1800000))+1]:
  lo=int(lo)
  if a.times[lo]+332000>=q['t'][-1]:continue
  for lat in (0,-2):
   rows,n=a.paired(lo,lat,100.);natural+=rows;runs.append([lo,lat,100.,n,len(rows)]);print(runs[-1],flush=True)
   j=max(0,int(a.f[2*lo])-1);need=(q['a'][j]/50.+q['a'][j]-q['b'][j]+2)/100.
   for res in (.25,1.,2.):
    cap=float(np.ceil((need+res)*100)/100);rows,n=a.paired(lo,lat,cap);stress+=rows;runs.append([lo,lat,cap,n,len(rows)]);print(runs[-1],flush=True)
 assert natural and stress
 na=pd.DataFrame(natural);sa=pd.DataFrame(stress);cut=int(q['t'][-1])+1;bindings,counts=paired_teacher_arguments(na,sa,cut,W/'deferred_reserve_models'/'isolated_branch_reference',evidence_origin='isolated-native-paired-account-reference');na.to_csv(W/'plerci_native_natural_reference.csv',index=False);sa.to_csv(W/'plerci_native_stress_reference.csv',index=False);receipt=dict(month=month,quotes=len(q),quote_hash=hashlib.sha256(memoryview(q)).hexdigest(),runs=runs,natural=len(na),stress=len(sa),bindings=len(bindings),counts=counts,fit_called=False,authority_changed=False,independent_book_teachers=0);(W/'plerci_native_branch_teacher_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt,flush=True)
