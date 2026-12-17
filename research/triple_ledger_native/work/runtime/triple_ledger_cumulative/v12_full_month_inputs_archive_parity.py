"""Complete authenticated month inputs for the ordinary protected lifecycle.
Uses original frozen R99 router and original HFT/PLERCI inference. No fitting.
Spools original forecast arrays in bounded batches. Prefix mode is diagnostic.
"""
from pathlib import Path
import ast,sys,json,os,hashlib,ctypes as C,subprocess,tempfile,shutil
import numpy as np
from r66_r68_connection import digest,QT
from v9_source import load
from v16_stream_exact import StreamingV16
W=Path(__file__).resolve().parent;H=W/'original_hft';D=W/'original_plerci'

def defs(path,names,env):
 t=ast.parse(path.read_text());nodes=[x for x in t.body if (isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names) or (isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in names for y in x.targets))];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)

# The original complete scanner and source-union archive supply the same
# pinned historical inputs on every restore. Derived scratch caches are never
# a second training data population or substitute for a missing original tape.
def prepare_original_sources(months=range(1,10), *, root=W.parent):
 root=Path(root);raw=root/'tl_range05_scratch/raw';source=root/'tl_gram_scratch'
 raw.mkdir(parents=True,exist_ok=True);source.mkdir(parents=True,exist_ok=True)
 receipt=json.loads((W/'R99_ORIGINAL_SOURCE_INPUTS.json').read_text());pins={Path(f).name:h for h,f in (l.split() for l in (W/'original_v16/RAW_QUOTES.sha256').read_text().splitlines())}
 if digest(W/'original_v16/scan.cpp')!=receipt['scanner_sha256'] or digest(W/'v16_archive_union_all_months.npz')!=receipt['union_sha256']:raise ValueError('original V16 source identity mismatch')
 months=tuple(months);records={r['month']:r for r in receipt['months']}
 if not months or len(set(months))!=len(months) or not set(months)<=set(records):raise ValueError('invalid source months')
 for m in months:
  p=raw/f'month{m:02}.bin';r=records[m]
  if p.exists() and (digest(p)!=pins[p.name] or p.stat().st_size!=16*r['quotes']):raise ValueError(f'foreign raw tape; original preserved: {p}')
 missing=[m for m in months if not (raw/f'month{m:02}.bin').exists()]
 if missing:
  # A subset of the original logger parts is sufficient only if the complete
  # monthly tape matches both its pinned digest and exact quote count.
  inputs=[root/f'GoldMuwahaha_R9_TickLog_REAL_TESTER_20260101_000000_part{k:02}_of_10.csv.gz' for k in range(1,11)]
  parts_root=Path(os.environ.get('TL_ORIGINAL_LOGGER_DIRECTORY',str(root)))
  inputs=[(k,p if p.is_file() else parts_root/p.name) for k,p in enumerate(inputs,1)]
  inputs=[(k,p) for k,p in inputs if p.is_file()]
  if not inputs:raise FileNotFoundError('original REAL logger parts missing; use the protected source manifest')
  with tempfile.TemporaryDirectory(prefix='r99_restore_',dir=raw) as d:
   d=Path(d);exe=d/'restore';subprocess.run(['g++','-O3','-std=c++17',str(W/'original_v16/restore.cpp'),'-lz','-o',str(exe)],check=True)
   for k,p in inputs:subprocess.run([str(exe),str(p),str(d/f'p{k:02}')],check=True)
   for m in missing:
    name=f'month{m:02}.bin';p=d/name
    with p.open('wb') as out:
     for part in sorted(d.glob(f'p??_{m}.bin')):
      with part.open('rb') as f:shutil.copyfileobj(f,out,4<<20)
    if digest(p)!=pins[name] or p.stat().st_size!=16*records[m]['quotes']:raise ValueError('original logger reconstruction mismatch '+name)
    os.link(p,raw/name)
 with np.load(W/'v16_archive_union_all_months.npz',allow_pickle=False) as union:
  for m in months:
   r=records[m];p=raw/f'month{m:02}.bin';files=r['files']
   if r['raw_sha256']!=pins[p.name]:raise ValueError('foreign scanner receipt')
   # Existing valid files are reused. Never overwrite a discrepant original.
   needed=[]
   for name,meta in files.items():
    q=source/name
    if q.exists():
     if q.stat().st_size!=meta['bytes'] or digest(q)!=meta['sha256']:raise ValueError(f'foreign scanner cache; original preserved: {q}')
    else:needed.append(name)
   if not needed:continue
   with tempfile.TemporaryDirectory(prefix='r99_scan_',dir=source) as d:
    d=Path(d);exe=d/'scan';subprocess.run(['g++','-O3','-std=c++17',str(W/'original_v16/scan.cpp'),'-o',str(exe)],check=True)
    f=d/f'f{m}.bin';x=d/f'x{m}.bin';y=d/f'y{m}.bin';np.ascontiguousarray(union[f'f{m}'],'i4').tofile(f)
    subprocess.run([str(exe),str(p),str(f),str(x),str(y),'0'],check=True)
    for name,meta in files.items():
     q=d/name
     if q.stat().st_size!=meta['bytes'] or digest(q)!=meta['sha256']:raise ValueError('original scanner output mismatch '+name)
    for name in needed:os.link(d/name,source/name)
 return {'months':list(months),'quotes':sum(records[m]['quotes'] for m in months),'original_candidates':sum(records[m]['original_candidates'] for m in months),'source_pins_matched':True,'fit_called':False}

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

 out=p[:,1].copy() if fb else router.s['uroute'](a,p[:,1],scores,th,1)
 # Compare independent inference with the immutable ORIGINAL decision archive,
 # not the previously reconstructed route (which has one known rounding divergence).
 with np.load(W/'original_v16'/f'policy_decisions_1_{month}.npz',allow_pickle=False) as ref:
  np.testing.assert_array_equal(f,ref['f'][:ix]);expected=np.where(np.unpackbits(ref['R99_unified_chosen'])[:ix],np.unpackbits(ref['R99_unified_sell'])[:ix],-1).astype('i1');np.testing.assert_array_equal(out,expected)
 selected=out>=0;f=f[selected];chosen=np.ascontiguousarray(out[selected],'i1');entry=np.repeat(np.column_stack([scores[selected].reshape(-1,14),p[selected,1],chosen]).astype('f4'),2,axis=0);return np.repeat(f,2),np.tile(np.array([0,1],'i1'),len(f)),chosen,entry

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
