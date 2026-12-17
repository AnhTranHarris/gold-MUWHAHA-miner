import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,lightgbm as lgb,pathlib,json
P=pathlib.Path(__file__).parent;D=lambda n:np.dtype([('y','<i4'),('w','<i4'),('on','<i4'),('bar','<i4'),('x','<f4',(n,))]);data=[]
for m in range(1,5):
 a=np.memmap(P/f'train{m:02}.bin',D(320),mode='r');b=np.memmap(P/f'gridtrain{m:02}.bin',D(416),mode='r');assert len(a)==len(b)
 for j in range(0,len(a),8192):
  aa=a[j:j+8192];bb=b[j:j+8192];assert all(np.array_equal(aa[k],bb[k]) for k in ['y','w','on','bar']);assert np.array_equal(aa['x'],bb['x'][:,:320]);assert np.isfinite(bb['x']).all()
 data.append(np.array(b[::8]));print('matched month',m,len(b),flush=True)
a=np.concatenate(data);del data;x=a['x'];y=a['y'];w=a['w'];names=['rolling_control','fib_grid','lattice','lattice_only'];cols=[np.arange(176),np.r_[0:176,224:320],np.r_[0:176,224:416],np.arange(320,416)];params=dict(learning_rate=.13,num_leaves=19,min_data_in_leaf=150,max_bin=31,num_threads=4,verbosity=-1,seed=2667,force_col_wise=True,feature_fraction=.75,objective='multiclass',num_class=3)
for name,c in zip(names,cols):
 m=lgb.train(params,lgb.Dataset(x[:,c],label=y,weight=w),num_boost_round=12);dd=m.dump_model();rows=[f"3 {len(dd['tree_info'])}"]
 for tr in dd['tree_info']:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    left=rec(n['left_child']);right=rec(n['right_child']);nodes[j]=(c[n['split_feature']],left,right,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 (P/f'{name}.txt').write_text('\n'.join(rows)+'\n');m.save_model(str(P/f'{name}.lgb'));z=x[::31][:2048];np.savez_compressed(P/f'{name}_fixture.npz',x=z,p=m.predict(z[:,c],num_threads=4)[:,1:]);print(name,'done',flush=True)
(P/'grid_training.json').write_text(json.dumps({'rows_fit':len(x),'columns':[len(c) for c in cols],'inheritance_check':538253},indent=2))
