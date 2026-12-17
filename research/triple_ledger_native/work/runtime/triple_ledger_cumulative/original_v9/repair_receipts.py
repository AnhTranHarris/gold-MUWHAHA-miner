"""Recover missing September calibration and prefix receipt; compare to immutable saved directions."""
from adaptive import *
mode=0;m=9;w=np.load(O/f'coeff_{mode}_{m}.npz')['coef'];k=prep(m,mode,w);a,b,s,score,p,path=k;prev=prep(m-1,mode,w);n=int((prev[1]['side']>=0).sum());cal=[];qa=[]
for typ,name in enumerate(['R35_margin_memory','R35_corrective_memory']):
 lo=float(prev[3].min())-.5;hi=float(prev[3].max())+.5
 for _ in range(16):
  mid=(lo+hi)/2
  if (call(prev,mid,typ)>=0).sum()>n:lo=mid
  else:hi=mid
 th=hi;o=call(k,th,typ)
 with np.load(O/f'adaptive_decisions_{mode}_{m}.npz',allow_pickle=False) as z:
  choose=np.unpackbits(z[name+'_chosen'])[:len(a)].astype(bool);sell=np.unpackbits(z[name+'_sell'])[:len(a)].astype(bool);assert np.array_equal(np.where(choose,sell,-1),o)
 cap=4000;aa=a[:cap].copy();aa['y'][aa['t']+32000>aa['dt'][-1]]=99999;xx=path[:cap].copy();xx[aa['t']+32000>aa['dt'][-1]]=99999;assert np.array_equal(call((aa,b[:cap],s[:cap],score[:cap],p[:cap],xx),th,typ),o[:cap]);cal.append(dict(schedule=mode,month=m,model=name,threshold=th,trades=int((o>=0).sum())));qa.append(dict(schedule=mode,month=m,model=name,comparisons=cap));print(name,th,int((o>=0).sum()),flush=True)
for fn,rows in [('adaptive_calibration_0.csv',cal),('adaptive_qa_0.csv',qa)]:
 x=pd.read_csv(O/fn);x=pd.concat([x[x.month!=9],pd.DataFrame(rows)],ignore_index=True);x.to_csv(O/fn,index=False)
