"""Original 4O full-population frozen transfer. No fitting or new authority."""
import json,tempfile
from pathlib import Path
from types import SimpleNamespace, MappingProxyType
import numpy as np,pandas as pd
from h06r4n_source import HypothesisSource,N,MODES,ROLES,AGES,NA,LAT,CF,W,hh,H,ro,original_defs,DEP
from h06r4c_pretraining import sha,verify_oracle,freeze,immutable_npz
D=W/'original_h06r_cycle4o';N4=W/'original_h06r_cycle4n';C4=W/'original_h06r_cycle4c';RAW=W.parent/'tl_range05_scratch/raw';CHUNK=10000
class SourcePaths:
 def __truediv__(self,key):return {'H06R4N':N4,'H06R4C':C4}[key]
class FullHypothesisSource:
 def __init__(self,source):
  self.source=source;self.month=source.month;self.q=source.q;self.gap=source.gap;self.cache={}
  for name,pin in json.loads((D/f'complete_{self.month}.json').read_text()).items():assert sha(D/name)==pin
 def population(self,origin):
  if origin in self.cache:return self.cache[origin]
  if origin=='source':
   verify_oracle(self.month);f,s,e=hh.f4.ledger(self.month,self.q);valid=(e>f+1)&(self.q['t'][e]-self.q['t'][f]<=30000)&(self.gap[e]==self.gap[f]);ix=np.flatnonzero(valid);f,s,r=f[valid],s[valid],e[valid]-f[valid]-1
  elif origin in CF:
   f,s,_=self.source.schedule(origin);r=immutable_npz(C4/f'decisions_{self.month}.npz')[origin].astype('i4');ix=np.arange(len(f))
  else:raise ValueError('unknown 4O source population')
  self.cache[origin]=tuple(ro(np.asarray(v)) for v in (f,s,r,ix));return self.cache[origin]
 def requests(self,z,origin):
  r=z['r'];out={'reference':r}
  if origin=='source':return out
  for mode,co in self.source.bank.items():
   keys=[mode+'_'+role for role in ROLES];p=N['predict'](z,mode,co,self.source.teacher) if any(self.source.gates[k] is not None for k in keys) else None
   for key,role in zip(keys,ROLES):out[key]=N['decide'](z,p,self.source.gates[key],role) if self.source.gates[key] is not None else r.copy()
   a,b=[out[k] for k in keys];out[mode+'_combined']=np.where(a==r,b,np.where(b==r,a,np.minimum(a,b)))
  return out
 def blocks(self,origin,cutoff,side):
  if side not in (0,1) or not 0<cutoff<=len(self.q):raise ValueError('4O source frontier/side')
  f,s,r,ix=self.population(origin);q=self.q[:cutoff];gap=self.gap[:cutoff];ready=np.searchsorted(q['t'],self.q['t'][f]+32000,side='right');ids=np.flatnonzero((ready<cutoff)&(s==side))
  for lo in range(0,len(ids),CHUNK):
   j=ids[lo:lo+CHUNK];z,_=N['feature'](q,f[j],s[j],r[j]);req=self.requests(z,origin);grades={}
   if origin!='source':
    for k,rr in req.items():
     a=[H['grade'](q,gap,z['f'],z['s'],rr,l) for l in LAT];cash=np.column_stack([v[0] for v in a]);known=np.column_stack([v[1] for v in a]);ends=np.column_stack([v[2] for v in a]);assert np.all(ends[known]<cutoff)
     grades[k]=MappingProxyType(dict(cash=ro(np.where(known,cash,0)),known=ro(known),exit=ro(np.where(known,ends,-1))))
   yield dict(inputs=MappingProxyType({k:ro(v) for k,v in z.items()}),indices=ro(ix[j]),ready=ro(ready[j]),requests=MappingProxyType({k:ro(v) for k,v in req.items()}),grades=MappingProxyType(grades),atlas=tuple(N['atlas'](z,self.month,origin)),reference_only=True)
def verify_month(m):
 src=HypothesisSource(RAW/f'month{m:02}.bin',m);verify_oracle(m)
 h=SimpleNamespace(raw=lambda month:src.q if month==m else (_ for _ in ()).throw(ValueError('month mismatch')),load_entries=freeze.load_entries,sha=sha)
 n4=SimpleNamespace(**N)
 with tempfile.TemporaryDirectory(prefix='h06r4o_') as tmp:
  out=Path(tmp);fn=original_defs(D/'run.py',('main',),(),dict(np=np,pd=pd,json=json,D=out,B=SourcePaths(),h=h,hh=hh,n4=n4,CF=list(CF),LAT=LAT,CHUNK=CHUNK))['main'];fn(m)
  for name in ('atlas','score','qa'):
   f=f'{name}_{m}.csv';pd.testing.assert_frame_equal(pd.read_csv(out/f),pd.read_csv(D/f),check_dtype=False)
  f=f'changed_decisions_{m}.npz';a=immutable_npz(out/f);b=immutable_npz(D/f);assert set(a)==set(b)
  for k in a:np.testing.assert_array_equal(a[k],b[k])
  qa=pd.read_csv(out/f'qa_{m}.csv');return dict(month=m,source_paths=int(qa.iloc[0].paths),source_rows=int(qa.ledger_rows.sum()),schedule_paths=int(qa.iloc[1:].paths.sum()),events=int(qa.events.sum()),covered=int(qa.complete.sum()),sample_parity=int(qa.sample_parity.sum()),atlas_rows=len(pd.read_csv(out/f'atlas_{m}.csv')),score_rows=len(pd.read_csv(out/f'score_{m}.csv')),changed_arrays=len(a),changed_array_coordinates=sum(v.size for v in a.values()),fit_called=False)
