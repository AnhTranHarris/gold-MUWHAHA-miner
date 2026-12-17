"""Recover full execution arrays losslessly without model or quote dependencies."""
import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
META=['fill_ordinal','correct_side','original_side','fill_ms','common','oracle_covered']
def restore_month(month):
    with np.load(ROOT/'compact_receipts'/f'month{month:02}.npz',allow_pickle=False) as z:
        data={k:z[k] for k in META}; f=data['fill_ordinal'].astype('i8');t=data['fill_ms'];base=z['base_timer_0']; aliases=json.loads(str(z['aliases_json'])); keys=json.loads(str(z['keys_json']))
        for k in keys:
            canonical=aliases.get(k,k); a=(base if canonical=='timer_0' else base+z['delta_'+canonical]).astype('i8')
            for c,origin in [(1,f),(2,f),(3,t),(4,t)]: a[:,c]=np.where(a[:,c]>=0,a[:,c]+origin,-1)
            a[:,12]+=f;data[k]=a
        return data
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('months',type=int,nargs='+',choices=range(1,10));p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    for m in a.months: np.savez_compressed(a.out/f'execution_{m:02}.npz',**restore_month(m))
