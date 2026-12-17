import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pathlib,subprocess,gzip,json,itertools,csv
from grade import neural,get,names,emit,D
from grid_grade import names as grid_names,get as grid_get
P=pathlib.Path(__file__).parent;os.chdir(P);results={}
for n in ['direct','arrival','direction','formation','barrier']+grid_names:
 a=np.load('tree_fixtures.npz');x=np.ascontiguousarray(a['x416' if n in grid_names else 'x320'],'f4');p=a[n];q=np.frombuffer(subprocess.check_output(['./parity',n+'.txt',str(x.shape[1])],input=x.tobytes()),'<f8').reshape(p.shape);err=float(np.max(abs(p-q)));assert err<1e-10,(n,err);results[n]={'rows':len(x),'max_abs_error':err}
for n in ['specialists','hybrid']:
 a=np.load(f'{n}_fixture.npz');p=neural(a['p'],n);err=float(np.max(abs(p-a['q'])));assert err<1e-5;results[n]={'rows':len(p),'max_abs_error':err}
# Real quote-prefix and future perturbation tests. Preserve all same-ms rows at cut boundaries.
with gzip.open(str(pathlib.Path(os.environ.get('LEDGER_DATA','/mnt/data'))/'XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz'),'rt') as f:
 head=next(f);rows=list(itertools.islice(f,140000))
t=lambda s:int(s.split(',',2)[1]);cut=t(rows[69999]);short=[r for r in rows if t(r)<=cut];
for n,rr in [('full',rows),('prefix',short),('changed',rows)]:
 with gzip.open(f'qa_{n}.gz','wt') as f:
  f.write(head)
  for r in rr:
   if n=='changed' and t(r)>cut:
    cols=r.rstrip('\r\n').split(',');cols[2]=f'{float(cols[2])+10:.2f}';cols[3]=f'{float(cols[3])+10:.2f}';r=','.join(cols)+'\n'
   f.write(r)
for exe,models,fn,sel in [('scan',['direct','arrival','direction','formation','barrier'],get,'selected.json'),('grid',grid_names,grid_get,'grid_selected.json')]:
 data={}
 for n in ['full','prefix','changed']:
  out=subprocess.check_output([f'./{exe}',f'qa_{n}.gz','score']+[m+'.txt' for m in models],stderr=subprocess.DEVNULL);data[n]=np.frombuffer(out,D)
 a=data['full'];b=data['prefix'];c=data['changed'];n=len(b);assert n>0 and np.array_equal(a[:n],b) and np.array_equal(a[:n],c[:n]);checks=0
 for s in json.load(open(sel)):
  k=s['name'];pa=np.ascontiguousarray(fn(a['p'],k),'f4');pb=np.ascontiguousarray(fn(b['p'],k),'f4');pc=np.ascontiguousarray(fn(c['p'],k),'f4');assert np.allclose(pa[:n],pb,atol=1e-7) and np.allclose(pa[:n],pc[:n],atol=1e-7)
  def dec(x,p):return emit(x['t'].copy(),p,s['hi'],s['lo'],s['mode'])
  da=dec(a,pa);db=dec(b,pb);dc=dec(c,pc);assert np.array_equal(da[da<n],db) and np.array_equal(da[da<n],dc[dc<n]);checks+=len(db)
 results[exe]={'prefix_rows':n,'future_perturbation_rows':n,'decoder_prefix_decisions':checks,'configs':len(json.load(open(sel)))}
for x in P.glob('qa_*.gz'):x.unlink()
(P/'qa.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
