from pathlib import Path
import subprocess,os,hashlib,json,gzip
import numpy as np
P=Path(__file__).resolve().parent;Q=P.parent/'LN_FULL_RECONSTRUCTION';O=P/'results';D=P/'qa_work';D.mkdir(exist_ok=True)
q=np.fromfile(Q/'month05.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],count=100000)
q.tofile(D/'prefix.bin')
with gzip.open(D/'prefix.csv.gz','wt',compresslevel=1) as f:
 f.write('time,time_msc,bid,ask\n');f.writelines(f'{t//1000},{t},{b/100:.2f},{a/100:.2f}\n' for t,b,a in q)
rows=[]
for v,n,args,k,width in [('16','grid',['rolling_control.txt','fib_grid.txt','lattice.txt','lattice_only.txt'],2,8),('19','graph',['additive.txt','graph.txt'],1,4),('21','micro',['control_aux.txt','micro_control.txt','micro_supervised.txt'],2,6),('25','traj',['proto.txt'],0,2)]:
 cwd=P/v;subprocess.run(['g++','-O3','-march=native','-fopenmp','-std=c++17',n+'.cpp','-lz','-o',str(D/f'{v}_original')],cwd=cwd,check=True)
 fmt=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(width,))]);res=[]
 for exe,path in [(str(D/f'{v}_original'),D/'prefix.csv.gz'),('./replay',D/'prefix.bin')]:
  r=subprocess.run([exe,str(path),'score',*args],cwd=cwd,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);res.append(np.frombuffer(r.stdout,dtype=fmt))
 a,b=res;assert len(a)==len(b) and np.array_equal(a['t'],b['t']) and np.array_equal(a['fill'],b['fill']);pa=a['p'][:,2*k:2*k+2];pb=b['p'][:,2*k:2*k+2];assert np.array_equal(pa,pb),v;rows.append(dict(model='LN'+v,quotes=len(q),candidate_rows=len(a),exact_probability_records=len(a),max_abs_error=float(np.max(np.abs(pa-pb)))));print(rows[-1],flush=True)
(O/'adapter_qa.json').write_text(json.dumps(rows,indent=2))
# Check actual extracted frozen archives against their own original manifests.
checks={}
for v in ['16','19','21','25']:
 d=P/v;man=json.loads((d/'MANIFEST.json').read_text());bad=[n for n,h in man.items() if hashlib.sha256((d/n).read_bytes()).hexdigest()!=h];assert not bad,(v,bad);checks[v]=len(man)
# verify reconstruction package manifest too
man=json.loads((Q/'MANIFEST.json').read_text());bad=[n for n,h in man.items() if hashlib.sha256((Q/n).read_bytes()).hexdigest()!=h];assert not bad,bad;checks['R1']=len(man)
(O/'source_archive_qa.json').write_text(json.dumps(checks,indent=2));print('manifest verified',checks,flush=True)
