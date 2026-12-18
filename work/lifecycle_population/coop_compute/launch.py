from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
 p=D.parent/'policy_routes/launch.py';sp=importlib.util.spec_from_file_location('route_parent',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 s=m.source_patch(raw)
 def one(a,b):
  nonlocal s
  if s.count(a)!=1:raise ValueError((a,s.count(a)))
  s=s.replace(a,b,1)
 one('  install_learning(ns)', '  install_learning(ns)\n  from coop_compute.fast import install as install_coop\n  install_coop(ns)')
 one('scope=restart_scope(', "source_files.extend(D/'coop_compute'/f for f in ('launch.py','fast.py','native.cpp','native.so'))\nscope=restart_scope(")
 one(" r['fit_called']=", " from coop_compute.fast import STATS as coop_stats\n r['coop_compute']=dict(coop_stats)\n r['fit_called']=")
 return s
if __name__=='__main__':
 mode=sys.argv.pop(1)
 if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
 p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
 exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
