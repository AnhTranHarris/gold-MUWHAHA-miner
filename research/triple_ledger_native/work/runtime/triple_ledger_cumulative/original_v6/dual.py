"""Dual ledger research. All inputs to decisions are past-only; y is used only for training/grade or matured online updates."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']: os.environ[k]='3'
import numpy as np,pandas as pd,joblib,json,hashlib,subprocess
from pathlib import Path
from lightgbm import LGBMClassifier,LGBMRegressor
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import StandardScaler
O=Path(__file__).parent; T=Path('/tmp/aovl6'); P=Path('/tmp/aovl5'); V=O.parent/'AOVL30_v4'; V5=O.parent/'AOVL30_v5'; W=Path('/tmp/aovl2/work')
D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]); th=json.loads((V/'competing_selection.json').read_text())['thresholds']['Competing_opportunity']['0.25']; cutoff=int(np.datetime64('2026-05-21','ms').astype('int64')); auc=joblib.load(V5/'authority.joblib')
def load(m): return dict(np.load(P/f'pred{m}.npz'))
def feats(a,m):
 i=a['i']; r=np.memmap(W/f'rows{m:02}.bin',D,'r'); d=np.memmap(T/f'decision{m:02}.bin','f4','r').reshape(-1,180)[i]; q=np.memmap(P/f'seq{m:02}.bin','f4','r').reshape(-1,210); cols=[35*k+j for k in range(6) for j in [0,3,5,6,8,9,11,12,13,18,19,20,24,25]]; old=[16*k+j for k in range(12) for j in [0,1,6,8,9,10,11,14]]; x=np.column_stack([a['base'],a['opp'],a['diff'],a['ps'],a['context'],r['x'][i][:,old],q[i][:,cols],d]); return np.nan_to_num(x,nan=0,posinf=0,neginf=0).astype('f4')
def fixed(a):
 # exact same pending-slot rule as v4
 side=(a['base']>.5).astype(int); sc=a['opp'][np.arange(len(side)),side]; selected=np.zeros(len(side),bool); slots=[-1]*3
 for i in np.flatnonzero(sc>=th):
  k=next((j for j in range(3) if slots[j]<a['dt'][i]),-1)
  if k<0:continue
  if a['t'][i]-a['dt'][i]>2000:slots[k]=a['dt'][i]+2000;continue
  selected[i]=True;slots[k]=a['t'][i]+30000
 return side,sc,selected

def basis(a):return np.column_stack([a['base'],a['diff'],a['ps'][:,:3],a['ps'][:,4]-a['ps'][:,3],a['opp'][:,1]-a['opp'][:,0]])
# Independent supervised heads, with nonlinear bounded basis and regularized closed-form regression.
# Avoid repeated tree fitting; save each head before replay.
def transform(x,sca):
 z=np.clip(sca.transform(x),-5,5); return np.column_stack([np.ones(len(z),dtype='f4'), z, np.tanh(z), np.minimum(z*z,9)]).astype('f4')
def ridge(x,y,reg=350.):
 return np.linalg.solve((x.T@x).astype('f8')+np.eye(x.shape[1])*reg,(x.T@y).astype('f8')).astype('f4')
if not (O/'heads.joblib').exists():
 X=[];Y=[];S=[];rng=np.random.default_rng(261127)
 for m in range(1,5):
  a=load(m); s,sc,sel=fixed(a); ix=np.flatnonzero(sel&a['v'][:,1]);ix=np.sort(rng.choice(ix,min(18000,len(ix)),replace=False)); X.append(feats(a,m)[ix]);Y.append(a['y'][ix,:,1]);S.append(s[ix]);print('train rows',m,len(ix),flush=True)
 x=np.concatenate(X);y=np.concatenate(Y);s=np.concatenate(S);del X,Y,S
 sca=StandardScaler().fit(x); z=transform(x,sca);models={};counts={}
 for side in range(2):
  j=s==side;counts[f'actual_{side}']=int(j.sum()); targets=np.column_stack([y[j,side]>0,np.arcsinh(y[j,side]/100.)]).astype('f4');models[f'a{side}']=ridge(z[j],targets);print('actual',side,counts,flush=True)
 j=(y.max(1)>0)&(y[:,0]!=y[:,1]);counts['perfect']=int(j.sum());label=(y[j,1]>y[j,0]); weights=np.sqrt(1+np.minimum(np.abs(y[j,1]-y[j,0])/100.,4)).astype('f4');
 for side in range(2):models[f'v{side}']=ridge(z[j]*weights[:,None],(label==side).astype('f4')*weights,500.)
 # label-free context projections, using a small learned representation rather than expensive all-feature clustering
 kmeans=MiniBatchKMeans(n_clusters=64,batch_size=1024,n_init=1,max_iter=12,random_state=732).fit(np.clip(sca.transform(x[::8])[:,:110],-5,5));joblib.dump(dict(models=models,scaler=sca,clusters=kmeans,counts=counts),O/'heads.joblib');(O/'training_receipt.json').write_text(json.dumps(counts,indent=2));print('fit done',flush=True)
H=joblib.load(O/'heads.joblib'); models=H['models']
# binary row layout exactly matches C++: timestamps, ordinal, valid, fixed selection, groups, current model outputs, future labels (read only after maturity)
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
def precompute(m):
 a=load(m);x=feats(a,m);s,sc,sel=fixed(a); n=len(s);out=np.zeros(n,R); out['dt']=a['dt'];out['t']=a['t'];out['f']=a['f'];out['valid']=a['v'][:,1];out['sel']=sel;out['base_side']=s;out['y']=a['y'][:,:,1];p=out['p'];p[:,0]=a['base'];p[:,1:3]=a['opp'];zfit=transform(x,H['scaler']); aa=[zfit@models[f'a{k}'] for k in range(2)];p[:,3:5]=np.clip(np.column_stack([u[:,0] for u in aa]),0.01,0.99);p[:,5:7]=np.column_stack([u[:,1] for u in aa]);p[:,7:9]=np.clip(np.column_stack([zfit@models[f'v{k}'] for k in range(2)]),.01,.99);del zfit;z=np.clip(auc['scaler'].transform(basis(a)),-6,6);p[:,9]=auc['fit']['Static_fusion'].predict_proba(z)[:,1];p[:,10]=a['ps'][:,0];p[:,11]=a['ps'][:,1];g=out['group'];g[:,0]=0;vol=np.digitize(a['context'][:,0],auc['volcuts']);tr=np.where(a['context'][:,1]<-auc['trendcut'],0,np.where(a['context'][:,1]>auc['trendcut'],2,1));g[:,1]=1+(a['hour']//4)*9+vol*3+tr;g[:,2]=55+H['clusters'].predict(np.clip(H['scaler'].transform(x)[:,:110],-5,5)); # distinct fine state and explicit model disagreement
 g[:,3]=119+vol*16+(p[:,0]>.5)*8+(p[:,9]>.5)*4+(p[:,10]>.5)*2+(p[:,11]>.5);g[:,4]=167+(a['hour']//4)*16+(p[:,0]>.5)*8+(p[:,3]>p[:,4])*4+(p[:,5]>p[:,6])*2+(p[:,7]>p[:,8]);assert g.max()<263
 out.tofile(T/f'input{m}.bin'); print('scored',m,n,int(sel.sum()),flush=True)
if __name__=='__main__':
 for m in range(1,10):
  if not (T/f'input{m}.bin').exists():precompute(m)
