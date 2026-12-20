"""Learn role-specific cooperation reliability from complete earlier chronological
validation populations using previously accumulated sufficient statistics.
No repeated raw extraction, no future holdout fitting and no opportunity rejection."""
import pathlib,struct,json,numpy as np
P=pathlib.Path(__file__).parent;W=[228,324,180,192,72,64,60,370,84,140]
def read(path):
 with open(path,'rb') as f:
  n=struct.unpack('<i',f.read(4))[0];a=[]
  for k in range(n):
   w=struct.unpack('<i',f.read(4))[0];a.append(np.frombuffer(f.read(16*(w+1)*4),'<f4').reshape(16,w+1).astype('d'))
 return a
def weights(fitbank,prior_months,output):
 a=read(P/fitbank);data=[np.load(P/'results'/f'stats{m:02}.npz') for m in prior_months];regret=np.zeros((10,8))
 for k in range(10):
  A=sum(x[f'A{k}'] for x in data);B=sum(x[f'B{k}'] for x in data);c=a[k][:8]-a[k][8:]
  # Same paired target variance for every family; Y'Y cancels from the comparison.
  regret[k]=(np.einsum('ij,jk,ik->i',c,A,c)-2*np.einsum('ij,ji->i',c,B[:,:8]-B[:,8:]))/A[0,0]
 # Stable weights from earlier paired evidence, with floor: every expert stays connected.
 # Units differ; temperature is fixed by economic/probability role, not fitted on test.
 temp=np.array([.08,.01,.01,.01,.02,.08,.01,.08])
 z=np.exp(-np.minimum(8,(regret-regret.min(0))/temp));prob=z/z.sum(0)
 weights=.8*(.35/10+.65*prob)
 np.asarray(weights,'<f4').tofile(P/output)
 (P/(output+'.json')).write_text(json.dumps({'out_of_fit_bank':fitbank,'calibration_months':prior_months,'paired_error_minus_constant':regret.tolist(),'weights':weights.tolist(),'source_specific_mass':.2,'all_experts_nonzero':bool((weights>0).all())},indent=2))
for a,b,c in [('jan.bin',[2],'janfeb.bin.weights'),('janfeb.bin',[6,7],'four.bin.weights')]:weights(a,b,c)
