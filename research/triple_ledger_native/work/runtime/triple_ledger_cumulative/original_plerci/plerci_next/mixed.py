"""Variable-latency execution stress adapter; original control and candidate signals are unchanged."""
import pathlib,sys,ctypes as C,os
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_next');sys.path.insert(0,str(D.parent/'plerci'))
import replay_next as N
from replay_shock import *
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_next')
S=C.CDLL(str(T/'stream_mixed.so'));S.stream.argtypes=N.R.S.stream.argtypes

def delay_vector(q,f,s,lat):
 if lat>=0:return np.full(len(f),lat,'i8')
 x=q['t'][f].astype('u8')+f.astype('u8')*np.uint64(0x9e3779b97f4a7c15)+s.astype('u8');x=(x^(x>>np.uint64(30)))*np.uint64(0xbf58476d1ce4e5b9);x=(x^(x>>np.uint64(27)))*np.uint64(0x94d049bb133111eb);x^=x>>np.uint64(31);return np.array([0,250,1000,2000],dtype='i8')[(x&np.uint64(3)).astype('i8')]
def run_mixed(q,n,f,s,z,a,pred,mode,lat,risk,lo=0,hi=None,start=0,end=None,cap=500):
 if hi is None:hi=len(f)
 if end is None:end=len(q)
 st=init(cap);o=np.zeros((hi-lo,16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');ptr=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']];S.stream(q.ctypes.data,end,n,f[lo:hi].ctypes.data,s[lo:hi].ctypes.data,hi-lo,*[x.ctypes.data for x in ptr],2,lat,risk,st.ctypes.data,o.ctypes.data,d.ctypes.data,a['off'][lo:hi+1].ctypes.data,a['j'].ctypes.data,a['typ'].ctypes.data,pred.ctypes.data,float(a['prior_mean']),float(a['loss_weight']),float(a['gap_buffer']),mode,int(risk),start)
 assert d[17]==hi-lo and d[18]==0 and (o[:,0]>0).all() and o[:,5].sum()==round(st[0]-cap*100) and st[9]<=3,(d.tolist(),lo,hi)
 u=o[:,14].astype(bool);jj=o[u,1];ff=f[lo:hi][u];ss=s[lo:hi][u];val=o[u,5];assert np.array_equal(val,np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert np.all(jj>ff);delay=delay_vector(q,ff,ss,lat);assert (q['t'][jj]>=o[u,3]+delay).all();rq=o[u,2];rt=o[u,3];assert (jj[rq>=0]>rq[rq>=0]).all() and (q['t'][jj[rq<0]]>rt[rq<0]).all();assert (o[u,7]==(q['t'][jj]-q['t'][ff]>=30000)).all();assert d[19]==(o[:,15]==1).sum();
 # first eligible quote check (quote-timer requests use strict timestamp ordering, others strict ordinal)
 prev=np.maximum(jj-1,0);assert np.all((prev<=rq)| (q['t'][prev]<rt+delay)|((rq<0)&(q['t'][prev]<=rt)))
 cash=o[:,5]/100;w=cash[cash>0];l=cash[cash<0];return o,dict(scheduled=len(o),closed=int(u.sum()),wins=len(w),losses=len(l),gross_win=w.sum(),gross_loss=l.sum(),net=cash.sum(),avg_win=w.mean() if len(w) else np.nan,avg_loss=l.mean() if len(l) else np.nan,late=int(o[:,7].sum()),gap=int(o[:,6].sum()),margin_reject=int((o[:,0]==3).sum()),capacity_reject=int((o[:,0]==2).sum()),stopout=int(o[:,10].sum()),min_equity=st[2]/100,max_dd_pct=st[4],ending_balance=st[0]/100,worst=cash.min(),**{k:int(d[i]) for i,k in enumerate(DKEY) if k in ['ticks','early','actual','corrective','ledger_queries','capital_only','capital_veto','stale_watchdog'] or k.startswith('early_ev')})

def main(m):
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=dict(np.load(T/f'next{m:02}.npz'));pred=np.ascontiguousarray(a['pred'][:,0]);dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');weeks=pd.to_datetime(v['fill_ms'],unit='ms').to_period('W-SUN').astype(str);times=np.ascontiguousarray(q['t'])
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]]);times=np.ascontiguousarray(q['t'])
 # Fixed-latency parity verifies that the mixed adapter does not alter the original engine.
 o,r=run_mixed(q,n,f,s,z,a,pred,0,0,0);assert np.array_equal(o[:,:15],v['hft07_hft09_0']);assert r['ticks']==n
 rows=[];daily=[];delay=delay_vector(q,f,s,-2)
 for name,mode in [('control',0),('parent_budget',2),('residual',9),('capital_watchdog',12)]:
  cp=D/f'mixed_cash_{m:02}_{name}.csv';fp=D/f'mixed_fresh_{m:02}_{name}.csv'
  if name!='capital_watchdog' and not cp.exists():
   o,r=run_mixed(q,n,f,s,z,a,pred,mode,-2,0);cash=o[:,5];assert r['ticks']==n;atomic(T/f'mixed_receipt_{m:02}_{name}.npz',o=o,delay=delay.astype('i2'));N.save_csv(cp,pd.DataFrame([dict(month=m,policy=name,latency=-2,**r,delay0=int((delay==0).sum()),delay250=int((delay==250).sum()),delay1000=int((delay==1000).sum()),delay2000=int((delay==2000).sum()))]));print('MIXED CASH',m,name,r['net'],r['gross_loss'],r['late'],flush=True)
  old=[] if not fp.exists() else pd.read_csv(fp).to_dict('records');done={(r['period'],r['key']) for r in old};cohorts=[('month',0,len(f))]
  for typ,labels in [('day',dates),('week_fragment',weeks)]:
   cuts=np.r_[0,np.flatnonzero(labels[1:]!=labels[:-1])+1,len(f)];cohorts.extend((typ,int(lo),int(hi)) for lo,hi in zip(cuts[:-1],cuts[1:]))
  for typ,lo,hi in cohorts:
   key=dates[lo]
   if (typ,key) in done:continue
   end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1);o,r=run_mixed(q,n,f,s,z,a,pred,mode,-2,1,lo,hi,int(f[lo]),end,100);old.append(dict(month=m,period=typ,key=key,policy=name,latency=-2,**r));N.save_csv(fp,pd.DataFrame(old))
  print('MIXED FRESH',m,name,len(old),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):main(m)
