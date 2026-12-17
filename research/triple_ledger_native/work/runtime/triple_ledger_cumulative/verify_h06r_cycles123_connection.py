"""One bounded connection witness on preserved ordinary native paths; no replay
of unchanged predecessors, no fitting, no execution authority changes."""
import argparse, json
from collections import Counter
from pathlib import Path
import numpy as np
from h06r_cycles123_connection import *

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--witness',type=Path,default=W/'h06r4klm_native_witness');a=p.parse_args()
 pins={Path(n).name:h for h,n in (line.split() for line in (W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/audit/RAW_QUOTES.sha256').read_text().splitlines())};assert sha(a.raw)==pins[a.raw.name]
 q=np.memmap(a.raw,dtype=freeze.Q,mode='r');r=Cycle123Receiver.from_saved(q,a.witness);cut=r.cutoff;month=r.month;src=SourceCycles(q,month);source_checks={};
 # Exercise original frozen source functions only for newly connected families.
 for c in CONFIGS:
  f,s,rr=src.schedule(c);ix=np.flatnonzero((f>0)&(f<cut)&(np.searchsorted(q['t'],q['t'][f]+30000,side='right')<cut));assert len(ix)>0
  f,s,rr=f[ix],s[ix],rr[ix];d=scan(q[:cut],f,s,rr);x=features(q[:cut],f,s);_,one=src.bank.cycle1(d,rr,c);_,two=src.bank.cycle2(d,rr,c);names,rs,_,three=src.bank.cycle3(q[:cut],f,s,x,one,two,c)
  counts={}
  for cycle,folder,requests,prefix in [(1,D,one,''),(2,E,two,''),(3,T,three,'router_')]:
   if cycle==1 and c==CONFIGS[3]:continue
   count=0
   with np.load(folder/f'decisions_{month}.npz',allow_pickle=False) as z:
    for k,v in requests.items():
     np.testing.assert_array_equal(v,z[c+'_'+prefix+k][ix]);count+=len(v)
   counts[f'cycle{cycle}_request_comparisons']=count
  source_checks[c]=dict(paths=len(ix),**counts)
 print('Source reference:',source_checks,flush=True)
 rep={}
 for cycle in (1,2,3):
  z=r.connect(cycle);assert z['recipient_origins']==54 and z['recipient_lanes']==30 and z['paths']>0
  frontier=int(q['t'][cut-1])+1;bindings=0;by_book=Counter()
  for k,h in r.lanes[cycle].items():
   by_book[h['teacher'][0]]+=int(h['data'][4].sum())
   for c in (CONFIGS if cycle==3 else CONFIGS[:1]):
    b=r.fit_arguments(cycle,k,frontier,c)
    if cycle<3:
     for v in b.values():assert isinstance(v.arguments['d' if cycle==2 else 'data'],tuple)
     bindings+=len(b)
    else:assert b.arguments['vs'].shape==b.arguments['ks'].shape;bindings+=1
   # At the first book maturity ordinal, strictly no later data may enter.
   first=min(h['ready']);v=r.fit_arguments(cycle,k,int(q['t'][first]),CONFIGS[0])
   if cycle<3:
    for a0 in v.values():assert len(a0.arguments['d' if cycle==2 else 'data'][0])==0
   else:assert len(v.arguments['f'])==0
  z.update(fit_argument_bindings=bindings,strict_teacher_rows_by_book=dict(by_book));rep[f'cycle{cycle}']=z;print(z,flush=True)
 # Distinct original physical/cash and mirrored destructive targets; Actual book
 # never receives the counterfactual full 30s virtual suffix after settlement.
 checked=0;actual_censored=0
 for p0 in r.packets.values():
  m=p0['meta'];obs=p0['observed'];t=p0['signed_teacher'];obj=p0['objective_teacher'];f=m['fill'];ex=m['exit'];b=m['book']
  if ex>f:assert np.all(f+obs[1][obs[1]>0]<=ex)
  if b==0:
   assert not t[4].any() or (ex>f and q['t'][ex]-q['t'][f]>=30000);actual_censored+=int(not t[4].any())
  if b!=2:continue
  np.testing.assert_array_equal(t[1],obj[1]);valid=t[2][:,:,0]!=NA;np.testing.assert_array_equal(t[2][:,:,0][valid],-obj[2][:,:,0][valid]);checked+=int(valid.sum())
  assert np.all(obj[1][:,16]==-1) # no virtual order marker
 rep.update(status='PASS_BOUNDED_H06R_CYCLES123_RECIPIENT_CONNECTION',source_checks=source_checks,raw_sha256=pins[a.raw.name],month=month,ordinary_witness_quote_frontier=cut,unique_native_paths=len(r.packets),loss_signed_cash_mirror_checks=checked,actual_strict_censored_paths=actual_censored,fit_called=False,authority_changed=False,ordinary_engine_replayed_this_cycle=False,parent_ordinary_execution_receipt='ordinary_h06r4klm_runtime_m2_30000_receipt.json')
 (W/'h06r_cycles123_connection_receipt.json').write_text(json.dumps(rep,indent=2)+'\n')
 print('PASS',flush=True)
if __name__=='__main__':main()
