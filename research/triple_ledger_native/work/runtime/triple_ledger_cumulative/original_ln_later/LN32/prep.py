from pathlib import Path
import numpy as np,subprocess,time,sys
P=Path(__file__).resolve().parent;W=P/'work';Q=P.parent/'LN_FULL_RECONSTRUCTION';U=P.parent/'LN31_AUDIT/work';DT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);CD=np.dtype([('t','<i8'),('p','<f4',(2,))]);F=216
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):
  st=time.monotonic();z=np.load(U/f'meta{m:02}.npz');t=z['t'];c=np.empty(len(t),CD);c['t']=t;c['p']=z['base'];i=W/f'c{m:02}.bin';c.tofile(i);o=W/f'features{m:02}.bin'
  with o.open('wb') as f:subprocess.run([str(W/'corrective'),str(Q/f'month{m:02}.bin'),str(i)],stdout=f,check=True)
  assert o.stat().st_size==len(t)*F*4;print(m,len(t),round(time.monotonic()-st,2),flush=True)
