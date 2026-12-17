from pathlib import Path
import numpy as np,pandas as pd,subprocess,sys,time
P=Path(__file__).resolve().parent;W=P/'work';R=P/'results';Q=P.parent/'LN_FULL_RECONSTRUCTION';U=P.parent/'LN31_AUDIT';DT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);AT=np.dtype([('t','<i8'),('side','<i4')]);F=96
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):
  st=time.monotonic();a=pd.read_csv(U/f'results/uncertain_direct_proposals{m:02}.csv.gz');z=np.load(U/f'work/meta{m:02}.npz');t=z['t'];assert a.fill_time_msc.is_monotonic_increasing and a.fill_time_msc.is_unique and np.all(np.diff(t)>0)
  b=np.empty(len(a),AT);b['t']=a.fill_time_msc;b['side']=a.side;b.tofile(W/f'a{m:02}.bin');t.astype('<i8').tofile(W/f't{m:02}.bin');o=W/f'feat{m:02}.bin';log=W/f'log{m:02}.txt';out=W/f'corrected{m:02}.csv'
  with o.open('wb') as f,log.open('w') as l:subprocess.run([str(W/'replay'),str(Q/f'month{m:02}.bin'),str(W/f'a{m:02}.bin'),str(W/f't{m:02}.bin'),str(out)],stdout=f,stderr=l,check=True)
  assert o.stat().st_size==len(t)*F*4
  print(m,len(a),len(t),log.read_text().strip(),round(time.monotonic()-st,2),flush=True)
