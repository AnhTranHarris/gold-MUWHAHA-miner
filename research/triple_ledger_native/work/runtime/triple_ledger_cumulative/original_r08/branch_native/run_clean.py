"""Original WHATIF V4 conditional experiment. No alternate authority or refit.
Historical R99 predictions may be tested separately with --predicted-direction.
Original native V4 policy (mode 13, HFT07/HFT09 mode 2), not mode14/holddual.
"""
from inference_helpers import *
from pathlib import Path
from fast_cache import cache_hft
from entry_assembly import assemble
import argparse,shutil,gc,time
from spool import Spool
from native_trail_bridge import Lane,digest
TRAIL_MODE=int(os.getenv("HG_TRAIL_MODE","0"))
assert TRAIL_MODE in range(5)
def schedule(clock):
 return np.ascontiguousarray(np.loadtxt(D/'session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'))
lib=C.CDLL(str(D/'stream_release.so'))
lib.configure_coop_trace.argtypes=[C.c_char_p];lib.configure_coop_trace.restype=I;lib.finish_coop_trace.restype=C.c_int64
lib.configure_watchdog.argtypes=[I];lib.watchdog_stat.restype=C.c_int64
lib.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[C.c_double]*3+[I,I,I]
lib.configure_governor.argtypes=[I,P,I];lib.governor_stat.argtypes=[I];lib.governor_stat.restype=C.c_int64
lib.configure_leverage.argtypes=[C.c_double];lib.configure_leverage.restype=None
lib.configure_chain.argtypes=[P];lib.configure_capital.argtypes=[P,P,I];lib.configure_cliff.argtypes=[P,P,P,I,I];lib.configure_release.argtypes=[I,I,I,I,I,P]
lib.configure_hold.argtypes=[P,P,P,P,I];lib.holding_stat.argtypes=[I];lib.holding_stat.restype=C.c_int64
RELEASE=C.CFUNCTYPE(I,C.POINTER(C.c_double),I,I)
# Use the original PLERCI-27 gate, not an alternative local support or new score adjustment.
orig=D/'reference_v4.py'
tree=ast.parse(orig.read_text());node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Runtime');method=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=='callback');env={'np':np};exec(compile(ast.Module(body=[method],type_ignores=[]),str(orig),'exec'),env);original_callback=env['callback']
# Same frozen model predictions using LightGBM; use native original flattened evaluator when available.
class Heads:
 def __init__(self,heads):self.heads=heads
 def __call__(self,x):return np.array([h if isinstance(h,float) else h.predict(x.reshape(1,-1),num_threads=1)[0] for h in self.heads],dtype='f8')

def protective_scores(a,q,f,s,all_f):
 """Archived restore_frozen_scores.py, evaluated only on original causal feature rows."""
 a.bind(q,f,s);n=len(a.j);now=q['t'][a.j];t=q['t'][all_f];k=np.searchsorted(all_f,a.j,'left');cad=[(k-np.searchsorted(t,now-w,'left')).astype('f4') for w in [1000,3000,7000,14000]];cad.append(np.minimum(30,np.where(k>0,(now-t[np.maximum(k-1,0)])*.001,30)).astype('f4'));X=np.column_stack([a.x,a.geo,*cad,a.pre[a.i]]).astype('f4');p=np.zeros((n,65),'f4');roles=np.where(a.typ>=6,3,np.where(np.isin(a.typ,[0,5]),0,np.where(a.typ==1,1,2)))
 def predict(h,x,leaf=False):return h.boost.predict(x,pred_leaf=leaf,num_threads=1)
 for key in a.head:
  role,side=key;mask=(roles==role)&(s[a.i]==side);Z=X[mask]
  if not len(Z):continue
  for i,h in enumerate(a.head[key]):p[mask,i]=predict(h,Z).astype('f4')
  le=predict(a.part[key],Z,True);pr=np.zeros((len(Z),46),'f4')
  for i in range(le.shape[1]):pr+=a.tabs[key][str(i)][le[:,i].astype('i4')]/le.shape[1]
  p[mask,2:48]=pr
 for k,h in enumerate(a.res):
  le=predict(h,X,True)
  for j in range(le.shape[1]):p[:,48:60]+=a.restab[f'{k}_{j}'][le[:,j].astype('i4')]/(3*le.shape[1])
 if a.m>=3:
  X=np.column_stack([X,a.seq]).astype('f4');probs=np.zeros((n,16),'f4');branch={0:np.ones(n,'f4')}
  for d,h in enumerate(a.transitions):
   nxt={}
   for c,w in branch.items():
    z=predict(h,np.column_stack([X,np.full(n,c,'f4')])).astype('f4');probs[:,c]=w*z[:,0]
    if d==0:probs[:,15]=w*z[:,3]
    for j in (0,1):
     child=c*2+1+j
     if d==2:probs[:,child]=w*z[:,j+1]
     else:nxt[child]=w*z[:,j+1]
   branch=nxt
  assert np.max(abs(probs.sum(1)-1),initial=0)<1e-5
  Z=np.column_stack([X,probs]);pred=[predict(h,Z).astype('f4') for h in a.joint];p[:,60:62]=np.column_stack(pred[:2]);p[:,62:65]=np.maximum(0,np.maximum(0,pred[2])[:,None]+p[:,51:54]-p[:,51:54].mean(1)[:,None])
 else:p[:,60:65]=p[:,[0,1,51,52,53]]
 return p

