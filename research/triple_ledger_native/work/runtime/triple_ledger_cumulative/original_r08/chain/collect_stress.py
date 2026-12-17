"""Bounded same-prefix real-quote native research. No model fitting. No economic promotion."""
import os,sys,json,hashlib
from pathlib import Path
D=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();H=Path(sys.argv[3]).resolve();sys.path.insert(0,str(D))
import run_clean as r
from native_trail_bridge import DT,bind,digest
import numpy as np,ctypes as C
lib=r.lib;I=C.c_int;p=r.ptr
for name,args in [('hg_branch_configure',[I]*4),('hg_branch_stat',[I]),('hg_branch_snapshot',[I]),('hg_trail_load_prior',[C.c_char_p]),('hg_branch_features',[C.c_void_p]),('hg_branch_age_min',[I])]:
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=C.c_int64 if name in ('hg_branch_stat','hg_branch_snapshot') else I
bind(lib)
q0=np.memmap(r.RAW/'month07.bin',r.Q,'r');all_f,all_s,orig,meta,ctx=r.assemble(7,q0,conditional_direction=False,return_context=True)
lo=int(np.searchsorted(q0['t'][all_f],np.datetime64(os.environ['START_TS'],'ms').astype('i8')));n=int(sys.argv[4]) if len(sys.argv)>4 else 150;hi=min(lo+n,len(all_f));n=hi-lo
assert n>10, "insufficient remaining anchors"
f=np.ascontiguousarray(all_f[lo:hi],'i4');s=np.ascontiguousarray(all_s[lo:hi],'i1');entry=np.ascontiguousarray(ctx[lo:hi],'f4');q=q0[:int(np.searchsorted(q0['t'],q0['t'][f[-1]]+31000,'right'))+1]
arch=H/'integrated_lanes/m07_500_0_predicted_lane1_v7_2026-07-20_2026-07-23.npz'
OUT.mkdir(parents=True,exist_ok=True);assert digest(r.RAW/'month07.bin')=='2dead821ea2cca9089715c36bc6b06e8fe4fa3eefd7f13b1a0535ae5f5574bc8';print('original entry prefix',lo,n,flush=True)
a=r.Protection(q,f,s,7);z=r.cache_hft(q,f,s,7,True);pe=r.protective_scores(a,q,f,s,all_f[all_f<len(q)]);print('bounded forecasts',len(z['j7']),len(z['j9']),len(pe),flush=True)
w=r.schedule('nyplus7');xp=np.zeros((1,5),'f4');a.pflat={k:r.Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:r.Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};r.env['IDX']=a.IDX;cb=r.RELEASE(lambda x,n,stage:r.original_callback(a,x,n,stage))
args=[z[k] for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']]
prior={7:D/'trajectory_prior.bin',9:H/'h9_prior.bin',10:H/'h10_prior.bin'}
for k,path in prior.items():
 proof=json.loads((D/'prior_receipt.json' if k==7 else path.with_suffix('.json')).read_text());assert digest(path)==proof['model_sha256'];assert k==7 or proof['training_end']<='2026-07-20'

def run(name,mode,branch,i=-1,j=-1,variant=7,shadow=None):
 a.n_release=a.n_veto=0;lib.configure_chain(p(a.chain));lib.configure_capital(p(a.ep),p(xp),1);lib.configure_cliff(p(a.cliff['nodes']),p(a.cliff['roots']),p(a.cliff['ends']),6,0);lib.configure_release(-1,-1,-1,0,2,C.cast(cb,r.P));lib.configure_governor(2,p(w),len(w));lib.configure_leverage(500.);lib.configure_watchdog(0);lib.configure_hold(*[p(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3);lib.configure_coop_trace(None)
 assert lib.hg_branch_configure(branch,i,j,1)==1;assert lib.hg_branch_age_min(int(os.getenv("AGE_BAND_MIN","0")))==1;assert lib.hg_trail_load_prior(os.fsencode(prior[variant]))==1;lib.hg_trail_set_variant(variant,a.weight)
 dest=OUT/(name+'_episodes.bin');assert lib.hg_trail_configure(mode,p(entry),n,None if shadow is None else p(shadow),0 if shadow is None else len(shadow),os.fsencode(dest))==1
 cap=int(os.getenv('CAPITAL','500'))*100;st=np.array([cap,cap,cap,0,0,cap,1e20,1e20,0,0,0],'f8');o=np.zeros((n,17),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8');lib.stream(p(q),len(q),len(q),p(f),p(s),n,*[p(v) for v in args],2,int(os.getenv("LATENCY","0")),1,p(st),p(o),p(diag),p(a.off),p(a.j),p(a.typ),p(pe),0.,a.weight,a.buffer,13,1,int(f[0]));lib.hg_trail_finish();lib.finish_coop_trace();assert not a.errors,a.errors
 u=o[:,14]>0;jj=o[u,1];ff=f[u];ss=s[u];v=o[u,5];assert np.array_equal(v,o[u,16]*np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert v.sum()==round(st[0]-cap);assert not diag[18]
 stat=[int(lib.hg_branch_stat(k)) for k in range(8)];snap=[int(lib.hg_branch_snapshot(k)) for k in range(24)];features=np.zeros(40,'f4');seen=lib.hg_branch_features(p(features));assert np.isfinite(features).all();res=dict(features=features.tolist() if seen else None,last_settlement=int(jj.max(initial=-1)),gross_profit_cents=int(v[v>0].sum()),name=name,variant=variant,mode=mode,branch=branch,stats=stat,snapshot=snap,closed=int(u.sum()),net_cents=int(v.sum()),gross_loss_cents=int(-v[v<0].sum()),ending_balance_cents=int(round(st[0])),min_equity_cents=float(st[2]),max_drawdown_pct=float(st[4]),episode_sha256=digest(dest));np.savez_compressed(OUT/(name+'.npz'),f=f,s=s,o=o,state=st,diag=diag);print(name,res['closed'],res['net_cents'],stat,flush=True);return o,st,diag,res,dest

base=run('control',1,0);e=np.fromfile(base[4],DT);idx=e['i'].astype('i8')*36+e['group'];shadow=np.ascontiguousarray(e[np.argsort(idx,kind='stable')]);assert len(np.unique(idx))==len(idx)
report=dict(age_band_min=int(os.getenv('AGE_BAND_MIN','0')),start=os.environ['START_TS'],side=int(os.environ['SIDE']),capital=int(os.getenv('CAPITAL','500')),latency=int(os.getenv('LATENCY','0')),first_quote=int(f[0]),last_quote=int(len(q)-1),end_time=int(q['t'][-1]),base=base[3],loss_weight=a.weight,branches=[],target=None,source_pin=digest(r.RAW/'month07.bin'))
if len(shadow):
 capture=run('capture',4,3,10,report['side'],7,shadow);assert all(np.array_equal(x,y) for x,y in zip(base[:3],capture[:3]));report['capture']=capture[3]
 if capture[3]['stats'][0]:
  i,j=capture[3]['snapshot'][:2];assert s[i]==report['side'] and j>=f[i];report['target']=[i,j];report['target_time']=int(q['t'][j]);report['features']=capture[3]['features'];report['base_target_cents']=int(base[0][i,5]);assert report['features'] is not None
  for k in (7,9,10):
   act=run(f'v{k}',4,2,i,j,k,shadow);assert act[3]['snapshot']==capture[3]['snapshot'] and act[3]['features']==capture[3]['features'];past=(base[0][:,14]>0)&(base[0][:,1]<j);assert np.array_equal(act[0][past],base[0][past]);assert np.array_equal(act[0][f<j,0],base[0][f<j,0]);assert act[0][i,14]>0 and base[0][i,14]>0
   v=act[3];v.update(target_delta_cents=int(act[0][i,5]-base[0][i,5]),net_delta_cents=v['net_cents']-base[3]['net_cents'],gross_loss_avoided_cents=base[3]['gross_loss_cents']-v['gross_loss_cents'],gross_profit_delta_cents=v['gross_profit_cents']-base[3]['gross_profit_cents'],min_equity_delta_cents=v['min_equity_cents']-base[3]['min_equity_cents'],drawdown_improvement_pct=base[3]['max_drawdown_pct']-v['max_drawdown_pct'],admission_delta=v['closed']-base[3]['closed'],prefix_settled=int(past.sum()));v['downstream_delta_cents']=v['net_delta_cents']-v['target_delta_cents'];report['branches'].append(v)
assert all(v['last_settlement']<=report['last_quote'] for v in [report['base']]+report['branches'])
tmp=OUT/'receipt.tmp';tmp.write_text(json.dumps(report,indent=2));os.replace(tmp,OUT/'receipt.json');print('CHECKPOINT',report['start'],report['target'],[v['net_delta_cents'] for v in report['branches']],flush=True)
