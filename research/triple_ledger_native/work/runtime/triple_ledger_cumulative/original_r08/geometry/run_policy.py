"""Bounded original-direction native account runs; same forecast inputs across all geometries."""
import os,sys,json,hashlib,ctypes as C
from pathlib import Path
D=Path(__file__).resolve().parent;NATIVE=Path('/tmp/r08geo/policy');sys.path.insert(0,str(NATIVE))
import run_clean as r
from native_trail_bridge import DT,bind,digest
import numpy as np
m=int(sys.argv[1]);start=sys.argv[2];cap=int(sys.argv[3]);lat=int(sys.argv[4]);n0=int(sys.argv[5]);out=D/'policy_evidence'/f'm{m:02}_{start.replace(":", "-")}_{cap}_{lat}_{n0}';out.mkdir(parents=True,exist_ok=True)
if (out/'complete.json').exists():print('ALREADY',out);sys.exit(0)
lib=r.lib;I=C.c_int;p=r.ptr;bind(lib)
lib.hg_geometry_config.argtypes=[I];lib.hg_geometry_config.restype=I;lib.hg_branch_configure.argtypes=[I]*4;lib.hg_branch_configure.restype=I;lib.hg_branch_stat.argtypes=[I];lib.hg_branch_stat.restype=C.c_int64;lib.oc_config.argtypes=[I,I,C.c_double];lib.oc_config.restype=I
lib.hg_fullgeo_config.argtypes=[I,C.c_void_p,I,C.c_void_p,I];lib.hg_fullgeo_config.restype=I;lib.hg_fullgeo_pair_size.restype=I;lib.hg_fullgeo_stat.argtypes=[I];lib.hg_fullgeo_stat.restype=C.c_int64;lib.hg_commit_open.argtypes=[C.c_char_p];lib.hg_commit_open.restype=I;lib.hg_commit_finish.restype=I
assert lib.hg_fullgeo_pair_size()==2*DT.itemsize
q0=np.memmap(r.RAW/f'month{m:02}.bin',r.Q,'r');pin=json.loads((D/'quote_pins.json').read_text())[m-1];assert len(q0)==pin['quotes'] and digest(r.RAW/f'month{m:02}.bin')==pin['sha256'];af,ass,orig,meta,ctx=r.assemble(m,q0,conditional_direction=False,return_context=True);assert meta['fallback'] and np.array_equal(ass,orig)
lo=int(np.searchsorted(q0['t'][af],np.datetime64(start,'ms').astype('i8')));hi=min(lo+n0,len(af));f=np.ascontiguousarray(af[lo:hi],'i4');s=np.ascontiguousarray(ass[lo:hi],'i1');entry=np.ascontiguousarray(ctx[lo:hi],'f4');n=len(f);assert n>10;q=q0[:min(len(q0),int(np.searchsorted(q0['t'],q0['t'][f[-1]]+31000,'right'))+1)]
# Verify fallback identities from original frozen R03 receipt, independent of restored offer export.
import zipfile,io
with zipfile.ZipFile(D.parent/'HybridGate_Operational_Governor_R03_Full_Comparison_20261130.zip') as z:
 a0=np.load(io.BytesIO(z.read(f'receipts/month{m:02}.npz')));assert np.array_equal(af,a0['f']) and np.array_equal(ass,a0['original'])
a=r.Protection(q,f,s,m);z=r.cache_hft(q,f,s,m,True);pe=r.protective_scores(a,q,f,s,af[af<len(q)]);w=r.schedule('nyplus7');xp=np.zeros((1,5),'f4');cb=None
if m>=4:
 a.pflat={k:r.Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:r.Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};r.env['IDX']=a.IDX;cb=r.RELEASE(lambda x,n,stage:r.original_callback(a,x,n,stage))
