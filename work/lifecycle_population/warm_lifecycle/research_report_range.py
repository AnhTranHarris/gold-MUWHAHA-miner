"""Disk-backed final report consumers using bounded native record slices.
No new quote-time calculations or specialist policy changes."""
from pathlib import Path
import ctypes as C,sqlite3,inspect,textwrap,json
import numpy as np
BLOCK=4096
P=C.c_void_p;I=C.c_int;U=C.c_uint64
def chunks(lib,h,kind,count,width,stats):
 f=lib.hg_wu35_report_range;f.argtypes=[P,I,U,U,P];f.restype=I
 for first in range(0,count,BLOCK):
  n=min(BLOCK,count-first);a=np.empty((n,width),'i4')
  if not f(h,kind,first,n,a.ctypes.data):raise RuntimeError('WU36 native report range')
  stats['blocks']+=1;stats['rows']+=n;stats['peak_raw_bytes']=max(stats['peak_raw_bytes'],a.nbytes)
  yield first,a
class Count:
 def __init__(self,n):self.n=n
 def __len__(self):return self.n
class SurfaceIndex:
 def __init__(self,db):self.db=db
 def __iter__(self):
  for k in self.db.execute('SELECT DISTINCT trade,side,event FROM surface ORDER BY trade,side,event'):yield k
 def get(self,k,default=()):
  a=self.db.execute('SELECT horizon,lat,trigger,settle,delta,minimum,maximum FROM surface WHERE trade=? AND side=? AND event=? ORDER BY horizon,lat',tuple(map(int,k))).fetchall()
  return a if a else default
class AtlasJournal:
 def __init__(self,db):self.db=db;self.n=0
 def __len__(self):return self.n
 def get(self,key,default=None):
  a=self.db.execute('SELECT im,tr,la,v0,v1 FROM atlas WHERE trade=? AND side=? AND age=? AND horizon=? AND lat=?',tuple(map(int,key))).fetchone()
  return a if a is not None else default
 def __contains__(self,key):return self.get(key) is not None
 def __setitem__(self,key,v):
  self.db.execute('INSERT INTO atlas VALUES(?,?,?,?,?,?,?,?,?,?)',tuple(map(int,key))+tuple(map(int,v)));self.n+=1
class SequenceRows:
 def __init__(self,db):self.db=db
 @staticmethod
 def decode(raw):
  a=np.frombuffer(raw,dtype='<i4');return a[:15],a[15:].view('<f4')
 def get(self,key,default=()):
  a=self.db.execute('SELECT raw FROM seq WHERE trade=? AND side=? ORDER BY ord',tuple(map(int,key))).fetchall()
  return [self.decode(raw) for raw, in a] if a else default
 def values(self):
  for k in self.db.execute('SELECT trade,side FROM seq GROUP BY trade,side ORDER BY min(ord)'):
   yield self.get(k)
class SequencePaths:
 def __init__(self,db):self.db=db
 def get(self,key,default=None):
  a=self.db.execute('SELECT raw FROM paths WHERE trade=? AND side=?',tuple(map(int,key))).fetchone()
  return np.frombuffer(a[0],dtype='<i4') if a is not None else default
 def __contains__(self,key):return self.get(key) is not None
