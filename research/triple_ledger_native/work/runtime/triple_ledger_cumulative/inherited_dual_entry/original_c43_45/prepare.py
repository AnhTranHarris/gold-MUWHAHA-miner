import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import ast,hashlib,zipfile,json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent; R=P.parent; T=Path('/tmp/hg31'); S=Path('/tmp/hg43'); sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(next(R.glob('*Corrected_CHECKPOINT*.zip')))=='e144b0a75cb2875d2ab5c34301b5fd31f03759d0a3bef1603824ba7a5d8faf20'
with zipfile.ZipFile(next(R.glob('*Restart42_Source*.zip'))) as z:
 for l in z.read('MANIFEST.sha256').decode().splitlines():
  h,n=l.split(maxsplit=1);n=n.lstrip('*');assert hashlib.sha256(z.read(n)).hexdigest()==h
h=np.load(T/'restore/entry_handoff_04.npz');F=h['f'];x=np.memmap(T/'x4.bin','f4','r').reshape(-1,140);np.testing.assert_array_equal(np.fromfile(T/'f4.bin','i4'),F)
a=ast.parse((S/'AOVL30_v16/research.py').read_text());rng=np.random.default_rng(1624);env={'np':np,'A':rng.normal(0,.15,(158,48)).astype('f4'),'phase':rng.uniform(-np.pi,np.pi,48).astype('f4')};exec(compile(ast.Module(body=[z for z in a.body if isinstance(z,ast.FunctionDef) and z.name in ('basis','statefeat')],type_ignores=[]),'orig','exec'),env)
w=np.load(S/'AOVL30_v16/policy_heads_1_4.npz');B=[env['basis']({'x':x,'mask':h['mask']},s) for s in range(2)];actual=[B[s]@w[f'actual{s}'] for s in range(2)];virtual=[np.clip((B[s]@w[f'virtual{s}'])[:,0],0,1) for s in range(2)];direct=np.zeros((len(F),7,2),'f4');err=0
for s in range(2):
 for state in range(7):
  for lo in range(0,len(F),12000):
   k=slice(lo,min(lo+12000,len(F)));g=env['statefeat'](B[s][k],state)@w[f'direct{s}'];d=g[:,0]+4*(g[:,1]-.805011*g[:,2])-.15*g[:,3];direct[k,state,s]=d;score=d+.25*(np.clip(actual[s][k,1],0,1)-.805011)+.10*np.clip(actual[s][k,0],-2,8)+.20*(virtual[s][k]-.5);err=max(err,float(np.max(abs(score-h['scores'][k,state,s]))))
assert err<1e-4
out=np.zeros((len(F),7,5),'f4');out[:,:,0]=np.tanh(direct[:,:,1]-direct[:,:,0]);out[:,:,1]=(.65*(np.clip(actual[1][:,1],0,1)-np.clip(actual[0][:,1],0,1))+.35*np.tanh(actual[1][:,0]-actual[0][:,0]))[:,None];out[:,:,2]=(virtual[1]-virtual[0])[:,None];out[:,:,3]=np.where(h['p'][:,1]<0,0,2*h['p'][:,1]-1)[:,None];out[:,:,4]=np.tanh(h['scores'][:,:,1]-h['scores'][:,:,0]);np.save('/tmp/hg43/advice.npy',out)
(P/'head_qa.json').write_text(json.dumps(dict(candidates=len(F),score_comparisons=len(F)*14,max_abs=err,head_sha=sha(S/'AOVL30_v16/policy_heads_1_4.npz'),advice_sha=sha(Path('/tmp/hg43/advice.npy'))),indent=2));print('head parity',err,flush=True)
