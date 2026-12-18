from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
    p=D.parent/'rolling120_learning/launch.py'
    spec=importlib.util.spec_from_file_location('learning_parent',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    s=mod.source_patch(raw)
    def one(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((a,s.count(a)))
        s=s.replace(a,b,1)
    if os.getenv('TL_SOURCE_REFERENCE')!='1':
        s=s.replace("D/'rolling120_learning/engine_rolling120_learning.so'","D/'source_compact/engine_source_compact.so'")
        one('DERIVED_FINAL=[]','DERIVED_FINAL=[];SRC_FINAL=[]')
        one('DERIVED_FINAL=DERIVED_FINAL,ENGINE=','DERIVED_FINAL=DERIVED_FINAL,SRC_FINAL=SRC_FINAL,ENGINE=')
        one('DERIVED_FINAL.extend(derived.tolist())','DERIVED_FINAL.extend(derived.tolist());src=np.empty(5,\'i8\');assert B(\'hg_source_view_stats\',[P,P])(h,ptr(src));SRC_FINAL.extend(src.tolist())')
        one(" r['fit_called']=", " r['source_compact']=dict(zip(('avoided_history_appends','avoided_teacher_slice_quotes','teacher_slices','bounded_prefix_writes','quote_bytes'),SRC_FINAL))\n r['fit_called']=")
    one('  install_learning(ns)',"""  install_learning(ns)
  sys.path.insert(0,str(D/'source_compact'))
  if os.getenv('TL_SOURCE_TRACE')=='1':
   from source_trace import install as install_trace
   install_trace(ns)""")
    one(" atomic_json(OUT/'receipt.json',r)",""" if os.getenv('TL_SOURCE_TRACE')=='1':
  from source_trace import receipt as trace_receipt
  atomic_json(OUT/'source_trace.json',trace_receipt())
 atomic_json(OUT/'receipt.json',r)""")
    one('scope=restart_scope(', """source_files.extend(D/'source_compact'/f for f in ('launch.py','patch_sources.py','tl_received_view.hpp','source_trace.py','engine_source_compact.so'))
scope=restart_scope(""")
    return s
if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
    p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
    exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