def run(m,limit,capital,lat,predicted):
 q0=np.memmap(RAW/f'month{m:02}.bin',Q,'r');nreal=len(q0)
 if TRAIL_MODE:
  assert m>=2,"January is protected cold start; no experimental authority"
  f,s,original,meta,entry_context=assemble(m,q0,conditional_direction=not predicted,return_context=True)
 else:f,s,original,meta=assemble(m,q0,conditional_direction=not predicted)
 if limit:
  f,s,original=[v[:limit] for v in [f,s,original]]
  if TRAIL_MODE:entry_context=entry_context[:limit].copy()
 # Test only requested number of original entries, allowing real quote witnesses through close.
 q=q0
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:
  nextpath=RAW/f'month{m+1:02}.bin'
  if not nextpath.exists() and m in (3,7):
   nextpath=RAW/f'month{m+1:02}_first.bin';proof=json.loads((D.parent/('boundary_receipt.json' if m==3 else 'restore_july/receipt.json')).read_text());assert digest(nextpath)==proof['quote_sha256' if m==3 else 'boundary_sha256'] and nextpath.stat().st_size==16
  q=np.concatenate([q,np.memmap(nextpath,Q,'r')[:1]])
 if limit:q=q[:min(len(q),int(np.searchsorted(q['t'],q['t'][f[-1]]+31000,'right'))+1)]
 f,s=np.ascontiguousarray(f,'i4'),np.ascontiguousarray(s,'i1');n=len(f);a=Protection(q,f,s,m)
 sp=None
 if m>=2:
  sp=Spool(D/f'cache_{m:02}_{n}_{"predicted" if predicted else "whatif"}',dict(month=m,n=n,decision_digest=meta['decision_digest'],side=hashlib.sha256(s.tobytes()).hexdigest(),source=hashlib.sha256((D/'inference_helpers.py').read_bytes()).hexdigest()))
  if sp.progress('hft')<n:
   prepared=(A.prefix(q),dict(np.load(A.D/f'model_{m}.npz')),dict(np.load(A.D/f'persist_model_{m}.npz')),dict(np.load(M.D/f'model_{m}.npz')))
   for lo in range(sp.progress('hft'),n,1800):
    hi=min(n,lo+1800);part=cache_hft(q,f[lo:hi],s[lo:hi],m,True,prepared);sp.append('hft',hi,part);del part
    if lo%9000==0 or hi==n:print('HFT',m,hi,n,flush=True)
   del prepared;gc.collect()
  z={k:sp.get(k) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9','h7off','h7act','h7trend','h7pred']}
 else:z=cache_hft(q,f,s,m,False)
 if m>=2:
  # Bound feature construction by trade blocks, retaining global prior-entry cadence.
  for lo in range(sp.progress('protection'),n,2000):
   hi=min(n,lo+2000);ff=f[lo:hi];ss=s[lo:hi];v=protective_scores(a,q,ff,ss,f);sp.append('protection',hi,dict(forecastE=v,jE=a.j,kindE=a.typ,offE=a.off));del v
   if lo%10000==0 or hi==n:print('PROTECTION',m,hi,n,flush=True)
  p=sp.get('forecastE');a.j=sp.get('jE');a.typ=sp.get('kindE');a.off=sp.get('offE');assert len(p)==a.off[-1]
 else:p=np.empty((0,65),'f4')
 # Window research: slice original full-month forecasts, preserving absolute quote ordinals.
 window=os.getenv('HG_WINDOW','')
 if window:
  begin,end=window.split(':');t0,t1=np.datetime64(begin,'ms').astype('i8'),np.datetime64(end,'ms').astype('i8');lo,hi=np.searchsorted(q['t'][f],[t0,t1]);assert hi>lo
  a.ep=np.ascontiguousarray(a.ep[lo:hi]);a.off=a.off[lo:hi+1]
  for k in ('off7','off9'):z[k]=z[k][lo:hi+1]
  # h7off indexed by absolute j7 rows, therefore no slice or rebasing.
  f,s,original,entry_context=[np.ascontiguousarray(v[lo:hi]) for v in (f,s,original,entry_context)];n=len(f)
  q=q[:min(len(q),int(np.searchsorted(q['t'],q['t'][f[-1]]+31000,'right'))+1)]
  meta['research_window']=window;meta['window_lo']=int(lo);meta['window_hi']=int(hi)
 lib.configure_chain(ptr(a.chain));xp=np.zeros((1,5),'f4');lib.configure_capital(ptr(a.ep),ptr(xp),int(m>=2));lib.configure_cliff(*((ptr(a.cliff['nodes']),ptr(a.cliff['roots']),ptr(a.cliff['ends']),6,0) if a.cliff else (None,None,None,0,0)))
 if m>=4:
  a.pflat={k:Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};a.n_release=a.n_veto=0;env['IDX']=a.IDX;cb=RELEASE(lambda x,n,stage:original_callback(a,x,n,stage))
 else:cb=None
 lib.configure_release(-1,-1,-1,0,2,C.cast(cb,P) if cb else None)
 print("FORECASTS READY",m,n,flush=True)
 mode="predicted" if predicted else "whatif"
 # Same forecasts, separate broker/account stress scenarios. 50: original V4; 500: source report.
 scenarios=[(500,c,l,policy_name) for policy_name in ('base','ladder') for c in (100,500) for l in (0,250,1000,-2)]
 if os.getenv('HG_NOMINAL_ONLY')=='1':scenarios=[x for x in scenarios if x[2]==0]
 if os.getenv('HG_LADDER_ONLY')=='1':scenarios=[x for x in scenarios if x[3]=='ladder']
 if os.getenv('HG_TRACE_ONLY')=='1':scenarios=[x for x in scenarios if x[1]==100 and x[2]==0 and x[3]=='ladder']
 if TRAIL_MODE:
  scenarios=[x for x in scenarios if x[1]==int(os.getenv('HG_TRAIL_CAPITAL','100')) and x[2]==int(os.getenv('HG_TRAIL_LATENCY','0')) and x[3]=='ladder'];assert len(scenarios)==1
  assert os.getenv('HG_TRACE_ONLY')!='1','Use native lane evidence, not legacy trace-only output' 
 for lv,cap0,lat,scenario in scenarios:
  dest=D/f'm{m:02}_{scenario}_{cap0}_{lat}'
  if not TRAIL_MODE and dest.with_suffix('.npz').exists() and dest.with_suffix('.json').exists() and os.getenv('HG_RESUME')=='1':
   previous=json.loads(dest.with_suffix('.json').read_text());assert previous['decision_digest']==meta['decision_digest'] and previous['tested_entries']==n and previous['conditional']==(not predicted);continue
  capmode=2 if scenario=='ladder' else 0;w=schedule('nyplus7') if capmode else np.empty((0,4),'i8');lib.configure_governor(capmode,ptr(w),len(w))
  if scenario=='carry' and m>1:
   parent=D/f'carry_m{m-1:02}_{cap0}_{lv}_{lat}_{mode}.npz'
   if not parent.exists() and os.getenv('HG_WAIT_CARRY')=='1':
    deadline=time.monotonic()+900
    while not parent.exists() and time.monotonic()<deadline:time.sleep(2)
   if not parent.exists():
    print('SKIP CARRY: previous month missing',m,cap0,flush=True);continue
   with np.load(parent) as par:
    if par['diag'][18]:print('SKIP CARRY: prior positions unresolved',m,cap0,flush=True);continue
    st=par['state'].copy()
   capital=float(st[0]/100)
  else:
   capital=cap0;st=np.array([capital*100,capital*100,capital*100,0,0,capital*100,1e20,1e20,0,0,0],'f8')
  hm=3;lib.configure_leverage(float(lv));lib.configure_watchdog(int(os.getenv("HG_WATCHDOG","0")))
  lib.configure_hold(*([ptr(z[k]) for k in ["h7off","h7act","h7trend","h7pred"]] if m>=2 else [None]*4),hm if m>=2 else 0)
  lib.configure_cliff(*((ptr(a.cliff['nodes']),ptr(a.cliff['roots']),ptr(a.cliff['ends']),6,0) if a.cliff else (None,None,None,0,0)))
  lib.configure_release(-1,-1,-1,0,2,C.cast(cb,P) if cb else None)
  o=np.zeros((n,17),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8');args=[z[k] for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']]
  trace=D/f'trace_m{m:02}_{cap0}_{lat}.bin';assert lib.configure_coop_trace(str(trace.with_suffix('.tmp')).encode() if os.getenv('HG_TRACE_ONLY')=='1' else None)
  lane=None
  if TRAIL_MODE:
   prior_proof=None
   if int(os.getenv("HG_TRAIL_VARIANT","3"))>=5:
    prior_file=Path(os.getenv('HG_PRIOR_FILE',str(D/'trajectory_prior.bin')))
    prior_proof=json.loads(Path(os.getenv('HG_PRIOR_RECEIPT',str(D/'prior_receipt.json'))).read_text())
    assert (m>prior_proof['training_month'] or (window and prior_proof.get('training_end','9999')<=window.split(':')[0])) and digest(prior_file)==prior_proof['model_sha256']
    lib.hg_trail_load_prior.argtypes=[C.c_char_p];lib.hg_trail_load_prior.restype=I
    assert lib.hg_trail_load_prior(os.fsencode(prior_file))==1
   assert int(os.getenv('HG_WATCHDOG','0'))==0,'R03 protected comparator requires watchdog off'
   model_digest=hashlib.sha256()
   for name in sorted(z):model_digest.update(memoryview(np.ascontiguousarray(z[name]).view('u1').reshape(-1)))
   for arr in (p,a.off,a.j,a.typ,a.ep,a.chain):model_digest.update(memoryview(np.ascontiguousarray(arr).view('u1').reshape(-1)))
   if a.cliff:
    for key in ('nodes','roots','ends'):model_digest.update(memoryview(np.ascontiguousarray(a.cliff[key]).view('u1').reshape(-1)))
   identity=dict(forecast_sha=model_digest.hexdigest(),geometry_sha=hashlib.sha256((D/'cooperative_trail.hpp').read_bytes()+(D/'trajectory_prior.hpp').read_bytes()+(D/'reliability.hpp').read_bytes()).hexdigest(),month=m,capital=cap0,latency=lat,leverage=lv,direction=meta['direction_mode'],entries=len(f),quote_sha=digest(RAW/f'month{m:02}.bin'),entry_sha=hashlib.sha256(entry_context.tobytes()+f.tobytes()+s.tobytes()).hexdigest(),source_sha=digest(D/'stream_release.cpp'))
   if int(os.getenv('HG_TRAIL_VARIANT','3'))>=11:
    policy_name='policy_seq_prior' if int(os.getenv('HG_TRAIL_VARIANT','3'))>=14 else 'policy_prior';pp=json.loads((D/(policy_name+'.json')).read_text());assert window and pp['training_end']<=window.split(':')[0] and digest(D/(policy_name+'.bin'))==pp['model_sha256'];identity['policy_model_sha256']=pp['model_sha256'];identity['geometry_sha']=hashlib.sha256((identity['geometry_sha']+digest(D/'policy_lifecycle.hpp')).encode()).hexdigest()
    lib.hg_policy_load.argtypes=[C.c_char_p];lib.hg_policy_load.restype=I;assert lib.hg_policy_load(os.fsencode(D/(policy_name+'.bin')))==1
   if window:identity['research_window']=window
   if prior_proof is not None:identity['trajectory_prior_sha256']=prior_proof['model_sha256']
   ld=D/'integrated_lanes'/f'm{m:02}_{cap0}_{lat}_{mode}_lane{TRAIL_MODE}_v{os.getenv("HG_TRAIL_VARIANT","3")}'
   if window:ld=ld.with_name(ld.name+'_'+window.replace(':','_'))
   lane=Lane(lib,TRAIL_MODE,entry_context,f,s,identity,ld.with_name(ld.name+'_episodes.bin'),os.getenv('HG_TRAIL_SHADOW'),q=q)
   lib.hg_trail_set_variant(int(os.getenv('HG_TRAIL_VARIANT','3')),a.weight)
   commit_tmp=None
   if os.getenv('HG_CAPTURE_COMMITS')=='1':
    commit_tmp=ld.with_name(ld.name+'_commits.tmp');lib.hg_commit_open.argtypes=[C.c_char_p];lib.hg_commit_open.restype=I;lib.hg_commit_finish.restype=I;assert lib.hg_commit_open(os.fsencode(commit_tmp))==1
   policy_pairs=None;policy_proof=None
   if int(os.getenv('HG_TRAIL_VARIANT','3'))>=11 and TRAIL_MODE>=3:
    from policy_bridge import attach
    policy_pairs,policy_proof=attach(lib,os.environ['HG_TRAIL_SHADOW'],os.environ['HG_POLICY_ACTIVE'],q,f,s,identity)
  lib.stream(ptr(q),len(q),min(nreal,len(q)),ptr(f),ptr(s),n,*[ptr(v) for v in args],2,lat,1,ptr(st),ptr(o),ptr(diag),ptr(a.off),ptr(a.j),ptr(a.typ),ptr(p),0.,a.weight,a.buffer,13 if m>=2 else 0,1,int(f[0]))
  lane_record=lane.finish() if lane else None
  if TRAIL_MODE and commit_tmp is not None:
   assert lib.hg_commit_finish()==1;commit_file=commit_tmp.with_suffix('.bin');os.replace(commit_tmp,commit_file);meta['first_commit_sha256']=digest(commit_file)
  rows=lib.finish_coop_trace()
  if os.getenv('HG_TRACE_ONLY')=='1':os.replace(trace.with_suffix('.tmp'),trace);print('TRACE',m,rows,flush=True)
  assert not a.errors,a.errors;u=o[:,14]>0;ff=f[u];ss=s[u];jj=o[u,1];v=o[u,5];assert np.array_equal(v,o[u,16]*np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert (jj>ff).all() and np.array_equal(o[u,4],q['t'][jj]);assert np.array_equal(o[u,7],(q['t'][jj]-q['t'][ff]>=30000));assert v.sum()==round(st[0]-capital*100)
  meta=meta.copy();meta.update(start_balance=capital,initial_capital=cap0,leverage=lv,scenario=scenario,latency_ms=lat,tested_entries=n,closed=int(u.sum()),unresolved=int(diag[18]),net_cents=int(v.sum()),gross_win_cents=int(v[v>0].sum()),gross_loss_cents=int(-v[v<0].sum()),wins=int((v>0).sum()),losses=int((v<0).sum()),flat=int((v==0).sum()),min_equity_cents=float(st[2]),max_drawdown_pct=float(st[4]),margin_denied=int(diag[14]),capacity_denied=int(diag[13]),stopouts=int(diag[11]),deadline_breaches=int(diag[2]),hft07_commits=int(o[:,8].sum()),hft09_selected=int((o[:,9]>0).sum()),hft09_actual=int(diag[5]),hft09_corrective=int(diag[6]),early_exits=int(diag[19]),lifecycle='original_V4_mode13_HFT07_HFT09_PLERCI27',conditional=not predicted,holding_mode=hm if m>=2 else 0,holding_feedback=[lib.holding_stat(k) for k in range(8)],session_denied=lib.governor_stat(0),session_requests=lib.governor_stat(1),volume_units=int(o[u,16].sum()),max_lot=float(o[u,16].max(initial=0)*.01),lot_fixed=(0.01 if scenario=="base" else None),max_positions=float(st[9]),clock_assumption=("NY+7 confirmed March" if len(w) else None))
  if lane_record:meta["integrated_trailing"]=lane_record
  if TRAIL_MODE>=3 and int(os.getenv('HG_TRAIL_VARIANT','3'))>=11:meta['policy_lifecycle']={**policy_proof,'counters':[int(lib.hg_policy_stat(i)) for i in range(12)]}
  if TRAIL_MODE and int(os.getenv("HG_TRAIL_VARIANT","3"))>=5:meta["trajectory_prior_sha256"]=prior_proof["model_sha256"]
  meta["watchdog_requests"]=int(lib.watchdog_stat());meta["watchdog_enabled"]=int(os.getenv("HG_WATCHDOG","0"))
  out=D/(f'carry_m{m:02}_{cap0}_{lv}_{lat}_{mode}' if scenario=="carry" else f'm{m:02}_{scenario}_{cap0}_{lat}');out=ld if TRAIL_MODE else out;tmp=out.with_suffix('.tmp.npz');np.savez_compressed(tmp,f=f,s=s,original=original,o=o,diag=diag,state=st);os.replace(tmp,out.with_suffix('.npz'));tmp=out.with_suffix('.tmp.json');tmp.write_text(json.dumps(meta,indent=2));os.replace(tmp,out.with_suffix('.json'));print(json.dumps(meta),flush=True)
 if sp is not None and os.getenv('HG_KEEP_FORECASTS')!='1':
  del z,p,a;gc.collect();shutil.rmtree(sp.d)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('month',type=int,choices=range(1,10));p.add_argument('--limit',type=int,default=0);p.add_argument('--capital',type=int,default=500);p.add_argument('--latency',type=int,default=0);p.add_argument('--predicted-direction',action='store_true');a=p.parse_args();run(a.month,a.limit,a.capital,a.latency,a.predicted_direction)
