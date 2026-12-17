from atlas_sequence import *
sys.path.insert(0,str(D.parent/'plerci_next'))
import replay_next as N
from replay_shock import init,DKEY,V,qload,atomic
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_seq')
PARENT=pathlib.Path('/tmp/plerci_next')
S=C.CDLL(str(T/'stream_chain.so'));S.stream.argtypes=N.R.S.stream.argtypes;S.configure_chain.argtypes=[C.c_void_p]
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
 cash=o[:,5]/100;w=cash[cash>0];l=cash[cash<0];return o,dict(scheduled=len(o),closed=int(u.sum()),wins=len(w),losses=len(l),gross_win=w.sum(),gross_loss=l.sum(),net=cash.sum(),avg_win=w.mean() if len(w) else np.nan,avg_loss=l.mean() if len(l) else np.nan,late=int(o[:,7].sum()),gap=int(o[:,6].sum()),margin_reject=int((o[:,0]==3).sum()),capacity_reject=int((o[:,0]==2).sum()),stopout=int(o[:,10].sum()),min_equity=st[2]/100,max_dd_pct=st[4],ending_balance=st[0]/100,worst=cash.min(),**{k:int(d[i]) for i,k in enumerate(DKEY) if k in ['ticks','early','actual','corrective','ledger_queries','capital_only','capital_veto','stale_watchdog','unused'] or k.startswith('early_ev')})

def inputs(m):
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=dict(np.load(PARENT/f'next{m:02}.npz'));dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');weeks=pd.to_datetime(v['fill_ms'],unit='ms').to_period('W-SUN').astype(str);times=np.ascontiguousarray(q['t']);
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]]);times=np.ascontiguousarray(q['t'])
 cohorts=[('month',0,len(f))]
 for typ,labels in [('day',dates),('week_fragment',weeks)]:
  cuts=np.r_[0,np.flatnonzero(labels[1:]!=labels[:-1])+1,len(f)];cohorts.extend((typ,int(lo),int(hi)) for lo,hi in zip(cuts[:-1],cuts[1:]))
 return q,n,f,s,z,a,dates,times,cohorts

def history(cash):
 # Each row represents the state AFTER k actual closes. Zero is unknown/breakeven.
 sign=np.where(cash>0,2,np.where(cash<0,1,0));z=np.pad(sign,(3,0));c=np.pad(np.maximum(-cash,0),(3,0));code=z[:len(cash)+1]*9+z[1:len(cash)+2]*3+z[2:len(cash)+3];neg=c[:len(cash)+1]+c[1:len(cash)+2]+c[2:len(cash)+3];b=np.where(neg==0,0,np.where(neg<=50,1,np.where(neg<=200,2,3)));return code*4+b

