from cold_atlas import *
import ctypes as C
import release as L
import hashlib, zipfile
from model import IDX
LIB=C.CDLL('/tmp/plerci_release/stream_regime.so');LIB.stream.argtypes=L.S.stream.argtypes
for name in ['configure_chain','configure_capital','configure_cliff','configure_release']:getattr(LIB,name).argtypes=getattr(L.S,name).argtypes
for name in ['cliff_actions','cliff_actual','cliff_correct','episode_blocks']:getattr(LIB,name).restype=C.c_int64
for name in ['release_rows','release_changes']:getattr(LIB,name).restype=C.c_int
LIB.release_data.restype=C.POINTER(C.c_double)
LIB.regime_batch.argtypes=[C.c_void_p]*3+[C.c_int,C.c_void_p]
LIB.source_snapshot.argtypes=[C.c_void_p]*4+[C.c_int,C.c_void_p]
REG=[f'x{i}' for i in range(45,60)];BASE=[f'x{i}' for i in IDX];ALL=BASE+REG
SOURCE=[f'x{i}' for i in [0,1,2,3,4,5,6,12,27]]+REG
# Activate extended engine only for actual callback replays. Original branch runner remains unchanged.
def activate():L.S=LIB;L.RF=60

def enrich(m):
 p=D/f'enriched_{m:02}.csv'
 if p.exists():return pd.read_csv(p)
 a=pd.read_csv(D/f'branches_{m:02}.csv' if m==2 else D.parent/'plerci_release'/f'wide_branches_{m:02}.csv')
 q=R.qload(m);j=np.ascontiguousarray(a.ord,'i4');s=np.ascontiguousarray(a.x0,'i1');v=np.empty((len(a),15),'f8');LIB.regime_batch(q.ctypes.data,j.ctypes.data,s.ctypes.data,len(a),v.ctypes.data);a[REG]=v
 a.to_csv(p,index=False);return a

def source(m):
 p=D/f'source_{m:02}.csv'
 if p.exists():return pd.read_csv(p)
 # Exact source archive, not a reconstructed cache. Select only strict nonoverlapping nonborrowed paths.
 z=zipfile.ZipFile(D.parent/'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip')
 def read(s):return pd.read_csv(z.open(next(n for n in z.namelist() if f'months/2026-{m:02}/' in n and s in n and n.endswith('.csv'))))
 a=read('INDEPENDENT_OUTCOME_ORACLE').merge(read('ORACLE_INTRATRADE_PATH_METRICS'),on=['original_row','entry_quote_ordinal','exit_quote_ordinal'],validate='one_to_one').merge(read('ORACLE_STUDY_FLAGS')[['original_row','overlaps_any_other_mapped_trade','borrowed_time_outside_nonoverlap_partition']],on='original_row',validate='one_to_one')
 a=a[((a.exit_time_msc-a.entry_time_msc)<30000)&(a.max_observed_quote_gap_milliseconds<=2000)&(a.exit_quote_ordinal>a.entry_quote_ordinal+1)&~a.overlaps_any_other_mapped_trade.astype(bool)&~a.borrowed_time_outside_nonoverlap_partition.astype(bool)]
 q=R.qload(m);t=np.ascontiguousarray(q['t']);f=a.entry_quote_ordinal.to_numpy('i4')-1;e=a.exit_quote_ordinal.to_numpy('i4')-1;s=a.side.eq('SELL').to_numpy('i1');assert np.array_equal(t[f],a.entry_time_msc) and np.array_equal(t[e],a.exit_time_msc)
 # Verify exact booked outcome in executable cents.
 y=np.where(s,q['b'][f]-q['a'][e]-2,q['b'][e]-q['a'][f]-2)/100.;assert np.allclose(y,a.aligned_net_usd)
 rows=[]
 for age in [500,1000,3000,7000,14000,20000]:
  j=np.searchsorted(t,t[f]+age,'left');mask=j<e;ff=np.ascontiguousarray(f[mask],'i4');jj=np.ascontiguousarray(j[mask],'i4');ss=np.ascontiguousarray(s[mask],'i1');v=np.empty((len(ff),24),'f8');LIB.source_snapshot(q.ctypes.data,ff.ctypes.data,jj.ctypes.data,ss.ctypes.data,len(ff),v.ctypes.data);d=pd.DataFrame(v,columns=SOURCE);d['month']=m;d['id']=a.original_row.to_numpy()[mask];d['maturity']=t[e[mask]];d['net']=y[mask];d['continuation_gain']=d.net-d.x2;rows.append(d)
 d=pd.concat(rows,ignore_index=True);d.to_csv(p,index=False);print('SOURCE',m,len(a),len(d),flush=True);return d
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):
  a=enrich(m);print('BRANCH',m,len(a),flush=True);source(m)
