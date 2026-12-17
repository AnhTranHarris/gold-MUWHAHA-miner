from develop import *
(R/'portable').mkdir(exist_ok=True)
for p in sorted(R.glob('*.txt')):
 md=lgb.Booster(model_file=str(p));forest=[]
 for v in md.dump_model()['tree_info']:
  ns=[]
  def walk(n):
   i=len(ns);ns.append(None)
   if 'leaf_value' in n:ns[i]=(-1,0,0,0,n['leaf_value'])
   else:
    assert n['decision_type']=='<=' and n['missing_type']!='Zero';l=walk(n['left_child']);r=walk(n['right_child']);ns[i]=(n['split_feature'],l,r,int(n['default_left']),float(n['threshold']))
   return i
  walk(v['tree_structure']);forest.append(ns)
 with (R/'portable'/f'{p.stem}.forest').open('w') as out:
  out.write(f'{md.num_feature()} {len(forest)} 1 0\n')
  for ns in forest:out.write(f'{len(ns)}\n');out.writelines(' '.join(map(str,n))+'\n' for n in ns)
