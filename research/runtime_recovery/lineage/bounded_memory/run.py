from pathlib import Path
import os,sys,runpy
D=Path(__file__).resolve().parent;lineage=D.parent
sys.path.insert(0,str(D));sys.path.insert(0,str(lineage/'upstream_redesign'))
import frozen_math_bridge
from memory import MemoryBridge
from fusion import Fusion
sys.path.insert(0,str(lineage/"source_heads"))
from heads import Heads
sys.path.insert(0,str(lineage/"native_v1415_owner"))
from configure import install as install_v1415
class Bind(MemoryBridge):
    def __init__(self,ns,check=False):
        super().__init__(ns,check)
        for k in ('lc','tr'):self.walk(ns[k])
        self.fusion=Fusion(ns,os.getenv('TL_FUSION_CHECK')=='1')
        self.heads=Heads(ns,os.getenv('TL_FUSION_CHECK')=='1')
        self.native_v1415=install_v1415(ns,os.getenv('TL_FUSION_CHECK')=='1')
    def receipt(self):
        r=super().receipt();r['v5_v15_fusion']=self.fusion.receipt();r['source_heads']=dict(self.heads.work)
        for version in (14,15):
            v=self.ns[f'v{version}'];r['bounded_memory'][f'v{version}_active']=len(v.byid)
        return r
frozen_math_bridge.Bridge=Bind
runpy.run_path(str(lineage/'upstream_redesign/run.py'),run_name='__main__')
