import pathlib,sys,ctypes as C,numpy as np,pandas as pd,os
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HybridGate_ENTRY_FREEZE_V21_20261128'));from load_entries import load_entries,Q
lib=C.CDLL(str(D/'probability_eval.so'));lib.tablesize.restype=C.c_int;lib.run.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p];n=lib.tablesize();ptr=lambda a:a.ctypes.data
m=int(sys.argv[1]);q=np.memmap(pathlib.Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'))/f'month{m:02}.bin',dtype=Q,mode='r');a=load_entries(m,'R99 broad');f=np.ascontiguousarray(a['fill_ordinal']);s=np.ascontiguousarray(a['side']);prev=np.load(D/f'prob_train_{m-1}.npz')['table'];out=np.zeros(n);req=np.empty((len(f),9),'i2');meta=np.empty((len(f),4),'i4');diag=np.zeros((7,2,3,4,5));lib.run(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(prev),ptr(out),ptr(req),ptr(meta),1,ptr(diag));assert np.array_equal(req,np.load(D/f'prob_decisions_{m}.npz')['R99 broad']);assert np.array_equal(out,np.load(D/f'prob_train_{m}.npz')['table']);rows=[]
for k,key in enumerate(['base','fib','equal','proxy','actual','virtual','dual']):
 for side in range(2):
  for state in range(3):
   for e,event in enumerate(['beat_timer','recovery','extension','adverse_100c']):
    ct,b,ba,p,y=diag[k,side,state,e];rows.append(dict(month=m,head=key,side=side,state=state,event=event,count=int(ct),brier_sum=b,base_brier_sum=ba,pred_sum=p,event_sum=y))
pd.DataFrame(rows).to_csv(D/f'calibration_{m}.csv',index=False)
