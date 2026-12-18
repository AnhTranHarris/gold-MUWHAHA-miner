"""Pinned source-identical Numba artifacts; compiled code only, never market data."""
import ast,hashlib,importlib.metadata as md,json,os,platform,stat,sys,types
from pathlib import Path
from collections import Counter
from time import perf_counter

ROOT=Path(__file__).resolve().parent
WORK=ROOT.parents[1]
MODULE=ROOT/'compiled_source_wu06.py'
PINS={
 'native_profit_baseline/wu03/r4_memory.py':'e549b7199b5c0890f94075f76883d9c9663e4288bd3994046e8b7ed6a45ba630',
 'native_profit_baseline/wu02/v9_exact.py':'86cdd774cd2c97f4fd2232c9ec3d6eac6b1187416424f0b90f1a1e66ab913dd2',
 'runtime/triple_ledger_cumulative/original_v2/online.py':'ae167e872d1c90b25dafeeacdc987c4a16b37ea33da6573590e5bb488c06afdc',
 'runtime/triple_ledger_cumulative/original_v9/research.py':'cebf04f098e5e3e3c627d9a13e447b35799b11a2ec9349084d8001b35fab201a',
 'runtime/triple_ledger_cumulative/original_v9/adaptive.py':'f9129573dd3bcfb0120620627ba6f5e2ad94b1d94f2441a4112adb33a2bf9fd2'}
STATS=Counter();REGISTRY={};CACHE=None;FINGERPRINT=None
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def source_nodes(path,name):
    return next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
def extract_builder(path,name,result):
    # Use the original acceleration builder itself, but return its transformed
    # AST instead of compiling it in a process-local anonymous module.
    f=source_nodes(path,name)
    cut=next(i for i,n in enumerate(f.body) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='env')
    f.body=f.body[:cut]+[ast.Return(ast.Name(result,ast.Load()))]
    e=dict(ast=ast,Path=Path,W=WORK/'runtime/triple_ledger_cumulative')
    exec(compile(ast.fix_missing_locations(ast.Module(body=[f],type_ignores=[])),str(path),'exec'),e)
    return e[name]
def generate():
    for p,h in PINS.items():
        if sha(WORK/p)!=h:raise RuntimeError('unqualified JIT source: '+p)
    r4=WORK/'native_profit_baseline/wu03/r4_memory.py'
    v9=WORK/'native_profit_baseline/wu02/v9_exact.py'
    nodes=extract_builder(r4,'build','nodes')()
    step=extract_builder(v9,'step','f')
    w=WORK/'runtime/triple_ledger_cumulative/original_v9'
    nodes += [step(w/'research.py','route'),step(w/'adaptive.py','allocate'),source_nodes(v9,'ema')]
    for node in nodes:node.decorator_list=[ast.parse('njit(cache=True)',mode='eval').body]
    src='# Generated from exact pinned inherited AST. Only cache=True differs.\nimport numpy as np\nfrom numba import njit\n\n'+ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))+'\n'
    parsed=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)]
    assert [ast.dump(n) for n in parsed]==[ast.dump(n) for n in nodes], 'generated AST round-trip mismatch'
    return src.encode()
def fingerprint():
    cpu={}
    for line in Path('/proc/cpuinfo').read_text().split('\n\n')[0].splitlines():
        if ':' in line:
            k,v=line.split(':',1);k=k.strip()
            if k in ('vendor_id','cpu family','model','model name','stepping','flags'):cpu[k]=v.strip()
    return {'schema':1,'python':sys.version,'machine':platform.machine(),'libc':list(platform.libc_ver()),'cpu':cpu,
            'packages':{p:md.version(p) for p in ('numpy','numba','llvmlite')},
            'source_sha256':sha(MODULE),'pins':PINS,'absolute_module':str(MODULE),
            'numba_environment':{k:v for k,v in sorted(os.environ.items()) if k.startswith('NUMBA_') and k not in ('NUMBA_CACHE_DIR','NUMBA_DEBUG_CACHE')}}
def cache_files(root):
    out={}
    for p in root.rglob('*'):
        if p.is_symlink():raise RuntimeError('symlink in compiled cache')
        if p.is_file() and p.name!='MANIFEST.json':
            if p.suffix not in ('.nbi','.nbc'):raise RuntimeError('unexpected compiled-cache payload')
            out[str(p.relative_to(root))]=sha(p)
    return out
