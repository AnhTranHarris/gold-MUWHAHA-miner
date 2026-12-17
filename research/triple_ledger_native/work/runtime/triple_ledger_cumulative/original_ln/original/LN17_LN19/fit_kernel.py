import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,lightgbm as lgb,pathlib,json,sys
P=pathlib.Path(__file__).parent;D=np.dtype([('y','<i4'),('w','<i4'),('on','<i4'),('bar','<i4'),('x','<f4',(754,))]);a=np.concatenate([np.fromfile(P/f'ktrain{m:02}.bin',D) for m in range(1,5)]);x=a['x'];y=a['y'];w=a['w'];assert np.isfinite(x).all();neutral=np.r_[0:176,416:552];names=['event_kernel','kernel_only'];cols=[np.r_[neutral,552:584,616:754],np.arange(616,754)];params=dict(learning_rate=.13,num_leaves=19,min_data_in_leaf=150,max_bin=31,num_threads=4,verbosity=-1,seed=2667,force_col_wise=True,feature_fraction=.75,objective='multiclass',num_class=3)
for name,c in zip(names,cols):
 if len(sys.argv)>1 and name!=sys.argv[1]:continue
 m=lgb.train(params,lgb.Dataset(x[:,c],label=y,weight=w),num_boost_round=20);dd=m.dump_model();rows=[f"3 {len(dd['tree_info'])}"]
 for tr in dd['tree_info']:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    left=rec(n['left_child']);right=rec(n['right_child']);nodes[j]=(c[n['split_feature']],left,right,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 (P/f'{name}.txt').write_text('\n'.join(rows)+'\n');m.save_model(str(P/f'{name}.lgb'));z=x[::31][:2048];np.savez_compressed(P/f'{name}_fixture.npz',x=z,p=m.predict(z[:,c],num_threads=4)[:,1:]); print(name,'done',len(x),len(c),flush=True)
(P/'kernel_training.json').write_text(json.dumps({'rows_fit':len(x),'classes':np.bincount(y).tolist(),'columns':[len(c) for c in cols]},indent=2))
