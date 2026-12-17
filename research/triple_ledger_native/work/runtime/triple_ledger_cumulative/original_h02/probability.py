import numpy as np, pandas as pd, ctypes as C, sys, os, pathlib, hashlib, zipfile, json
D=pathlib.Path(__file__).resolve().parent; F=D.parent/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(F));from load_entries import load_entries,Q
lib=C.CDLL(str(D/'probability.so'));lib.tablesize.restype=C.c_int;lib.run.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]
N=lib.tablesize();K=9;names=['timer28','actual_book','virtual_book','dual_mean','equal_dual_mean','dual_probability','self_book_risk','dual_confidence','self_book_guard5']; raw=pathlib.Path(os.environ.get('RAW_DIR','/tmp/aovl16/raw'));na=np.iinfo('i4').min
ptr=lambda a:a.ctypes.data
m=int(sys.argv[1]);q=np.memmap(raw/f'month{m:02}.bin',dtype=Q,mode='r');prev=np.load(D/f'prob_train_{m-1}.npz')['table'] if m>1 else np.zeros(N);out=np.zeros(N);rows=[];paired=[];save={}
for ci,config in enumerate(['R99 broad','R64 balanced','R61 broad']):
 a=load_entries(m,config);f=np.ascontiguousarray(a['fill_ordinal']);s=np.ascontiguousarray(a['side']);req=np.empty((len(f),K),dtype='i2');meta=np.empty((len(f),4),dtype='i4');lib.run(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(prev),ptr(out),ptr(req),ptr(meta),int(ci==0));save[config]=req
 for k,name in enumerate(names):
  r=f+req[:,k].astype('i4');e=np.minimum(r+1,len(q)-1);valid=(req[:,k]>0)&(r+1<=meta[:,2])&((meta[:,3]<0)|(r+1<meta[:,3]))&(q['t'][e]-q['t'][np.maximum(r,0)]<=2000);v=np.where(s==0,q['b'][e]-q['a'][f]-2,q['b'][f]-q['a'][e]-2).astype('i8');v[~valid]=0
  if k==0:base=v.copy();bk=valid.copy()
  for sd in [-1,0,1]:
   mask=np.ones(len(f),bool) if sd<0 else s==sd;z=mask&valid;both=z&bk;rows.append(dict(month=m,config=config,policy=name,side=sd,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(v>0)).sum()),net_cents=int(v[z].sum()),gross_win=int(v[z&(v>0)].sum()),gross_loss=int(v[z&(v<0)].sum()),loss2=int((z&(v<=-200)).sum()),loss5=int((z&(v<=-500)).sum()),hold_ms=int((q['t'][e[z]]-q['t'][f[z]]).sum()),changed=int((mask&(req[:,k]!=req[:,0])).sum()),common=int(both.sum()),delta_cents=int((v[both]-base[both]).sum()),stress20=int(v[z].sum()-20*z.sum())))
  if k==0: print(m,config,len(f),int(valid.sum()),int(v.sum()),flush=True)
 # independent strict oracle reconciliation against freeze scorecard via integer peaks
 print('strict',int(meta[:,0].sum()),int(meta[meta[:,0]==1,1].sum()),flush=True)
np.savez_compressed(D/f'prob_train_{m}.npz',table=out);np.savez_compressed(D/f'prob_decisions_{m}.npz',**save);pd.DataFrame(rows).to_csv(D/f'prob_month_{m}.csv',index=False)
