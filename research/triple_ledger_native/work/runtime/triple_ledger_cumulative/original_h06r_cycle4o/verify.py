"""Independent Python scalar verification of exact suffix labels and checkpoint integrity."""
import pathlib,sys,numpy as np,pandas as pd,json
import importlib.util
spec=importlib.util.spec_from_file_location("dehv_full",pathlib.Path(__file__).with_name("run.py"));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);n4,h,hh,CF,D,B=mod.n4,mod.h,mod.hh,mod.CF,mod.D,mod.B
rows=[]
for m in range(1,10):
 q=h.raw(m);gaps=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];n=0;fcount=0
 for c in CF:
  z=h.load_entries(m,c);f=z['fill_ordinal'];s=z['side'];i=np.linspace(0,len(f)-1,80,dtype=int);f,s=f[i],s[i];x,o,y=n4.scan(q,f,s)
  for k,u in enumerate(f):
   end=np.searchsorted(q['t'],q['t'][u]+30000,side='right');complete=end<len(q) and gaps[end]==gaps[u];
   for a in range(n4.A):
    j=u+o[k,a];
    if o[k,a]<=0:continue
    assert q['t'][j]-q['t'][u]>=n4.AGES[a] and q['t'][j]-q['t'][u]<=n4.AGES[a]+1000 and gaps[j]==gaps[u];fcount+=1
    if not complete or j+1>=end:continue
    aa=q['b'][j+1:end]-q['a'][u]-2;bb=q['b'][u]-q['a'][j+1:end]-2;v,w=(bb,aa) if s[k] else (aa,bb);cur=q['b'][u]-q['a'][j]-2 if s[k] else q['b'][j]-q['a'][u]-2
    np.testing.assert_array_equal(y[k,a],[v.max(),w.max(),v.min(),cur]);n+=4
 rows.append(dict(month=m,independent_label_checks=n,landmark_checks=fcount));print(m,n,fcount,flush=True)
pd.DataFrame(rows).to_csv(D/'independent_qa.csv',index=False)
