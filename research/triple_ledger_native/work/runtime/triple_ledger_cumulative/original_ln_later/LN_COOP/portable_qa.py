from pathlib import Path
import numpy as np,lightgbm as lgb,json,subprocess
from router import prepare,select
P=Path(__file__).parent;O=P/'results';D=P/'qa_work';D.mkdir(exist_ok=True)
model=lgb.Booster(model_file=str(O/'nonlinear_context.lgb'));dd=model.dump_model();rows=[f"1 {len(dd['tree_info'])}"]
for tr in dd['tree_info']:
 nodes=[]
 def rec(n):
  j=len(nodes);nodes.append(None)
  if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
  else:
   assert n['decision_type']=='<=';l=rec(n['left_child']);r=rec(n['right_child']);nodes[j]=(n['split_feature'],l,r,int(n['default_left']),n['threshold'])
  return j
 rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,x)) for x in nodes)
(O/'nonlinear_context_portable.txt').write_text('\n'.join(rows)+'\n');subprocess.run(['g++','-O3','-march=native','-std=c++17',str(P/'portable_router.cpp'),'-o',str(D/'router')],check=True)
s=json.loads((O/'router_selected.json').read_text())['chosen']['nonlinear_context'];assert s['cooldown']==1500;res=[]
for m in range(5,10):
 r=prepare(m);a=np.empty(len(r['t']),dtype=[('t','<i8'),('x','<f4',(58,))]);a['t']=r['t'];a['x']=r['X'];a.tofile(D/'event.bin');subprocess.run([str(D/'router'),str(O/'nonlinear_context_portable.txt'),str(D/'event.bin'),str(D/'prob.bin'),str(s['threshold'])],check=True);p=np.fromfile(D/'prob.bin','<f8');ix=np.fromfile(D/'prob.bin.indices','<i8');pp=model.predict(r['X']);expected=select(r['t'],pp,s['threshold'],s['cooldown']);err=np.max(np.abs(p-pp));assert err<1e-10 and np.array_equal(ix,expected);res.append(dict(month=m,event_rows=len(p),max_probability_error=float(err),exact_admissions=len(ix)));print(res[-1],flush=True)
(O/'portable_router_qa.json').write_text(json.dumps(res,indent=2));(D/'event.bin').unlink();(D/'prob.bin').unlink();(D/'prob.bin.indices').unlink()
