import numpy as np, lightgbm as lgb, pathlib,json
P=pathlib.Path(__file__).parent; D=np.dtype([('stamp','<i8'),('fill','<i8'),('label','<i4'),('x','<f4',(104,)),('hold','<f4')]); a=np.concatenate([np.fromfile(P/f'train_{m:02}.bin',D) for m in range(1,5)]); x=np.ascontiguousarray(a['x']); y=a['label']; print(len(a),np.bincount(y),flush=True)
# Correct deterministic sampling fractions before fitting. Labels are never runtime features.
params=dict(learning_rate=.12,num_leaves=23,min_data_in_leaf=100,max_bin=63,num_threads=4,verbosity=-1,seed=2661,feature_fraction=.85)
entry=lgb.train(dict(params,objective='multiclass',num_class=3),lgb.Dataset(x,label=y,weight=np.where(y==0,96,8)),num_boost_round=24)
keep=y!=0; hx=np.column_stack([x[keep],np.where(y[keep]==1,1,-1)]).astype('f4');hy=np.log(np.maximum(.001,a['hold'][keep])); hold=lgb.train(dict(params,objective='quantile',alpha=.5),lgb.Dataset(hx,label=hy),num_boost_round=20)
def export(m,name):
 m.save_model(str(P/(name+'.lgb')));dd=m.dump_model();t=dd['tree_info'];rows=[f"{dd['num_class']} {len(t)}"]
 for tr in t:
  nodes=[]
  def rec(n):
   i=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[i]=(-1,0,0,1,n['leaf_value'])
   else:
    left=rec(n['left_child']);right=rec(n['right_child']);nodes[i]=(n['split_feature'],left,right,int(n['default_left']),n['threshold'])
   return i
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 (P/(name+'.txt')).write_text('\n'.join(rows)+'\n')
export(entry,'entry');export(hold,'hold');print('train complete',flush=True)
# Small verification fixture, expected predictions (runtime feature vectors only).
np.savez_compressed(P/'fixture.npz',x=x[:1024],p=entry.predict(x[:1024]),hx=hx[:1024],hold=hold.predict(hx[:1024]))
