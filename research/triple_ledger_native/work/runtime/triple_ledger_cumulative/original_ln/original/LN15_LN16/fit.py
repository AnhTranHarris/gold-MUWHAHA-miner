import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, lightgbm as lgb, pathlib, json, gc, torch
P=pathlib.Path(__file__).parent
D=np.dtype([('y','<i4'),('w','<i4'),('on','<i4'),('bar','<i4'),('x','<f4',(320,))]);aa=[np.fromfile(P/f'train{m:02}.bin',D) for m in range(1,5)];ends=np.cumsum([len(a) for a in aa]);x=np.concatenate([a['x'] for a in aa]);y=np.concatenate([a['y'] for a in aa]);w=np.concatenate([a['w'] for a in aa]);on=np.concatenate([a['on'] for a in aa]);bar=np.concatenate([a['bar'] for a in aa]);del aa;gc.collect();assert np.isfinite(x).all()
def cols_for(horizons, candle=True, fib=True):
 return np.array([c for i in horizons for a,b in [(8*i,8*i+8),(64+14*i,64+14*i+14)]+([(176+6*i,176+6*i+6)] if candle else [])+([(224+12*i,224+12*i+12)] if fib else []) for c in range(a,b)],dtype='i4')
# distinct tasks, with distinct receptive fields; no clock phase features
cols=[np.arange(320),cols_for([0,1,2,3,4,5,6],True),cols_for([0,1,2,3,4,5,6,7],False),cols_for([1,3,5,7],False),cols_for([0,1,2,3],False)]
labels=[y,y>0,y==1,on,bar]; names=['direct','arrival','direction','formation','barrier']; classes=[3,1,1,1,3];params=dict(learning_rate=.13,num_leaves=19,min_data_in_leaf=150,max_bin=31,num_threads=4,verbosity=-1,seed=2667,force_col_wise=True,feature_fraction=.75)
def fit(i,n):
 ids=np.flatnonzero(y[:n]>0)[::2] if i==2 else np.arange(n)[::8]; p=dict(params,objective='multiclass' if classes[i]==3 else 'binary');
 if classes[i]==3:p['num_class']=3
 return lgb.train(p,lgb.Dataset(x[np.ix_(ids,cols[i])],label=labels[i][ids],weight=w[ids]),num_boost_round=12)
def pred(m,i,z):
 v=m.predict(z[:,cols[i]],num_threads=4);return v[:,1:] if classes[i]==3 else v[:,None]
def export(m,i):
 dd=m.dump_model();rows=[f"{dd['num_class']} {len(dd['tree_info'])}"]
 for tr in dd['tree_info']:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    left=rec(n['left_child']);right=rec(n['right_child']);nodes[j]=(cols[i][n['split_feature']],left,right,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 (P/f'{names[i]}.txt').write_text('\n'.join(rows)+'\n');m.save_model(str(P/f'{names[i]}.lgb'));z=x[::263][:2048];np.savez_compressed(P/f'{names[i]}_fixture.npz',x=z,p=pred(m,i,z))
# forward-only predictions for learned cooperation; no in-sample specialist outputs used for fusion fit
starts=[0,2,3,4,5];width=[2,1,1,1,2];oof=np.empty((ends[-1]-ends[1],7),np.float32)
for i in range(5):
 print("starting",names[i],flush=True)
 for a,b in [(ends[1],ends[2]),(ends[2],ends[3])]:
  m=fit(i,a);oof[a-ends[1]:b-ends[1],starts[i]:starts[i]+width[i]]=pred(m,i,x[a:b])
 m=fit(i,ends[-1]);export(m,i);np.save(P/f"oof_partial{i}.npy",oof[:,starts[i]:starts[i]+width[i]]);print(names[i], 'done',flush=True)
np.save(P/'oof.npy',oof);torch.set_num_threads(4);torch.manual_seed(20261126)
# learned cooperation: no direct-classifier inputs in the specialist-only variant, plus an independent residual ensemble control.
for kind,ix in [('specialists',list(range(2,7))),('hybrid',list(range(7)))]:
 p=torch.from_numpy(oof[:,ix]);raw=torch.logit(p.clamp(1e-6,1-1e-6));mu=raw.mean(0);sd=raw.std(0).clamp_min(.01);z=(raw-mu)/sd;Y=torch.from_numpy(y[ends[1]:]).long();W=torch.from_numpy(w[ends[1]:].astype('f4'));W/=W.mean();net=torch.nn.Sequential(torch.nn.Linear(len(ix),24),torch.nn.SiLU(),torch.nn.Linear(24,3));opt=torch.optim.AdamW(net.parameters(),lr=.006,weight_decay=.01)
 for ep in range(10):
  for ids in torch.randperm(len(Y)).split(4096):
   out=net(z[ids]);loss=(torch.nn.functional.cross_entropy(out,Y[ids],reduction='none')*W[ids]).mean();opt.zero_grad();loss.backward();opt.step()
  print(kind,ep,float(loss),flush=True)
 np.savez(P/f'{kind}.npz',ix=ix,mu=mu.numpy(),sd=sd.numpy(),w0=net[0].weight.detach().numpy(),b0=net[0].bias.detach().numpy(),w1=net[2].weight.detach().numpy(),b1=net[2].bias.detach().numpy())
 with torch.no_grad():np.savez_compressed(P/f'{kind}_fixture.npz',p=oof[::142][:2048],q=torch.softmax(net(z[::142][:2048]),1).numpy()[:,1:])
(P/'training.json').write_text(json.dumps({'rows':len(x),'months':ends.tolist(),'entry':np.bincount(y).tolist(),'formation':np.bincount(on).tolist(),'barrier':np.bincount(bar).tolist(),'oof':len(oof),'cols':[len(c) for c in cols]},indent=2))
