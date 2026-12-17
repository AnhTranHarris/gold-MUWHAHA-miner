"""Full original R99 offer universe feeding the inherited native lifecycle.
The original C49–51 runner used all offers, with separate selected reference cadence.
This module composes the original forecast functions; it does not change their equations.
"""
from v12_full_month_inputs_archive_parity import W,H,D,defs,prepare_original_sources,digest
import os,sys,json,hashlib,ast,ctypes as C
from pathlib import Path
import numpy as np
from .source import decode,NativeHandoff,build

def replay_protected_route(month,q,f,parent,mask,score,archived):
    """Execute the original V5/R03 R99 reservation router on existing inputs.

    Archived decisions are a regression oracle only. Preserve original fallback,
    seven reservation states, two sides, and the original 30s/2s conventions.
    No fitted heads, route coefficients, or trading authority are modified.
    """
    f=np.ascontiguousarray(f,'i4');n=len(f)
    parent=np.ascontiguousarray(parent,'i1');mask=np.ascontiguousarray(mask,'i4')
    score=np.ascontiguousarray(score,'f4');archived=np.asarray(archived,'i1')
    if parent.shape!=(n,) or mask.shape!=(n,2) or score.shape!=(n,7,2) or archived.shape!=(n,):raise ValueError('original route input shape')
    if np.any(f<=0) or np.any(f>=len(q)) or np.any(np.diff(f)<=0):raise ValueError('invalid original offer ordinals')
    if not np.isin(parent,[-1,0,1]).all() or not np.isfinite(score).all():raise ValueError('invalid original route input')
    with np.load(W/f'r99_route_month{month}.npz',allow_pickle=False) as ref:
        np.testing.assert_array_equal(f,ref['f'][:n]);np.testing.assert_array_equal(parent,ref['p'][:n]);np.testing.assert_array_equal(mask,ref['mask'][:n]);fallback=bool(ref['fallback']);th=np.ascontiguousarray(ref['threshold'],'f8')
    # The original V16 archive is authoritative; a derived route cache can
    # differ at a numerical tie. Never use its recorded output as policy.
    with np.load(W/'original_v16'/f'policy_decisions_1_{month}.npz',allow_pickle=False) as ref:
        np.testing.assert_array_equal(f,ref['f'][:n]);np.testing.assert_array_equal(archived,decode(ref,'R99_unified',n))
    if fallback:
        chosen=parent.copy()
    else:
        if not np.isfinite(th).all():raise ValueError('missing original route calibration')
        dt=np.ascontiguousarray(q['t'][f-1],'i8');ft=np.ascontiguousarray(q['t'][f],'i8');chosen=np.empty(n,'i1')
        router=C.CDLL(str(W/'v16_competition.so')).unified_route
        router.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_void_p];router.restype=C.c_int
        p=lambda x:C.c_void_p(x.ctypes.data)
        selected=router(n,*map(p,(dt,ft,parent,mask,score,th)),1,p(chosen))
        if selected!=int((chosen>=0).sum()):raise RuntimeError('original R99 admission count mismatch')
    np.testing.assert_array_equal(chosen,archived)
    return chosen

def full_offer_schedule(month,q,entry_directory):
    if month==1:
        # Original January fallback has no fitted V16/V12 adviser bank.
        with np.load(W/'v16_archive_union_all_months.npz',allow_pickle=False) as u:
            f=u['f1'];p=u['p1'][:,1];mask=u['mask1'];n=np.searchsorted(f,len(q)-1,'right');f=f[:n];p=p[:n];mask=mask[:n]
        with np.load(W/'original_v16/policy_decisions_1_1.npz',allow_pickle=False) as r:
            np.testing.assert_array_equal(f,r['f'][:n]);archived=decode(r,'R99_unified',n)
        score=np.zeros((n,7,2),'f4');bank=None
    else:
        bank=Path(entry_directory)/f'm{month:02}_dual_entry.npz'
        if not bank.is_file():build(month,entry_directory)
        proof=json.loads(bank.with_suffix('.json').read_text());assert digest(bank)==proof['data_sha256']
        with np.load(bank,allow_pickle=False) as z:
            n=np.searchsorted(z['f'],len(q)-1,'right');f=z['f'][:n];p=z['parent'][:n];archived=z['decision'][:n];score=z['score'][:n];mask=z['mask'][:n]
    chosen=replay_protected_route(month,q,f,p,mask,score,archived)
    reference_f=np.ascontiguousarray(f[chosen>=0],'i4');entry=np.repeat(np.column_stack([score.reshape(-1,14),p,chosen]).astype('f4'),2,axis=0)
    return np.repeat(f,2),np.tile(np.array([0,1],'i1'),len(f)),np.ascontiguousarray(chosen,'i1'),np.ascontiguousarray(entry,'f4'),reference_f,bank

