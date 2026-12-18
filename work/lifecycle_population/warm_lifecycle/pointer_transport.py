"""Scope direct NumPy address extraction to known active specialist transports.
All existing calls, array owners, dtypes, strides, lifetimes and order stay intact.
"""
import dis,inspect,os,sys,textwrap,types
from collections import Counter
from pathlib import Path
from ._native_pointer import address as native_address
STATS=Counter()
def verified_address(a):
    p=native_address(a)
    assert p==a.ctypes.data
    STATS['verified_addresses']+=1
    return p
address=verified_address if os.getenv('TL_POINTER_VERIFY')=='1' else native_address
TARGETS={'v12_book_inputs.py','v18_source.py','h06r4c_pretraining.py','fast.py','prepare_forecasts.py','v16_stream_exact.py','triple_handoff.py','protected_port.py'}
def compatible(fn):
    if not isinstance(fn,types.FunctionType):return False
    path=Path(fn.__code__.co_filename)
    if path.name not in TARGETS:return False
    if path.name=='fast.py' and path.parent.name!='coop_compute':return False
    ops=[(i.opname,i.argval) for i in dis.get_instructions(fn) if i.opname not in ('RESUME','CACHE')]
    return len(ops)==4 and ops[0][0]=='LOAD_FAST' and ops[1:]==[('LOAD_ATTR','ctypes'),('LOAD_ATTR','data'),('RETURN_VALUE',None)]
def install(ns):
    # Also find copied/imported function globals in dynamic original sources.
    scopes={id(vars(m)):vars(m) for m in list(sys.modules.values()) if isinstance(m,types.ModuleType)}
    for key,obj in ns.items():
        if not key.startswith('v'):continue
        for name,fn in inspect.getmembers(type(obj),inspect.isfunction):
            scopes[id(fn.__globals__)]=fn.__globals__
    for scope in scopes.values():
        if compatible(scope.get('ptr')):
            source=Path(scope['ptr'].__code__.co_filename).name
            scope['ptr']=address
            STATS['scope_'+source]+=1
    # Preserve V17 original live state mutations; replace address retrieval
    # only in the two loops, before any quote is consumed.
    v=ns['v17'];old=v.admit;fn=old.__func__
    if Path(fn.__code__.co_filename).name!='v17_source.py':raise RuntimeError('unqualified V17 admit')
    s=textwrap.dedent(inspect.getsource(fn));g=dict(fn.__globals__)
    base={};exec(compile(s,fn.__code__.co_filename,'exec'),base)
    code=base['admit'].__code__
    if code.co_code!=fn.__code__.co_code or code.co_names!=fn.__code__.co_names:
        # A previously installed adapter must not be replaced by the disk
        # source. Leave its active method intact; note the rejected hook.
        STATS['v17_source_hook_rejected']+=1
        return STATS
    for target,n in [('sc[k]',1),('rg[k]',1),('th[i]',2),('self.slots[mode,i]',2)]:
        a=target+'.ctypes.data';assert s.count(a)==n
        s=s.replace(a,'_tl_native_address('+target+')');STATS['v17_source_address_sites']+=n
    g['_tl_native_address']=address;exec(compile(s,fn.__code__.co_filename,'exec'),g)
    v.admit=types.MethodType(g['admit'],v)
    return STATS
