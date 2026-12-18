"""Candidate record-block and R4 code-cache launcher on approved V5/V7 parent."""
from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
    p=D.parent/'native_v5v7/approved_launch.py';sp=importlib.util.spec_from_file_location('v5v7_parent',p);parent=importlib.util.module_from_spec(sp);sp.loader.exec_module(parent)
    s=parent.source_patch(raw)
    def one(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((a,s.count(a)))
        s=s.replace(a,b,1)
    assert s.count("D/'policy_projection/engine_policy_projection.so'")==2
    s=s.replace("D/'policy_projection/engine_policy_projection.so'","D/'native_projection2/engine_projection2.so'")
    one('  install_source_packets(ns)', '  from native_projection2.startup_cache import install as install_r4_code\n  install_r4_code()\n  install_source_packets(ns)')
    one(" r['fit_called']=", " from native_projection2.startup_cache import receipt as cache_receipt\n r['r4_code_cache']=cache_receipt()\n r['fit_called']=")
    one('scope=restart_scope(', "source_files.extend(D/'native_projection2'/f for f in ('candidate_launch.py','record_blocks.hpp','patch_records.py','build_candidate.py','r4_cached.py','r4_pins.json','startup_cache.py','build_r4_cache.py'))\nscope=restart_scope(")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or os.getenv('TL_DISPATCH_STAGE')!='deep' or not __debug__:raise RuntimeError('January engineering only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
