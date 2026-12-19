"""Exact original scanner parity and fresh-process continuation with only suffix.
No original tape is opened in the child, only a temporary suffix fixture."""
import ctypes as C, csv, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
W=ROOT/'work/lifecycle_population/warm_lifecycle';R=ROOT/'work/runtime/triple_ledger_cumulative'
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);P=C.c_void_p;I=C.c_int;U=C.c_uint64
def ptr(x):return x.ctypes.data
def bind(lib,name,args,r=I):
 f=getattr(lib,name);f.argtypes=args;f.restype=r;return f
class ABI:
 def __init__(self,kind,old=False):
  self.kind=kind
  if kind=='r61':
   file=R/'h06r4t_incremental_trace.so' if old else W/'r61_scanner_state.so'
   new,free,step='h06r4t_stream_new','h06r4t_stream_free','h06r4t_stream_step'
   newargs=[];args=[P,P,I,P,P,P]
  else:
   file=R/'h06r4b_observed_grid.so' if old else W/'hazard_grid_state.so'
   new,free,step='make','destroy','observed_grid';newargs=[P,I];args=[P,I,C.c_int8,I,P,P,P]
  self.lib=C.CDLL(str(file));self.new=bind(self.lib,new,newargs,P);self.free=bind(self.lib,free,[P],None);self.step=bind(self.lib,step,args)
  if not old:
   pre='wu32_'+kind+'_';self.exp=bind(self.lib,pre+'export',[P,P,U],C.c_int64);self.imp=bind(self.lib,pre+'import',[P,U],P);self.stat=bind(self.lib,pre+'stats',[P,P])
   self.suffix=bind(self.lib,pre+'step_suffix',[P,P,I,I,P,P,P] if kind=='r61' else [P,P,I,I,C.c_int8,I,P,P,P])
 def make(self,q):
  h=self.new() if self.kind=='r61' else self.new(ptr(q),len(q));assert h;return h
 def stats(self,h):
  a=(C.c_int64*4)();assert self.stat(h,a);return list(a)
 def state(self,h):
  n=self.exp(h,None,0);assert n>0;b=C.create_string_buffer(n);assert self.exp(h,b,n)==n;return b.raw
 def load(self,data):
  h=self.imp(C.create_string_buffer(data,len(data)),len(data));assert h;return h
 def output(self,h,q,row,base=None):
  f,s,j=map(int,row)
  if self.kind=='r61':
   d=np.empty(160,'f4');x=np.empty(60,'f4');g=np.empty(1,'i4')
   ok=self.step(h,ptr(q),f,ptr(d),ptr(x),ptr(g)) if base is None else self.suffix(h,ptr(q),len(q),f,ptr(d),ptr(x),ptr(g))
   assert ok,('r61',row)
   return d.tobytes()+x.tobytes()+g.tobytes()
  x=np.zeros((64,40),'f4');o=np.full(64,-1,'i4');g=np.full(64,-1,'i1')
  ok=self.step(h,f,s,j,ptr(x),ptr(o),ptr(g)) if base is None else self.suffix(h,ptr(q),len(q),f,s,j,ptr(x),ptr(o),ptr(g))
  assert ok,('grid',row,base)
  assert np.count_nonzero(o==j-f)==1,('grid missing forced event',row)
  return x.tobytes()+o.tobytes()+g.tobytes()
def worker(kind,p):
 a=ABI(kind);h=a.load((p/'state').read_bytes());q=np.fromfile(p/'suffix',QT);rows=np.load(p/'events.npy');want=(p/'expected').read_bytes();start=a.stats(h)[0];n=start;got=bytearray()
 for row in rows:
  end=int(row[0]) if kind=='r61' else int(row[2])+1
  got.extend(a.output(h,q[n-start:end-start],row,n));n=end
 assert got==want,('independent suffix mismatch',kind)
 a.free(h);print(json.dumps(dict(kind=kind,child_pid=__import__('os').getpid(),suffix_rows=len(q),events=len(rows),old_prefix_file_supplied=False,exact=True)))
def cases(q,trades):
 f=[int(r['fill_ordinal']) for r in trades]
 # Required actual fills plus densely distributed independent probes.
 r61=sorted(set(f+list(range(1,len(q),71))+[len(q)-1]))
 rows=[]
 for i in sorted(set(f+list(range(0,len(q)-2,89)))):
  if i>=len(q)-1:continue
  end=min(len(q)-1,int(np.searchsorted(q['t'],q['t'][i]+30000,'right')-1))
  gap=np.flatnonzero(np.diff(q['t'][i:end+1])>2000)
  if len(gap):end=i+int(gap[0])
  if end<=i:continue
  for j in sorted(set((i+1,(i+end)//2,end))):
   if j<=i:continue
   for s in (0,1):rows.append((i,s,j))
 return [(i,0,i) for i in r61],sorted(set(rows),key=lambda v:(v[2],v[0],v[1]))
def run(kind,q,rows,checkpoint=None):
 old=ABI(kind,True);new=ABI(kind);h0=old.make(q);h1=new.make(q)
 split=len(rows)//2;got=bytearray();state=None;peak=0;coords=0
 if checkpoint:
  state=checkpoint.read_bytes();hr=new.load(state);start=new.stats(hr)[0];new.free(hr)
  split=next(i for i,r in enumerate(rows) if (r[0] if kind=='r61' else r[2]+1)>start)
 for i,row in enumerate(rows):
  if i==split and not checkpoint:state=new.state(h1);start=new.stats(h1)[0]
  want=old.output(h0,q,row);have=new.output(h1,q,row);assert have==want,(kind,row,'bit mismatch')
  if i>=split:got.extend(want)
  coords+=len(want);peak=max(peak,new.stats(h1)[2])
 assert state and got
 for bad in (state[:-1],state+b'\0',bytes([state[0]^1])+state[1:]):
  assert not new.imp(C.create_string_buffer(bad,len(bad)),len(bad))
 end=rows[-1][0] if kind=='r61' else rows[-1][2]+1
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);(p/'state').write_bytes(state);q[start:end].tofile(p/'suffix');np.save(p/'events.npy',np.array(rows[split:],'i4'));(p/'expected').write_bytes(got)
  child=json.loads(subprocess.check_output([sys.executable,__file__,'worker',kind,str(p)],text=True))
 st=new.stats(h1);new.free(h1);old.free(h0)
 return dict(kind=kind,quotes=len(q),cases=len(rows),byte_coordinates=coords,peak_retained_quote_rows=peak,terminal_state=st,checkpoint_bytes=len(state),checkpoint_source='actual_runtime' if checkpoint else 'standalone',fresh_process=child)
if __name__=='__main__':
 if sys.argv[1]=='worker':worker(sys.argv[2],Path(sys.argv[3]))
 else:
  tape=Path(sys.argv[1]);control=Path(sys.argv[2]);q=np.fromfile(tape,QT)
  with (control/'trades.csv').open() as f:trades=list(csv.DictReader(f))
  r,g=cases(q,trades)
  checkpoints=[Path(x) if x!='-' else None for x in sys.argv[3:]]+[None,None]
  print(json.dumps(dict(r61=run('r61',q,r,checkpoints[0]),grid=run('grid',q,g,checkpoints[1])),indent=2))
