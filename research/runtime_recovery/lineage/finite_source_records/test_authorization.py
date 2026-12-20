"""Authorization-only synthetic timestamps, never trading results."""
import os,sys,tempfile,hashlib
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'upstream_redesign'))
from owner_catalog import authorize,QT
root=Path(sys.argv[1]);base=D.parent
def expect_fail(f,term):
 try:f()
 except ValueError as e:
  assert term in str(e),(term,str(e));print('PASS rejected:',e)
 else:raise AssertionError('accepted forbidden authorization')
with tempfile.TemporaryDirectory() as t:
 t=Path(t);q=t/'auth.bin';c=t/'session_fixture.csv'
 a=np.zeros(2,QT);a['b']=100;a['a']=101
 def setq(first,last):a['t']=[first,last];a.tofile(q)
 def check():return authorize(root,base,q,0,2)
 setq(1788220799999,1788220800000);expect_fail(check,'no complete')
 setq(1798761600000,1801440000000);expect_fail(check,'calendar coverage')
 # Test-only schedule near year/month boundary, not a broker-published schedule.
 c.write_text('open,entry_cutoff,flatten,close\n1798761500000,1801440100000,1801440200000,1801440300000\n')
 os.environ['TL_VERIFIED_SESSION_CALENDAR']=str(c)
 os.environ['TL_VERIFIED_SESSION_SHA256']='0'*64
 expect_fail(check,'hash mismatch')
 os.environ['TL_VERIFIED_SESSION_SHA256']=hashlib.sha256(c.read_bytes()).hexdigest()
 x=check();assert x.catalog.select(int(a[0]['t'])).source_id==x.catalog.select(int(a[1]['t'])).source_id==9
 print('PASS year/month-independent eligible complete bank, explicitly hash-pinned schedule fixture')
