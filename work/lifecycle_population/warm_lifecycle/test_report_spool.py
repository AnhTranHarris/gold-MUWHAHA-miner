"""Bounded transport and rollback engineering fixture; no market results."""
from pathlib import Path
import tempfile,sys,sqlite3
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from warm_lifecycle.report_spool import EvidenceStore,encode
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'test.sqlite'
 s=EvidenceStore(p);m=s.map('events')
 for i in range(50000):
  v=(np.array([i,i+1],'i8'),np.arange(58,dtype='f4'),np.array([float('nan')],'f4'))
  m[i]=v
  assert s.pending_bytes<=8*1024*1024 and len(s.pending)<=4096
  if (i+1)%5000==0:s.commit(i+1)
 assert len(m)==50000;before=s.finish();s.close()
 s=EvidenceStore(p,create=False);m=s.map('events')
 for i in range(0,50000,13):
  v=(np.array([i,i+1],'i8'),np.arange(58,dtype='f4'),np.array([float('nan')],'f4'))
  assert encode(m[i])==encode(v)
 # Identical duplicate is idempotent after reopen; conflict cannot overwrite.
 m[0]=m[0];s.flush();s.db.commit()
 m[0]=(np.array([999],'i8'),)
 try:s.flush()
 except sqlite3.IntegrityError:s.db.rollback();s.pending.clear();s.pending_bytes=0
 else:raise AssertionError('conflicting writes accepted')
 assert m[0][0][0]==0
 # Uncommitted rows must be absent after termination/reopen.
 m[50000]=('uncommitted',);s.flush();s.close()
 s=EvidenceStore(p,create=False);m=s.map('events');assert len(m)==50000 and 50000 not in m
 assert s.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 print(before)
 s.close()
