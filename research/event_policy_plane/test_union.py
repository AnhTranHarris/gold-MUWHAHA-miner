import ctypes as C,numpy as np,os
from pathlib import Path
from v11_event_source import OriginalEvents,E
R=Path(os.environ['TL_INHERITED_RUNTIME']);o=OriginalEvents(R/'original_v11')
U=C.CDLL(str(Path(__file__).resolve().parent/'union.so'));P=C.c_void_p;I=C.c_int
U.union_config.argtypes=[I,I,C.c_double,P];U.union_packet.argtypes=[I,I,I,I,P,P,P,P,P]
for md in range(2):
 z=np.ascontiguousarray(o.th[md,9],'f8');assert U.union_config(9,md,o.nth[md,9],z.ctypes.data)
ROW=np.dtype([('dt','i8'),('t','i8'),('f','i4'),('valid','i4'),('sel','i4'),('base_side','i4'),('g','i4',5),('p','f4',12),('y','i4',2)],align=True);assert ROW.itemsize==112
rng=np.random.default_rng(403);a=np.zeros(600,ROW);e=np.zeros(600,E)
af=np.sort(rng.choice(np.arange(1,1500),len(a),replace=False));ef=np.sort(rng.choice(np.arange(1,1500),len(e),replace=False))
for x,f in ((a,af),(e,ef)):
 x['f']=f;x['dt']=1000000000+500*f;x['t']=x['dt']+rng.integers(1,3000,len(x))
# enforce fill chronological in ordinal stream
for x in (a,e):x['t']=np.maximum.accumulate(x['t'])
e['reason']=rng.integers(1,4,len(e));p=rng.random((len(a),8),dtype='f4');r=rng.random((len(e),12),dtype='f4')
for md in range(2):
 p[:,4*md]=rng.integers(0,2,len(a));p[:,4*md+1]=rng.integers(-1,2,len(a))
 for k in (0,2,4):r[:,6*md+k]=rng.integers(0,2,len(e))
i=j=0;checks=0
for d in sorted(set(af)|set(ef)):
 ai=np.searchsorted(af,d,side='left');ei=np.searchsorted(ef,d,side='left')
 for kind in (1,0):
  if kind==0 and d not in af or kind==1 and d not in ef:continue
  nn=ai+(kind==0);ne=ei+(kind==1)
  aa=a[:nn].copy();ee=e[:ne].copy()
  (ee if kind else aa)['t'][-1]=(ee if kind else aa)['dt'][-1]
  z=o.policy(9,aa,ee,p[:nn],r[:ne],kind);got=np.empty(14,'i4')
  ap=np.ascontiguousarray(aa[i:]);ep=np.ascontiguousarray(ee[j:]);pp=np.ascontiguousarray(p[i:nn]);rr=np.ascontiguousarray(r[j:ne])
  assert U.union_packet(9,len(ap),len(ep),kind,ap.ctypes.data,pp.ctypes.data,ep.ctypes.data,rr.ctypes.data,got.ctypes.data)
  np.testing.assert_array_equal(z,got,err_msg=f'{d=} {kind=}');i=ai;j=ei;checks+=14
print('exact union policy decisions',checks)
