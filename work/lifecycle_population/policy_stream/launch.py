from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
 p=D.parent/'policy_delta/launch.py';spec=importlib.util.spec_from_file_location('delta_parent',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 if os.getenv('TL_DELTA_REFERENCE')=='1' or os.getenv('TL_SOURCE_REFERENCE')=='1':raise RuntimeError('use saved delta parent')
 s=mod.source_patch(raw)
 def one(a,b):
  nonlocal s
  if s.count(a)!=1:raise ValueError((a,s.count(a)))
  s=s.replace(a,b,1)
 if os.getenv('TL_STREAM_REFERENCE')!='1':
  s=s.replace("D/'policy_delta/engine_policy_delta.so'","D/'policy_stream/engine_policy_stream.so'")
  one('DELTA_FINAL=[]','DELTA_FINAL=[];STREAM_FINAL=[]')
  one('DELTA_FINAL=DELTA_FINAL,ENGINE=','DELTA_FINAL=DELTA_FINAL,STREAM_FINAL=STREAM_FINAL,ENGINE=')
  one('DELTA_FINAL.extend(delta.tolist())','DELTA_FINAL.extend(delta.tolist());stream=np.empty(8,\'i8\');assert B(\'hg_policy_stream_stats\',[P,P])(h,ptr(stream));STREAM_FINAL.extend(stream.tolist())')
  one(" r['fit_called']=", " r['policy_stream']=dict(zip(('v6_calls','v6_commits','v6_prefix_rows','v6_checks','v7_calls','v7_commits','v7_prefix_rows','v7_checks'),STREAM_FINAL))\n r['fit_called']=")
 one('scope=restart_scope(', """source_files.extend(D/'policy_stream'/f for f in ('launch.py','patch_stream.py','v67_delta.hpp','engine_policy_stream.so'))
scope=restart_scope(""")
 return s
if __name__=='__main__':
 mode=sys.argv.pop(1)
 if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
 p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
 exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
