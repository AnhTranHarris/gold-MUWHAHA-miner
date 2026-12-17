"""Full original LN31 historical sufficient statistics; no new prior fitting."""
from pathlib import Path
import hashlib,json,sys,zipfile
import numpy as np,pandas as pd
from ln26_29_connection import W,D,js
from ln31_renewal_cycle_connection import original_update_interfaces

def prepare(archives):
    d=D('LN31'); prior=js(d/'renewal_prior.json'); cp=js(d/'cycle_decoder_selected.json'); pins=js(d/'source_pins.json')
    B=np.array(prior['bins'],'i8'); C=np.array(cp['bins'],'i8'); n=np.zeros(len(B)-1); exposure=n.copy(); same=n.copy(); cn=np.zeros(len(C)-1); cs=cn.copy(); rows=[]
    zips=sorted(Path(archives).glob('R9_*OUTCOME*20261122.zip'));assert len(zips)==2
    for z in zips:assert hashlib.file_digest(z.open('rb'),'sha256').hexdigest()==pins[z.name]
    for m in range(1,10):
        z=next(p for p in zips if ('JAN' in p.name)==(m==1))
        with zipfile.ZipFile(z) as zz:
            name=next(n for n in zz.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'2026-{m:02}/' in n));a=pd.read_csv(zz.open(name),usecols=['original_row','entry_quote_ordinal','entry_time_msc','exit_time_msc','side']).sort_values(['entry_time_msc','entry_quote_ordinal','original_row'])
        a['side']=a.side.map({'BUY':1,'SELL':-1});a=a[['original_row','entry_quote_ordinal','entry_time_msc','exit_time_msc','side']].to_numpy('i8');assert np.all(np.diff(a[:,2])>=0)
        g=np.diff(a[:,2]);s=a[1:,4]==a[:-1,4];rows.append({'month':m,'reference_rows':len(a),'transition_rows':len(g)})
        for k,(l,r) in enumerate(zip(B[:-1],B[1:])):
            exposure[k]+=np.clip(g-l,0,r-l).sum()/1000.;hit=(g>=l)&(g<r);n[k]+=hit.sum();same[k]+=(hit&s).sum()
        for k,(l,r) in enumerate(zip(C[:-1],C[1:])):
            hit=(g>=l)&(g<r);cn[k]+=hit.sum();cs[k]+=(hit&s).sum()
    archived=pd.read_csv(d/'cycle_gap.csv').groupby('bin')[['n','same']].sum()
    assert np.array_equal(n,prior['count']) and np.allclose(exposure,prior['exposure_seconds'],rtol=0,atol=1e-8)
    assert np.array_equal(cn,archived.n) and np.array_equal(cs,archived.same) and np.array_equal(same,cs[:len(same)])
    args=original_update_interfaces(n,exposure,same,cn,cs)
    return dict(months=rows,reference_rows=sum(r['reference_rows'] for r in rows),within_month_transitions=sum(r['transition_rows'] for r in rows),renewal_inputs=dict(bins=B.tolist(),event_count=n.tolist(),exposure_seconds=exposure.tolist(),same_count=same.tolist()),cycle_inputs=dict(bins=C.tolist(),event_count=cn.tolist(),same_count=cs.tolist()),original_sufficient_statistics_match=True,original_update_callables_bound=sorted(args),fit_called=False,original_source_hashes={z.name:pins[z.name] for z in zips})
if __name__=='__main__':
    r=prepare(sys.argv[1]);(W/'ln31_reference_prior_inputs_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
