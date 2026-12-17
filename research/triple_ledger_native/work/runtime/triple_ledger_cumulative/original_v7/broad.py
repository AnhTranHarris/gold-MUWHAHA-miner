"""Broader executed-population specialist: soft structural prototypes plus conditional switch model.
Use actual selected-side outcomes, positive-only virtual labels, and separately marked forensic deltas.
"""
import fit
from fit import np,pd,joblib,Path,R,U,O,T,P,StandardScaler,reg
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics.pairwise import euclidean_distances
B=Path('/tmp/aovl7/broad_run');B.mkdir(exist_ok=True)
# Distinct model vocabulary: coarse structural location, curvature, reversal and occupancy across both quote sides.
cols=np.r_[np.arange(12),[66+24*w+12*s+j for w in range(8) for s in range(2) for j in [1,3,5,6,8,9]],np.arange(258,278)]
def read(m):
 a,o,x=fit.load(m);b=np.fromfile(P/f'm{m}_Dual_broad.bin',U);return a,b,o,x
# Soft assignments use training-only cluster centers. Membership weights are normalized for every observation.
def memberships(x,sc,km):
 z=np.clip(sc.transform(x[:,cols]),-5,5);D=euclidean_distances(z,km.cluster_centers_,squared=True);j=np.argpartition(D,3,axis=1)[:,:4];d=np.take_along_axis(D,j,axis=1);w=np.exp(-(d-d.min(1,keepdims=True))/np.maximum(1.,d.mean(1,keepdims=True)*.15));w/=w.sum(1,keepdims=True);return j,w

def train():
 X=[];Y=[];S=[];rng=np.random.default_rng(2271)
 for m in range(1,5):
  a,b,o,x=read(m);i=np.flatnonzero((b['side']>=0)&(a['valid']>0));i=np.sort(rng.choice(i,min(22000,len(i)),replace=False));X.append(x[i]);Y.append(a['y'][i]);S.append(b['side'][i]);print('broad training',m,len(i),flush=True)
 x=np.concatenate(X);y=np.concatenate(Y);s=np.concatenate(S);del X,Y,S
 sc=StandardScaler().fit(x[:,cols]);z=np.clip(sc.transform(x[:,cols]),-5,5);km=MiniBatchKMeans(n_clusters=96,batch_size=2048,n_init=1,max_iter=20,random_state=2271).fit(z[::2]);j,w=memberships(x,sc,km);n=len(x);v=y[np.arange(n),s];alt=y[np.arange(n),1-s];best=y.argmax(1);perfect=(y.max(1)>0)&(y[:,0]!=y[:,1]);masses=np.zeros((96,2,6));glob=np.zeros((2,6));mods={}
 # Per side: actual count / win / utility, perfect-positive count / side indicator, actual direction switch oracle separate.
 for side in range(2):
  k=s==side;weight=np.minimum(4.,1+np.abs(y[:,1]-y[:,0])/100.);g=np.column_stack([k,k*(v>0),k*np.arcsinh(v/100.),perfect*weight,perfect*weight*(best==side),np.zeros(n)]);glob[side]=g.sum(0)
  for p in range(4):np.add.at(masses[:,side,:],j[:,p],w[:,p,None]*g)
  t=np.column_stack([(alt[k]>0).astype('f4')-(v[k]>0).astype('f4'),np.arcsinh((alt[k]-v[k])/100.)]);mods[side]=[reg(x[k],t[:,q],2271+side*10+q) for q in range(2)]
  print('broad fit',side,int(k.sum()),flush=True)
 h=dict(sc=sc,km=km,masses=masses,glob=glob,mods=mods,n=n,perfect=int(perfect.sum()));joblib.dump(h,O/'broad_heads.joblib');pd.DataFrame([dict(rows=n,actual_buy=int((s==0).sum()),actual_sell=int((s==1).sum()),perfect_positive_unique=int(perfect.sum()),prototypes=96)]).to_csv(O/'broad_training_receipt.csv',index=False);return h

def score(m,h):
 a,b,o,x=read(m);n=len(a);j,w=memberships(x,h['sc'],h['km']);p=np.zeros((n,14),'f4');s=np.where(b['side']>=0,b['side'],(b['score']>0).astype(int));local=(h['masses'][j]*w[:,:,None,None]).sum(1);g=h['glob'];
 for k in range(2):
  z=local[:,k,:];p[:,k]=(z[:,1]+50*g[k,1]/g[k,0])/(z[:,0]+50);p[:,2+k]=(z[:,2]+50*g[k,2]/g[k,0])/(z[:,0]+50);p[:,4+k]=(z[:,4]+80*g[k,4]/g[k,3])/(z[:,3]+80)
  ix=np.flatnonzero(s==k);p[ix,8:10]=np.column_stack([h0.predict(x[ix]) for h0 in h['mods'][k]]);# local relative actual estimates (opportunity/utility) for alternate side, assigned below
 for k in range(2):
  ix=np.flatnonzero(s==k);p[ix,6]=p[ix,1-k]-p[ix,k];p[ix,7]=p[ix,3-k]-p[ix,2+k]
 p[:,10]=b['score'];p[:,11]=o[0]['score'];p[:,12]=o[2]['score'];p[:,13]=o[3]['score'];assert np.isfinite(p).all();p.tofile(B/f'heads{m}.bin');print('broad scored',m,len(p),flush=True)
if __name__=='__main__':
 h=joblib.load(O/'broad_heads.joblib') if (O/'broad_heads.joblib').exists() else train()
 for m in range(1,10):
  if not (B/f'heads{m}.bin').exists():score(m,h)
