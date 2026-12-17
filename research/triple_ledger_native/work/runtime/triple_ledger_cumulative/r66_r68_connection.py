"""Qualified original V12 historical priors, only for authenticated 2026 research tape.
No fitting or changes to protected execution authority. This is an opt-in native
callback implementation; the predecessor's default runtime remains intact.
"""
import hashlib,json
from pathlib import Path
from types import MappingProxyType
import numpy as np
from v12_source import OriginalV12,ROOT
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
RECEIPT_SHA='2a78fc5404e7e3cf00cb1157b38d56a2f0b4a825719b81af021ae256fc4df2fb'
def digest(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def threshold(x):
 if x is None:return float('inf')
 x=float(x)
 if not np.isfinite(x):raise ValueError('invalid restored threshold')
 return x
class HistoricalV12(OriginalV12):
 def __init__(self,quote_file,month,root=ROOT):
  root=Path(root);self.month=int(month)
  if not 1<=self.month<=9:raise ValueError('original V12 historical month only')
  receipt=root/'r66_r68_historical_calibration.json'
  if digest(receipt)!=RECEIPT_SHA:raise ValueError('unqualified historical V12 receipt')
  j=json.loads(receipt.read_text())
  if j['status']!='PASS_ORIGINAL_HISTORICAL_POLICY_PARITY' or j['fit_called'] or j['authority_changed'] or any(any(s['disagreements']) for r in j['months'] for s in r['schedules']):raise ValueError('unqualified V12 historical tables')
  months={r['month']:r for r in j['months']};r=months[self.month]
  if digest(quote_file)!=r['raw_sha256']:raise ValueError('V12 historical tape hash mismatch')
  self._q=np.memmap(quote_file,QT,'r')
  if len(self._q)!=r['quotes']:raise ValueError('V12 historical tape length mismatch')
  src=root/'original_v12';pins={p:h for h,p in (line.split(maxsplit=1) for line in (src/'SHA256SUMS').read_text().splitlines())}
  required={'research.py','path_research.py','cooperate.py'}
  for m in range(2,10):
   required.add(f'path_heads_{m}.npz')
   for mode in (0,1):
    required.update([f'heads_{mode}_{m}.npz',f'meta_{mode}_{m}.npz'])
    if m>=3:required.update([f'cal_{mode}_{m}.npz',f'path_cal_{mode}_{m}.npz'])
  for p in required:
   if digest(src/p)!=pins[p]:raise ValueError('V12 original source/head hash mismatch: '+p)
  super().__init__(src);self._tables={};self._active=None
  for z in j['tables']:
   m,mode=z['month'],z['mode']
   if m!=self.month:continue
   if mode not in (0,1) or (m,mode) in self._tables:raise ValueError('invalid V12 schedule')
   end=z['prior_end_ms']
   if m>=2 and (end!=months[m-1]['candidate_last_decision_ms'] or end>=int(self._q['t'][0])):raise ValueError('V12 prior chronology')
   peer=hier=meta=None
   if m>=3:
    peer={(int(g),int(s)):(int(h),threshold(t)) for g,s,h,t,*_ in z['peer']}
    ag={(int(g),int(s)):threshold(t) for g,s,t,*_ in z['agreement']}
    keys={(g,s) for g in range(4) for s in (0,1)}
    if set(peer)!=keys or set(ag)!=keys or any(not -1<=h<=4 for h,t in peer.values()):raise ValueError('incomplete historical peer/agreement')
    peer=MappingProxyType(peer);a=np.array([[ag[g,s] for s in (0,1)] for g in range(4)],'f8');meta=np.frombuffer(a.tobytes(),'f8').reshape(4,2)
   if m>=2:
    c=np.asarray(z['hierarchy']['cuts'],'f8');a={tuple(map(int,r[:4])):int(r[4]) for r in z['hierarchy']['experts']}
    if c.shape!=(2,) or not np.isfinite(c).all() or c[0]>c[1] or any(not (0<=g<4 and s in (0,1) and 0<=ss<4 and 0<=v<3 and 0<=h<10) for (g,s,ss,v),h in a.items()):raise ValueError('invalid historical hierarchy')
    hier=(np.frombuffer(c.tobytes(),'f8'),MappingProxyType(a))
   self._tables[m,mode]=(end,peer,hier,meta)
  if len(self._tables)!=2:raise ValueError('missing original schedules')
  self._tables=MappingProxyType(self._tables);self.prior_reads={'peer':0,'hierarchy':0,'agreement':0}
 def _get(self,m,mode,slot,kind):
  if self._active is None or m!=self.month or mode not in (0,1):raise ValueError('prior outside authenticated received decision')
  end,*_=self._tables[m,mode]
  if end is not None and end>=self._active:raise ValueError('premature historical prior')
  a=self._tables[m,mode][slot]
  if a is not None:self.prior_reads[kind]+=1
  return a
 def peer_table(self,m,mode):return self._get(m,mode,1,'peer')
 def hierarchy_table(self,m,mode):return self._get(m,mode,2,'hierarchy')
 def agreement_table(self,m,mode):return self._get(m,mode,3,'agreement')
 def policy(self,m,g,dt,t,d,fill,x,p):
  if m!=self.month or not (0<=d<fill<len(self._q)) or fill!=d+1 or int(self._q['t'][d])!=dt or int(self._q['t'][fill])!=t:raise ValueError('V12 historical quote ordinal/time mismatch')
  if np.datetime64(int(dt),'ms').astype('datetime64[M]')!=np.datetime64(f'2026-{m:02d}','M'):raise ValueError('V12 historical year/month mismatch')
  self._active=dt
  try:return super().policy(m,g,dt,t,d,fill,x,p)
  finally:self._active=None
 def verify_prefix(self,q):
  if q.dtype!=QT or len(q)>len(self._q) or not np.array_equal(q,self._q[:len(q)]):raise ValueError('native V12 received tape is not authenticated prefix')
