"""Focused May native release recipients; no predecessor model requalification."""
import pathlib,os,sys,ctypes as C,json,hashlib,numpy as np
from types import SimpleNamespace
from collections import defaultdict,Counter
from plerci_longitudinal_feedback import NativeBranchSupport,qload,W,ro
from r99_r61_ordinary_consumers import LANES
s=(W/'run_native.py').read_text();exec(compile(s[:s.index('MODE=sys.argv[1]')],str(W/'run_native.py'),'exec'))
lib=C.CDLL(str(W/'engine_aovl_plerci_cliff_observer.so'))
def B(name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
begin=B('hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P);advance=B('hg_event_advance',[P,I]);finish=B('hg_event_finish',[P]);read=B('hg_event_read',[P,P,P,P]);free=B('hg_event_free',[P],None)
month=5;q=qload(month)[:35116];n=len(q);z=dict(np.load(W/f'plerci_veto_hft_m{month}_{n}.npz'));e=dict(np.load(W/f'plerci_veto_protection_m{month}_{n}.npz'));f=z['f'];side=z['s'];N=len(f);s0=z['chosen'];scores=np.zeros((len(s0),14),'f4');th=np.zeros(2,'f8');st=np.array([10000,10000,10000,0,0,10000,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8');h=0
try:
 B('configure_leverage',[F],None)(50.);B('configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3)
 xp=np.zeros((1,5),'f4');B('configure_chain',[P],None)(ptr(e['chain']));B('configure_capital',[P,P,I],None)(ptr(e['ep']),ptr(xp),1)
 bank=dict(np.load(W/f'original_plerci/plerci_cliff/model_{month:02}.npz'));B('configure_cliff',[P,P,P,I,I],None)(*[ptr(bank[k]) for k in ('nodes','roots','ends')],6,0)
 callback_type=C.CFUNCTYPE(I,C.POINTER(F),I,I);release_cb=callback_type(lambda x,n,stage:-1);B('configure_release',[I,I,I,I,I,P],None)(-1,-1,-1,0,0,C.cast(release_cb,P))
 h=begin(ptr(q),n,n,ptr(f),ptr(side),N,*[ptr(z[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],2,0,1,ptr(st),ptr(out),ptr(diag),*[ptr(e[k]) for k in ['off','j','kind','p']],0.,float(e['weight']),float(e['buffer']),13,1,int(f[0]));assert h
 assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);assert B('hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,R(),RL());assert B('hg_hft_lifecycle_enable',[P])(h);assert B('hg_plerci_enable',[P])(h);assert advance(h,n) and finish(h) and read(h,ptr(st),ptr(out),ptr(diag));assert not errors,errors;assert out[:,5].sum()==round(st[0]-10000)
 rd=B('hg_plerci_read',[P,I,L,P,P]);cnt=B('hg_plerci_count',[P]);peer=B('hg_plerci_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B('hg_aovl_lane_count',[P,I,I,I,I]);lr=B('hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(12,'i8');v=np.empty(60,'f8');byid=defaultdict(list);receiver=SimpleNamespace(packets={},lanes={});cutoff=n-1
 for i in range(cnt(h)):
  if rd(h,i,cutoff,ptr(m),ptr(v)) and m[0]==6:
   assert m[11]==60 and v[0]==m[3] and q['t'][m[4]]==m[10]
   receiver.packets[i]=(ro(m),ro(v),{},{});byid[int(m[1])].append(i)
 lm=np.empty(14,'i8');hist=np.empty(300,'f8');path=np.empty(24,'f8');r1=np.empty(134,'f4');pm=np.empty(26,'i8');pv=np.empty(60,'f8')
 for k in LANES:
  for a in range(lc(h,*k)):
   args=(h,*k,a)
   if not lr(*args,cutoff,ptr(lm),ptr(hist),ptr(path),ptr(r1)):continue
   for i in byid.get(int(lm[0]),()):
    if peer(*args,i,cutoff,ptr(pm),ptr(pv)):
     mm,x,_,_=receiver.packets[i];assert np.array_equal(mm,pm[:12]) and np.array_equal(lm,pm[12:]) and np.array_equal(x,pv)
     receiver.lanes.setdefault(k,[]).append((i,ro(lm),{},{}))
 support=NativeBranchSupport.saved(month,int(q['t'][0]));r=support.attach(receiver);assert r['events'] and r['forecast_events'] and r['recipient_deliveries'];by=Counter();fc=Counter();gates=Counter()
 for k,items in support.recipient_references.items():
  for _,ref in items:
   by[k[0]]+=bool(ref['forecast']);fc.update(ref['forecast'].keys());gates.update(g for g,v in ref['decisions'].items() if v)
 r.update(quote_count=n,quote_hash=hashlib.sha256(memoryview(q)).hexdigest(),closed=int(out[:,14].sum()),forecast_deliveries_by_book=dict(by),forecast_counts=dict(fc),reference_gate_selections=dict(gates),source='May predicted-side native recipient fixture; earlier April isolated-account support; no book account teacher',fit_called=False,authority_changed=False)
 (W/'plerci_native_support_recipient_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)
finally:
 if h:free(h)
