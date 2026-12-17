import os,numpy as np,pandas as pd,zipfile,pathlib,lightgbm as lgb
P=pathlib.Path(__file__).parent;D=np.dtype([('stamp','<i8'),('fill','<i8'),('label','<i4'),('x','<f4',(104,)),('hold','<f4')]); x=[];y=[];rows={}
for f in sorted(pathlib.Path(os.environ.get('LEDGER_DATA','/mnt/data')).glob('*OUTCOME*.zip')):
 with zipfile.ZipFile(f) as z:
  for n in z.namelist():
   if not n.endswith('INTRATRADE_PATH_METRICS_V1.csv'):continue
   a=pd.read_csv(z.open(n),usecols=['original_row','mfe_net_usd','mae_net_usd']);rows.update(zip(a.original_row,zip(a.mfe_net_usd,a.mae_net_usd)))
for m in range(1,5):
 a=np.fromfile(P/f'train_{m:02}.bin',D);a=a[a['label']!=0];t=np.loadtxt(P/f'target_{m:02}.txt',dtype='i8');k=np.searchsorted(t[:,2],a['fill']);k=np.clip(k,0,len(t)-1);j=np.maximum(0,k-1);k=np.where(abs(a['fill']-t[j,2])<=abs(a['fill']-t[k,2]),j,k);k=np.searchsorted(t[:,2],t[k,2],side='left');assert np.all(t[k,4]==np.where(a['label']==1,1,-1));assert np.allclose((t[k,3]-t[k,2])/1000.,a['hold'],atol=1e-4);y.extend(rows[int(i)] for i in t[k,0]);x.append(np.column_stack([a['x'],np.where(a['label']==1,1,-1)]).astype('f4'))
x=np.concatenate(x);y=np.asarray(y);print(x.shape, np.quantile(y,[.1,.5,.9],axis=0),flush=True)
params=dict(learning_rate=.12,num_leaves=23,min_data_in_leaf=100,max_bin=63,num_threads=4,verbosity=-1,seed=2661,objective='quantile')
for i,name in enumerate(['favorable','adverse']):
 v=np.log1p(np.maximum(0,100*y[:,i]*(1 if i==0 else -1)));m=lgb.train(dict(params,alpha=.5 if i==0 else .8),lgb.Dataset(x,label=v),num_boost_round=20);m.save_model(str(P/(name+'.lgb')));dd=m.dump_model();trees=dd['tree_info'];lines=[f"1 {len(trees)}"]
 for tr in trees:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    a=rec(n['left_child']);b=rec(n['right_child']);nodes[j]=(n['split_feature'],a,b,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);lines.append(str(len(nodes)));lines.extend(' '.join(map(str,n)) for n in nodes)
 (P/(name+'.txt')).write_text('\n'.join(lines)+'\n')
print('exit models trained',flush=True)
