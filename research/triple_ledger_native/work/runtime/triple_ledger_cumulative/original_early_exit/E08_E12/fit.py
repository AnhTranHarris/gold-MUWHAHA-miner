import os
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,hashlib
D=pathlib.Path(__file__).resolve().parent;R=D.parent;sys.path.insert(0,str(R/'early_exit_e07'));from forecast import geometry,qload,C,P,I,np,pd,lgb,V,PINS
T=pathlib.Path('/tmp/early_e08');E=pathlib.Path('/tmp/early_e01');L=C.CDLL(str(T/'barrier.so'));L.labels.argtypes=[P,I,P,P,I,P,P,P,P];L.pressure.argtypes=[P,P,P,P,I,P]
def data(m):
 a=dict(np.load(E/f'target{m:02}.npz'));v=np.load(V/f'execution_{m:02}.npz');q=qload(m);f=v['fill_ordinal'];s=v['correct_side'];j=a['j'];ids=a['i'];off=a['off'];assert hashlib.file_digest((pathlib.Path('/tmp/whatif_raw')/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==PINS[f'month{m:02}.bin'];p=T/f'label{m:02}.npz'
 if not p.exists():
  y=np.zeros((len(j),15),'u1');valid=np.zeros((len(j),3),'u1');L.labels(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,len(f),off.ctypes.data,j.ctypes.data,y.ctypes.data,valid.ctypes.data);valid=valid.astype(bool)&a['valid'][:,None];extra=np.empty((len(j),16),'f4');L.pressure(q.ctypes.data,s.ctypes.data,ids.ctypes.data,j.ctypes.data,len(j),extra.ctypes.data);np.savez(p,y=y,valid=valid,extra=extra)
 return a,dict(np.load(p)),a['x'],geometry(m)
def key(x):return (((x[:,16].astype('i4')*4+np.digitize(x[:,0],[3,7,14]))*4+np.digitize(-x[:,1],[.3,.5,1]))*3+np.digitize(x[:,19],[-.15,.15])).astype('i4')
def table(keys,n,y,w,shrink):
 c=np.bincount(keys,weights=w,minlength=n);mu=np.average(y,axis=0,weights=w);return np.column_stack([(np.bincount(keys,weights=w*y[:,k],minlength=n)+shrink*mu[k])/(c+shrink) for k in range(y.shape[1])])
def fit(m):
 p=T/f'pred{m:02}.npz'
 if p.exists():return
 a,z,x,g=data(m);b,wz,bx,bg=data(m-1);mask=wz['valid'].all(1);yy=wz['y'][mask];ids=b['i'][mask];w=1/np.bincount(ids)[ids];w*=len(w)/w.sum();pred=np.empty((len(x),4,15),'f4');kb=key(bx[mask]);ke=key(x);tab=table(kb,96,yy,w,20);np.save(D/f'grid_{m:02}.npy',tab);pred[:,0]=tab[ke];metrics=[]
 target=yy[:,10:14]@np.array([.25,.25,.5,1.])+.5*(1-yy[:,14])+.25*yy[:,5:9].sum(1)
 for k in (1,2,3):
  X=bx[mask] if k==1 else np.column_stack((bx[mask],bg[mask])) if k==2 else np.column_stack((bx[mask],bg[mask],wz['extra'][mask]));Z=x if k==1 else np.column_stack((x,g)) if k==2 else np.column_stack((x,g,z['extra']));model=lgb.train(dict(objective='regression',verbosity=-1,num_threads=3,learning_rate=.2,num_leaves=31,min_data_in_leaf=300,lambda_l2=5,force_col_wise=True,seed=81,deterministic=True,max_bin=63),lgb.Dataset(X,label=target,weight=w),num_boost_round=8);model.save_model(str(D/f'tree_{m:02}_{k}.txt'));tr=model.predict(X,pred_leaf=True,num_threads=3);te=model.predict(Z,pred_leaf=True,num_threads=3);pr=np.zeros((len(x),15),'f4');leaf=[]
  for r in range(tr.shape[1]):
   trk=tr[:,r].astype('i4');tek=te[:,r].astype('i4');n=max(int(trk.max()),int(tek.max()))+1;t=table(trk,n,yy,w,50);leaf.append(t);pr+=t[tek]/tr.shape[1]
  pred[:,k]=pr;np.savez_compressed(D/f'leaf_{m:02}_{k}.npz',**{str(i):v for i,v in enumerate(leaf)});print('FIT',m,k,len(w),flush=True);del X,Z,tr,te,pr
 for k in range(4):
  v=pred[:,k].reshape(-1,3,5);assert (v>=0).all() and (v<=1.000001).all() and (np.diff(v[:,:,:4],axis=2)<=1e-6).all() and (np.diff(v,axis=1)>=-1e-6).all()
  for h in range(3):
   sel=z['valid'][:,h];Y=z['y'][sel,h*5:h*5+5];p0=pred[sel,k,h*5:h*5+5]
   for c in range(5):metrics.append(dict(month=m,design=k,horizon=[3,7,30][h],event=['additional_025','additional_050','additional_100','additional_200','recovery'][c],n=len(Y),observed=Y[:,c].mean(),predicted=p0[:,c].mean(),brier=np.mean((p0[:,c]-Y[:,c])**2)))
 np.savez(T/f'pred{m:02}.tmp.npz',off=a['off'],j=a['j'],pred=pred);(T/f'pred{m:02}.tmp.npz').replace(p);pd.DataFrame(metrics).to_csv(D/f'cal_{m:02}.csv',index=False);print('DONE',m,len(x),int(z['valid'].all(1).sum()),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):fit(m)
