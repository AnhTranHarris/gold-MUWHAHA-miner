from develop import *
import subprocess
(R/'portable').mkdir(exist_ok=True);rng=np.random.default_rng(3809);a,f=read(5);ix=rng.choice(len(a),4000,replace=False);p=loadpath(5,len(a))[ix];b=a['x'][ix];rows=[]
for name in ['flow_sym','path_sym','guide']:
 md=lgb.Booster(model_file=str(R/f'{name}.txt'));trees=[]
 for v in md.dump_model()['tree_info']:
  ns=[]
  def walk(n):
   i=len(ns);ns.append(None)
   if 'leaf_value' in n:ns[i]=(-1,0,0,0,n['leaf_value'])
   else:
    assert n['decision_type']=='<=' and n['missing_type']!='Zero';l=walk(n['left_child']);r=walk(n['right_child']);ns[i]=(n['split_feature'],l,r,int(n['default_left']),float(n['threshold']))
   return i
  walk(v['tree_structure']);trees.append(ns)
 dst=R/'portable'/f'{name}.forest'
 with dst.open('w') as out:
  out.write(f'{md.num_feature()} {len(trees)} 1 0\n')
  for ns in trees:out.write(f'{len(ns)}\n');out.writelines(' '.join(map(str,n))+'\n' for n in ns)
 for side in [1,-1]:
  if name=='guide':x=p.copy();x[:,SIGN_PATH]*=side
  else:x=sym(b,f[ix] if name=='flow_sym' else p,side,name.split('_')[0])
  x.tofile(W/'qa_x.bin');pred=np.frombuffer(subprocess.check_output([str(U/'portable'),str(dst),str(W/'qa_x.bin')]),'f8');err=float(np.max(abs(pred-md.predict(x,raw_score=True,num_threads=4))));assert err<1e-8;rows.append(dict(model=name,side=side,trees=len(trees),rows=len(x),maxerror=err))
pd.DataFrame(rows).to_csv(R/'portable_qa.csv',index=False)
