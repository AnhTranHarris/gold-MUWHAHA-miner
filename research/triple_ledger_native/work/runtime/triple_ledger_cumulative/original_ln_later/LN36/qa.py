from research import *
from event_policy import event_read
import subprocess,hashlib
D=np.dtype([('t','<i8'),('channel','<i4'),('x','<f4',(124,))]);A=np.dtype([('t','<i8'),('side','<i4'),('score','<f4')]);(R/'portable').mkdir(exist_ok=True);rng=np.random.default_rng(3607);a,f=read(5);ix=rng.choice(len(a),4000,replace=False);x=features(a,f,ix);rr=[]
for p in sorted(R.glob('*.txt')):
 md=lgb.Booster(model_file=str(p));forest=[]
 for v in md.dump_model()['tree_info']:
  ns=[]
  def walk(n):
   i=len(ns);ns.append(None)
   if 'leaf_value'in n:ns[i]=(-1,0,0,0,n['leaf_value'])
   else:
    assert n['decision_type']=='<=' and n['missing_type']!='Zero';l=walk(n['left_child']);r=walk(n['right_child']);ns[i]=(n['split_feature'],l,r,int(n['default_left']),float(n['threshold']))
   return i
  walk(v['tree_structure']);forest.append(ns)
 dst=R/'portable'/f'{p.stem}.forest'
 with dst.open('w') as out:
  out.write(f'{md.num_feature()} {len(forest)} 1 0\n')
  for ns in forest:out.write(f'{len(ns)}\n');out.writelines(' '.join(map(str,n))+'\n' for n in ns)
 xx=np.ascontiguousarray(x[:,:md.num_feature()]);xx.tofile(W/'qa_x.bin');v=np.frombuffer(subprocess.check_output([str(U/'portable'),str(dst),str(W/'qa_x.bin')]),'f8');err=float(np.max(abs(v-md.predict(xx,num_threads=4))));assert err<1e-8;rr.append(dict(model=p.stem,trees=len(forest),rows=len(xx),maxerror=err))
pd.DataFrame(rr).to_csv(R/'portable_qa.csv',index=False)
qa=[];settings=json.loads((R/'settings.json').read_text());est=json.loads((R/'event_settings.json').read_text()) if (R/'event_settings.json').exists() else None
for m in [1,5,9]:
 a,f=read(m);e,ef=event_read(m);cut=int(a['t'][9999]);q=np.memmap(U/f'month{m:02}.bin',Q,'r');end=np.searchsorted(q['t'],cut+35000,side='right');sub=q[:end].copy();sub.tofile(W/'qa_q.bin');sub['b'][sub['t']>cut]+=100000;sub['a'][sub['t']>cut]+=100000;sub.tofile(W/'qa_shock_q.bin');base=[]
 for name in ['qa_q','qa_shock_q']:
  subprocess.run([str(W/'runtime'),str(W/f'{name}.bin'),str(W/f'{name}_out.bin'),str(cut)],check=True);base.append(np.fromfile(W/f'{name}_out.bin',D))
 z,v=base;assert np.array_equal(z,v);n=z[z['channel']==0];e0=z[z['channel']==1];assert np.array_equal(n['t'],a['t'][:len(n)]) and np.array_equal(e0['t'],e['t'][:len(e0)]);assert np.array_equal(n['x'],features(a,f,slice(0,len(n)))) and np.array_equal(e0['x'],features(e,ef,slice(0,len(e0))));row=dict(month=m,native=len(n),event=len(e0),prefix_exact=True)
 # End-to-end quote -> fitted trees -> admission; not merely precomputed score parity.
 pols=[('confirmed','confirmed_1x',settings['confirmed_1x']['threshold'],False)]
 if est:
  name=est['selected'][-1];pols.append((name,'event_'+name,est[name]['threshold'],True))
 for mode,policy,threshold,is_event in pols:
  subprocess.run([str(W/'forward'),str(W/'qa_q.bin'),str(W/'qa_forward.bin'),str(R/'portable'),mode,str(threshold),str(cut)],check=True);out=np.fromfile(W/'qa_forward.bin',A);want=pd.read_csv(R/f'{policy}_{m:02}.csv.gz');want=want[want.decision_time_msc<=cut];assert np.array_equal(out['t'],want.decision_time_msc.to_numpy('i8'));assert np.array_equal(out['side'],want.side.to_numpy('i4'));err=float(np.max(abs(out['score']-want.score.to_numpy('f4')))) if len(out) else 0;assert err<1e-6;row[mode+'_decisions']=len(out);row[mode+'_score_error']=err
 qa.append(row)
pd.DataFrame(qa).to_csv(R/'runtime_qa.csv',index=False);print('QA',qa,flush=True)
# Independent one-to-one match grader for every retained stream.
RD=np.dtype([('time','<i8'),('id','<i8'),('side','i1')]);res=[]
for p in sorted(R.glob('*.csv.gz')):
 m=int(p.name.split('_')[-1].split('.')[0]);d=pd.read_csv(p);r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');r0=np.empty(len(r),RD);r0['time']=r.entry_time_msc;r0['id']=r.original_row;r0['side']=np.where(r.side=='BUY',1,-1);r0.tofile(W/'qa_ref.bin');p0=np.empty(len(d),RD);p0['time']=d.fill_time_msc;p0['id']=-1;p0['side']=d.side;p0.tofile(W/'qa_prop.bin');out=np.frombuffer(subprocess.check_output([str(U/'regrade'),str(W/'qa_ref.bin'),str(W/'qa_prop.bin')]),'i8');assert np.array_equal(out,d.target_id.to_numpy('i8'));res.append(dict(file=p.name,proposals=len(d),matched=int((out>=0).sum())))
pd.DataFrame(res).to_csv(R/'independent_regrade.csv',index=False);print('REGRADE',len(res),sum(r['proposals'] for r in res),flush=True)
