"""Focused native connection witness. No model fit; not whole-system qualification."""
import json, tempfile, hashlib
from pathlib import Path
import numpy as np
from h06r_cycles123_connection import Cycle123Receiver,freeze,W
from h00_h01_lifecycle_connection import LifecycleReceiver,G,H0,H1,NA,sha,load_bank,selective_original
raw=W.parent/'tl_range05_scratch/raw/month02.bin'
pins={Path(parts[-1]).name:parts[0] for line in (W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/audit/RAW_QUOTES.sha256').read_text().splitlines() if (parts:=line.split()) and len(parts[0])==64}
assert sha(raw)==pins[raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');r=LifecycleReceiver(front);result=r.connect()
checks=0
for p in r.packets.values():
    m=p['meta'];f=m['fill'];s=m['side'];b=m['book'];end=p['end'];x,req,fill,mark,meta=p['data'];known=p['known'];ix=fill[known]
    assert np.all(req[req>=0]<=end) and np.all(ix<=end)
    cash=q['b'][f]-q['a'][ix]-2 if s else q['b'][ix]-q['a'][f]-2
    np.testing.assert_array_equal(p['signed'][known],cash);np.testing.assert_array_equal(p['objective'][known],-cash if b==2 else cash);checks+=len(ix)
    if b==0:
        assert np.all(p['h00'][16:]==NA) and np.all(p['transition'][:33]==NA)
    for v in p['reference_policies'].values():
        if v[1]>=0:assert v[1]<=end
    for k,v in r.fit_bindings.items():assert not v['fit_called']
# Reopen the actual typed histories, then bind original fitting and selective
# signatures without ever invoking fit_policy or learn.
path=W/'h00_h01_native_witness.npz';published=r.publish(path);rr=LifecycleReceiver.from_history(path,q,published['history_sha256']);assert rr.lanes==r.lanes
bound=0;source_role=0
for key,v in rr.fit_bindings.items():
    for k,fn in v['staged'].items():
        if k in ('source','transfer'):
            # Only bind an explicit source-role population if its teacher exists.
            # Different objective orientations are not silently mixed by driver.
            teacher=v['native_teacher']
            if teacher is None:continue
            args=fn('/tmp/h01_deferred_only',source_data=teacher);source_role+=1
        else:args=fn('/tmp/h01_deferred_only')
        assert args.arguments['kind']==k;bound+=1
    fn,args=v['selective'](front.month+1,'/tmp/h01_deferred_only');assert args.arguments['m']==front.month+1;bound+=1
    for j in rr.lanes[key]['paths']:np.testing.assert_array_equal(rr.packets[j]['objective'],r.packets[j]['objective'])
# Original frozen research parity on original February R99 rows, not native
# autonomous trading. All original 22 + 15 configurations are evaluated.
a=freeze.load_entries(2,'R99 broad')[:128];f=a['fill_ordinal'];s=a['side'];d=G['scan'](q,f,s);x,req,fill,mark,meta=d
choices={'timer28':np.full(len(f),9,'i1'),'timer16':np.full(len(f),6,'i1'),'timer5':np.full(len(f),3,'i1')}
models,sm,cal=load_bank(2)
for k,v in models.items():choices[k]=G['choose'](x,req,s,v,k)
policychecks=0
with np.load(H1/'decisions_02.npz',allow_pickle=False) as z:
    for name,actions in choices.items():
        for cap in ([0,2,5] if name in ('timer28','bellman','risk','tree','transfer','hazard') else [0]):
            k=name+(f'_guard{cap}' if cap else '');request,exit_,*_=G['execute'](q,f,s,req,meta,actions,cap)
            np.testing.assert_array_equal(np.where(request>=0,request-f,-1),z['R99_broad_'+k+'_request'][:len(f)]);np.testing.assert_array_equal(np.where(exit_>=0,exit_-f,-1),z['R99_broad_'+k+'_exit'][:len(f)]);policychecks+=2*len(f)
sel,_=selective_original(x,req,s,sm,cal)
with np.load(H1/'selective_decisions_02.npz',allow_pickle=False) as z:
    for name,actions in sel.items():
        for cap in ([0,2] if name.endswith('joint') else [0]):
            k=name+(f'_guard{cap}' if cap else '');request,exit_,*_=G['execute'](q,f,s,req,meta,actions,cap)
            np.testing.assert_array_equal(np.where(request>=0,request-f,-1),z[k+'_request'][:len(f)]);np.testing.assert_array_equal(np.where(exit_>=0,exit_-f,-1),z[k+'_exit'][:len(f)]);policychecks+=2*len(f)
# Original H00/H01 archive member checks and exact source population handoff.
source_members=0
for directory in (H0,H1):
    for line in (directory/'SHA256SUMS').read_text().splitlines():
        h,n=line.split(maxsplit=1);assert sha(directory/n)==h,n;source_members+=1
# Historical input contracts are not refits. Verify original anchored sampling
# on preceding January for both original source roles.
historical=r.historical_sources;ref=historical['train_data'](1,0);teacher=historical['train_data'](1,1)
assert len(ref[0]) and len(teacher[0]);assert np.all(ref[4]==0) and np.all(teacher[4]==1)
result.update(published,source_members_verified=source_members,signed_cash_checks=checks,original_frozen_policy_coordinate_checks=policychecks,bound_native_fit_signatures=bound,explicit_source_role_signature_checks=source_role,historical_january_R99_rows=len(ref[0]),historical_january_source_rows=len(teacher[0]),raw_sha256=pins[raw.name],quote_frontier=front.cutoff,month=front.month,ordinary_cumulative_replayed=False,training_authorized=False,protected_engine_changed=False)
assert result['recipient_origins']==54 and result['recipient_lanes']==30
(W/'h00_h01_lifecycle_connection_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
