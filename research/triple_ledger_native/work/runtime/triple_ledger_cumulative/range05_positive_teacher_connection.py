"""Original independent positive-reference teacher; no fit or order authority."""
import hashlib,inspect,json,pathlib,zipfile
import numpy as np,pandas as pd
from v9_source import load
from range05_source import Source,ROOT,QT,R
from v12_book_inputs import ro
ARCHIVES=ROOT.parent/'TL_V16_MASK_REPAIR_WORK'/'archives';RAW=ROOT.parent/'tl_range05_scratch'/'raw';ORIG=ROOT/'original_range05/HFT_RANGE01/run.py'
PINS=json.loads((ROOT/'original_ln/original/LN15_LN16/source_pins.json').read_text());SIDES=tuple((b,s) for b in range(3) for s in range(2))
AI=np.array([0,2,4,6,7,8,9,10,12,14,16,17,18,19,20]);TARGET=np.array([0,25,50,75,100,150,200,300,500,700,1000,25,50,75,100,150,200,300,500,700,1000])[AI]+np.where(AI>=11,15,0)
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class PositiveTeacher:
 def __init__(self,archives=ARCHIVES,raw=RAW):
  self.archives=pathlib.Path(archives);self.raw=pathlib.Path(raw);self.source=Source();self._rows={}
  self._validated_archives=False
  self.rawpins={pathlib.Path(n).name:h for h,n in [x.split() for x in (ROOT/'original_v20/RAW_QUOTES.sha256').read_text().splitlines()]}
  self.original=load(ORIG,{'source'},dict(B=self.archives,zipfile=zipfile,pd=pd))['source'];self.split=load(ROOT/'original_range05/HFT_RANGE03/models.py',{'split'})['split'];self.solve=load(ROOT/'original_range05/HFT_RANGE03/models.py',{'solve'})['solve']
 def _validate_archives(self):
  if self._validated_archives:return
  for prefix in ('R9_JAN_COINEXX_HYPOTHETICAL','R9_FEB_SEP_COINEXX_244372'):
   path=next(self.archives.glob(prefix+'*.zip'),None)
   if path is None:raise FileNotFoundError(f'Original RANGE05 positive teacher archive: {prefix}')
   if digest(path)!=PINS[path.name]:raise ValueError('original oracle hash mismatch')
  self._validated_archives=True
 def population(self,m):
  self._validate_archives()
  if m not in range(1,10):raise ValueError('month')
  if m not in self._rows:
   path=self.raw/f'month{m:02}.bin'
   if digest(path)!=self.rawpins[path.name]:raise ValueError('source quote pin mismatch')
   q=np.memmap(path,QT,'r');gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];f,s,e,v=self.original(m,q,gap);k=(v>0)&(f>0);f,s,e,v=map(ro,(f[k],s[k],e[k],v[k]));st=ro(q['t'][f-1]);ready=ro(np.maximum(np.searchsorted(q['t'],st+32000,'right'),e));assert np.all(e>f) and np.all(v>0)
   self._rows[m]=dict(f=f,ss=s,exit=e,sv=v,st=st,ready=ready,month=m)
  return self._rows[m]
 def history(self,m,cutoff):
  q=np.memmap(self.raw/f'month{m:02}.bin',QT,'r');a=self.population(m)
  if not 0<cutoff<len(q):raise ValueError('quote frontier')
  with np.load(R/'menu'/f'decisions_{m}.npz') as z:f=z['f']
  ts=q['t'][f-1];_,ca=self.split(dict(ts=ts,time=q['t'][f]));cal=int(ts[ca].min());ix=np.flatnonzero((a['ready']<cutoff)&(a['st']+32000<cal))
  if not len(ix):return dict(month=m,indices=ro(ix),rows=0,calibration_start_ms=cal)
  ids=a['f'][ix];order=np.argsort(ids,kind='stable');rev=np.argsort(order);d=ids[order]-1;received=int(d.max())+1;ref=f[f<received];g=self.source.geometry(q[:received],d,np.full(len(d),2,'i4'),a['ss'][ix][order],ref,m)
  return dict(sz=ro(g['z'][rev]),sfast=ro(g['fast'][rev]),slead=ro(g['lead'][rev]),spath=ro(g['path'][rev]),sco=ro(g['co'][rev]),ss=a['ss'][ix],sv=a['sv'][ix],st=a['st'][ix],f=ids,ready=a['ready'][ix],indices=ix,month=m,rows=len(ix),calibration_start_ms=cal,complete_history=(cutoff==len(q)-1))
 def bind(self,recipient,kind,histories,target_month,*,diagnostic=False):
  if recipient not in SIDES or kind not in ('current','phase','bilateral'):raise ValueError('recipient/kind')
  if not histories or any(h['month']>=target_month for h in histories):raise ValueError('prior month only')
  months=[h['month'] for h in histories]
  if months!=list(range(max(1,target_month-3),target_month)):raise ValueError('original rolling history required')
  if any(not h['rows'] for h in histories):raise ValueError('unavailable positive source')
  if not diagnostic and any(not h['complete_history'] for h in histories):raise ValueError('prefix is diagnostic only')
  s=recipient[1];x=np.concatenate([self.source.r['feat'](h,s,kind,True) for h in histories]);y=np.concatenate([np.column_stack([h['ss']==s,(h['ss'][:,None]==s)&(h['sv'][:,None]>=TARGET[None,:])]) for h in histories]).astype('f4')
  if not np.isfinite(x).all():raise ValueError('invalid original features')
  return dict(recipient=recipient,kind=kind,source_domain='independent_positive_reference',source_months=months,fit_arguments=inspect.signature(self.solve).bind(ro(x),ro(y),.06),frozen_authority=False)