def prepare(month,q,source,cache,protected,entry_directory):
 from original_plerci import prepare_forecasts as P
 # Exact protected helpers use the locally restored model vault; import
 # original HFT module in a separate namespace to avoid fixture generation.
 os.environ.update(DDEI_WORK=str(H),H06_WORK=str(H),H06_RAW=str(W.parent/'tl_range05_scratch/raw'),DDEI_RAW=str(W.parent/'tl_range05_scratch/raw'))
 sys.path.insert(0,str(H/'HFT09'));import run09 as M
 A=M.A7;S=M.U.S7;env=dict(np=np,C=C,M=M,A=A,S=S);defs(H/'native/reference_precompute.py',{'TARGET','HORIZON','geometry','predict7'},env);defs(H/'r03/fast_cache.py',{'cache_hft'},env)
 # Protected Spool is included by content hash; keep its offset semantics.
 spenv=dict(Path=Path,json=json,os=os,np=np);defs(protected/'native/spool.py',{'Spool'},spenv);Spool=spenv['Spool']
 f,s,chosen,entry,reference_f,bank=full_offer_schedule(month,q,entry_directory);n=len(f);assert n>0
 a=P.Protection(q,f,s,month);ep=a.ep.copy();identity=dict(month=month,quotes=len(q),quote_sha=hashlib.sha256(memoryview(q)).hexdigest(),anchors=hashlib.sha256(f.tobytes()+s.tobytes()+chosen.tobytes()).hexdigest(),hft_source=digest(H/'r03/fast_cache.py'),protection_source=digest(D/'protected_run_clean.py'))
 z=dict(f=f,s=s,chosen=chosen);e=dict(ep=ep,weight=a.weight,buffer=a.buffer,chain=a.chain);cache=Path(cache)
 if month==1:
  z.update(env['cache_hft'](q,f,s,month));z.update(h7off=np.zeros(1,'i4'),h7act=np.empty(0,'i1'),h7trend=np.empty(0,'i1'),h7pred=np.empty((0,3),'f4'));e.update(off=a.off,j=a.j,kind=a.typ,p=np.empty((0,65),'f4'));return z,e,entry,a,None,bank
 sp=Spool(cache,identity)
 if sp.progress('hft')<n:
  prepared=(A.prefix(q),dict(np.load(A.D/f'model_{month}.npz')),dict(np.load(A.D/f'persist_model_{month}.npz')),dict(np.load(M.D/f'model_{month}.npz')))
  for lo in range(sp.progress('hft'),n,1800):
   hi=min(n,lo+1800);sp.append('hft',hi,env['cache_hft'](q,f[lo:hi],s[lo:hi],month,True,prepared))
  del prepared
 for lo in range(sp.progress('protection'),n,2000):
  hi=min(n,lo+2000);p=P.protective_scores(a,q,f[lo:hi],s[lo:hi],reference_f);sp.append('protection',hi,dict(forecastE=p,jE=a.j,kindE=a.typ,offE=a.off))
 z.update({k:sp.get(k) for k in ('off7','j7','ch7','off9','j9','score9','pred9','mask9','h7off','h7act','h7trend','h7pred')});e.update(off=sp.get('offE'),j=sp.get('jE'),kind=sp.get('kindE'),p=sp.get('forecastE'))
 callback=None
 if month>=4:
  henv=dict(np=np);defs(D/'protected_run_clean.py',{'Heads'},henv);Heads=henv['Heads'];a.pflat={k:Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};a.n_release=a.n_veto=0
  node=next(x for x in ast.parse((D/'reference_v4.py').read_text()).body if isinstance(x,ast.ClassDef) and x.name=='Runtime');fn=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=='callback');ce=dict(np=np,IDX=a.IDX);exec(compile(ast.Module(body=[fn],type_ignores=[]),str(D/'reference_v4.py'),'exec'),ce);callback=ce['callback']
 return z,e,entry,a,callback,bank