def prepare():
    """Before importing Numba. A cache without matching provenance is never loaded."""
    global CACHE,FINGERPRINT
    if MODULE.read_bytes()!=generate():raise RuntimeError('generated compiler source differs from inherited builder')
    # Stable source stamp across verified zip recovery, with exact bytes checked.
    os.utime(MODULE,ns=(1797580800000000000,1797580800000000000))
    fp=fingerprint();FINGERPRINT=fp
    tag=hashlib.sha256(json.dumps(fp,sort_keys=True).encode()).hexdigest()[:24]
    root=ROOT/'compiled_cache_wu06'/tag
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    if root.is_symlink() or root.stat().st_uid!=os.getuid():raise RuntimeError('unsafe compiled cache directory')
    manifest=root/'MANIFEST.json'
    if any(root.iterdir()):
        try:
            m=json.loads(manifest.read_text());ok=m['fingerprint']==fp and m['files']==cache_files(root)
        except (OSError,ValueError,KeyError,RuntimeError):ok=False
        if not ok:
            # Retain suspect bytes, but never deserialize them. Start isolated.
            import uuid
            root.rename(root.with_name(tag+'-quarantine-'+uuid.uuid4().hex))
            root.mkdir(mode=0o700)
            STATS['invalid_cache_bypassed']+=1
        else:STATS['verified_cache_files_at_start']=len(m['files'])
    CACHE=root
    os.environ['NUMBA_CACHE_DIR']=str(root)
    return root
def code_contract(code):
    return (code.co_names,code.co_varnames,code.co_argcount,code.co_kwonlyargcount,code.co_posonlyargcount,
            code.co_cellvars,code.co_freevars,code.co_flags,tuple(code_contract(c) if isinstance(c,types.CodeType) else c for c in code.co_consts))
def verify_same(old,new):
     # Python 3.12 uses distinct LOAD_GLOBAL/LOAD_ATTR call-site flags for
    # ASTs without original source locations; source AST round-trip above is
    # exact, and live verification checks every returned field/mutable state.
    if code_contract(old.py_func.__code__)!=code_contract(new.py_func.__code__):
        raise RuntimeError('compiled source semantic mismatch: '+str(old.py_func.__name__))
def exact(x,y):
    import numpy as np
    if isinstance(x,np.ndarray):return type(y) is np.ndarray and x.dtype==y.dtype and x.shape==y.shape and x.tobytes()==y.tobytes()
    if isinstance(x,tuple):return isinstance(y,tuple) and len(x)==len(y) and all(exact(a,b) for a,b in zip(x,y))
    return x==y
def install(verify=False):
    import r4_memory,v9_exact
    from . import compiled_source_wu06 as K
    from numba import config
    if CACHE is None or str(config.CACHE_DIR)!=str(CACHE):raise RuntimeError('compiler cache not prepared before import')
    verify_same(r4_memory.step.py_func.__globals__['keys'],K.keys)
    verify_same(r4_memory.step.py_func.__globals__['digit'],K.digit)
    for owner,key,new,mut in [(r4_memory,'step',K.memory_last,(10,11)),
                              (v9_exact,'route',K.route_next,tuple(range(-8,-1))),
                              (v9_exact,'allocate',K.allocate_next,tuple(range(-8,-1))),
                              (v9_exact,'ema',K.ema,())]:
        old=getattr(owner,key);verify_same(old,new);REGISTRY[new.py_func.__name__]=new
        if verify:
            def wrap(*a,_old=old,_new=new,_mut=mut):
                aa=list(a)
                for i in _mut:aa[i]=a[i].copy()
                out=_new(*a);ref=_old(*aa)
                if not exact(out,ref) or not all(exact(a[i],aa[i]) for i in _mut):
                    raise AssertionError('compiled state/output mismatch: '+_new.py_func.__name__)
                STATS[_new.py_func.__name__+'_exact_calls']+=1
                return out
            target=wrap
        else:target=new
        setattr(owner,key,target)
    # direct.py snapshot-copies Stream.one global scope; install before its
    # import, or repair only the exact four bound function references.
    import sys
    if 'policy_routes.direct' in sys.modules:
        one=sys.modules['policy_routes.direct'].one
        for k in ('route','allocate','ema'):one.__globals__[k]=getattr(v9_exact,k)
def receipt():
    if CACHE is None:return {}
    data={k:{'cache_hits':sum(v._cache_hits.values()),'cache_misses':sum(v._cache_misses.values()),
             'signatures':list(map(str,v.signatures))} for k,v in REGISTRY.items()}
    files=cache_files(CACHE)
    m={'fingerprint':FINGERPRINT,'files':files}
    tmp=CACHE/'MANIFEST.json.tmp';tmp.write_text(json.dumps(m,sort_keys=True,indent=2));tmp.replace(CACHE/'MANIFEST.json')
    return {'cache_relative':str(CACHE.relative_to(WORK)),'stats':dict(STATS),'dispatchers':data,'cache_file_count':len(files),'cache_bytes':sum((CACHE/p).stat().st_size for p in files)}
if __name__=='__main__':MODULE.write_bytes(generate())
