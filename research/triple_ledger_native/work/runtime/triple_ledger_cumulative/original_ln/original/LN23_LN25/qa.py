import gzip,itertools,pathlib,subprocess,numpy as np,pandas as pd,json,tempfile,os
from context import apply
from grade import emit
P=pathlib.Path(__file__).parent;ROOT=pathlib.Path(os.environ.get('LEDGER_DATA','/mnt/data'));names=['control','proto','contrast','hard','teacher','aligned','elastic'];dtype=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(2*len(names),))]);q={}
with gzip.open(ROOT/'XAUUSD_MT5_BROKER_2026_01_ticks_ALL.csv.gz','rt') as f:head=next(f);lines=list(itertools.islice(f,90000))
tm=lambda s:int(s.split(',',2)[1]);cut=45000
while tm(lines[cut])==tm(lines[cut-1]):cut+=1
with tempfile.TemporaryDirectory() as d:
 paths=[]
 for name,rr in [('full',lines),('prefix',lines[:cut]),('perturb',lines[:cut]+[','.join(v[:2]+[f'{float(v[2])+1.23:.2f}',f'{float(v[3])+1.23:.2f}']+v[4:]) for v in [line.split(',') for line in lines[cut:]]])]:
  path=pathlib.Path(d)/f'{name}.gz';paths.append(path)
  with gzip.open(path,'wt') as f:f.write(head);f.writelines(rr)
 def run(path):return np.frombuffer(subprocess.check_output([str(P/'traj'),str(path),'score']+[str(P/f'{name}.txt') for name in names],stderr=subprocess.DEVNULL),dtype=dtype)
 full,pre,pert=map(run,paths);assert np.array_equal(pre,full[:len(pre)]);n=np.searchsorted(full['t'],tm(lines[cut]));assert np.array_equal(pert[:n],full[:n]);q.update(prefix_candidates=len(pre),perturb_candidates=int(n),models=len(names))
 # Verify frozen context decoder uses observable decision timestamps and remains prefix invariant.
 r=pd.read_csv(P/'phase_context_fit.csv').correction.to_numpy('f4');s=json.loads((P/'selectedctx.json').read_text())['context50'];p=apply(full,r,.5,1);z=apply(pre,r,.5,1);assert np.array_equal(z,p[:len(pre)]);ix=emit(p,s['h'],s['l'],s['mode']);iy=emit(z,s['h'],s['l'],s['mode']);assert np.array_equal(ix[ix<len(pre)],iy);q['decoded_prefix_entries']=len(iy)
for name in names:
 f=np.load(P/f'{name}_fixture.npz');c=np.frombuffer(subprocess.check_output([str(P/'fixture'),str(P/f'{name}.txt')],input=f['x'].astype('f4').tobytes()),dtype='f4').reshape(-1,2);e=float(np.max(abs(c-f['pred'])));assert e<2e-6;q[name+'_export_recheck']={'rows':len(c),'max_error':e}
(P/'qa.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
