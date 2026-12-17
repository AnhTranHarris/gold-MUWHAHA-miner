"""Source-exact C43–51 adviser handoff on the original R99 full offer universe.
No current-month labels are used. Original C43 prepare.py/restore_v12.py/
assemble_advice.py equations, original V16/V12 frozen coefficients and native
reservation geometry. Missing cold-start models are explicit, never synthesized.
"""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[key]='1'
from pathlib import Path
import ctypes as C
import io, json, hashlib, zipfile, subprocess
import numpy as np
from v9_source import load, ROW
from v12_source_population_windows import E
from r66_r68_connection import QT, digest
W=Path(__file__).resolve().parents[1]
ROOT=W.parent
HERE=Path(__file__).resolve().parent

def decode(z,key,n):
    return np.where(np.unpackbits(z[key+'_chosen'])[:n],np.unpackbits(z[key+'_sell'])[:n],-1).astype('i1')

def ptr(a): return C.c_void_p(a.ctypes.data)

def build(month,output):
    m=int(month)
    if not 2<=m<=9: raise ValueError('original C43 fitted adviser bank starts February; January requires its original cold-start path, not fabricated weights')
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    raw=ROOT/'tl_range05_scratch/raw'/f'month{m:02}.bin';q=np.memmap(raw,QT,'r')
    with np.load(W/'v16_archive_union_all_months.npz',allow_pickle=False) as u:
        f=u[f'f{m}'];mask=u[f'mask{m}'];parent=u[f'p{m}'][:,1].copy()
    np.testing.assert_array_equal(np.fromfile(ROOT/'tl_gram_scratch'/f'f{m}.bin','i4'),f)
    x=np.memmap(ROOT/'tl_gram_scratch'/f'x{m}.bin','f4','r').reshape(-1,140)
    n=len(f);assert len(x)==n
    rng=np.random.default_rng(1624)
    env=load(W/'original_v16/research.py',{'basis','statefeat'},dict(A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4')))
    model=W/'original_v16'/f'policy_heads_1_{m}.npz';w=dict(np.load(model,allow_pickle=False)); B=[env['basis']({'x':x,'mask':mask},s) for s in range(2)]
    actual=[B[s]@w[f'actual{s}'] for s in range(2)];virtual=[np.clip((B[s]@w[f'virtual{s}'])[:,0],0,1) for s in range(2)]
    direct=np.zeros((n,7,2),'f4');scores=np.zeros_like(direct);route_scores=np.zeros_like(direct)
    for s in range(2):
        for state in range(7):
            for lo in range(0,n,12000):
                k=slice(lo,min(lo+12000,n));g=env['statefeat'](B[s][k],state)@w[f'direct{s}'];d=g[:,0]+4*(g[:,1]-.805011*g[:,2])-.15*g[:,3];direct[k,state,s]=d;scores[k,state,s]=d+.25*(np.clip(actual[s][k,1],0,1)-.805011)+.10*np.clip(actual[s][k,0],-2,8)+.20*(virtual[s][k]-.5)
            # Original R99 route's separate 20,000-row BLAS batches, as in the authenticated ordinary route.
            for lo in range(0,n,20000):
                k=slice(lo,min(lo+20000,n));g=env['statefeat'](B[s][k],state)@w[f'direct{s}'];d=g[:,0]+4*(g[:,1]-.805011*g[:,2])-.15*g[:,3];route_scores[k,state,s]=d+.25*(np.clip(actual[s][k,1],0,1)-.805011)+.10*np.clip(actual[s][k,0],-2,8)+.20*(virtual[s][k]-.5)
    error=float(np.max(abs(scores-route_scores)));assert error<1e-4,error
    del B
    advice=np.empty((n,7,9),'f4');advice[:,:,:]=np.nan
    advice[:,:,0]=np.tanh(direct[:,:,1]-direct[:,:,0]);advice[:,:,1]=(.65*(np.clip(actual[1][:,1],0,1)-np.clip(actual[0][:,1],0,1))+.35*np.tanh(actual[1][:,0]-actual[0][:,0]))[:,None];advice[:,:,2]=(virtual[1]-virtual[0])[:,None];advice[:,:,3]=np.where(parent<0,0,2*parent-1)[:,None];advice[:,:,4]=np.tanh(route_scores[:,:,1]-route_scores[:,:,0]);del direct,scores,actual,virtual
    hand=np.load(W/f'r99_route_month{m}.npz');np.testing.assert_array_equal(hand['f'],f);th=np.ascontiguousarray(hand['threshold'],'f8');fallback=bool(hand['fallback']);dt=np.ascontiguousarray(q['t'][f-1]);t=np.ascontiguousarray(q['t'][f]);decision=parent.copy() if fallback else np.empty(n,'i1')
    lib=C.CDLL(str(W/'v16_competition.so'));fn=lib.unified_route;fn.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_void_p];fn.restype=C.c_int
    if not fallback: assert fn(n,*map(ptr,(dt,t,parent,mask,route_scores,th)),1,ptr(decision))==int((decision>=0).sum())
    with np.load(W/'original_v16'/f'policy_decisions_1_{m}.npz',allow_pickle=False) as ref:
        np.testing.assert_array_equal(f,ref['f']);np.testing.assert_array_equal(decision,decode(ref,'R99_unified',n))
    # Exact original native reservation state function, not account balance or hindsight outcomes.
    so=output/'reservation.so'
    subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(HERE/'reservation.cpp'),'-o',str(so)],check=True)
    st=np.empty(n,'i1');r=C.CDLL(str(so));r.inherited_states.argtypes=[C.c_int]+[C.c_void_p]*4;r.inherited_states.restype=C.c_int;assert r.inherited_states(n,*map(ptr,(dt,t,decision,st)))==1
    # Original V12 source domain, exact fill-ordinal join. Never extrapolate missing event geometry.
    from .recover_v12_geometry import authenticated_geometry
    source=ROOT/'tl_r66_scratch';nr=np.fromfile(authenticated_geometry(m,raw,source),ROW);ev=np.fromfile(source/f'e{m}.events',E);nn=len(nr);ne=len(ev);v12f=np.r_[nr['f'],ev['f']];groups=np.r_[np.zeros(nn,'i4'),ev['reason']];assert len(np.unique(v12f))==len(v12f)
    np.testing.assert_array_equal(q['t'][v12f-1],np.r_[nr['dt'],ev['dt']]);np.testing.assert_array_equal(q['t'][v12f],np.r_[nr['t'],ev['t']]);order=np.argsort(v12f);sf=v12f[order];k=np.searchsorted(sf,f);match=(k<len(sf))&(sf[np.minimum(k,len(sf)-1)]==f);inds=order[k[match]]
    g=np.full(n,-1,'i1');g[match]=groups[inds];legacy=np.tile(np.array([0,1],'i1'),(n,1));vm=W/'original_v12'/f'heads_1_{m}.npz';w12=dict(np.load(vm,allow_pickle=False));env12=load(W/'original_v12/research.py',{'basis','quality','adv','scorepack','apply'})
    # One original source population at a time; no change to native prediction equations.
    vsc=np.empty((nn+ne,4),'f4')
    for tag,xf,gg,start in [('native','native',groups[:nn],0),('event','features',groups[nn:],nn)]:
        xx=np.memmap(source/f'e{m}.{xf}','f4','r').reshape(-1,60);dc=np.memmap(source/f'dc{m}.{tag}','f4','r').reshape(-1,2,80);assert len(xx)==len(dc)==len(gg)
        predictions=[]
        for s in (0,1):
            b=env12['basis'](dc,xx,gg,s);pr=b@w12[f'{s}_probe'];local=pr.copy()
            for j in range(4):
                idx=gg==j;local[idx]=.45*pr[idx]+.55*(b[idx]@w12[f'{s}_local'][j])
            predictions.append((pr,local,b@w12[f'{s}_actual'],np.clip(b@w12[f'{s}_virtual'],0,1)));del b
        sc,_=env12['scorepack'](predictions);vsc[start:start+len(sc)]=sc
    with zipfile.ZipFile(ROOT/'AOVL30_v11_trajectory_opportunity_research.zip') as arc:
        with np.load(io.BytesIO(arc.read(f'AOVL30_v11/event_decisions_1_{m}.npz')),allow_pickle=False) as z:
            base=np.r_[decode(z,'R51_quality_native',nn),decode(z,'R51_quality_event',ne)]
    with np.load(W/'original_v12'/f'decisions_1_{m}.npz',allow_pickle=False) as z:
        ref=np.r_[decode(z,'R61_competing_native',nn),decode(z,'R61_competing_event',ne)]
    calfile=W/'original_v12'/f'cal_1_{m}.npz';o=base.copy()
    if calfile.exists():
        cal=np.load(calfile,allow_pickle=False)['R61_competing'];o=env12['apply'](base,vsc,groups,cal)
        ix=np.flatnonzero(match)
        for side in (0,1):
            j=cal[g[ix],side,0].astype('i4');threshold=cal[g[ix],side,1];flip=vsc[inds,j]*(1-2*side)>threshold;legacy[ix[flip],side]=1-side
    np.testing.assert_array_equal(o,ref)
    advice[match,:,5:]=vsc[inds,None,:]
    assert np.isfinite(advice[:,:,:5]).all() and np.isfinite(advice[match]).all() and np.isnan(advice[~match,:,5:]).all()
    dest=output/f'm{m:02}_dual_entry.npz';np.savez_compressed(dest,f=f,advice=advice,original_state=st,group=g,legacy=legacy,decision=decision,score=route_scores,threshold=th,parent=parent,mask=mask)
    receipt={'month':m,'full_offer_count':n,'selected':int((decision>=0).sum()),'v12_matches':int(match.sum()),'v12_selected_matches':int((match&(decision>=0)).sum()),'v12_original_population':nn+ne,'r99_route_exact':True,'r61_route_exact':True,'direct_score_batch_max_abs':error,'native_heads_sha256':digest(model),'v12_heads_sha256':digest(vm),'data_sha256':digest(dest),'fitted_new_models':False,'loss_heads_inherited':False,'current_month_outcomes_used':False}
    dest.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt

