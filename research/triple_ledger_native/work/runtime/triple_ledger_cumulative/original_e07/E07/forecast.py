"""Previous-month model fitting; the runtime consumes only scores, never labels."""
import sys,pathlib
D=pathlib.Path(__file__).resolve().parent;R=D.parent;sys.path.insert(0,str(R/'early_exit_e01'))
from train import qload,C,P,I,np,pd,lgb,hashlib,V,PINS
T=pathlib.Path('/tmp/early_e07');E=pathlib.Path('/tmp/early_e01');G=C.CDLL(str(T/'geometry.so'));G.geom.argtypes=[P,I,P,P,I,P,P,P]
def geometry(m):
 p=T/f'geo{m:02}.npy'
 if p.exists():return np.load(p,mmap_mode='r')
 q=qload(m);assert hashlib.file_digest((pathlib.Path('/tmp/whatif_raw')/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==PINS[f'month{m:02}.bin'];a=np.load(E/f'target{m:02}.npz');v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];o=a['off'];j=a['j'];x=np.empty((len(j),24),'f4');G.geom(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,len(f),o.ctypes.data,j.ctypes.data,x.ctypes.data);assert np.isfinite(x).all();np.save(p,x);return x

def train(m):
 p=T/f'pred{m:02}.npz'
 if p.exists():return
 a=np.load(E/f'target{m:02}.npz');x=a['x'];j=a['j'];off=a['off'];pred=np.zeros((len(j),2,4),'f4');pred[:,:,2]=1;rows=[]
 if m>=3:
  b=np.load(E/f'target{m-1:02}.npz');valid=b['valid'];bx=b['x'][valid];yy=b['y'][valid];ids=b['i'][valid];tail=np.load(E/f'tail_labels{m-1:02}.npz')['y'][valid,0];assert np.isfinite(tail).all();gx=geometry(m);gb=geometry(m-1)[valid];fx=np.column_stack((x,gx));fb=np.column_stack((bx,gb));
  for kind in [0,1]:
   X=bx if kind==0 else fb;Z=x if kind==0 else fx
   for side in [0,1]:
    tr=bx[:,16]==side;te=x[:,16]==side;w=1/np.bincount(ids[tr])[ids[tr]];w*=len(w)/w.sum()
    # identical capacity and labels, only geometry differs.
    for k,(obj,y) in enumerate([('regression',np.clip(yy[:,0],-10,10)),('regression',np.clip(yy[:,1],-10,10)),('binary',yy[:,2]),('regression',np.clip(tail,0,20))]):
     ds=lgb.Dataset(X[tr],label=y[tr],weight=w);model=lgb.train(dict(objective=obj,verbosity=-1,num_threads=3,learning_rate=.15,num_leaves=15,min_data_in_leaf=200,lambda_l2=5,force_col_wise=True,seed=71,deterministic=True),ds,num_boost_round=20);model.save_model(str(D/f'model_{m:02}_{kind}_{side}_{k}.txt'));pred[te,kind,k]=model.predict(Z[te],num_threads=3)
   va=a['valid'];y=a['y'][va];p0=pred[va,kind];t=np.load(E/f'tail_labels{m:02}.npz')['y'][va,0];rows.append(dict(month=m,kind=kind,labeled=len(y),brier=np.mean((p0[:,2]-y[:,2])**2),cash_mae=np.mean(np.abs(p0[:,0]-y[:,0])),tail_mae=np.mean(np.abs(p0[:,3]-t))))
 np.savez(T/f'pred{m:02}.tmp.npz',off=off,j=j,pred=pred);(T/f'pred{m:02}.tmp.npz').replace(p);pd.DataFrame(rows,columns=['month','kind','labeled','brier','cash_mae','tail_mae']).to_csv(D/f'cal_{m:02}.csv',index=False);print('FIT',m,len(j),rows,flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):train(m)
