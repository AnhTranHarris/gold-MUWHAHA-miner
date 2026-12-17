"""Fit frozen H3 complete policy contrasts on independently executed July 1–18 windows.
No evaluation outcomes used in fit or calibration. One matched first decision per trade."""
import sys,os,ctypes as C,hashlib,json,struct
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
D=Path(__file__).resolve().parent;N=D/'nativeH';sys.path.insert(0,str(N));from policy_bridge import verified,matched,PARENT,uncommitted;from native_trail_bridge import digest
TRAIN=['2026-07-01:2026-07-04','2026-07-06:2026-07-09','2026-07-09:2026-07-12','2026-07-13:2026-07-16','2026-07-16:2026-07-19']
q=np.memmap('/tmp/hg_entryfix/raw/month07.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');pin=json.loads((D/'quote_pins.json').read_text())[6];assert digest('/tmp/hg_entryfix/raw/month07.bin')==pin['sha256']; cutoff=int(np.datetime64('2026-07-20','ms').astype('i8'))
lib=C.CDLL(str(N/'stream_release.so'));P=C.c_void_p;lib.hg_policy_features.argtypes=[P,P,C.c_int,P];lib.hg_policy_load.argtypes=[C.c_char_p];lib.hg_policy_load.restype=C.c_int;lib.hg_policy_predict.argtypes=[C.c_int,C.c_int,P,P];lib.hg_policy_predict.restype=C.c_int
parts=[];pins=[];splits=[];weights=[]
for j,w in enumerate(TRAIN):
 paths=[PARENT/'integrated_lanes'/f'm07_500_0_predicted_lane{mode}_v7_{w.replace(":","_")}_episodes.bin' for mode in (1,4)];paths[1]=N/'integrated_lanes'/paths[1].name;b,bm=verified(paths[0],q,all_visits=True);a,am=verified(paths[1],q,all_visits=True);a=uncommitted(a,paths[1]);p=matched(b,a,True);weights.append(1./np.bincount(p['base']['i'])[p['base']['i']]);assert np.all(np.maximum(p['base']['time'],p['active']['time'])<cutoff);parts.append(p);splits.append(np.full(len(p),j<3));d=p['active']['net']-p['base']['net'];pins.append(dict(window=w,base_sha256=bm['sha256'],active_sha256=am['sha256'],matched=len(p),changed=int((d!=0).sum()),delta_cents=int(np.sum(d*p['base']['units']))));print(pins[-1],flush=True)
p=np.concatenate(parts);tr=np.concatenate(splits);W=np.concatenate(weights);b=p['base']['net'];a=p['active']['net'];d=a-b;l=np.maximum(0,-b)-np.maximum(0,-a);pdelta=(a>0).astype('i4')-(b>0).astype('i4');Y=np.zeros((len(p),40),'f4');Y[:,:6]=np.column_stack([np.maximum(0,d),np.maximum(0,-d),np.maximum(0,l),np.maximum(0,-l),np.maximum(0,pdelta),np.maximum(0,-pdelta)]);Y[:,6]=(d<0);Y[:,7]=(d>0);Y[:,8]=np.maximum(0,a);Y[:,9]=np.maximum(0,-a);Y[:,10]=np.maximum(0,b);Y[:,11]=np.maximum(0,-b)
models=[];checks=[];samples={};metrics=[]
for book,key in enumerate(('active','base')):
 for side in (0,1):
  ix=p['base']['s']==side;e=np.ascontiguousarray(p[key][ix]);x=np.empty((len(e),46),'f4');lib.hg_policy_features(q.ctypes.data,e.ctypes.data,len(e),x.ctypes.data);y=Y[ix];t=tr[ix];wt=W[ix];assert np.isfinite(x).all() and t.sum()>64 and (~t).sum()>64
  scale=np.maximum(1,np.sqrt((y[t]**2).mean(0)));model=ExtraTreesRegressor(n_estimators=20,max_depth=7,min_samples_leaf=32,max_features=.8,n_jobs=2,random_state=8321+book*2+side);model.fit(x[t],y[t]/scale,sample_weight=wt[t]);pr=model.predict(x[~t])*scale;bias=np.average(y[~t]-pr,axis=0,weights=wt[~t]);cal=pr+bias
  for a0 in range(0,40,8):cal[:,a0:a0+4]=np.maximum(0,cal[:,a0:a0+4])
  net=cal[:,0]-cal[:,1];loss=cal[:,2]-cal[:,3];profit=cal[:,4]-cal[:,5];take=(net>0)&(loss>=0)&(profit>=0);metrics.append(dict(book=book,side=side,train=int(t.sum()),calibration=int((~t).sum()),nonzero_train=int(np.count_nonzero(y[t,0]+y[t,1])),nonzero_calibration=int(np.count_nonzero(y[~t,0]+y[~t,1])),calibration_selected=int(take.sum()),calibration_matched_delta=int(((y[~t,0]-y[~t,1])*take).sum())))
  rows=np.flatnonzero(~t)[::max(1,int((~t).sum())//64)][:64];v=model.predict(x[rows])*scale+bias
  for a0 in range(0,40,8):v[:,a0:a0+4]=np.maximum(0,v[:,a0:a0+4])
  checks.append((x[rows],v.astype('f4')));models.append((model,scale,bias));samples.update({f'{book}_{side}_x':x,f'{book}_{side}_y':y,f'{book}_{side}_train':t,f'{book}_{side}_weight':wt});print(metrics[-1],flush=True)
out=N/'policy_seq_prior.bin';tmp=out.with_suffix('.tmp')
with tmp.open('wb') as f:
 f.write(b'HGF20261')
 for model,scale,bias in models:
  nodes=[];roots=[];leaves=[]
  for tree in model.estimators_:
   t=tree.tree_;base=len(nodes);roots.append(base)
   for j in range(t.node_count):
    if t.children_left[j]<0:off=len(leaves);leaves.extend((t.value[j,:,0]*scale).astype('f4'));nodes.append((-1.,-1,-1,-1,off))
    else:nodes.append((float(t.threshold[j]),base+int(t.children_left[j]),base+int(t.children_right[j]),int(t.feature[j]),-1))
  f.write(struct.pack('<iii',len(nodes),len(roots),len(leaves)))
  for node in nodes:f.write(struct.pack('<diiii',*node))
  f.write(np.asarray(roots,'<i4').tobytes());f.write(np.asarray(leaves,'<f4').tobytes());f.write(np.asarray(bias,'<f4').tobytes())
tmp.replace(out);assert lib.hg_policy_load(os.fsencode(out))==1;maxerr=0;n=0
for k,(x,y) in enumerate(checks):
 for a,b in zip(x,y):
  v=np.zeros(40,'f4');assert lib.hg_policy_predict(k//2,k%2,a.ctypes.data,v.ctypes.data)==1;np.testing.assert_allclose(v,b,atol=2e-4,rtol=2e-5);maxerr=max(maxerr,float(np.max(abs(v-b))));n+=1
np.savez_compressed(D/'policy_seq_samples.npz',**samples);receipt=dict(training_end='2026-07-20',model_sha256=digest(out),quote_sha256=pin['sha256'],source_pins=pins,heads=metrics,native_python_checks=n,max_error=maxerr,samples_sha256=digest(D/'policy_seq_samples.npz'),paired_training_rows=int(tr.sum()),paired_calibration_rows=int((~tr).sum()),source_sha256=digest(__file__));(N/'policy_seq_prior.json').write_text(json.dumps(receipt,indent=2));print('FROZEN',receipt,flush=True)
