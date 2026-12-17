import os,subprocess,hashlib
import numpy as np,pandas as pd
from fit import R,U,T,P,O
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);rng=np.random.default_rng(802);receipts=[]
for m in range(1,10):
 a=np.fromfile(P/f'input{m}.bin',R);q=np.memmap(f'/tmp/aovl2/raw/month{m:02}.bin',Q,'r');tt=np.array(q['t']);v=np.fromfile(T/f'm{m}.stress','i4').reshape(-1,3,3);count=0
 for i in rng.choice(len(a),100,replace=False):
  z=a[i];f=z['f'];assert q[f-1]['t']==z['dt'] and q[f]['t']==z['t']
  for k,delay in enumerate((100,250,500)):
   j=max(f,int(np.searchsorted(tt,z['dt']+delay,'left')));valid=False
   if j<len(q) and tt[j]-z['dt']<=2000:
    e=int(np.searchsorted(tt,tt[j]+30000,'right'));valid=e<len(q) and e>j+1 and np.diff(tt[j:e+1]).max()<=2000
    if valid:
     y=[int(q['b'][j+1:e].max()-q['a'][j]-2),int(q['b'][j]-q['a'][j+1:e].min()-2)];assert np.array_equal(y,v[i,k,1:])
   assert valid==bool(v[i,k,0]);count+=1
 receipts.append(dict(test='independent_stress_path',month=m,comparisons=count));print('stress QA',m,count,flush=True)
# Test prefix output with labels changed only where the 32s maturity time lies beyond the prefix.
cap=6000;a=np.fromfile(P/'input1.bin',R);cut=a['dt'][cap-1];a['y'][a['t']+32000>cut]=[-99999,99999];root=T/'qa_input';root.mkdir(exist_ok=True);a.tofile(root/'input1.bin')
for mode in (0,1):
 dest=T/f'qa{mode}';dest.mkdir(exist_ok=True);env=dict(os.environ,AOVL8_INPUT_ROOT=str(root)+'/',AOVL8_MONTHS='1',AOVL8_CAP=str(cap));subprocess.run([str(T/'router'),str(T)+'/',str(dest)+'/',str(mode),str(cap)],env=env,check=True,stdout=subprocess.DEVNULL);subprocess.run([str(T/'experts'),str(T)+'/',str(dest)+'/',str(mode)],env=env,check=True,stdout=subprocess.DEVNULL)
 for f in dest.glob('*.bin'):
  x=np.fromfile(f,U);b=np.fromfile(T/f'r{mode}'/f.name,U)[:cap];assert np.array_equal(x,b),f.name;receipts.append(dict(test=f'future_mutation_prefix_schedule{mode}_{f.stem}',month=1,comparisons=cap))
pd.DataFrame(receipts).to_csv(O/'qa.csv',index=False);print('QA completed',sum(z['comparisons'] for z in receipts))
