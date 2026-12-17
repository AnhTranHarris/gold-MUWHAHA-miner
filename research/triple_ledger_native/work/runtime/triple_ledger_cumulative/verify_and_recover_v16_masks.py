"""Restore the nine original proposal memberships without int8 shift overflow.
The legacy historical inference domain is preserved separately, never passed off
as the correct native provenance mask. No model fitting or live decisions.
"""
from pathlib import Path
import argparse, hashlib, io, json, zipfile
import numpy as np
import pandas as pd

def sha(p):
    with Path(p).open('rb') as fh: return hashlib.file_digest(fh, 'sha256').hexdigest()

def run(parent, archives, dest):
    parent, archives, dest = map(Path, (parent, archives, dest))
    pins = {Path(n).name:h for h,n in (l.split(maxsplit=1) for l in (parent/'original_v16/ARCHIVES.sha256').read_text().splitlines())}
    for name,h in pins.items():
        assert sha(archives/name)==h, name
    base=[]
    with zipfile.ZipFile(archives/'AOVL30_v11_trajectory_opportunity_research.zip') as v11, zipfile.ZipFile(archives/'AOVL30_v12_independent_buy_sell_research.zip') as v12:
        for mode,name in enumerate(('R55_balanced','R51_broad')):
            a=np.load(io.BytesIO(v11.read(f'AOVL30_v11/{name}_actual.npz')))['rows'].copy()
            z=np.load(io.BytesIO(v12.read(f'AOVL30_v12/actual_delta_{mode}.npz')))['rows']
            for m in range(1,10):
                k=np.flatnonzero(a['month']==m); d=z[z['month']==m]
                i=k[np.searchsorted(a['entry_ordinal'][k],d['entry_ordinal'])]
                assert np.array_equal(a['entry_ordinal'][i],d['entry_ordinal']) and np.array_equal(a['side'][i],d['old_side'])
                for col in ['side','valid','exit_ordinal','exit_ms','net_cents']: a[col][i]=d[col]
            assert len(a)==[398167,604152][mode]; base.append(a)
    with zipfile.ZipFile(archives/'AOVL30_v4_cooperative_entry_whatif.zip') as z:
        with z.open('may_selected_trade_entries.csv.gz') as f:
            v4=pd.read_csv(f,compression='gzip',usecols=['month','fill_ordinal_zero_based','side'])
    with zipfile.ZipFile(archives/'AOVL30_v13_independent_transition_research.zip') as z:
        new=[np.load(io.BytesIO(z.read(f'AOVL30_v13/new_actual_{i}.npz')))['rows'] for i in (0,1)]
    legacy=np.load(parent/'v16_archive_union_all_months.npz'); result={}; rows=[]
    ref=pd.read_csv(parent/'original_v16/population.csv').set_index('month')
    for m in range(1,10):
        streams=[]
        for a in base:
            b=a[a['month']==m]; streams.append((b['entry_ordinal'],b['side']))
        b=v4[v4.month==m]; streams.append((b.fill_ordinal_zero_based.to_numpy('i4'),(b.side=='SELL').to_numpy('i1')))
        for a in new:
            b=a[a['month']==m]; streams.append((b['entry_ordinal'],b['side']))
        for v in (14,15):
            name=next(n for n in pins if n.startswith(f'AOVL30_v{v}_'))
            with zipfile.ZipFile(archives/name) as z:
                for i in (0,1):
                    a=np.load(io.BytesIO(z.read(f'AOVL30_v{v}/ledger_delta_{i}_{m}.npz')))
                    streams.append((a['entry'],a['direction']))
        f=np.concatenate([a[0] for a in streams]);s=np.concatenate([a[1] for a in streams]);src=np.concatenate([np.full(len(a[0]),k,'i4') for k,a in enumerate(streams)])
        assert np.all((s>=0)&(s<=1)); uf,i=np.unique(f,return_inverse=True)
        mask=np.zeros((len(uf),2),'i4');np.bitwise_or.at(mask,(i,s),np.left_shift(np.int32(1),src))
        # The original historical prep used int8 source codes. Reproduce its
        # exact legacy representation ONLY for provenance and frozen-domain comparison.
        old=np.zeros_like(mask);np.bitwise_or.at(old,(i,s),np.left_shift(np.int8(1),src.astype('i1')).astype('i4'))
        assert np.array_equal(uf,legacy[f'f{m}']) and np.array_equal(old,legacy[f'mask{m}'])
        p=np.full((len(uf),2),-1,'i1')
        for k in (0,1):
            j=src==k;p[i[j],k]=s[j]
            z=np.load(parent/f'original_v16/decisions_{k}_{m}.npz'); assert np.array_equal(uf,z['f'])
            orig=np.where(np.unpackbits(z['parent_chosen'])[:len(uf)],np.unpackbits(z['parent_sell'])[:len(uf)],-1).astype('i1');assert np.array_equal(p[:,k],orig)
        assert np.array_equal(p,legacy[f'p{m}']); assert ((mask>=0)&(mask<=511)).all() and ((mask[:,0]|mask[:,1])!=0).all()
        for k,(sf,ss) in enumerate(streams):
            expected=np.zeros_like(mask,dtype=bool);expected[np.searchsorted(uf,sf),ss]=True
            assert np.array_equal((mask&(1<<k))!=0,expected),(m,k)
        assert len(f)==ref.loc[m,'offers'] and len(uf)==ref.loc[m,'unique']
        assert int(np.unpackbits(mask.astype('<u2').view('u1')).sum())==sum(len(np.unique(np.stack(a,axis=1),axis=0)) for a in streams)
        result.update({f'f{m}':uf,f'mask{m}':mask,f'p{m}':p})
        rows.append(dict(month=m,offers=len(f),unique=len(uf),source_counts=[len(a[0]) for a in streams],legacy_negative_cells=int((old<0).sum()),legacy_empty_union_rows=int(((old[:,0]|old[:,1])==0).sum()),affected_rows=int(np.any(old!=mask,axis=1).sum()),source_7_memberships=int(np.count_nonzero(mask&128)),source_8_memberships=int(np.count_nonzero(mask&256)),corrected_invalid_cells=0,corrected_empty_union_rows=0));print(rows[-1],flush=True)
    np.savez_compressed(dest/'v16_archive_union_corrected_masks.npz',**result)
    receipt=dict(status='PASS_NINE_SOURCE_PROVENANCE_RECONSTRUCTION',source_archive_sha256=pins,legacy_archive_sha256=sha(parent/'v16_archive_union_all_months.npz'),corrected_archive_sha256=sha(dest/'v16_archive_union_corrected_masks.npz'),months=rows,totals={k:sum(r[k] for r in rows) for k in ('offers','unique','legacy_negative_cells','legacy_empty_union_rows','affected_rows','source_7_memberships','source_8_memberships')},legacy_archived_mask_exact=True,corrected_frozen_model_parity_qualified=False,fit_called=False,authority_changed=False)
    (dest/'v16_mask_recovery_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n'); print(receipt['totals'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent');p.add_argument('archives');p.add_argument('destination');a=p.parse_args();run(a.parent,a.archives,a.destination)
