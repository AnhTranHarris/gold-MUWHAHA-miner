from pathlib import Path
import os,sys,runpy
W=Path(__file__).resolve().parent;D=W.parent;R=W.parents[1]/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D),str(R),str(D/'speed9')]
os.environ['TL_PACKET_TRANSPORT']='direct'
from native_packets import fast
from warm_lifecycle.wu45_math import engine
fast.native_call=lambda fn,owner,*a:(engine.v19 if fn is fast.native.v19 else engine.v20)(*a,getattr(owner,'_tl_packet_dest',None))
runpy.run_path(str(D/'native_packets/test_packets.py'),run_name='__main__')
print('WU45',engine.stats(),engine.math_stats())
