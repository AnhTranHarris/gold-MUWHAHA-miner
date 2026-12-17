"""Frozen historical entry interface; no future outcome fields. Requires NumPy only."""
import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
CONFIGS=json.loads((ROOT/'configurations.json').read_text())
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def load_entries(month:int,config:str='R99 broad'):
    if not 1<=month<=9: raise ValueError('month 1..9 only')
    j=next(c['index'] for c in CONFIGS if c['name']==config)
    with np.load(ROOT/'entries'/f'month{month:02}.npz',allow_pickle=False) as z:
        f=z['fill_ordinal'];n=len(f);b=np.unpackbits(z['buy'][j],count=n);s=np.unpackbits(z['sell'][j],count=n)
        if np.any(b&s): raise ValueError('conflicting side')
        ix=np.flatnonzero(b|s);dtype=[('fill_ordinal','<i4'),('decision_ordinal','<i4'),('origin_decision_ordinal','<i4'),('stage','u1'),('side','i1'),('decision_ms','<i8'),('fill_ms','<i8'),('decision_bid_cents','<i4'),('decision_ask_cents','<i4'),('fill_bid_cents','<i4'),('fill_ask_cents','<i4')];r=np.empty(len(ix),dtype)
        for k in ('fill_ordinal','decision_ms','fill_ms','decision_bid_cents','decision_ask_cents','fill_bid_cents','fill_ask_cents'):r[k]=z[k][ix]
        r['decision_ordinal']=r['fill_ordinal']-1;r['origin_decision_ordinal']=r['decision_ordinal'];r['stage']=0;r['side']=s[ix]
        if f'origin_{j}_index' in z:
            k=np.searchsorted(ix,z[f'origin_{j}_index']);assert np.array_equal(ix[k],z[f'origin_{j}_index']);r['origin_decision_ordinal'][k]=z[f'origin_{j}_decision'];r['stage'][k]=z[f'origin_{j}_stage']
    return r
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('month',type=int);p.add_argument('--config',default='R99 broad');a=p.parse_args();r=load_entries(a.month,a.config);print(a.config,a.month,len(r),r.dtype.names);print(r[:3])