args=[z[k] for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']];hashes={k:hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest() for k,v in z.items()};hashes['pe']=hashlib.sha256(pe.tobytes()).hexdigest();identity=dict(month=m,start=start,cap=cap,latency=lat,n=n,lo=lo,hi=hi,first=int(f[0]),last=len(q)-1,quote_sha=pin['sha256'],forecast_hashes=hashes,entry_digest=meta['decision_digest']);print('prepared',identity['month'],start,n,len(z['j7']),len(pe),flush=True)
verify=C.CDLL('/tmp/r08geo/verify.so');verify.verify.argtypes=[C.c_void_p,I,I,C.c_void_p,C.c_void_p,I,C.c_void_p,C.c_int64,I,C.c_void_p,C.c_void_p];verify.verify.restype=I

def atomic(path,obj):
 t=path.with_suffix('.tmp');t.write_text(json.dumps(obj,indent=2));os.replace(t,path)
def loadshadow(name):
 a=np.fromfile(out/(name+'_episodes.bin'),DT);ix=a['i'].astype('i8')*36+a['group'];assert len(np.unique(ix))==len(ix);raw=np.ascontiguousarray(a.view("u1").reshape(-1,DT.itemsize)[np.argsort(ix,kind="stable")]);raw[:,228:232]=0;raw[:,244:248]=0;return raw.view(DT).reshape(-1)
def run(name,mode,geo,variant,shadow=None,pmode=0,pairs=None,base_ep=None):
 jf=out/(name+'.json');nf=out/(name+'.npz');ef=out/(name+'_episodes.bin');cf=out/(name+'_commits.bin')
 if jf.exists() and nf.exists() and ef.exists():
  r0=json.loads(jf.read_text());assert r0['identity']==identity and r0['geometry']==geo and r0['mode']==mode and r0['variant']==variant and r0['episode_sha']==digest(ef) and r0['shadow_sha']==(hashlib.sha256(shadow.tobytes()).hexdigest() if shadow is not None else None);assert r0['policy_mode']==pmode and r0['pair_sha']==(hashlib.sha256(pairs.tobytes()).hexdigest() if pairs is not None else None) and r0['commit_sha']==digest(cf);return r0
 assert lib.hg_geometry_config(geo)==1;assert lib.hg_branch_configure(0,-1,-1,1)==1;assert lib.oc_config(0,0,0.)==1
 a.n_release=a.n_veto=0;lib.configure_chain(p(a.chain));lib.configure_capital(p(a.ep),p(xp),1);lib.configure_cliff(*((p(a.cliff['nodes']),p(a.cliff['roots']),p(a.cliff['ends']),6,0) if a.cliff else (None,None,None,0,0)));lib.configure_release(-1,-1,-1,0,2,C.cast(cb,r.P) if cb else None);lib.configure_governor(2,p(w),len(w));lib.configure_leverage(500.);lib.configure_watchdog(0);lib.configure_hold(*[p(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3);lib.configure_coop_trace(None);lib.hg_trail_set_variant(variant,a.weight)
 assert lib.hg_fullgeo_config(pmode,None if base_ep is None else p(base_ep),0 if base_ep is None else len(base_ep),None if pairs is None else p(pairs),0 if pairs is None else len(pairs))==1
 tmp=ef.with_suffix('.tmp');assert lib.hg_trail_configure(mode,p(entry),n,None if shadow is None else p(shadow),0 if shadow is None else len(shadow),os.fsencode(tmp))==1
 assert lib.hg_commit_open(os.fsencode(cf.with_suffix('.tmp')))==1
 st=np.array([cap*100,cap*100,cap*100,0,0,cap*100,1e20,1e20,0,0,0],'f8');o=np.zeros((n,17),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8');lib.stream(p(q),len(q),len(q),p(f),p(s),n,*[p(v) for v in args],2,lat,1,p(st),p(o),p(diag),p(a.off),p(a.j),p(a.typ),p(pe),0.,a.weight,a.buffer,13,1,int(f[0]));lib.hg_trail_finish();assert lib.hg_commit_finish()==1;cf.with_suffix('.tmp').replace(cf);lib.finish_coop_trace();assert not a.errors,a.errors
 u=o[:,14]>0;jj=o[u,1];ff=f[u];ss=s[u];v=o[u,5];assert np.array_equal(v,o[u,16]*np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert v.sum()==round(st[0]-cap*100);assert not diag[18];assert np.array_equal(o[u,7],q['t'][jj]-q['t'][ff]>=30000)
 vs=np.zeros(9,'f8');stats=np.zeros(3,'i8');assert verify.verify(p(q),len(q),int(f[0]),p(f),p(s),n,p(o),cap*100,1,p(vs),p(stats))==0;np.testing.assert_allclose(vs,st[[0,1,2,3,4,8,9,6,7]],rtol=1e-10,atol=1e-7)
 ep=np.fromfile(tmp,DT);raw=ep.view("u1").reshape(-1,DT.itemsize);raw[:,228:232]=0;raw[:,244:248]=0;ep.tofile(tmp);assert np.all(ep['end']>ep['anchor']) and np.array_equal(ep['f'],f[ep['i']]) and np.array_equal(ep['s'],s[ep['i']]);eo=o[ep['i']];assert np.array_equal(eo[:,1],ep['end']) and np.array_equal(eo[:,5],ep['net'].astype('i8')*ep['units']);tmp.replace(ef)
 comm=np.fromfile(cf,'i4').reshape(-1,2);assert len(comm)==u.sum() and len(np.unique(comm[:,0]))==len(comm);res=dict(identity=identity,name=name,policy_mode=pmode,pair_sha=hashlib.sha256(pairs.tobytes()).hexdigest() if pairs is not None else None,commit_sha=digest(cf),first_commits=int((comm[:,1]>=0).sum()),policy_stats=[int(lib.hg_fullgeo_stat(k)) for k in range(10)],mode=mode,geometry=geo,variant=variant,net=int(v.sum()),gross_loss=int(-v[v<0].sum()),gross_profit=int(v[v>0].sum()),ending=int(st[0]),min_equity=float(st[2]),dd=float(st[4]),closed=int(u.sum()),buy=int(v[ss==0].sum()),sell=int(v[ss==1].sum()),margin_denied=int(diag[14]),capacity_denied=int(diag[13]),deadline=int(diag[2]),triggers=int(lib.hg_trail_stat(5)),commits=int(lib.hg_trail_stat(7)),mature_actual=int(lib.hg_trail_stat(0)),mature_corrective=int(lib.hg_trail_stat(1)),branch=[int(lib.hg_branch_stat(k)) for k in range(8)],episodes=len(ep),episode_sha=digest(ef),shadow_sha=hashlib.sha256(shadow.tobytes()).hexdigest() if shadow is not None else None,verified=True)
 np.savez_compressed(out/(name+'.tmp.npz'),f=f,s=s,o=o,state=st,diag=diag);(out/(name+'.tmp.npz')).replace(nf);atomic(jf,res);print(name,res['net'],res['gross_loss'],res['triggers'],res['mature_actual'],res['mature_corrective'],flush=True);return res
# Match complete independently executed trajectories at their actual first commitment.
# Require exact 40 recorded features, matching ordinal/entry/side/units; not full serialized engine-state identity.
def make_pairs(name,base_ep):
 a=np.fromfile(out/(name+'_episodes.bin'),DT);c=np.fromfile(out/(name+'_commits.bin'),'i4').reshape(-1,2);first=dict(c.tolist());bmap={int(e['i'])*36+int(e['group']):k for k,e in enumerate(base_ep)};ix=[];bx=[];eligible=0
 for k,e in enumerate(a):
  if int(e['anchor'])!=first.get(int(e['i']),-1):continue
  eligible+=1;key=int(e['i'])*36+int(e['group']);h=bmap.get(key)
  if h is None:continue
  b=base_ep[h]
  if all(e[fld]==b[fld] for fld in ('i','f','s','group','anchor','units','mark')) and np.array_equal(e['ctx']['x'],b['ctx']['x']):ix.append(k);bx.append(h)
 ix=np.asarray(ix,'i4');bx=np.asarray(bx,'i4');pair=np.empty((len(ix),2*DT.itemsize),'u1');pair[:,:DT.itemsize]=a.view('u1').reshape(-1,DT.itemsize)[ix];pair[:,DT.itemsize:]=base_ep.view('u1').reshape(-1,DT.itemsize)[bx];ordr=np.argsort(np.maximum(a['end'][ix],base_ep['end'][bx]),kind='stable');pair=np.ascontiguousarray(pair[ordr]);np.savez_compressed(out/(name+'_pairs.npz'),pairs=pair,eligible=eligible,matched=len(ix));return pair,eligible
base=run('R03',1,0,3);obs=run('geometry_observation',1,5,3);aa=np.load(out/'R03.npz');bb=np.load(out/'geometry_observation.npz');assert all(np.array_equal(aa[k],bb[k]) for k in aa.files);sh=loadshadow('R03');results=[base,obs]
for g in (4,5):
 ref=run(f'robust_g{g}',4,g,4,sh);results.append(ref)
 actual=run(f'active_corrective_g{g}',2,g,4);results.append(actual);pairs,eligible=make_pairs(f'active_corrective_g{g}',sh);print('MATCHED',g,len(pairs),eligible,flush=True)
 for pm in (1,2):results.append(run(f'policy{pm}_g{g}',4,g,4,sh,pm,pairs,sh))
atomic(out/'complete.json',dict(identity=identity,results=results,parity=True));print('COMPLETE',out,flush=True)
