"""Bounded same-prefix real-quote native research. No model fitting. No economic promotion."""
import os,sys,json,hashlib
from pathlib import Path
D=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();H=Path(sys.argv[3]).resolve();sys.path.insert(0,str(D))
import run_clean as r
from native_trail_bridge import DT,bind,digest
import numpy as np,ctypes as C
lib=r.lib;I=C.c_int;p=r.ptr
for name,args in [('hg_branch_configure',[I]*4),('hg_branch_stat',[I]),('hg_branch_snapshot',[I]),('hg_trail_load_prior',[C.c_char_p])]:
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=C.c_int64 if name in ('hg_branch_stat','hg_branch_snapshot') else I
bind(lib)
q0=np.memmap(r.RAW/'month07.bin',r.Q,'r');all_f,all_s,orig,meta,ctx=r.assemble(7,q0,conditional_direction=False,return_context=True)
lo=int(np.searchsorted(q0['t'][all_f],np.datetime64('2026-07-20','ms').astype('i8')));n=int(sys.argv[4]) if len(sys.argv)>4 else 150;hi=lo+n
f=np.ascontiguousarray(all_f[lo:hi],'i4');s=np.ascontiguousarray(all_s[lo:hi],'i1');entry=np.ascontiguousarray(ctx[lo:hi],'f4');q=q0[:int(np.searchsorted(q0['t'],q0['t'][f[-1]]+31000,'right'))+1]
arch=H/'integrated_lanes/m07_500_0_predicted_lane1_v7_2026-07-20_2026-07-23.npz'
old=np.load(arch);assert np.array_equal(f,old['f'][:n]) and np.array_equal(s,old['s'][:n]);print('original entry prefix',lo,n,flush=True)
a=r.Protection(q,f,s,7);z=r.cache_hft(q,f,s,7,True);pe=r.protective_scores(a,q,f,s,all_f[all_f<len(q)]);print('bounded forecasts',len(z['j7']),len(z['j9']),len(pe),flush=True)
w=r.schedule('nyplus7');xp=np.zeros((1,5),'f4');a.pflat={k:r.Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:r.Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};r.env['IDX']=a.IDX;cb=r.RELEASE(lambda x,n,stage:r.original_callback(a,x,n,stage))
args=[z[k] for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']]
prior={7:D/'trajectory_prior.bin',9:H/'h9_prior.bin',10:H/'h10_prior.bin'}
for k,path in prior.items():
 proof=json.loads((D/'prior_receipt.json' if k==7 else path.with_suffix('.json')).read_text());assert digest(path)==proof['model_sha256'];assert k==7 or proof['training_end']<='2026-07-20'

def run(name,mode,branch,i=-1,j=-1,variant=7,shadow=None):
 a.n_release=a.n_veto=0;lib.configure_chain(p(a.chain));lib.configure_capital(p(a.ep),p(xp),1);lib.configure_cliff(p(a.cliff['nodes']),p(a.cliff['roots']),p(a.cliff['ends']),6,0);lib.configure_release(-1,-1,-1,0,2,C.cast(cb,r.P));lib.configure_governor(2,p(w),len(w));lib.configure_leverage(500.);lib.configure_watchdog(0);lib.configure_hold(*[p(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3);lib.configure_coop_trace(None)
 assert lib.hg_branch_configure(branch,i,j,1)==1;assert lib.hg_trail_load_prior(os.fsencode(prior[variant]))==1;lib.hg_trail_set_variant(variant,a.weight)
 dest=OUT/(name+'_episodes.bin');assert lib.hg_trail_configure(mode,p(entry),n,None if shadow is None else p(shadow),0 if shadow is None else len(shadow),os.fsencode(dest))==1
 st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');o=np.zeros((n,17),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8');lib.stream(p(q),len(q),len(q),p(f),p(s),n,*[p(v) for v in args],2,0,1,p(st),p(o),p(diag),p(a.off),p(a.j),p(a.typ),p(pe),0.,a.weight,a.buffer,13,1,int(f[0]));lib.hg_trail_finish();lib.finish_coop_trace();assert not a.errors,a.errors
 u=o[:,14]>0;jj=o[u,1];ff=f[u];ss=s[u];v=o[u,5];assert np.array_equal(v,o[u,16]*np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert v.sum()==round(st[0]-50000);assert not diag[18]
 stat=[int(lib.hg_branch_stat(k)) for k in range(8)];snap=[int(lib.hg_branch_snapshot(k)) for k in range(24)];res=dict(name=name,variant=variant,mode=mode,branch=branch,stats=stat,snapshot=snap,closed=int(u.sum()),net_cents=int(v.sum()),gross_loss_cents=int(-v[v<0].sum()),ending_balance_cents=int(round(st[0])),min_equity_cents=float(st[2]),max_drawdown_pct=float(st[4]),episode_sha256=digest(dest));np.savez_compressed(OUT/(name+'.npz'),f=f,s=s,o=o,state=st,diag=diag);print(name,res['closed'],res['net_cents'],stat,flush=True);return o,st,diag,res,dest
base=run('bounded_R03',1,0);assert np.array_equal(base[0],old['o'][:n]),np.flatnonzero((base[0]!=old['o'][:n]).any(1))[:10];print('exact protected prefix receipt parity',flush=True)
e=np.fromfile(base[4],DT);idx=e['i'].astype('i8')*36+e['group'];shadow=np.ascontiguousarray(e[np.argsort(idx,kind='stable')]);assert len(np.unique(idx))==len(idx)
# Engineering sample: first recorded landmark after 10 initial anchors per direction.
# Selected from completed observer episodes; no profit-based selection, not a random population sample.
results=[base[3]];targets=[]
for side in [0,1]:
 cand=e[(e['s']==side)&(e['i']>=10)];ix=np.lexsort((cand['anchor'],cand['i']));target=cand[ix[0]];i,j=int(target['i']),int(target['anchor']);targets.append([side,i,j]);control=run(f's{side}_control',4,1,i,j,7,shadow);assert all(np.array_equal(a,b) for a,b in zip(base[:3],control[:3]));results.append(control[3]);
 for variant in [7,9,10]:
  act=run(f's{side}_v{variant}',4,2,i,j,variant,shadow);assert act[3]['snapshot']==control[3]['snapshot'];past=(base[0][:,14]>0)&(base[0][:,1]<j);assert np.array_equal(act[0][past],base[0][past]);act[3].update(target_row=act[0][i].tolist(),control_row=base[0][i].tolist(),settled_prefix_exact=int(past.sum()),net_delta_cents=act[3]['net_cents']-base[3]['net_cents']);results.append(act[3]);
 report=dict(scope='Bounded actual July original-direction native engineering comparison, first selected frozen anchors from July20, independent reset $500 nominal, no refit; same-prefix target-specific policy branches, not a deployable selector or monthly evaluation',original_entry_lo=lo,entries=n,targets=targets,quote_sha256=digest(r.RAW/'month07.bin'),parent_receipt_sha256=digest(arch),prior_pins={str(k):digest(v) for k,v in prior.items()},control_receipts_exact=True,runs=results);(OUT/'bounded_receipt.json').write_text(json.dumps(report,indent=2))