def train_table(m):
 path=D/f'chain_table_{m+1:02}.npz';report=D/f'chain_table_{m+1:02}.csv'
 if path.exists() and report.exists():return
 q,n,f,s,z,a,dates,times,cohorts=inputs(m);pred=np.ascontiguousarray(a['pred'][:,0]);base=pd.read_csv(D.parent/'plerci_next'/f'fresh_{m:02}_capital_watchdog.csv').query("period=='day' and latency==0").set_index('key');all_key=[];all_label=[];all_dd=[];all_starve=[];qa=[]
 for typ,lo,hi in cohorts:
  if typ!='day':continue
  end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1);o,r=run_mixed(q,n,f,s,z,a,pred,12,0,1,lo,hi,int(f[lo]),end,100);old=base.loc[dates[lo]];assert abs(r['net']-old.net)<1e-5 and r['closed']==old.closed and r['margin_reject']==old.margin_reject and abs(r['min_equity']-old.min_equity)<1e-5
  u=np.flatnonzero(o[:,14]);u=u[np.lexsort((u,o[u,1]))];mature=u[o[u,4]<qload(m+1)['t'][0]];unmatured=len(u)-len(mature);u=mature;c=o[u,5];N=len(c);state=history(c);lab=np.full(N+1,27,'i4');dd=np.full(N+1,np.nan,'f4');starve=np.zeros(N+1,'u1');k=max(0,N-2)
  if k:
   cc=np.column_stack([c[:k],c[1:k+1],c[2:k+2]]);sg=np.where(cc>0,2,np.where(cc<0,1,0));lab[:k]=sg@np.array([9,3,1]);dd[:k]=np.maximum(0,-np.cumsum(cc,axis=1).min(1))/100.
  # Fewer than 3 later actual closes. Margin starvation witness, not label of absent market opportunities.
  for j in range(k,N+1):
   last_ord=-1 if j==0 else o[u[j-1],1];starve[j]=int(((o[:,0]==3)&(f[lo:hi]>last_ord)).sum()>=3)
  all_key.append(state);all_label.append(lab);all_dd.append(dd);all_starve.append(starve);qa.append(dict(month=m,day=dates[lo],closed=N,complete=k,starve_witness=int(starve.sum()),excluded_unmatured=unmatured,net=r['net']))
 key=np.concatenate(all_key);lab=np.concatenate(all_label);dd=np.concatenate(all_dd);starve=np.concatenate(all_starve);valid=np.isfinite(dd);cnt=np.bincount(key*28+lab,minlength=108*28).reshape(108,28);freq=cnt.sum(0)/cnt.sum();es=lambda x:float(np.partition(x,len(x)-max(1,int(np.ceil(.05*len(x)))))[-max(1,int(np.ceil(.05*len(x)))):].mean()) if len(x) else 0.;global_es=es(dd[valid]);tab=np.empty(108,'f4');probs=np.empty((108,28),'f4');rows=[]
 for i in range(108):
  sel=(key==i);good=sel&valid;nn=int(good.sum());tail=es(dd[good]);tab[i]=(nn*tail+100*global_es)/(nn+100);probs[i]=(cnt[i]+100*freq)/(cnt[i].sum()+100);rows.append(dict(training_month=m,forward_month=m+1,state=i,observed=int(sel.sum()),complete=nn,censored=int((sel&~valid).sum()),starvation_witness=int(starve[sel].sum()),tail_es=tail,shrunken_es=float(tab[i]),p_next3_two_or_more_losses=float(sum(probs[i,j] for j in range(27) if [j//9,(j//3)%3,j%3].count(1)>=2)),p_censored=float(probs[i,27])))
 assert np.isfinite(tab).all() and np.max(abs(probs.sum(1)-1))<1e-5;np.savez_compressed(path,reserve=tab,prob=probs);pd.DataFrame(rows).to_csv(report,index=False);pd.DataFrame(qa).to_csv(D/f'chain_training_{m:02}.csv',index=False);S0=np.load(path);assert np.array_equal(S0['reserve'],tab);print('CHAIN_TABLE',m,'contexts',len(key),'complete',int(valid.sum()),'starve',int(starve.sum()),'pooledES',global_es,flush=True)

def chain_test(m):
 q,n,f,s,z,a,dates,times,cohorts=inputs(m);tab=np.load(D/f'chain_table_{m:02}.npz')['reserve'];S.configure_chain(tab.ctypes.data);p=dict(np.load(T/f'forecast{m:02}.npz'));assert np.array_equal(p['j'],a['j']);parent=np.ascontiguousarray(a['pred'][:,0]);joint=np.ascontiguousarray(parent.copy());joint[:,[0,1,51,52,53]]=p['joint'];combined=np.ascontiguousarray(np.column_stack([parent,p['joint']]),'f4');# Exact fixed nominal V3 control parity, native engine unaffected when route off
 o,r=run_mixed(q,n,f,s,z,a,parent,0,0,0);v=np.load(V/f'execution_{m:02}.npz');assert np.array_equal(o[:,:15],v['hft07_hft09_0'])
 # Mixed cash comparison only, fixed cash already complete. Store deltas against preserved mixed V3 receipts.
 cp=D/f'mixed_cash_{m:02}_joint.csv';
 if not cp.exists():
  o,r=run_mixed(q,n,f,s,z,a,joint,9,-2,0);b=np.load(PARENT/f'mixed_receipt_{m:02}_control.npz')['o'];chg=np.flatnonzero((o!=b).any(1));atomic(T/f'mixed_diff_{m:02}_joint.npz',i=chg.astype('i4'),o=o[chg]);bc=b[:,5];c=o[:,5];r.update(five_plus_lost=int(((bc>=500)&(c<500)).sum()),high_regret=float(np.maximum(bc-c,0)[bc>=500].sum()/100));N.save_csv(cp,pd.DataFrame([dict(month=m,policy='joint',latency=-2,**r)]));print('MIXED CASH',m,r['net'],r['gross_loss'],r['late'],flush=True)
 # Route tests: fixed and mixed same dynamic policy; also standalone joint mixed for ablation.
 for name,mode,pred,lats in [('chain_route',13,combined,[0,250,1000,-2]),('joint_capital_mixed',12,joint,[-2])]:
  fp=D/f'fresh_{m:02}_{name}.csv';old=[] if not fp.exists() else pd.read_csv(fp).to_dict('records');done={(r['period'],r['key'],r['latency']) for r in old};
  for typ,lo,hi in cohorts:
   key=dates[lo];end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1)
   for lat in lats:
    if (typ,key,lat) in done:continue
    o,r=run_mixed(q,n,f,s,z,a,pred,mode,lat,1,lo,hi,int(f[lo]),end,100);r['sequence_authority_events']=r.pop('unused',0);old.append(dict(month=m,period=typ,key=key,policy=name,latency=lat,**r));N.save_csv(fp,pd.DataFrame(old))
  print('CHAIN FRESH',m,name,len(old),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[2:]):
  if sys.argv[1]=='train':train_table(m)
  else:chain_test(m)
