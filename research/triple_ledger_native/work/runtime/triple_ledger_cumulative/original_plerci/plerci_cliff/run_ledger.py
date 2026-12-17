import os,sys,pathlib,ctypes as C
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_cliff');sys.path.insert(0,str(D.parent/'plerci_seq'))
import chain_replay as R
from chain_replay import np,pd
P=D.parent/'plerci_capital';PT=pathlib.Path('/tmp/plerci_capital');S=C.CDLL(str(T/'stream_cliff_ledger.so'));S.stream.argtypes=R.S.stream.argtypes;S.configure_chain.argtypes=[C.c_void_p];S.configure_capital.argtypes=[C.c_void_p,C.c_void_p,C.c_int];S.configure_cliff.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_int];S.evidence_rows.restype=C.c_int;S.evidence_data.restype=C.POINTER(C.c_float);S.cliff_actions.restype=C.c_int64;S.cliff_actual.restype=C.c_int64;S.cliff_correct.restype=C.c_int64;S.test_score.argtypes=[C.c_int,C.c_void_p];S.test_score.restype=C.c_double;R.S=S
F=28

def run(m,mode,periods):
 name={0:'control',1:'utility',2:'cash_guard',3:'pooled_access',4:'pooled_access_utility',5:'adaptive_cash_guard'}[mode];collect=mode==0;path=D/f'{name}_{m:02}.csv';old=[] if not path.exists() else pd.read_csv(path).to_dict('records');done={(r['period'],r['key'],r['latency']) for r in old}
 q,n,f,s,z,a,dates,times,cohorts=R.inputs(m);tab=np.load(R.D/f'chain_table_{m:02}.npz')['reserve'];S.configure_chain(tab.ctypes.data);p=np.load(R.T/f'forecast{m:02}.npz');pred=np.ascontiguousarray(np.column_stack([a['pred'][:,0],p['joint']]),'f4');ep=np.load(PT/f'pred_entry_{m:02}.npz')['pred'];xp=np.zeros((1,5),'f4');base=pd.read_csv(P/f'fresh_{m:02}_admission.csv').set_index(['period','key','latency']);
 model=None if collect else dict(np.load(D/f'pool_{m:02}.npz' if mode in (3,4) else D/f'model_{m:02}.npz'))
 for typ,lo,hi in cohorts:
  if typ not in periods:continue
  key=dates[lo];end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1);e=np.ascontiguousarray(ep[lo:hi]);S.configure_capital(e.ctypes.data,xp.ctypes.data,1)
  for lat in [0,250,1000,-2]:
   if (typ,key,lat) in done:continue
   S.configure_cliff(None if collect else model['nodes'].ctypes.data,None if collect else model['roots'].ctypes.data,None if collect else model['ends'].ctypes.data,(1 if mode==4 else mode),int(collect and typ=='day'))
   o,r=R.run_mixed(q,n,f,s,z,a,pred,13,lat,1,lo,hi,int(f[lo]),end,100);r['risk_reject']=int((o[:,0]==4).sum());r['cliff_actions']=S.cliff_actions();r['observed']=S.evidence_rows();r['cliff_actual']=S.cliff_actual();r['cliff_correct']=S.cliff_correct();assert r['closed']+r['margin_reject']+r['capacity_reject']+r['risk_reject']==r['scheduled']; b=base.loc[(typ,key,lat)]
   if collect:
    assert abs(b.net-r['net'])<1e-5 and b.closed==r['closed'] and abs(b.min_equity-r['min_equity'])<1e-5 and b.late==r['late'] and b.risk_reject==r['risk_reject']
    if typ=='day' and r['observed']:
     v=np.ctypeslib.as_array(S.evidence_data(),shape=(r['observed']*(F+2),)).copy().reshape(-1,F+2);i=v[:,0].astype('i4');j=v[:,1].astype('i4');g=lo+i;ff=f[g];ss=s[g];delay=R.delay_vector(q,ff,ss,lat);ready=np.maximum(j+1,np.searchsorted(times,times[j]+delay,'left'));valid=(ready<len(q))&(o[i,14]>0)&(ready<=o[i,1]);i,j,g,ff,ss,ready=[x[valid] for x in [i,j,g,ff,ss,ready]];x=v[valid,2:];close=np.where(ss,q['b'][ff]-q['a'][ready]-2,q['b'][ready]-q['a'][ff]-2)/100.;hold=o[i,5]/100.;mature=np.maximum(o[i,4],times[ready]);R.atomic(T/f'train_{key}_{lat}.npz',x=x,close=close,hold=hold,g=g,j=j,ready=ready,mature=mature)
   if not collect and typ=='day' and (r['net']<0 or b.net<0 or r['cliff_actions']):
    u=np.flatnonzero(o[:,14]);R.atomic(T/f'trace_{name}_{key}_{lat}.npz',i=(lo+u).astype('i4'),o=o[u],status=o[:,0].astype('i1'),lo=np.array(lo))
   old.append(dict(month=m,period=typ,key=key,policy=name,latency=lat,**r));R.N.save_csv(path,pd.DataFrame(old))
 print('DONE',m,name,len(old),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3].split(','))
