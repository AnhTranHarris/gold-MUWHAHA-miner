"""Original V10 fitting-input contract; build target arrays without fitting/mutating coefficients."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ast,hashlib,json
import numpy as np
from pathlib import Path
from v10_source import OriginalV10
W=Path(__file__).resolve().parent;v=OriginalV10(W/'original_v10');f=np.load(W/'v10_fixture_capture.npz');a=f['r'];parents=f['parent'];X=f['X'];V9=f['V9'];geo=f['geo'];lab=f['path'];d,ct=v.r['neighbors'](a['dt'].copy(),a['y'].copy(),a['valid'].copy());jobs=[]
# Native distribution and competition, parent-selected actual and positive-only best-side labels.
# Exact original source assignments are executed, stopping before any fit or statistic updates.
run=next(n for n in ast.parse((W/'original_v10'/'research.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='run');loop=next(n for n in run.body if isinstance(n,ast.For));wanted={'elig','ix','i','Y','L','target','A','k','s','best','good'};nodes=[]
for n in loop.body:
 if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in wanted and n.lineno>=104 and n.lineno<=110:nodes.append(n)
for mode in range(2):
 z=v.basis(X[:,211*mode:211*mode+187].astype('f4'),geo[:,:60],V9[:,:64].astype('f4'),d);parent=parents[:,2*mode].astype('i1');rng=np.random.default_rng(1000+mode);valid=a['valid']>0;env=dict(np=np,a=a,z=z,lab=lab,ct=ct,parent=parent,rng=rng,valid=valid)
 # Restrict native source to the statements between the embargo and first statistic update.
 src=(W/'original_v10'/'research.py').read_text().splitlines();line=next(s.strip() for s in src if s.strip().startswith('elig=valid&'));exec(line[:line.index(';G+=')],env);i=env['i'];target=env['target'];assert target.shape==(len(i),19) and len(i)>0 and np.isfinite(target).all();assert np.all(a['t'][i]+62000<a['dt'][-1]);line=next(s.strip() for s in src if s.strip().startswith('k=np.flatnonzero(elig&'));exec(line,env);k=env['k'];s=env['s'];good=env['good'];jobs.append(dict(schedule=mode,native_rows=len(i),native_targets=target.size,modeled_parent_selected_rows=len(k),modeled_positive_unique_best_rows=int(good.sum()),native_sha256=hashlib.sha256(target.tobytes()).hexdigest(),coverage_rows=int(np.sum(a['t']+62000<a['dt'][-1])),fit_called=False))
 # R40 coverage inputs and R41 exact historical pair selection; no statistic mutation.
 env=dict(np=np,a=a,parent=parent,base=np.where(parent>=0,parent,parents[:,2*mode+1]>0).astype('i1'),z=z,rng=np.random.default_rng(415+mode));fnode=next(n for n in ast.parse((W/'original_v10'/'expand.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='pairfit');stmts=[]
 for node in fnode.body:
  if isinstance(node,ast.For):break
  stmts.append(node)
 exec(compile(ast.fix_missing_locations(ast.Module(body=stmts,type_ignores=[])),'pairfit-prefix','exec'),env);assert np.all(env['elig'][env['i']]) and np.all(env['elig'][env['j']]);pairs=[];loop=next(n for n in fnode.body if isinstance(n,ast.For));keep=[n for n in loop.body if isinstance(n,ast.Assign) and not isinstance(n,ast.AugAssign)]
 for side in (0,1):
  env['side']=side;exec(compile(ast.fix_missing_locations(ast.Module(body=keep,type_ignores=[])),'pairfit-target','exec'),env);assert env['D'].shape==(len(env['target']),393) and np.isfinite(env['target']).all();pairs.append(len(env['target']))
 # R43 separate side-specific paired regret input, original source statements, stop before storing historical samples.
 base=env['base'];valid=(a['valid']>0)&(a['t']+32000<a['dt'][-1]);rng=np.random.default_rng(4300+mode);x=np.column_stack([z[:,1:1+(z.shape[1]-37)//2],geo[:,60:94]]).astype('f4');counts=[]
 ln=next(k.strip() for k in (W/'original_v10'/'correct.py').read_text().splitlines() if k.strip().startswith('i=np.flatnonzero(valid&(parent==s))') and '6000' in k);ln=ln[:ln.index(';X[s].append')];env=dict(np=np,a=a,parent=parent,valid=valid,rng=rng,x=x)
 for side in (0,1):
  env['s']=side;exec(ln,env);assert np.all(valid[env['i']]) and np.isfinite(env['y']).all();counts.append(len(env['i']))
 jobs[-1].update(r41_pair_counts=pairs,r43_correction_rows=counts,r40_coverage_input_shape=list(geo[:,60:94].shape),r40_coverage_target_positive=int((a['valid']>0).sum()))
receipt=dict(status='V10_ORIGINAL_NATIVE_AND_BOOK_FIT_INPUTS_PASS',jobs=jobs,scope='Independent received probes and modeled parent selections; no real actual trade substitution, no coefficient update. Original R40 coverage and R41/R43 paired input constructions exercised on bounded fixture.');(W/'v10_fit_contract_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
