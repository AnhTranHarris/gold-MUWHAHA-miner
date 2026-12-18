"""Qualified V5/V7/receiver-view engineering accelerator on the approved parent."""
from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
    p=D.parent/'native_source_packets/launch.py';sp=importlib.util.spec_from_file_location('v5v7_parent',p);parent=importlib.util.module_from_spec(sp);sp.loader.exec_module(parent)
    s=parent.source_patch(raw)
    def one(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((a,s.count(a)))
        s=s.replace(a,b,1)
    one('  install_source_packets(ns)', '  install_source_packets(ns)\n  from native_v5v7.fast import install as install_v5v7\n  install_v5v7(ns)')
    one(" r['fit_called']=", " from native_v5v7.fast import receipt as v5v7_receipt\n r['native_v5v7']=v5v7_receipt()\n r['fit_called']=")
    one('scope=restart_scope(', "source_files.extend(D/'native_v5v7'/f for f in ('approved_launch.py','fast.py','native.cpp','_native.so','build.py'))\nscope=restart_scope(")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or os.getenv('TL_DISPATCH_STAGE')!='deep' or not __debug__:raise RuntimeError('January engineering only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
