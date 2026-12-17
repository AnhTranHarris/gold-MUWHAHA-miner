import os
os.environ['OPENBLAS_NUM_THREADS']='1';import numpy as np,pandas as pd,sys,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl20');P=Path('/tmp/aovl17');V=Path('/tmp/aovl16');Q=np.dtype([('t','i8'),('b','i4'),('a','i4')]);D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);S=np.dtype([('d','i4'),('f','i4'),('valid','i4'),('b','i4'),('s','i4'),('delta1','i4'),('delta5','i4'),('eligible','i4'),('x','f4',(72,))])
def verify(m,paired=False):
 prefix="pass_" if paired else ""
 z=np.load(O/f'{prefix}decisions{m}.npz');d=z['d'];df=pd.read_csv(O/f'{prefix}monthly_{m}.csv');r=np.fromfile(P/f'm{m}.rows',D);qpath=V/f'raw/month{m:02}.bin';q=np.memmap(qpath,Q,'r');if_unused=0;
 if paired:assert np.array_equal(z['f'],r['f']);
 assert np.array_equal(z['f'],r['f']);assert np.array_equal(d[0],r['f']-1);keys=[k[:-2] for k in z.files if k.endswith('_i')];fill=np.unique(np.concatenate([d[z[k+'_k'],z[k+'_i']]+1 for k in keys]));fill.astype('i4').tofile(T/f'{prefix}qa{m}.f');subprocess.run([str(T/'audit'),str(qpath),str(T/f'{prefix}qa{m}.f'),str(T/f'{prefix}qa{m}.g')],check=True,stdout=subprocess.DEVNULL);g=np.fromfile(T/f'{prefix}qa{m}.g','i4').reshape(-1,3);count=0;comp=0
 # Validate stage clocks independently from raw times, on a bounded random sample and all executed delayed fills.
 rng=np.random.default_rng(19000+m);n=len(r);sample=rng.choice(n,min(1500,n),False);sample=np.unique(np.r_[sample,*[z[k+'_i'][z[k+'_k']>0] for k in keys]])
 for k,ms,ev in ([] if paired else [(1,250,4),(2,1000,12)]):
  base=r['f'][sample]-1;expected=np.minimum(np.minimum(base+ev,len(q)-1),np.searchsorted(q['t'],q['t'][base]+ms,'left'));expected=np.maximum(base+1,expected);assert np.array_equal(d[k,sample],expected)
 for key in keys:
  mode,name=key.split('_',1);row=df[(df.schedule==int(mode))&(df.model==name)].iloc[0];i=z[key+'_i'];s=z[key+'_s'];k=z[key+'_k'];di=d[k,i];f=di+1;assert np.all((s==0)|(s==1));assert len(np.unique(i))==len(i)==len(np.unique(f));assert np.all(q['t'][f]-q['t'][di]<=2000);assert np.all(q['t'][di]-r['dt'][i]<=2000);order=np.argsort(di);ends=np.sort(q['t'][f]+30000);assert (np.arange(len(i))-np.searchsorted(ends,q['t'][di[order]],'left')).max(initial=0)<3;G=g[np.searchsorted(fill,f)];v=G[:,0]>0;Y=G[np.arange(len(i)),1+s];U=G[np.arange(len(i)),2-s];w=v&(Y>0);ex=v&((Y>0)!=(U>0));b=s==0;actual=dict(trades=len(i),wins=int(w.sum()),net_cents=int(Y[v].sum(dtype='i8')),strict=int(v.sum()),unknown=int((~v).sum()),losses=int((v&(Y<0)).sum()),zero=int((v&(Y==0)).sum()),gross_profit=int(Y[w].sum(dtype='i8')),gross_loss=int(Y[v&(Y<0)].sum(dtype='i8')),exclusive=int(ex.sum()),exclusive_correct=int((ex&w).sum()),regret=int(np.maximum(U[v]-Y[v],0).sum(dtype='i8')),buy_trades=int(b.sum()),buy_wins=int((b&w).sum()),buy_net=int(Y[b&v].sum(dtype='i8')),sell_trades=int((~b).sum()),sell_wins=int((~b&w).sum()),sell_net=int(Y[~b&v].sum(dtype='i8')),stage1=int((k==1).sum()),stage2=int((k==2).sum()))
  for a,vv in actual.items():assert int(row[a])==vv,(m,key,a,row[a],vv)
  count+=1;comp+=len(actual)
 pd.DataFrame([dict(month=m,unique_raw_paths=len(fill),stage_clock_checks=0 if paired else len(sample)*2,scorecards=count,metric_comparisons=comp)]).to_csv(O/f'{prefix}verification_{m}.csv',index=False);print('QA',m,len(fill),count,flush=True)
if __name__=='__main__':verify(int(sys.argv[1]),len(sys.argv)>2)