def setup(out):
 from h06r4d_event_connection import SurfaceEvent,api,P,C,ptr
 from h06r4e_event_connection import AtlasEvent
 from h06r4f_sequence_connection import SequenceEvent
 from pipeline import HoldPipeline
 from run_control import atomic_json
 db=sqlite3.connect(Path(out)/'wu36_research_reports.sqlite')
 db.execute('PRAGMA cache_size=-2048');db.execute('PRAGMA temp_store=FILE');db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=NORMAL')
 db.executescript('''
 CREATE TABLE surface(trade INTEGER,side INTEGER,event INTEGER,horizon INTEGER,lat INTEGER,trigger INTEGER,settle INTEGER,delta INTEGER,minimum INTEGER,maximum INTEGER,PRIMARY KEY(trade,side,event,horizon,lat)) WITHOUT ROWID;
 CREATE TABLE atlas(trade INTEGER,side INTEGER,age INTEGER,horizon INTEGER,lat INTEGER,im INTEGER,tr INTEGER,la INTEGER,v0 INTEGER,v1 INTEGER,PRIMARY KEY(trade,side,age,horizon,lat)) WITHOUT ROWID;
 CREATE TABLE seq(ord INTEGER PRIMARY KEY,trade INTEGER,side INTEGER,raw BLOB); CREATE INDEX seq_path ON seq(trade,side,ord);
 CREATE TABLE paths(trade INTEGER,side INTEGER,raw BLOB,PRIMARY KEY(trade,side)) WITHOUT ROWID;
 ''')
 stats=dict(rows=0,blocks=0,peak_raw_bytes=0,by_kind={})
 def read_surface(self):
  assert self.error is None and self.surface_error is None
  n=api(self.lib,'hg_h06r4d_count',[P],C.c_int64)(self.h);assert n>=0
  for _,a in chunks(self.lib,self.h,0,n,10,stats):db.executemany('INSERT INTO surface VALUES(?,?,?,?,?,?,?,?,?,?)',a.tolist())
  db.commit();self.surface_rows=Count(n);self.surface_index=SurfaceIndex(db);stats['by_kind']['4d']=n
  return self.surface_rows
 SurfaceEvent.read_journal=read_surface
 # Original exact 4D verifier consumes the same sorted key/label sequence.
 # Avoid a second all-history set allocation.
 def patch(cls,name,replacements,extra={}):
  f=getattr(cls,name);s=textwrap.dedent(inspect.getsource(f))
  for a,b in replacements:
   if s.count(a)!=1:raise RuntimeError((cls.__name__,name,a,s.count(a)))
   s=s.replace(a,b,1)
  env=dict(f.__globals__,**extra);exec(compile(s,f.__code__.co_filename,'exec'),env);setattr(cls,name,env[name])
 patch(SurfaceEvent,'verify_surface',[('assert set(self.surface_index)<=set(keys)','assert all(k in self.surface_events for k in self.surface_index)')])
 def atlas_rows(self,n):
  self.journal=AtlasJournal(db);stats['by_kind']['4e']=n
  for _,a in chunks(self.lib,self.handle,1,n,11,stats):yield from a.tolist()
 patch(AtlasEvent,'finish',[
  ("a=np.empty((n,11),'i4');assert api(self.lib,'hg_h06r4e_copy',[P,P,C.c_int64])(self.handle,ptr(a),n)","a=_atlas_rows(self,n)"),
  ('in a.tolist():','in a:')],{'_atlas_rows':atlas_rows})
 def sequence_finish(self):
  from h06r4f_sequence_connection import S,F,NA
  count=api(self.lib,'hg_h06r4f_count',[P,I],C.c_int64);n,m=count(self.handle,0),count(self.handle,1)
  known=0
  for first,a in chunks(self.lib,self.handle,2,n,44,stats):
   rows=[]
   for i,r in enumerate(a):
    trade,f,s,actual,j,slot,g,opened,request=map(int,r[:9]);assert 0<=f<j<self.cutoff and 0<=slot<S and g//3==s
    assert np.all((r[12:15]>=0)==(r[9:12]!=NA));assert np.all((r[12:15]==-1)|((r[12:15]>j)&(r[12:15]<self.cutoff)))
    known+=int(np.count_nonzero(r[9:12]!=NA));rows.append((first+i,trade,s,r.tobytes()))
   db.executemany('INSERT INTO seq VALUES(?,?,?,?)',rows)
  for _,a in chunks(self.lib,self.handle,3,m,10,stats):
   rows=[]
   for r in a:
    trade,f,s,last=map(int,r[:4]);assert 0<=f<last<self.cutoff;rows.append((trade,s,r.tobytes()))
   db.executemany('INSERT INTO paths VALUES(?,?,?)',rows)
  db.commit();self.rows=SequenceRows(db);self.paths=SequencePaths(db);stats['by_kind'].update({'4f':n,'4f_paths':m})
  return dict(rows=n,paths=m,known_labels=known,fit_called=False,authority_changed=False)
 SequenceEvent.finish=sequence_finish
 old=HoldPipeline.receipt
 def receipt(self):
  result=old(self);db.commit()
  assert db.execute('PRAGMA quick_check').fetchone()==('ok',)
  assert sum(stats['by_kind'].values())==stats['rows']
  stats['disk_bytes']=(Path(out)/'wu36_research_reports.sqlite').stat().st_size
  stats['maximum_native_chunk_rows']=BLOCK;stats['whole_report_array_allocations']=0;stats['sqlite_integrity']=True
  atomic_json(Path(out)/'wu36_report_range_receipt.json',stats)
  return result
 HoldPipeline.receipt=receipt
