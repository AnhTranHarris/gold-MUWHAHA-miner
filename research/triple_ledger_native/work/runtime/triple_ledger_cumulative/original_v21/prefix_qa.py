import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import sys,subprocess,zipfile,io,hashlib
import numpy as np,pandas as pd
from research import load,O,T,V20,payload,forecast_metrics
ROOT=Path('/mnt/data');P=Path('/tmp/aovl17');V=Path('/tmp/aovl16');A=Path('/tmp/aovl18')
def raw_label_qa():
 rows=[];marg=[];rng=np.random.default_rng(210046)
 for m in range(1,10):
  r,p,q=load(m);n=len(r);v=r['valid']>0;ix=rng.choice(np.flatnonzero(v),200,False);label=np.memmap(A/f'm{m}.y','f4','r',shape=(n,24));x=np.memmap(A/f'm{m}.x','f4','r',shape=(n,96));assert np.array_equal(label[v][:,[5,17]],r['y'][v]);nl=0;nx=0
  for i in ix:
   f=int(r['f'][i]);d=f-1;end=np.searchsorted(q['t'],q['t'][f]+30000,'right');t=q['t'][f+1:end]-q['t'][f];g=np.column_stack([q['b'][f+1:end]-q['a'][f]-2,q['b'][f]-q['a'][f+1:end]-2]);assert len(g)>0
   out=[]
   for s in range(2):
    a=g[:,s];first=np.flatnonzero(a>0);first20=np.flatnonzero(a>20);peak=int(np.argmax(a));hs=[a[t<=h].max() if (t<=h).any() else q['b'][f]-q['a'][f]-2 for h in [1000,3000,5000,10000,20000,30000]];out.extend(hs+[t[first[0]]/31000 if len(first) else 1,t[first20[0]]/31000 if len(first20) else 1,t[peak]/30000,min(0,a[:peak+1].min()),np.mean(a>0),min(0,a.min())])
   assert np.allclose(label[i],out,atol=1e-6,rtol=1e-6);nl+=24
   lag=[max(0,d-k) for k in [1,2,3,4,6,8,12,16,24,32,48,64,96,128,256,512]];lag+=[max(0,np.searchsorted(q['t'][:d+1],q['t'][d]-k,'right')-1) for k in [125,250,500,1000,2000,5000,15000,30000]];j=np.array(lag);scale=1+q['a'][d]-q['b'][d];xx=np.column_stack([np.arcsinh((q['b'][d]-q['b'][j])/scale),np.arcsinh((q['a'][d]-q['a'][j])/scale),np.arcsinh((q['a'][d]-q['b'][d]-q['a'][j]+q['b'][j])/scale),np.log1p(q['t'][d]-q['t'][j])/12]).ravel();assert np.allclose(x[i],xx,atol=2e-6,rtol=2e-6);nx+=96
  rows.append(dict(month=m,strict_peaks=int(v.sum()),sample_paths=len(ix),label_checks=nl,causal_morphology_checks=nx))
  if m>=2:
   z=np.concatenate([np.load(O/f'train{k}.npz')['y'] for k in range(max(1,m-2),m)]);pr=payload(z).mean(0);truth=payload(label[v]);a,b,c=forecast_metrics(np.broadcast_to(pr,truth.shape),truth);marg.append(dict(month=m,n=len(truth),horizon_brier=a/(len(truth)*12),joint_brier=b/len(truth),joint_logloss=c/len(truth),terminal_brier=np.square(truth[:,[5,11]]-pr[[5,11]]).mean()))
 pd.DataFrame(rows).to_csv(O/'morphology_qa.csv',index=False);pd.DataFrame(marg).to_csv(O/'unconditional_forecast.csv',index=False)

def prefix_qa():
 rows=[]
 for m in [8,9]:
  r,p,q=load(m);rp=str(P/f'm{m}.rows');qp=str(V/f'raw/month{m:02}.bin');prefix=[1200000,2400000];z=[]
  for k in prefix:
   path=T/f'dur_prefix_{m}_{k}.bin';subprocess.run([str(T/'duration'),rp,qp,str(path),str(k)],check=True,stdout=subprocess.DEVNULL);z.append(np.memmap(path,'f4','r').reshape(-1,60))
  assert np.array_equal(z[0],z[1][:len(z[0])]);count=z[0].size;del z
  for k in prefix:(T/f'dur_prefix_{m}_{k}.bin').unlink()
  # Independent current-quote truncation; earlier-month resampling banks are identical.
  qpath=T/'prefix_raw.bin';rpath=T/'prefix_rows.bin';q[:prefix[0]].tofile(qpath);rr=r[r['f']+4<prefix[0]];rr.tofile(rpath);base=T/'prefix_renewal';args=[str(T/'renewal'),str(rpath),str(qpath),str(base)]+[str(V/f'raw/month{k:02}.bin') for k in [m-1,m-2]];subprocess.run(args,check=True,stdout=subprocess.DEVNULL);out=np.load(O/f'renewal_table{m}.npz');assert np.array_equal(np.fromfile(str(base)+'.states','u2'),out['state'][:len(rr)]);assert np.array_equal(np.fromfile(str(base)+'.waitstates','u2'),out['waitstate'][:len(rr)]);assert np.array_equal(np.fromfile(str(base)+'.table','f4').reshape(2,972,14),out['table']);rows.append(dict(month=m,duration_feature_checks=count,renewal_state_checks=2*len(rr),renewal_table_checks=2*972*14));
  for f in [qpath,rpath,*[Path(str(base)+x) for x in ['.states','.waitstates','.table']]]:f.unlink()
 pd.DataFrame(rows).to_csv(O/'prefix_qa.csv',index=False)

def parent_qa():
 rows=[];arc=ROOT/'AOVL30_v20_quote_event_sequential_research.zip';count=0
 with zipfile.ZipFile(arc) as z:
  base='AOVL30_v20/';manifest=z.read(base+'SHA256SUMS').decode().splitlines();
  for line in manifest:
   h,name=line.split(maxsplit=1);name=name.lstrip('*');assert hashlib.sha256(z.read(base+name)).hexdigest()==h;count+=1
  for name in ['research.py','router.cpp','audit.cpp']:
   assert (V20/name).read_bytes()==z.read(base+name)
  for m in range(1,10):
   b=np.load(io.BytesIO(z.read(base+f'packed{m}.npz')));a=np.load(V20/f'decisions{m}.npz');f=b['f'];d=np.vstack([f-1,f-1+b['delta'].astype('i4')]);assert np.array_equal(f,a['f']) and np.array_equal(d,a['d']);kcount=2
   for mode in [0,1]:
    for model in ['parent','R131_joint']:
     k=f'{mode}_{model}';u=np.unpackbits(b[k],axis=1,count=len(f));c=u[0]+2*u[1]+4*u[2];i=np.flatnonzero(c);assert np.array_equal(i,a[k+'_i']);assert np.array_equal(((c[i]-1)%2).astype('i1'),a[k+'_s']);assert np.array_equal(((c[i]-1)//2).astype('i1'),a[k+'_k']);kcount+=3
   rows.append(dict(month=m,array_checks=kcount))
 pd.DataFrame(rows).to_csv(O/'parent_decision_qa.csv',index=False);(O/'parent_manifest_receipt.txt').write_text(f'{count} manifest hashes verified; helper, router, auditor match sealed archive\n')
if __name__=='__main__':
 parent_qa();raw_label_qa();prefix_qa();print('prefix, parent and morphology QA complete')
