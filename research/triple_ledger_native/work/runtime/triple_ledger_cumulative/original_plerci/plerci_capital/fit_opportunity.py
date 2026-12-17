from fit_capital import *
L2=C.CDLL(str(T/'opportunity.so'));L2.opportunity.argtypes=[C.c_void_p]*5+[C.c_int,C.c_int64,C.c_void_p,C.c_void_p]

def labels(t,close,cost,net,coverage):
 t=np.ascontiguousarray(t,'i8');close=np.ascontiguousarray(close,'i8');cost=np.ascontiguousarray(cost,'f8');net=np.ascontiguousarray(net,'f8');assert np.all(t[1:]>=t[:-1]);y=np.empty((len(t),4,4),'f4');ok=np.empty(len(t),'u1');L2.opportunity(t.ctypes.data,close.ctypes.data,cost.ctypes.data,net.ctypes.data,close.ctypes.data,len(t),int(coverage),y.ctypes.data,ok.ctypes.data);return y,ok.astype(bool)

def actual(m):
 q=S.qload(m);v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];t=q['t'][f];cost=(np.where(s,q['b'][f],q['a'][f])/50.+q['a'][f]-q['b'][f]+2)/100;ls=[];vs=[]
 for l in [0,250,1000]:
  base=np.column_stack([v[f'hft07_hft09_{l}'],np.zeros(len(f),'i8')]);d=np.load(f'/tmp/plerci_next/diff_{m:02}_residual_{l}.npz') if m>1 else None;
  if d is not None:base[d['i']]=d['o']
  y,ok=labels(t,base[:,4],cost,base[:,5]/100.,int(q['t'][-1]));ok&=base[:,14].astype(bool);ls.append(y);vs.append(ok)
 return np.mean(ls,axis=0),np.logical_and.reduce(vs)

def source():
 x=pd.read_pickle('/tmp/early_source.pkl');assert len(x)==244372 and round(x.net.sum()*100)==31917223;x=x[x.strict & (x.overlaps_any_other_mapped_trade==0)&(x.borrowed_time_outside_nonoverlap_partition==0)];rows=[]
 for m,d in x.groupby('month'):
  d=d.sort_values(['entry_time_msc','entry_quote_ordinal']);cost=np.where(d.side.eq('SELL'),d.entry_bid_usd,d.entry_ask_usd)/50.+d.entry_spread_usd+.02;y,ok=labels(d.entry_time_msc,d.exit_time_msc,cost,d.net,int(S.qload(m)['t'][-1]));
  for k,r in enumerate(K):rows.append(dict(month=m,reserve=r,paths=len(d),complete=int(ok.sum()),starvation_probability=float(y[ok,k,1].mean()),access_gain_probability=float(y[ok,k,2].mean()),two_step_cash_mean=float(y[ok,k,3].mean()),utility_mean=float(y[ok,k,0].mean())))
 pd.DataFrame(rows).to_csv(D/'source_affordability.csv',index=False)

def fit_opp(m):
 p=T/f'pred_opportunity_{m:02}.npz';report=D/f'fit_opportunity_{m:02}.csv'
 if p.exists() and report.exists():return
 a,b=get(m,'entry'),get(m-1,'entry');Y,valid=actual(m-1);Z,ok=actual(m);valid&=b['valid']&(b['end']<S.qload(m)['t'][0]);pred=np.zeros((len(a['x']),5),'f4');rows=[];w=weights(b['ids'][valid]);B=b['x'][valid]
 for k,r in enumerate(K):
  path=D/f'opportunity_{m:02}_u{k}.txt';model=lgb.Booster(model_file=str(path)) if path.exists() else S.lgb_fit(B,Y[valid,k,0],w,rounds=20);model.save_model(str(path));pred[:,k]=model.predict(a['x'],num_threads=3);rows.append(dict(month=m,reserve=r,train=int(valid.sum()),validation=int(ok.sum()),mae=float(abs(pred[ok,k]-Z[ok,k,0]).mean()),bias=float((pred[ok,k]-Z[ok,k,0]).mean()),starvation_probability=float(Z[ok,k,1].mean()),access_gain_probability=float(Z[ok,k,2].mean()),two_step_cash_mean=float(Z[ok,k,3].mean()),positive=int((pred[:,k]>0).sum())))
 # keep existing gap forecast for comparative forensics; not an unconditional exit gate
 pred[:,-1]=np.load(T/f'pred_entry_{m:02}.npz')['pred'][:,-1];S.atomic(p,pred=pred);pd.DataFrame(rows).to_csv(report,index=False);print('OPPORTUNITY',m,int(valid.sum()),int(ok.sum()),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='source':source()
 else:
  for m in map(int,sys.argv[1:]):fit_opp(m)
