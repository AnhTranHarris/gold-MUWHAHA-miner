from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
    p=D.parent/'source_compact/launch.py'
    spec=importlib.util.spec_from_file_location('compact_parent',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    if os.getenv('TL_SOURCE_REFERENCE')=='1':raise RuntimeError('Delta comparison must use compact parent')
    s=mod.source_patch(raw)
    def one(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((a,s.count(a)))
        s=s.replace(a,b,1)
    if os.getenv('TL_DELTA_REFERENCE')!='1':
        s=s.replace("D/'source_compact/engine_source_compact.so'","D/'policy_delta/engine_policy_delta.so'")
        one('SRC_FINAL=[]','SRC_FINAL=[];DELTA_FINAL=[]')
        one('SRC_FINAL=SRC_FINAL,ENGINE=','SRC_FINAL=SRC_FINAL,DELTA_FINAL=DELTA_FINAL,ENGINE=')
        one('SRC_FINAL.extend(src.tolist())','SRC_FINAL.extend(src.tolist());delta=np.empty(6,\'i8\');assert B(\'hg_policy_delta_stats\',[P,P])(h,ptr(delta));DELTA_FINAL.extend(delta.tolist())')
        one(" r['fit_called']=", " r['policy_delta']=dict(zip(('calls','committed_rows','speculative_prior_rows','avoided_full_prefix_rows','oracle_comparisons','maturity_label_reads'),DELTA_FINAL))\n r['fit_called']=")
    one('scope=restart_scope(', """source_files.extend(D/'policy_delta'/f for f in ('launch.py','patch_delta.py','v8_delta.hpp','engine_policy_delta.so'))
scope=restart_scope(""")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
