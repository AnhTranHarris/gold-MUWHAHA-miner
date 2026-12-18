from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
    p=D.parent/'native_source_packets/launch.py';sp=importlib.util.spec_from_file_location('cooperative_parent',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);s=m.source_patch(raw)
    def one(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((a,s.count(a)))
        s=s.replace(a,b,1)
    one('  install_source_packets(ns)','  install_source_packets(ns)\n  from native_cooperative_packets.fast import install as install_cooperative_packets\n  install_cooperative_packets(ns)')
    one('scope=restart_scope(', "source_files.extend(D/'native_cooperative_packets'/f for f in ('launch.py','fast.py','cooperative.cpp','_cooperative.so','build.py'))\nscope=restart_scope(")
    one(" r['fit_called']=", " from native_cooperative_packets.fast import receipt as cooperative_receipt\n r['native_cooperative_packets']=cooperative_receipt()\n r['fit_called']=")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or os.getenv('TL_DISPATCH_STAGE')!='deep' or not __debug__:raise RuntimeError('January engineering only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
