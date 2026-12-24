"""QC-only synthetic clock: 100 arrivals per market second, original price sequence."""
from pathlib import Path
import argparse,numpy as np
p=argparse.ArgumentParser();p.add_argument('tape',type=Path);p.add_argument('output',type=Path);p.add_argument('--offset',type=int,default=5015135);p.add_argument('--quotes',type=int,default=24000);a=p.parse_args()
if a.output.exists():raise RuntimeError('fresh synthetic output required')
D=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
q=np.memmap(a.tape,mode='r',dtype=D)[a.offset:a.offset+a.quotes].copy()
assert len(q)==a.quotes and len(q)>1
q['t']=q['t'][0]+10*np.arange(len(q),dtype='i8');q.tofile(a.output)
