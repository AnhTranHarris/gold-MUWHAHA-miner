from fit import *
sys.path.insert(0,str(R/'early_exit_e01'));from train import feat
sys.path.insert(0,str(R/'early_exit_baseline'));from audit import load
Z=R/'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip';assert hashlib.file_digest(Z.open('rb'),'sha256').hexdigest()=='335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837'
d=load();assert len(d)==244372 and d.original_row.is_unique and round(d.net.sum()*100)==31917223
L.source_labels.argtypes=[P,P,P,I,P,P,P,P];rows=[];counts=[]
for m in range(2,10):
 q=qload(m);assert hashlib.file_digest((pathlib.Path('/tmp/whatif_raw')/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==PINS[f'month{m:02}.bin'];a=d[(d.month==m)&d.strict&~d.overlaps_any_other_mapped_trade.astype(bool)&~d.borrowed_time_outside_nonoverlap_partition.astype(bool)];f=a.entry_quote_ordinal.to_numpy('i4')-1;s=a.side.eq('SELL').to_numpy('i1');end=a.exit_quote_ordinal.to_numpy('i4')-1;assert np.array_equal(q['t'][f],a.entry_time_msc) and np.array_equal(q['t'][end],a.exit_time_msc);assert np.array_equal(np.rint(a.net*100).astype('i4'),np.where(s,q['b'][f]-q['a'][end]-2,q['b'][end]-q['a'][f]-2));off,j,x=feat(q,f,s);i=np.repeat(np.arange(len(f),dtype='i4'),np.diff(off));y=np.zeros((len(j),15),'u1');L.source_labels(q.ctypes.data,f.ctypes.data,s.ctypes.data,len(f),off.ctypes.data,j.ctypes.data,end.ctypes.data,y.ctypes.data);v=j<end[i];counts.append(dict(month=m,paths=len(f),anchors=int(v.sum())));ages=np.digitize(x[:,0],[3,7,14]);state=x[:,17].astype(bool)
 for side in [0,1]:
  for age in range(4):
   for pastpos in (False,True):
    k=v&(s[i]==side)&(ages==age)&(state==pastpos);n=k.sum()
    if not n:continue
    a1=y[k].reshape(-1,3,5)
    for h in range(3):
     rows.append(dict(month=m,side='SELL' if side else 'BUY',age_band=age,previously_positive=pastpos,horizon=[3,7,30][h],anchors=n,source_terminal_win_rate=(a.net.to_numpy()[i[k]]>0).mean(),p25=a1[:,h,0].mean(),p50=a1[:,h,1].mean(),p100=a1[:,h,2].mean(),p200=a1[:,h,3].mean(),p_recovery=a1[:,h,4].mean()))
 print('SOURCE',m,counts[-1],flush=True)
pd.DataFrame(rows).to_csv(D/'source_barrier_atlas.csv',index=False);pd.DataFrame(counts).to_csv(D/'source_coverage.csv',index=False)
