from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
    p=D.parent/'coop_compute/launch.py'
    sp=importlib.util.spec_from_file_location('coop_parent',p);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
    s=mod.source_patch(raw)
    def one(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((a,s.count(a)))
        s=s.replace(a,b,1)
    one('  install_coop(ns)', '  install_coop(ns)\n  from native_dispatch.fast import install as install_dispatch\n  install_dispatch(ns)')
    one('scope=restart_scope(', "source_files.extend(D/'native_dispatch'/f for f in ('launch.py','fast.py','dispatch.cpp','_dispatch.so','build.py'))\nsource_files.extend(D/'speed11'/f for f in ('group_exact.py','group.so'))\nscope=restart_scope(")
    if os.getenv('TL_DISPATCH_STAGE') in ('deep','deep_stack'):
        one("scope=restart_scope(", "source_files.extend(D/'native_dispatch'/f for f in ('deep.cpp','_deep.so'))\nscope=restart_scope(")
    one(" r['fit_called']=", " from native_dispatch.fast import receipt as dispatch_receipt\n r['native_dispatch']=dispatch_receipt()\n r['fit_called']=")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
