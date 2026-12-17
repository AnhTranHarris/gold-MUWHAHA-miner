"""Complete authenticated month inputs for the ordinary protected lifecycle.
Uses original frozen R99 router and original HFT/PLERCI inference. No fitting.
Spools original forecast arrays in bounded batches. Prefix mode is diagnostic.
"""
from pathlib import Path
import ast,sys,json,os,hashlib,ctypes as C
import numpy as np
from r66_r68_connection import digest,QT
from v9_source import load
from v16_stream_exact import StreamingV16
W=Path(__file__).resolve().parent;H=W/'original_hft';D=W/'original_plerci'

def defs(path,names,env):
 t=ast.parse(path.read_text());nodes=[x for x in t.body if (isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names) or (isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in names for y in x.targets))];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)

def schedule(month,q,source,router):
 # Recompute original broad policy from original pinned V16 source population,
 # never use archived selected sides as inputs to the policy.
 from v16_source import OriginalV16
 z=np.load(W/'v16_archive_union_all_months.npz');f=z[f'f{month}'];mask=z[f'mask{month}'];p=z[f'p{month}'];n=len(f);assert np.array_equal(np.fromfile(source/f'f{month}.bin','i4'),f)
 # Original route calculation on the full tape, independently of diagnostic cut.
 ix=np.searchsorted(f,len(q)-1,'left');f=f[:ix];p=p[:ix];mask=mask[:ix];x=np.memmap(source/f'x{month}.bin','f4','r').reshape(n,140)[:ix];a={'f':f,'dt':np.ascontiguousarray(q['t'][f-1]),'t':np.ascontiguousarray(q['t'][f]),'mask':np.ascontiguousarray(mask,'i4'),'x':x};th=router.th[1,month][12];fb=router.fb[1,month][12];scores=np.zeros((ix,7,2),'f4')
 if not fb:
  J=router.J[1,month]
  # Reproduce the original frozen R99 calculation's matrix dimensions and
  # 20,000-row state batches. Changing BLAS reduction shape can alter a tie.
  old=np.load(W/'v16_archive_union_all_months.npz');full={'x':np.memmap(source/f'x{month}.bin','f4','r').reshape(n,140),'mask':old[f'mask{month}']}
  for side in range(2):
   B=router.r['basis'](full,side);ac=B@J[f'actual{side}'];vi=np.clip((B@J[f'virtual{side}'])[:,0],0,1)
   for st in range(7):
    for lo in range(0,ix,20000):
     j=slice(lo,min(n,lo+20000));v=router.r['statefeat'](B[j],st)@J[f'direct{side}'];quality=v[:,0]+4*(v[:,1]-.805011*v[:,2])-.15*v[:,3];ss=quality+.25*(np.clip(ac[j,1],0,1)-.805011)+.10*np.clip(ac[j,0],-2,8)+.20*(vi[j]-.5);scores[lo:min(ix,lo+20000),st,side]=ss[:min(ix-lo,len(ss))]
   del B,ac,vi

 out=p[:,1].copy() if fb else router.s['uroute'](a,p[:,1],scores,th,1);ref=np.load(W/f'r99_route_month{month}.npz');np.testing.assert_array_equal(f,ref['f'][:ix]);np.testing.assert_array_equal(out,ref['out'][:ix]);selected=out>=0;f=f[selected];chosen=np.ascontiguousarray(out[selected],'i1');entry=np.repeat(np.column_stack([scores[selected].reshape(-1,14),p[selected,1],chosen]).astype('f4'),2,axis=0);return np.repeat(f,2),np.tile(np.array([0,1],'i1'),len(f)),chosen,entry

def prepare(month,q,source,cache,protected):
 from original_plerci import prepare_forecasts as P
 # Exact protected helpers use the locally restored model vault; import
 # original HFT module in a separate namespace to avoid fixture generation.
 os.environ.update(DDEI_WORK=str(H),H06_WORK=str(H),H06_RAW=str(W.parent/'tl_range05_scratch/raw'),DDEI_RAW=str(W.parent/'tl_range05_scratch/raw'))
 sys.path.insert(0,str(H/'HFT09'));import run09 as M
 A=M.A7;S=M.U.S7;env=dict(np=np,C=C,M=M,A=A,S=S);defs(H/'native/reference_precompute.py',{'TARGET','HORIZON','geometry','predict7'},env);defs(H/'r03/fast_cache.py',{'cache_hft'},env)
 # Protected Spool is included by content hash; keep its offset semantics.
 spenv=dict(Path=Path,json=json,os=os,np=np);defs(protected/'native/spool.py',{'Spool'},spenv);Spool=spenv['Spool']
 router=StreamingV16();f,s,chosen,entry=schedule(month,q,Path(source),router);del router;n=len(f);assert n>0
 a=P.Protection(q,f,s,month);ep=a.ep.copy();identity=dict(month=month,quotes=len(q),quote_sha=hashlib.sha256(memoryview(q)).hexdigest(),anchors=hashlib.sha256(f.tobytes()+s.tobytes()+chosen.tobytes()).hexdigest(),hft_source=digest(H/'r03/fast_cache.py'),protection_source=digest(D/'protected_run_clean.py'))
 z=dict(f=f,s=s,chosen=chosen);e=dict(ep=ep,weight=a.weight,buffer=a.buffer,chain=a.chain);cache=Path(cache)
 if month==1:
  z.update(env['cache_hft'](q,f,s,month));z.update(h7off=np.zeros(1,'i4'),h7act=np.empty(0,'i1'),h7trend=np.empty(0,'i1'),h7pred=np.empty((0,3),'f4'));e.update(off=a.off,j=a.j,kind=a.typ,p=np.empty((0,65),'f4'));return z,e,entry,a,None
 sp=Spool(cache,identity)
 if sp.progress('hft')<n:
  prepared=(A.prefix(q),dict(np.load(A.D/f'model_{month}.npz')),dict(np.load(A.D/f'persist_model_{month}.npz')),dict(np.load(M.D/f'model_{month}.npz')))
  for lo in range(sp.progress('hft'),n,1800):
   hi=min(n,lo+1800);sp.append('hft',hi,env['cache_hft'](q,f[lo:hi],s[lo:hi],month,True,prepared))
  del prepared
 for lo in range(sp.progress('protection'),n,2000):
  hi=min(n,lo+2000);p=P.protective_scores(a,q,f[lo:hi],s[lo:hi],f[::2]);sp.append('protection',hi,dict(forecastE=p,jE=a.j,kindE=a.typ,offE=a.off))
 z.update({k:sp.get(k) for k in ('off7','j7','ch7','off9','j9','score9','pred9','mask9','h7off','h7act','h7trend','h7pred')});e.update(off=sp.get('offE'),j=sp.get('jE'),kind=sp.get('kindE'),p=sp.get('forecastE'))
 callback=None
 if month>=4:
  henv=dict(np=np);defs(D/'protected_run_clean.py',{'Heads'},henv);Heads=henv['Heads'];a.pflat={k:Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};a.n_release=a.n_veto=0
  node=next(x for x in ast.parse((D/'reference_v4.py').read_text()).body if isinstance(x,ast.ClassDef) and x.name=='Runtime');fn=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=='callback');ce=dict(np=np,IDX=a.IDX);exec(compile(ast.Module(body=[fn],type_ignores=[]),str(D/'reference_v4.py'),'exec'),ce);callback=ce['callback']
 return z,e,entry,a,callback