class NativeHandoff:
    """Keep native pointer-owned arrays alive for full replay. No silent mode changes.
    All offer identities are required by default; a selected-only benchmark is rejected.
    Original experimental mode is explicit and must not be labeled an approved production policy.
    """
    def __init__(self,path,offers,*,mode):
        if not 0<=mode<=16: raise ValueError('original specialist mode 0–16 required')
        path=Path(path);r=json.loads(path.with_suffix('.json').read_text());assert digest(path)==r['data_sha256']
        with np.load(path,allow_pickle=False) as z:
            f=z['f'];offers=np.asarray(offers,'i4');np.testing.assert_array_equal(offers,f[:len(offers)])
            self.arrays=tuple(np.ascontiguousarray(z[k][:len(offers)]) for k in ('advice','original_state','group','legacy'))
        self.mode=mode;self.n=len(offers)
    def bind(self,lib,handle):
        fn=lib.sp43_init;fn.argtypes=[C.c_void_p,C.c_int]+[C.c_void_p]*4;fn.restype=C.c_int
        if fn(handle,self.mode,*map(ptr,self.arrays))!=1: raise RuntimeError('original Dual Ledger specialist initialization rejected')
    def read(self,lib,handle):
        trace=np.empty((self.n,12),'f8');top=np.empty((self.n,84),'f4');fn=lib.sp43_read;fn.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int];fn.restype=C.c_int
        if fn(handle,ptr(trace),ptr(top),self.n)!=1:raise RuntimeError('native specialist trace unavailable')
        return trace,top

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('month',type=int);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(build(a.month,a.output),indent=2),flush=True)
