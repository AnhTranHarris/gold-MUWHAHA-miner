"""H1/H2: fit only early-July original-direction native account episodes.
Four independently trained directional heads per objective; calibration windows separate.
Retain exact sampled feature/label rows and source hashes. No evaluation rows read."""
from pathlib import Path
import sys,os,ctypes as C,hashlib,json,struct
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from run_windows import TRAIN
D=Path(__file__).resolve().parent; N=D/'nativeH';sys.path.insert(0,str(N));from native_trail_bridge import DT,digest
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q=np.memmap('/tmp/hg_entryfix/raw/month07.bin',Q,'r');pin=json.loads((D/'quote_pins.json').read_text())[6];assert digest('/tmp/hg_entryfix/raw/month07.bin')==pin['sha256']
L=C.CDLL(str(N/'train_labels.so'));P=C.c_void_p;L.training_labels.argtypes=[P,C.c_int,P,C.c_int,P,P,P];L.training_labels.restype=None;L.hg_trail_set_variant.argtypes=[C.c_int,C.c_double];L.hg_trail_load_prior.argtypes=[C.c_char_p];L.hg_trail_load_prior.restype=C.c_int;L.hg_trail_prior_predict.argtypes=[C.c_int,C.c_int,P,P];L.hg_trail_prior_predict.restype=C.c_int;ptr=lambda a:a.ctypes.data
variant=int(sys.argv[1]);assert variant in (9,10);L.hg_trail_set_variant(variant,0.)
models=[];records=[];checks=[];samples={};cutoff=np.datetime64('2026-07-20','ms').astype('i8');maxq=int(np.searchsorted(q['t'],cutoff,'left'))
for book,mode in enumerate((4,1)):
 for side in (0,1):
  X=[];Y=[];W=[];T=[];pins=[]
  for k,w in enumerate(TRAIN):
   stem=f'm07_500_0_predicted_lane{mode}_v7_{w.replace(":","_")}'
   path=N/'integrated_lanes'/f'{stem}_episodes.bin';meta=json.loads(path.with_suffix('.json').read_text());assert meta['sha256']==digest(path) and meta['identity']['direction']=='original_R99'
   e=np.fromfile(path,DT);good=(e['s']==side)&(e['research_trigger']==0)&(e['time']+1000<cutoff)
   rr=np.ascontiguousarray(e[good]);x=np.empty((len(rr),46),'f4');y=np.zeros((len(rr),40),'f4');v=np.zeros(len(rr),'u1');L.training_labels(ptr(q),maxq,ptr(rr),len(rr),ptr(x),ptr(y),ptr(v));good=v.astype(bool)&np.isfinite(x).all(1)&np.isfinite(y).all(1);x=x[good];y=y[good];rr=rr[good];wt=1./np.bincount(rr['i'])[rr['i']];X.append(x);Y.append(y);W.append(wt);T.append(np.full(len(x),k<3));pins.append(dict(window=w,sha256=meta['sha256'],rows=len(x),trades=len(np.unique(rr['i']))))
  x,y,wt,tr=map(np.concatenate,(X,Y,W,T));ca=~tr;assert tr.sum()>100 and ca.sum()>100
  scale=np.maximum(1.,np.sqrt(np.average(y[tr]**2,axis=0,weights=wt[tr])));model=ExtraTreesRegressor(n_estimators=12,max_depth=7,min_samples_leaf=64,max_features=.75,n_jobs=2,random_state=4200+book*2+side);model.fit(x[tr],y[tr]/scale,sample_weight=wt[tr]);pred=model.predict(x[ca])*scale;bias=np.average(y[ca]-pred,axis=0,weights=wt[ca]);cal=pred+bias
  for a in range(5):cal[:,a*8:a*8+4]=np.maximum(0,cal[:,a*8:a*8+4])
  rec=dict(book=book,side=side,rows=len(x),train=int(tr.sum()),calibration=int(ca.sum()),source_pins=pins,rmse=float(np.sqrt(np.average(((cal[:,::8]-cal[:,1::8])-(y[ca,::8]-y[ca,1::8]))**2,axis=0,weights=wt[ca]).mean())));records.append(rec);models.append((model,scale,bias));print(rec,flush=True)
  rows=np.flatnonzero(ca)[::max(1,int(ca.sum())//64)][:64];test=model.predict(x[rows])*scale+bias
  for a in range(5):test[:,a*8:a*8+4]=np.maximum(0,test[:,a*8:a*8+4])
  checks.append((x[rows],test.astype('f4')));key=f'{book}_{side}';samples.update({key+'_x':x,key+'_y':y,key+'_wt':wt,key+'_train':tr})
out=N/f'h{variant}_prior.bin';tmp=out.with_suffix('.tmp')
with tmp.open('wb') as f:
 f.write(b'HGF20261')
 for model,scale,bias in models:
  nodes=[];roots=[];leaves=[]
  for tree in model.estimators_:
   t=tree.tree_;base=len(nodes);roots.append(base)
   for j in range(t.node_count):
    if t.children_left[j]<0:
     off=len(leaves);leaves.extend((t.value[j,:,0]*scale).astype('f4'));nodes.append((-1.,-1,-1,-1,off))
    else:nodes.append((float(t.threshold[j]),base+int(t.children_left[j]),base+int(t.children_right[j]),int(t.feature[j]),-1))
  f.write(struct.pack('<iii',len(nodes),len(roots),len(leaves)))
  for n in nodes:f.write(struct.pack('<diiii',*n))
  f.write(np.asarray(roots,'<i4').tobytes());f.write(np.asarray(leaves,'<f4').tobytes());f.write(np.asarray(bias,'<f4').tobytes())
tmp.replace(out);assert L.hg_trail_load_prior(os.fsencode(out))==1;maxerr=0.;nchecks=0
for k,(x,y) in enumerate(checks):
 for a,b in zip(x,y):
  v=np.zeros(40,'f4');assert L.hg_trail_prior_predict(k//2,k%2,ptr(a),ptr(v))==1;np.testing.assert_allclose(v,b,atol=2e-4,rtol=2e-5);maxerr=max(maxerr,float(np.max(abs(v-b))));nchecks+=1
np.savez_compressed(N/f'h{variant}_samples.npz',**samples)
receipt=dict(variant=variant,training_month=7,training_end='2026-07-20',training_windows=TRAIN,model_sha256=digest(out),quote_sha256=pin['sha256'],source_sha256=digest(__file__),heads=records,native_python_checks=nchecks,max_error=maxerr,objective='raw cents' if variant==9 else 'concave capital value (cent-equivalent), gross-loss component unchanged',samples_sha256=digest(N/f'h{variant}_samples.npz'));(N/f'h{variant}_prior.json').write_text(json.dumps(receipt,indent=2));print('FROZEN',receipt['model_sha256'],nchecks,maxerr,flush=True)
