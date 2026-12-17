import pathlib,sys,ctypes as C,zipfile
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'HybridGate_H04_EXECUTABLE_ECONOMICS'));import research as old
lib=C.CDLL(str(D/'atlas.so'));P=C.c_void_p;lib.atlas.argtypes=[P,C.c_int,P,P,C.c_int,P];ptr=lambda a:a.ctypes.data

def run(m):
 rows=[];qa=0
 for c in old.CONFIGS+['source anchors']:
  if c!='source anchors':q,f,s,r=old.read(m,c)
  else:
   q=old.raw(m);p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
   with zipfile.ZipFile(p) as z:
    n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','entry_time_msc','entry_bid_usd','entry_ask_usd','side']);f=(a.entry_quote_ordinal.to_numpy()-1).astype('i4');s=(a.side=='SELL').to_numpy().astype('i1');assert np.array_equal(q['t'][f],a.entry_time_msc);assert np.array_equal(q['b'][f],np.rint(a.entry_bid_usd*100)) and np.array_equal(q['a'][f],np.rint(a.entry_ask_usd*100))
  out=np.zeros((len(f),3,16),'i4');lib.atlas(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(out));
  # Independent scalar checks on strict paths, 120 sampled trades per schedule/month.
  rng=np.random.default_rng(m);i0=rng.choice(len(f),min(120,len(f)),replace=False)
  for i in i0:
   u=f[i];t=q['t'][u];end=np.searchsorted(q['t'],t+30000,side='right')-1;strict=end>u and end+1<len(q) and np.max(np.diff(q['t'][u:end+2]))<=2000
   if not strict:assert not out[i,:,0].any();qa+=1;continue
   v=(q['b'][u]-q['a'][u:end+1]-2 if s[i] else q['b'][u:end+1]-q['a'][u]-2);cost=max(10,int(q['a'][u]-q['b'][u]+2))
   for a,age in enumerate([0,5000,15000]):
    j=np.searchsorted(q['t'][u:end+1],t+age);z=out[i,a];
    if j>=len(v)-1:assert z[0]==0;continue
    w=v[j+1:];hit=np.flatnonzero((w>=max(cost,v[j]+cost))|(w<=v[j]-cost));race=0 if len(hit)==0 else 1 if w[hit[0]]>=max(cost,v[j]+cost) else 2
    assert z[0]==1 and z[1]==(2 if v[j]>0 else 1 if (v[:j+1]>0).any() else 0) and z[2]==cost and z[3]==v[j] and z[4]==v[:j+1].max() and z[5]==v[:j+1].min() and z[6]==w.max() and z[7]==w.min() and z[8]==race and z[10]==(w>0).sum() and z[11]==len(w) and z[13]==(w>=cost).sum();qa+=12
  for a,age in enumerate([0,5000,15000]):
   z=out[:,a];
   for side in [-1,0,1]:
    for st in [-1,0,1,2]:
     for bucket in [-1,0,1,2]:
      mask=(z[:,0]==1)&((s==side) if side>=0 else True)&((z[:,1]==st) if st>=0 else True)&((np.digitize(z[:,2],[20,30])==bucket) if bucket>=0 else True);w=z[mask];n=len(w)
      if not n:continue
      rows.append(dict(month=m,config=c,age=age,side=side,state=st,cost_bucket=bucket,n=n,positive=int((w[:,6]>0).sum()),one_cost=int((w[:,6]>=w[:,2]).sum()),three_cost=int((w[:,6]>=3*w[:,2]).sum()),fav_first=int((w[:,8]==1).sum()),adv_first=int((w[:,8]==2).sum()),sustain1=int((w[:,9]>=1000).sum()),sustain3=int((w[:,9]>=3000).sum()),peak_sum=int(w[:,6].sum()),worst_sum=int(w[:,7].sum()),cost_sum=int(w[:,2].sum()),pos_quotes=int(w[:,10].sum()),quotes=int(w[:,11].sum()),terminal_sum=int(w[:,14].sum())))
 pd.DataFrame(rows).to_csv(D/f'atlas_{m}.csv',index=False);(D/f'atlas_qa_{m}.txt').write_text(str(qa));print(m,qa,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
