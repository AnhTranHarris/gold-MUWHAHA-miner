"""Additive shared-clock replay. One atomic receipt per policy/latency; fresh-start rows checkpointed independently."""
import pathlib,sys,ctypes as C
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_seq'); PARENT=pathlib.Path('/tmp/plerci_next');sys.path.insert(0,str(D.parent/'plerci'))
import replay_shock as R
import numpy as np,pandas as pd
args=R.S.stream.argtypes;R.S=C.CDLL(str(PARENT/'stream_next.so'));R.S.stream.argtypes=args
POL=[('direct',9),('joint',9),('direct_capital',12),('joint_capital',12)]
def save_csv(p,df):
 tmp=p.with_suffix('.tmp');df.to_csv(tmp,index=False);tmp.replace(p)
def main(m,part):
 q=R.qload(m);n=len(q);v=np.load(R.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=dict(np.load(PARENT/f'next{m:02}.npz'));p=dict(np.load(T/f'forecast{m:02}.npz'));assert np.array_equal(p['j'],a['j']);dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');weeks=pd.to_datetime(v['fill_ms'],unit='ms').to_period('W-SUN').astype(str);times=np.ascontiguousarray(q['t']);
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,R.qload(m+1)[:1]]);times=np.ascontiguousarray(q['t'])
 for name,mode in POL:
  base_name=name.split('_')[0]
  if base_name not in p:continue
  if part=='cash' and mode!=9:continue
  if part=='fresh' and mode!=12:continue
  pred=a['pred'][:,0].copy();pred[:,[0,1,51,52,53]]=p[base_name];pred=np.ascontiguousarray(pred)
  if __import__("os").environ.get("POLICY") and name not in __import__("os").environ["POLICY"].split(","):continue
  if part=='cash' and name in ('capital','residual_capital','capital_watchdog'):continue # identical to robust with unrestricted admission
  
  if part=='cash':
   for lat in [0,250,1000]:
    path=D/f'cash_{m:02}_{name}_{lat}.csv'
    if path.exists():continue
    o,r=R.run(q,n,f,s,z,a,pred,mode,lat,0);b=v[f'hft07_hft09_{lat}'];assert r['ticks']==n
    if mode==0:assert np.array_equal(o[:,:15],b)
    if mode==2:
     x=np.load(R.T/f'diff_{m:02}_shock_budget_{lat}.npz');par=np.column_stack([b,np.zeros(len(b),'i8')]);par[x['i']]=x['o'];assert np.array_equal(par,o)
    cash=o[:,5];bc=b[:,5];chg=np.flatnonzero((o[:,:15]!=b).any(1)|(o[:,15]>0));R.atomic(T/f'diff_{m:02}_{name}_{lat}.npz',i=chg.astype('i4'),o=o[chg]);dd=pd.DataFrame(dict(day=dates,scheduled=1,closed=o[:,14],wins=cash>0,losses=cash<0,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,late=o[:,7],early=o[:,15]==1));save_csv(D/f'daily_{m:02}_{name}_{lat}.csv',dd.groupby('day').sum().reset_index().assign(month=m,policy=name,latency=lat));r.update(delta=(cash-bc).sum()/100,win_to_nonpositive=int(((bc>0)&(cash<=0)).sum()),loss_to_win=int(((bc<0)&(cash>0)).sum()),five_plus_lost=int(((bc>=500)&(cash<500)).sum()),five_plus_gained=int(((bc<500)&(cash>=500)).sum()),high_regret=float(np.maximum(bc-cash,0)[bc>=500].sum()/100));save_csv(path,pd.DataFrame([dict(month=m,policy=name,latency=lat,**r)]));print('CASH',m,name,lat,r['net'],r['gross_loss'],r['early'],r['late'],flush=True)
  else:
   path=D/f'fresh_{m:02}_{name}.csv';rows=[] if not path.exists() else pd.read_csv(path).to_dict('records');done={(r['period'],r['key'],r['latency']) for r in rows};cohorts=[('month',0,len(f))];
   for typ,labels in [('day',dates),('week_fragment',weeks)]:
    cuts=np.r_[0,np.flatnonzero(labels[1:]!=labels[:-1])+1,len(f)];cohorts.extend((typ,int(lo),int(hi)) for lo,hi in zip(cuts[:-1],cuts[1:]))
   for typ,lo,hi in cohorts:
    end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1);key=dates[lo]
    for lat in [0,250,1000]:
     if (typ,key,lat) in done:continue
     o,r=R.run(q,n,f,s,z,a,pred,mode,lat,1,lo,hi,int(f[lo]),end,100);rows.append(dict(month=m,period=typ,key=key,policy=name,latency=lat,**r));save_csv(path,pd.DataFrame(rows));
   print('FRESH',m,name,len(rows),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[2:]):main(m,sys.argv[1])
