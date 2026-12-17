"""Original trajectory fitting-input contracts, without fit, update or normal equation mutation."""
import ast,hashlib,json
import numpy as np
from pathlib import Path
from v11_source import OriginalV11
W=Path(__file__).resolve().parent;v=OriginalV11(W/'original_v11');f=np.load(W/'v11_fixture_capture.npz');a=f['r'];p=f['parent'];geo=f['geo'];z=v.r['basis'](geo);tr=v.r['traj'](geo);g=geo[:,320:];jobs=[]
for mode in range(2):
 parent=p[:,5*mode+4].astype('i1');rng=np.random.default_rng(11000+mode);elig=(a['valid']>0)&(a['t']+32000<a['dt'][-1]);i=np.flatnonzero(elig);i=np.sort(rng.choice(i,min(14000,len(i)),False));j=np.flatnonzero(elig&(parent>=0));j=np.sort(rng.choice(j,min(12000,len(j)),False));y=a['y'];t=v.r['targets'](y[i]);assert t.shape==(len(i),6) and np.isfinite(t).all();good=(y[j].max(1)>0)&(y[j,0]!=y[j,1]);sel=parent[j];# original selected-action and unique-positive virtual target expressions, no fitting
 actual=[]
 for s in (0,1):
  k=sel==s;u=y[j][k,s];actual.append(np.column_stack([u>0,np.arcsinh(u/100.),u>20]))
 best=y[j][good].argmax(1);virtual=np.column_stack([best==0,best==1]);assert np.all(elig[i]) and np.all(elig[j]);assert len(actual[0])+len(actual[1])==len(j);assert tr.shape[1]==136 and z.shape[1]==371 and g.shape[1]==50
 # Original exemplar sample caps and source populations; no bank fitting.
 ni=rng.choice(len(i),min(96,len(i)),False);aj=rng.choice(len(j),min(128,len(j)),False)
 jobs.append(dict(schedule=mode,native_rows=len(i),native_target_coordinates=t.size,actual_selected_rows=len(j),actual_side_rows=[len(a) for a in actual],unique_positive_virtual_rows=len(virtual),exemplar_native_rows=len(ni),exemplar_selected_rows=len(aj),native_target_sha256=hashlib.sha256(t.tobytes()).hexdigest(),fit_called=False))
receipt=dict(status='V11_TRAJECTORY_INPUT_CONTRACT_PASS',jobs=jobs,scope='Original independent native probes and modeled R40 selections. Meta disagreement historical fitting is not executed; original source and archived meta heads preserved.');(W/'v11_fit_contract_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
