from fit_capital import *
W=C.CDLL(str(T/'wait.so'));W.wait_labels.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_int64,C.c_void_p,C.c_void_p]
def wait_y(m):
 q=S.qload(m);v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];t=np.ascontiguousarray(q['t'][f]);cost=np.ascontiguousarray((np.where(s,q['b'][f],q['a'][f])/50.+q['a'][f]-q['b'][f]+2)/100.,'f8');p=np.load(T/f'pred_opportunity_{m:02}.npz')['pred'];y=np.empty((len(f),4),'f4');ok=np.empty(len(f),'u1');W.wait_labels(t.ctypes.data,cost.ctypes.data,p.ctypes.data,len(f),int(q['t'][-1]),y.ctypes.data,ok.ctypes.data);return y,ok.astype(bool)
def fit(m):
 p=T/f'pred_wait_{m:02}.npz';report=D/f'fit_wait_{m:02}.csv'
 if p.exists() and report.exists():return
 a,b=get(m,'entry'),get(m-1,'entry');y,v=wait_y(m-1);Y,ok=wait_y(m);B=b['x'][v];A=a['x'];pr=np.load(T/f'pred_opportunity_{m:02}.npz')['pred'];orig=pr.copy();rows=[];w=weights(b['ids'][v])
 for k,r in enumerate(K):
  path=D/f'wait_{m:02}_u{k}.txt';model=lgb.Booster(model_file=str(path)) if path.exists() else S.lgb_fit(B,y[v,k],w,rounds=20);model.save_model(str(path));v0=model.predict(A,num_threads=3).astype('f4');pr[:,k]-=np.maximum(0,v0);rows.append(dict(month=m,reserve=r,train=int(v.sum()),evaluation=int(ok.sum()),mean_wait=float(Y[ok,k].mean()),predicted_wait=float(v0[ok].mean()),mae=float(abs(v0[ok]-Y[ok,k]).mean()),positive_before=int((orig[:,k]>0).sum()),positive_after=int((pr[:,k]>0).sum())))
 S.atomic(p,pred=pr);pd.DataFrame(rows).to_csv(report,index=False);print('WAIT',m,flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):fit(m)
