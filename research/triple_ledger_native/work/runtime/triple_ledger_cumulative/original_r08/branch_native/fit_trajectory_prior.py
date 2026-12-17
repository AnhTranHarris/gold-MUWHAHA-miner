"""F: Native cooperative distributional trajectory prior. Feb-only labels.
No March feature/label rows are read. Each sampled historical trade has total weight one.
Four independent books: actual D BUY/SELL, independent R03 corrective BUY/SELL.
The training target is decomposed into gain/sacrifice, loss avoided/added,
timing advantages, and latency witnesses for every candidate action.
"""
from pathlib import Path
import hashlib,ctypes as C,json,struct,sys,os
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from native_trail_bridge import DT
D=Path(__file__).resolve().parent; W=D.parent
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
raw=Path('/tmp/hg_entryfix/raw/month02.bin')
pin=json.loads((W/'quote_pins.json').read_text())[1];assert digest(raw)==pin['sha256']
q=np.memmap(raw,Q,'r')
L=C.CDLL(str(D/'train_labels.so'));L.training_labels.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p];L.training_labels.restype=None
ptr=lambda a:a.ctypes.data
rng=np.random.default_rng(20261201)
records=[];models=[];checks=[];idsout={}
for book,name in enumerate(['m02_100_0_whatif_lane4_v3','m02_100_0_whatif_lane1_v3']):
 path=W/'native/integrated_lanes'/f'{name}_episodes.bin';meta=json.loads(path.with_suffix('.json').read_text());assert meta['sha256']==digest(path)
 e=np.memmap(path,DT,'r')
 for side in (0,1):
  good=(e['s']==side)&(e['research_trigger']==0)&(e['time']+1000<=q['t'][-1])
  ids=np.unique(e['i'][good]);sel=np.sort(rng.choice(ids,min(6000,len(ids)),replace=False))
  rr=np.ascontiguousarray(e[good&np.isin(e['i'],sel)])
  x=np.empty((len(rr),46),'f4');y=np.zeros((len(rr),40),'f4');v=np.zeros(len(rr),'u1')
  L.training_labels(ptr(q),len(q),ptr(rr),len(rr),ptr(x),ptr(y),ptr(v))
  good=v.astype(bool)&np.isfinite(x).all(1)&np.isfinite(y).all(1);x=x[good];y=y[good];rr=rr[good];assert len(x)>1000
  # Group-split by prior-month trade ordinal. No repeated observations of the same
  # trade cross the model/calibration boundary.
  boundary=np.quantile(np.unique(rr['i']),.8);tr=rr['i']<=boundary;ca=~tr
  cnt=np.bincount(rr['i']);wt=1./cnt[rr['i']];scale=np.maximum(1.,np.sqrt(np.average(y[tr]**2,axis=0,weights=wt[tr])))
  model=ExtraTreesRegressor(n_estimators=12,max_depth=7,min_samples_leaf=64,max_features=.75,n_jobs=2,random_state=4200+book*2+side)
  model.fit(x[tr],y[tr]/scale,sample_weight=wt[tr])
  pred=model.predict(x[ca])*scale;bias=np.average(y[ca]-pred,weights=wt[ca],axis=0)
  cal=pred+bias
  for a in range(5):cal[:,a*8:a*8+4]=np.maximum(0,cal[:,a*8:a*8+4])
  rmse=np.sqrt(np.average((cal-y[ca])**2,axis=0,weights=wt[ca]))
  netpred=cal[:,::8]-cal[:,1::8];netobs=y[ca,::8]-y[ca,1::8]
  rec=dict(book=book,side=side,source_sha256=meta['sha256'],rows=len(rr),training_rows=int(tr.sum()),calibration_rows=int(ca.sum()),unique_trades=len(np.unique(rr['i'])),calibration_net_rmse_cents=float(np.sqrt(np.average(((netpred-netobs)**2).mean(1),weights=wt[ca]))),label_sha256=hashlib.sha256(y.tobytes()).hexdigest(),feature_sha256=hashlib.sha256(x.tobytes()).hexdigest(),calibration_component_rmse=rmse.tolist())
  print(rec,flush=True);records.append(rec);models.append((model,scale,bias));idsout[f'{book}_{side}']=sel
  rows=rng.choice(np.flatnonzero(ca),min(64,int(ca.sum())),replace=False);test=model.predict(x[rows])*scale+bias
  for a in range(5):test[:,a*8:a*8+4]=np.maximum(0,test[:,a*8:a*8+4])
  checks.append((x[rows],test.astype('f4')))
# Native little-endian binary trees: roots, validated forward child indexes, leaf vectors.
out=D/'trajectory_prior.bin';tmp=out.with_suffix('.tmp')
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
tmp.replace(out)
L.hg_trail_load_prior.argtypes=[C.c_char_p];L.hg_trail_load_prior.restype=C.c_int
L.hg_trail_prior_predict.argtypes=[C.c_int,C.c_int,C.c_void_p,C.c_void_p];L.hg_trail_prior_predict.restype=C.c_int
assert L.hg_trail_load_prior(os.fsencode(out))==1
maxerr=0.;nchecks=0
for k,(x,y) in enumerate(checks):
 for a,b in zip(x,y):
  v=np.zeros(40,'f4');assert L.hg_trail_prior_predict(k//2,k%2,ptr(a),ptr(v))==1
  np.testing.assert_allclose(v,b,atol=2e-4,rtol=2e-5);maxerr=max(maxerr,float(np.max(abs(v-b))));nchecks+=1
np.savez_compressed(D/'prior_sample_ids.npz',**idsout)
receipt=dict(training_month=2,book_heads=4,source_quote_sha256=pin['sha256'],model_sha256=digest(out),source_sha256=digest(D/'fit_trajectory_prior.py'),heads=records,native_python_prediction_checks=nchecks,native_python_max_absolute_error=maxerr,scope='Frozen February-only prior; architecture fixed before March D/E results reviewed for calibration. Actual D trajectories with prior protective termination excluded from alternative labels. Calibration split by trade ordinal.')
(D/'prior_receipt.json').write_text(json.dumps(receipt,indent=2));print('FROZEN',receipt['model_sha256'],nchecks,maxerr,flush=True)
