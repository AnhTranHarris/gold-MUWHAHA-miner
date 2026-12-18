"""Run only qualified January engineering replay; choose additive native overlay."""
from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw):
 p=D.parent/'coop_compute/launch.py';sp=importlib.util.spec_from_file_location('coop_parent',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 s=m.source_patch(raw)
 mode=os.getenv('TL_HOTPATH_STAGE','deadlines')
 if mode not in ('deadlines','hotpath'):raise ValueError(mode)
 mark="D/'policy_projection/engine_policy_projection.so'";assert s.count(mark)==2
 s=s.replace(mark,f"D/'native_hotpath/engine_{mode}.so'")
 if mode=='hotpath':
  mark='  install_coop(ns)';assert s.count(mark)==1
  s=s.replace(mark,mark+'\n  from native_hotpath.fast import install as install_hot\n  install_hot(ns)')
  mark=" r['fit_called']=";assert s.count(mark)==1
  s=s.replace(mark," from native_hotpath.fast import STATS as hot_stats\n r['native_hotpath']=dict(hot_stats)\n"+mark)

 mark='scope=restart_scope(';assert s.count(mark)==1
 s=s.replace(mark,f"source_files.extend(D/'native_hotpath'/f for f in ('launch.py','build.py','patch_deadlines.py','patch_geometry.py','packing.cpp','packing.so','fast.py','engine_{mode}.so'))\n"+mark)
 return s
if __name__=='__main__':
 mode=sys.argv.pop(1)
 if mode!='january' or os.getenv('TL_EXACT_SPEED')!='3' or not __debug__:raise RuntimeError('January engineering only')
 p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
 exec(compile(source_patch(p.read_bytes()),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
