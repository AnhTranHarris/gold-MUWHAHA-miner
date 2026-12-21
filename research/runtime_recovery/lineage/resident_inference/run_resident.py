import os,sys,runpy,ctypes
from pathlib import Path
here=Path(__file__).resolve().parent
root=Path(os.environ['TL_INHERITED_RUNTIME'])
graph=here.parent/'native_source_graph';parent=here.parent/'shared_source_plane'
sys.path.insert(0,str(here));sys.path.insert(0,str(graph));sys.path.insert(0,str(graph.parent/'tl_native_source_routes'))
import test_native_forward_entry as live
from resident_bridge import Resident
resident=Resident(os.environ.get('TL_RESIDENT_CHECK')=='1')
# Parent runner path resolution is preserved; a proxy rewrites only the
# catalog binary so no protected installation is overwritten.
class Loader:
 def __getattr__(self,name):return getattr(ctypes,name)
 def CDLL(self,path,*args,**kwargs):
  if Path(path).name in ('engine_aovl_triple_native_catalog.so','engine_aovl_shared_source_plane.so'):path=str(root/'engine_aovl_resident.so')
  return ctypes.CDLL(path,*args,**kwargs)
original=live.callbacks
def setup():
 ns=original()
 resident.install(ns);resident.install_evidence(ns)
 if os.environ.get("TL_RESIDENT_DENSE","1")=="1":resident.install_dense(ns)
 sys.path.insert(0,str(here.parent/'native_score_graph'))
 from configure_owner import NativeScoreGraph
 resident.native_score_graph=NativeScoreGraph(resident,ns,os.getenv('TL_FUSION_CHECK')=='1')
 sys.path.insert(0,str(here.parent/'native_late_source'))
 from configure_late import LateSource
 resident.native_late_source=LateSource(ns,os.getenv('TL_FUSION_CHECK')=='1')
 sys.path.insert(0,str(here.parent/'native_early_source'))
 from configure_early import EarlySource
 resident.native_early_source=EarlySource(resident,ns,os.getenv('TL_EARLY_PACKET_CHECK')=='1' or os.getenv('TL_FUSION_CHECK')=='1')


 return ns
live.callbacks=setup
# Parent execution runner defines its own Loader; use its exact code with
# only the selected library name substituted in this dedicated process.
code=(parent/'run_plane.py').read_text().replace("root/'engine_aovl_shared_source_plane.so'","root/'engine_aovl_resident.so'")
g={'__file__':str(parent/'run_plane.py'),'__name__':'__main__'}
try:exec(compile(code,str(parent/'run_plane.py'),'exec'),g)
finally:
 import json
 print("RESIDENT",json.dumps(resident.receipt()),flush=True)
