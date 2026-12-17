import os,numpy as np,pathlib,subprocess,gzip,itertools,json
from grade_base import emit
P=pathlib.Path(__file__).parent;os.chdir(P)
with gzip.open(str(pathlib.Path(os.environ.get('LEDGER_DATA','/mnt/data'))/'XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz'),'rt') as f: head=next(f);rows=list(itertools.islice(f,60000))
t=lambda s:int(s.split(',',2)[1]);cut=t(rows[29999]);short=[r for r in rows if t(r)<=cut]
for n,rr in [('full',rows),('prefix',short),('changed',rows)]:
 with gzip.open(f'qa_{n}.gz','wt') as f:
  f.write(head)
  for r in rr:
   if n=='changed' and t(r)>cut:
    cols=r.rstrip('\r\n').split(',');cols[2]=f'{float(cols[2])+10:.2f}';cols[3]=f'{float(cols[3])+10:.2f}';r=','.join(cols)+'\n'
   f.write(r)
res={};D=np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(6,))])
for exe,args,names,sel in [('score3',['control_aux.txt','frozen_aux.txt','joint_aux.txt'],['control_aux','frozen_aux','joint_aux'],'aux_selected.json'),('micro',['control_aux.txt','micro_control.txt','micro_supervised.txt'],['control_aux','micro_control','micro_supervised'],'selected.json'),('innov',['control_aux.txt','micro_supervised.txt','forecast.txt','forecast_control.txt','innovation.txt'],['micro_supervised','forecast_control','innovation'],'innov_selected.json')]:
 a,b,c=[np.frombuffer(subprocess.check_output(['./'+exe,f'qa_{n}.gz','score']+args,stderr=subprocess.DEVNULL),D) for n in ['full','prefix','changed']];n=len(b);assert n and np.array_equal(a[:n],b) and np.array_equal(a[:n],c[:n]),exe;checks=0
 for s in json.load(open(sel)):
  k=names.index(s['name']);pa,pb,pc=[np.ascontiguousarray(x['p'][:,2*k:2*k+2]) for x in [a,b,c]]
  def dec(x,p):return emit(x['t'].copy(),p,s['hi'],s['lo'],s['mode'])
  da,db,dc=dec(a,pa),dec(b,pb),dec(c,pc);assert np.array_equal(da[da<n],db) and np.array_equal(da[da<n],dc[dc<n]);checks+=len(db)
 res[exe]={'prefix_rows':n,'future_perturbation_rows':n,'decoder_prefix_decisions':checks,'configs':len(json.load(open(sel)))}
for x in P.glob('qa_*.gz'):x.unlink()
(P/'qa.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
