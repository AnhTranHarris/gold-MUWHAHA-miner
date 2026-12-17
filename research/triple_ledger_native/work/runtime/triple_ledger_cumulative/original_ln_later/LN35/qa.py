from research import *
import subprocess,hashlib
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);qa=[]
# Native profit-only scanner equality on two real-quote prefixes, and causal suffix perturbation.
for m in [1,5,9]:
 a=read(m);n=10000;cut=int(a['t'][n-1]);q=np.memmap(W/f'month{m:02}.bin',Q,'r');end=np.searchsorted(q['t'],cut+35000,side='right');sub=q[:end].copy();sub.tofile(W/'qa_q.bin')
 subprocess.run([str(W/'scan_profit'),str(W/'qa_q.bin'),str(W/'qa_base.bin'),str(cut)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);z=np.fromfile(W/'qa_base.bin',DT);assert len(z)==n and np.array_equal(z['t'],a['t'][:n]) and np.array_equal(z['x'],a['x'][:n]);assert np.array_equal(z['state'],a['state'][:n]);sub['b'][sub['t']>cut]+=100000;sub['a'][sub['t']>cut]+=100000;sub.tofile(W/'qa_q.bin');subprocess.run([str(W/'scan_profit'),str(W/'qa_q.bin'),str(W/'qa_shock.bin'),str(cut)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);v=np.fromfile(W/'qa_shock.bin',DT);assert np.array_equal(v['x'],z['x']) and np.array_equal(v['state'],z['state']) and np.array_equal(v['t'],z['t']);qa.append(dict(month=m,rows=n,strict_engine_equivalence=True,future_price_perturbation=True))
pd.DataFrame(qa).to_csv(R/'scanner_qa.csv',index=False)
# Export every fitted model to flat native trees; parity on real observations.
(R/'portable').mkdir(exist_ok=True);rng=np.random.default_rng(3507);a=read(5);ix=rng.choice(len(a),4000,replace=False);x=a['x'][ix];rows=[]
for file in sorted(R.glob('*.txt')):
 m=lgb.Booster(model_file=str(file));d=m.dump_model();assert d['objective'].startswith('regression') and not d.get('average_output',False);trees=[]
 for info in d['tree_info']:
  ns=[]
  def walk(v):
   i=len(ns);ns.append(None)
   if 'leaf_value'in v:ns[i]=(-1,0,0,0,v['leaf_value'])
   else:
    assert v['decision_type']=='<=' and v['missing_type']!='Zero';l=walk(v['left_child']);r=walk(v['right_child']);ns[i]=(v['split_feature'],l,r,int(v['default_left']),float(v['threshold']))
   return i
  walk(info['tree_structure']);trees.append(ns)
 p=R/'portable'/f'{file.stem}.forest'
 with p.open('w') as f:
  f.write(f'{m.num_feature()} {len(trees)} 1 0\n')
  for ns in trees:f.write(f'{len(ns)}\n');f.writelines(' '.join(str(i) for i in n)+'\n' for n in ns)
 s=np.ascontiguousarray(x[:,:m.num_feature()],'f4');s.tofile(W/'qa_x.bin');v=np.frombuffer(subprocess.check_output([str(W/'portable'),str(p),str(W/'qa_x.bin')]),'f8');u=m.predict(s,num_threads=4);err=float(np.max(abs(v-u)));assert err<1e-8;rows.append(dict(model=file.stem,trees=m.num_trees(),rows=len(x),features=m.num_feature(),max_abs_error=err))
pd.DataFrame(rows).to_csv(R/'portable_qa.csv',index=False)
print('QA prefix',qa,'portable trees',sum(r['trees'] for r in rows),'inference rows',sum(r['rows'] for r in rows),flush=True)
