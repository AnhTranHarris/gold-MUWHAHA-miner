"""Profile received quote loop after first native block (exclude initialization)."""
from pathlib import Path
import importlib.util,sys,os
D=Path(__file__).resolve().parent
def source_patch(raw,parent='coop_compute'):
 p=D.parent/parent/'launch.py';sp=importlib.util.spec_from_file_location('profile_parent',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 s=m.source_patch(raw)
 mark='def flush(lib,h,end,offers):\n global sent'
 assert s.count(mark)==1
 s=s.replace(mark,mark+"""
 global _ipprof,_pyprof
 if end==1025:
  _ipprof=C.CDLL(str(D/'native_hotpath/ip_sample.so'))
  assert _ipprof.tl_profile_start()==1
  if os.getenv("TL_PY_PROFILE")=="1":
   import cProfile
   _pyprof=cProfile.Profile();_pyprof.enable()
 elif end==N and '_ipprof' in globals():
  if '_pyprof' in globals():_pyprof.disable();_pyprof.dump_stats(str(OUT/'python_profile.pstats'))
  _ipprof.tl_profile_stop.argtypes=[C.c_char_p]
  assert _ipprof.tl_profile_stop(os.fsencode(OUT/'native_samples.txt'))>0
 """,1)
 return s
if __name__=='__main__':
 mode=sys.argv.pop(1)
 assert mode=='january' and os.getenv('TL_EXACT_SPEED')=='3'
 p=D.parent/'run_coinexx_january.py';sys.argv[0]=str(p);sys.path.insert(0,str(D.parent))
 exec(compile(source_patch(p.read_bytes(),os.getenv('TL_PROFILE_PARENT','coop_compute')),str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
