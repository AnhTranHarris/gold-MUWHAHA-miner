"""Generate the same oracle over a frozen executed quote-replay population.
This adapter is for quote-exact simulated fills, not live broker fill prices.
"""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from aovl30 import QT,H,FEE,loadq,paired,ledger

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--quotes',type=Path,required=True);p.add_argument('--replays',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    pins=json.loads(Path(__file__).with_name('quote_pins.json').read_text());a.out.mkdir(parents=True,exist_ok=False)
    for m in range(1,10):loadq(a.quotes/f'month{m:02}.bin',pins[str(m)])
    for m in range(1,10):
        # Input replays must carry original fill and exit quote ordinals in their respective month, not synthetic time matches.
        d=pd.read_csv(a.replays/f'replay_{m:02}.csv',usecols=['trade_id','side','fill_quote_ordinal','exit_quote_ordinal','net_cents'])
        if not d.side.isin(['BUY','SELL']).all() or not d.trade_id.is_unique:raise ValueError(f'invalid replay identities: month {m}')
        q=np.memmap(a.quotes/f'month{m:02}.bin',QT,'r');f=d.fill_quote_ordinal.to_numpy('i8');e=d.exit_quote_ordinal.to_numpy('i8')
        if np.any(f<0) or np.any(e<=f) or np.any(e>=len(q)):raise ValueError('invalid or cross-month replay ordinals')
        b=q['b'];ask=q['a'];t=q['t'];expected=np.where(d.side=='BUY',b[e]-ask[f],b[f]-ask[e])-FEE
        if not np.array_equal(expected,d.net_cents):raise ValueError('replay economics differ from pinned quote proxy; do not silently adjust actual fills')
        r=pd.DataFrame({'original_row':d.trade_id,'side':d.side,'aligned_net_cents':d.net_cents,'reference_hold_ms':t[e]-t[f],'entry_time_msc':t[f],'exit_time_msc':t[e]})
        al=np.column_stack([f,e,np.ones(len(d),dtype='i8'),np.ones(len(d),dtype='i8')])
        # Same horizon extension convention as source ledger; quote ordinals remain relative to fill month.
        if m<9:
            nxt=np.memmap(a.quotes/f'month{m+1:02}.bin',QT,'r')
            if nxt['t'][0]<t[-1]:raise ValueError('month chronology overlap')
            if nxt['t'][0]<=t[-1]+H:
                n=min(len(nxt),np.searchsorted(nxt['t'],t[-1]+H,'left')+1);q=np.concatenate((q,nxt[:n]));t,b,ask=q['t'],q['b'],q['a']
        v,meta=paired(t,b,ask,f);x=ledger(r,m,al,v,meta);x.insert(0,'comparison_population','frozen_quote_replay');x.to_csv(a.out/f'replay_oracle_{m:02}.csv.gz',index=False)
        print(m,len(x),flush=True)
if __name__=='__main__':main()
