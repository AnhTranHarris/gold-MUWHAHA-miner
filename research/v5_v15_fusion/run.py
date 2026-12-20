from pathlib import Path
import os,sys,runpy,json
D=Path(__file__).resolve().parent;lineage=D.parent
sys.path.insert(0,str(D));sys.path.insert(0,str(lineage/'upstream_redesign'))
import frozen_math_bridge
from fusion import Fusion
Original=frozen_math_bridge.Bridge
class Bind(Original):
    def __init__(self,ns,check=False):
        super().__init__(ns,check)
        # Two inherited specialist objects were outside the prior walk roots.
        for k in ('lc','tr'):self.walk(ns[k])
        self.fusion=Fusion(ns,os.getenv('TL_FUSION_CHECK')=='1')
    def receipt(self):
        r=super().receipt();r['v5_v15_fusion']=self.fusion.receipt();return r
frozen_math_bridge.Bridge=Bind
runpy.run_path(str(lineage/'upstream_redesign/run.py'),run_name='__main__')
