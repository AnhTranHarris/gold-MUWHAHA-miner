from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
 p=D.parent/'policy_stream/launch.py';spec=importlib.util.spec_from_file_location('stream_parent',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 if os.getenv('TL_STREAM_REFERENCE')=='1':raise RuntimeError('use saved stream parent launcher')
 s=mod.source_patch(raw)
 def one(a,b):
  nonlocal s
  if s.count(a)!=1:raise ValueError((a,s.count(a)))
  s=s.replace(a,b,1)
 s=s.replace("D/'policy_stream/engine_policy_stream.so'","D/'policy_projection/engine_policy_projection.so'")
 one('STREAM_FINAL=[]','STREAM_FINAL=[];PROJ_FINAL=[]')
 one('STREAM_FINAL=STREAM_FINAL,ENGINE=','STREAM_FINAL=STREAM_FINAL,PROJ_FINAL=PROJ_FINAL,ENGINE=')
 one('STREAM_FINAL.extend(stream.tolist())',"STREAM_FINAL.extend(stream.tolist());proj=np.empty(16,'i8');assert B('hg_projection_stats',[P,P])(h,ptr(proj));PROJ_FINAL.extend(proj.tolist())")
 one(" r['fit_called']=", " r['projection']=dict(zip((a+'_'+b for a in ('v9','v10','v11','union') for b in ('calls','commits','prefix_rows','checks')),PROJ_FINAL))\n r['fit_called']=")
 one('scope=restart_scope(', """source_files.extend(D/'policy_projection'/f for f in ('launch.py','patch_projection.py','projection.hpp','engine_policy_projection.so'))
scope=restart_scope(""")
 return s
if __name__=='__main__':
 mode=sys.argv.pop(1)
 if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
 p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
 exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
