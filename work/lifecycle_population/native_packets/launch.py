from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
    p=D.parent/'native_dispatch/launch.py'
    sp=importlib.util.spec_from_file_location('packet_parent',p);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
    s=mod.source_patch(raw)
    def one(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((a,s.count(a)))
        s=s.replace(a,b,1)
    one('  install_dispatch(ns)', '  install_dispatch(ns)\n  from native_packets.fast import install as install_packets\n  install_packets(ns)')
    one('scope=restart_scope(', "source_files.extend(D/'native_packets'/f for f in ('launch.py','fast.py','packets.cpp','_packets.so','build.py'))\nsource_files.append(D/'speed9/stage_routes.cpp')\nscope=restart_scope(")
    if os.getenv('TL_PACKET_TRANSPORT')=='direct':
        one('  install_stages(ns)', '  from native_packets.fast import prepare_bound_transport\n  prepare_bound_transport()\n  install_stages(ns)')
        one("scope=restart_scope(", "source_files.extend(D/'native_packets'/f for f in ('transport.cpp','_transport.so'))\nscope=restart_scope(")
    one(" r['fit_called']=", " from native_packets.fast import receipt as packet_receipt\n r['native_packets']=packet_receipt()\n r['fit_called']=")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or os.getenv('TL_DISPATCH_STAGE')!='deep' or not __debug__:raise RuntimeError('January engineering, deep parent only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
