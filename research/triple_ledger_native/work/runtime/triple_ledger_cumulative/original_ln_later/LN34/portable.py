from develop import *
import subprocess
# Export all new fitted LightGBM heads (binary, regression, multiclass).
def export(m,p):
 d=m.dump_model();obj=d['objective'];mode=1 if obj.startswith('binary') else 2 if obj.startswith('multiclass') else 0;nc=d['num_class'];assert mode!=1 or obj=='binary sigmoid:1';assert not d.get('average_output',False);trees=[]
 for info in d['tree_info']:
  ns=[]
  def walk(v):
   i=len(ns);ns.append(None)
   if 'leaf_value'in v:ns[i]=(-1,0,0,0,v['leaf_value'])
   else:
    assert v['decision_type']=='<=' and v['missing_type']!='Zero';l=walk(v['left_child']);r=walk(v['right_child']);ns[i]=(v['split_feature'],l,r,int(v['default_left']),float(v['threshold']))
   return i
  assert walk(info['tree_structure'])==0;trees.append(ns)
 with p.open('w') as f:
  f.write(f'{m.num_feature()} {len(trees)} {nc} {mode}\n')
  for ns in trees:
   f.write(f'{len(ns)}\n');f.writelines(' '.join(str(i) for i in n)+'\n' for n in ns)
 return nc
subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror',str(P/'portable.cpp'),'-o',str(W/'portable')],check=True);(R/'portable').mkdir(exist_ok=True);rng=np.random.default_rng(3470);n=4000;t,f,y,tr,c,d,x,o,p=load(5);ix=rng.choice(len(x),size=n,replace=False);sample=oriented(x[ix],0);del x,o
# Paired feature function only (do not execute fitting driver).
src=(P/'paired.py').read_text();exec(src[src.index('def data(m):'):src.index('A=[];X=[];Y=[]')]);pa=data(5)[7];ps=pa[rng.choice(len(pa),size=n,replace=False)];del pa
ED=np.dtype([('t','<i8'),('f','<i8'),('x','<f4',(76,)),('y','<f4',(2,8))]);e=np.memmap(W/'event05.bin',ED,'r');es=oriented(e['x'][rng.choice(len(e),size=n,replace=False)],1);fit=json.loads((R/'compete_fit.json').read_text());rows=[]
for file in sorted(R.glob('*.txt')):
 name=file.stem;m=lgb.Booster(model_file=str(file));s=ps if name=='paired_direction' else es if name.startswith('event_') else sample[:,fit['columns'][name.removeprefix('compete_')]] if name.startswith('compete_') else sample;s=np.ascontiguousarray(s,'f4');assert s.shape[1]==m.num_feature();nc=export(m,R/'portable'/f'{name}.forest');s.tofile(W/'qa_x.bin');v=np.frombuffer(subprocess.check_output([str(W/'portable'),str(R/'portable'/f'{name}.forest'),str(W/'qa_x.bin')]),'f8');v=v.reshape(-1,nc) if nc>1 else v;u=m.predict(s,num_threads=3);err=float(np.max(abs(v-u)));assert err<1e-8,(name,err);rows.append(dict(model=name,trees=m.num_trees(),rows=n,features=m.num_feature(),max_abs_error=err));print(rows[-1],flush=True)
# Ridge arrays are portable without a fitted Python estimator; verify numeric finiteness and dimensions.
z=np.load(R/'paired_linear.npz');assert len(z['coef'])==ps.shape[1] and (z['scale']>0).all();v=(ps-z['mean'])/z['scale']@z['coef']+z['intercept'];assert np.isfinite(v).all();pd.DataFrame(rows).to_csv(R/'portable_qa.csv',index=False);(W/'qa_x.bin').unlink()
