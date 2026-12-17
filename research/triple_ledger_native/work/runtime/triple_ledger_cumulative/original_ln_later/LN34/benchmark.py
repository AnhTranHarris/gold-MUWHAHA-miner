from pathlib import Path
import numpy as np,pandas as pd,subprocess
P=Path(__file__).resolve().parent;W=P/'work';R=P/'results';Q=P.parent/'LN_FULL_RECONSTRUCTION';rows=[]
for m in range(1,10):
 path=W/f'bench{m:02}.bin';subprocess.run([str(W/'benchmark'),str(Q/f'month{m:02}.bin'),str(Q/f'target{m:02}.txt'),str(path)],check=True);a=np.loadtxt(Q/f'target{m:02}.txt',dtype='i8',ndmin=2);o=np.fromfile(path,'f4').reshape(-1,8);assert len(a)==len(o);v=o[np.isfinite(o).all(1)];rows.append(dict(month=m,reference=len(a),eligible=len(v),sum30=float(v[:,3].sum(dtype='f8')/100),sumbar=float(v[:,5].sum(dtype='f8')/100),win=int((v[:,4]==1).sum()),loss=int((v[:,4]==-1).sum()),positive3=int((v[:,0]>0).sum()),positive8=int((v[:,1]>0).sum()),positive15=int((v[:,2]>0).sum()),positive30=int((v[:,3]>0).sum()),sum_mfe=float(v[:,6].sum(dtype='f8')/100),sum_mae=float(v[:,7].sum(dtype='f8')/100)))
d=pd.DataFrame(rows);d.to_csv(R/'ledger_benchmark_monthly.csv',index=False);s=[]
for name,g in [('Jan-Sep',d),('May-Sep',d[d.month>=5])]:
 v=g.sum(numeric_only=True);n=v.eligible;s.append(dict(period=name,reference=int(v.reference),eligible=int(n),mean30=v.sum30/n,meanbar=v.sumbar/n,win_rate=v.win/n,loss_rate=v.loss/n,positive3=v.positive3/n,positive8=v.positive8/n,positive15=v.positive15/n,positive30=v.positive30/n,mfe=v.sum_mfe/n,mae=v.sum_mae/n))
pd.DataFrame(s).to_csv(R/'ledger_benchmark_summary.csv',index=False)
