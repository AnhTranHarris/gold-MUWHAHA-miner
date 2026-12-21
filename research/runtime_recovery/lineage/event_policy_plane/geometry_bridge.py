from pathlib import Path
import ctypes as C,numpy as np,os
here=Path(__file__).resolve().parent
def install_geometry(resident,ns):
 G=C.CDLL(str(here/'geometry.so'));resident.geometry=G;G.rolling_config.argtypes=[C.c_int]
 if not os.environ.get('TL_SHARED_GEOMETRY'):
  G.rolling_config(int(os.environ.get('TL_GEOMETRY_CAP','0')))
 else:
  assert Path(os.environ['TL_SHARED_GEOMETRY']).resolve()==(here/'geometry.so').resolve()
  # Already initialized at owner creation, including the first received quote.
 G.rolling_work.argtypes=[C.c_int];G.rolling_work.restype=C.c_uint64
 h=np.array([resident.id(m,'f4') for name in ('models','r2models','r3models') for row in ns[name] for m in row],'i4')
 w=np.array([ns['weight'],ns['r2weight'],ns['r3weight']],'f4');p=lambda f:C.cast(f,C.c_void_p);c=ns['calibration']
 assert resident.lib.bank_configure(p(G.rolling_r1),p(G.rolling_r2),p(G.rolling_label),h.ctypes.data,w.ctypes.data,c['w'],c['economic'])
 if os.environ.get('TL_EVENT_UNION_NATIVE'):
  U=C.CDLL(str(here/'union.so'));resident.union=U;U.union_config.argtypes=[C.c_int,C.c_int,C.c_double,C.c_void_p];U.union_config.restype=C.c_int;U.union_work.argtypes=[C.c_int];U.union_work.restype=C.c_uint64
  ob=ns['ev11']
  for m in range(1,10):
   for md in range(2):
    z=np.ascontiguousarray(ob.th[md,m],'f8');assert U.union_config(m,md,ob.nth[md,m],z.ctypes.data)
  ns['ev_union']=ns['UNCB'](('union_packet',U))
 return G
