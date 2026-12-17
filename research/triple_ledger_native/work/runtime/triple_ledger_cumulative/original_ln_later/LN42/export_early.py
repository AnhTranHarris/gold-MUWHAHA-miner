import sys,subprocess
from pathlib import Path
import numpy as np,lightgbm as lgb
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln42');m=lgb.Booster(model_file=str(R/'early.txt'));f=[]
for t in m.dump_model()['tree_info']:
 ns=[]
 def walk(n):
  i=len(ns);ns.append(None)
  if 'leaf_value' in n:ns[i]=(-1,0,0,0,n['leaf_value'])
  else:
   assert n['decision_type']=='<=' and n['missing_type']!='Zero';l=walk(n['left_child']);r=walk(n['right_child']);ns[i]=(n['split_feature'],l,r,int(n['default_left']),float(n['threshold']))
  return i
 walk(t['tree_structure']);f.append(ns)
with (R/'early.forest').open('w') as out:
 out.write(f'{m.num_feature()} {len(f)} 1 0\n')
 for ns in f:out.write(f'{len(ns)}\n');out.writelines(' '.join(map(str,n))+'\n' for n in ns)
x=np.memmap('/tmp/ln41/x05.bin','f4','r').reshape(-1,76);a=np.array(x[np.random.default_rng(42).choice(len(x),4000,replace=False)]);a.tofile(W/'qa_x.bin');y=np.frombuffer(subprocess.check_output(['/tmp/ln35/portable',str(R/'early.forest'),str(W/'qa_x.bin')]),'f8');err=np.max(abs(y-m.predict(a,num_threads=4)));assert err<1e-8;print('portable rows',len(a),'maxerror',err);(R/'portable_qa.txt').write_text(f'rows={len(a)} maxerror={err}\n')
