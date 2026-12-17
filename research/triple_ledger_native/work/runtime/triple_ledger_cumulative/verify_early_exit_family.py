"""Focused native journal and exact original detached policy witness; no fit."""
import os,sys
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
from early_exit_family_connection import *

def original_policy_witness(risk=1,capital=100):
    raw=W.parent/'tl_range05_scratch/raw';source=raw/'month03.bin';pins={Path(p).name:h for h,p in (s.split() for s in (E/'RAW_QUOTES.sha256').read_text().splitlines())};assert digest(source)==pins[source.name]
    q=np.memmap(source,Q,'r')[:29999];m=3;fam=Family()
    # Archived selected R99 source population. Reference research schedule,
    # NOT claimed to be a newly computed autonomous decision or native Actual.
    with np.load(W/'original_v16/policy_decisions_1_3.npz') as a:
        f=a['f'];mask=np.unpackbits(a['R99_unified_chosen'])[:len(f)].astype(bool);s=np.unpackbits(a['R99_unified_sell'])[:len(f)].astype('i1');keep=mask&(f<np.searchsorted(q['t'],q['t'][-1]-32000,'left'));f=np.ascontiguousarray(f[keep],'i4');s=np.ascontiguousarray(s[keep],'i1')
    n=len(f);assert n>0
    # Original archived HFT09/07 frozen score producer, no refits.
    D=W/'original_hft';os.environ.update(DDEI_WORK=str(D),H06_WORK=str(D),H06_RAW=str(raw),DDEI_RAW=str(raw));sys.path.insert(0,str(D/'HFT09'));import run09 as M
    A=M.A7;S=M.U.S7
    env=dict(np=np,C=C,M=M,A=A,S=S)
    ref=D/'native/reference_precompute.py';tree=ast.parse(ref.read_text());nodes=[x for x in tree.body if (isinstance(x,ast.FunctionDef) and x.name in ('geometry','predict7')) or (isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in ('TARGET','HORIZON') for y in x.targets))];execute(nodes,env,ref);execute([function(D/'r03/fast_cache.py','cache_hft')],env,D/'r03/fast_cache.py');hft=env['cache_hft'](q,f,s,m,True)
    off=np.zeros(n+1,'i4');j=np.empty(n*32,'i4');x=np.empty((len(j),34),'f4');N=fam.extract(ptr(q),len(q),ptr(f),ptr(s),n,ptr(off),ptr(j),ptr(x));j=j[:N];x=x[:N];ids=np.repeat(np.arange(n,dtype='i4'),np.diff(off));g=np.empty((N,24),'f4');pressure=np.empty((N,16),'f4');lib=C.CDLL(str(W/'early_exit_geometry_original.so'));geom=api(lib,'geom',[P,I,P,P,I,P,P,P]);geom(ptr(q),len(q),ptr(f),ptr(s),n,ptr(off),ptr(j),ptr(g));fam.pressure(ptr(q),ptr(s),ptr(ids),ptr(j),N,ptr(pressure));refs=fam.frozen(m,np.column_stack((x,g,pressure)));result=[]
    for mode in range(8):
        p=fam.policy_inputs(refs,mode);o,st,d=detached_original_replay(fam,q,f,s,hft,off,j,p,mode,risk=risk,capital=capital);result.append(dict(mode=mode,design='early',closed=int(o[:,14].sum()),net_cents=int(o[:,5].sum()),early=int((o[:,15]==1).sum()),watchdog=int((o[:,15]==2).sum())))
    for mode,design in [(9,0),(9,1),(9,2),(9,3),(10,3)]:
        p=fam.policy_inputs(refs,mode,design);o,st,d=detached_original_replay(fam,q,f,s,hft,off,j,p,mode,risk=risk,capital=capital,barrier=True);result.append(dict(mode=mode,design=design,closed=int(o[:,14].sum()),net_cents=int(o[:,5].sum()),early=int((o[:,15]==1).sum()),watchdog=int((o[:,15]==2).sum())))
    return dict(risk=risk,capital=capital,month=m,quotes=len(q),source_tape_sha256=pins[source.name],source_population='archived R99 selected predicted side reference; isolated accounts, no Actual authority',scheduled=n,negative_landmarks=N,policy_runs=result)

if __name__=='__main__':
    p=W.parent/'tl_run_results/e07_integration/focused_e07_native.npz';source=W.parent/'tl_range05_scratch/raw/month01.bin';d=E07History.load(p,digest(p),source).data;q=np.memmap(source,Q,'r')[:int(d['quote_rows'])];fam=Family();r=fam.publish(d,q,W/'early_exit_native_witness.npz');print({k:v for k,v in r.items() if k!='lanes'});print(original_policy_witness())
