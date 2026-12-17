from pathlib import Path
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;W=Path('/tmp/ln39');R=P/'results';DAY=86400000
A=np.dtype([('t','<i8'),('ord','<i8'),('fill','<i8'),('side','<i4'),('score','<f4')]);L=[]
for m in range(1,10):
 a=np.fromfile(f'/tmp/ln36/ord{m:02}.bin',A);z=np.fromfile(W/f'timef{m:02}.bin','f4').reshape(-1,16);assert len(a)==len(z);ok=(a['t']%DAY>=120000)&(a['fill']%DAY<DAY-32000)&(a['fill']-a['t']<=2000);df=pd.DataFrame(z,columns=['best','age','best_anchor','base30','basebar','imp250','mark250','bar250','imp500','mark500','bar500','imp1000','mark1000','bar1000','fill_age','anchor_imp']);df['block']=a['t']//DAY%5;df['ok']=ok;df['month']=m;L.append(df)
d=pd.concat(L,ignore_index=True);d=d[d.ok];out=[]
for name,b in [('all',np.ones(len(d),bool)),('cal',d.block==0),('diag',d.block==1),('fit',d.block>=2)]:
 g=d[b];valid=np.isfinite(g.base30)&np.isfinite(g.basebar);g=g[valid];r={'block':name,'n':len(g),'better5':(g.best>=5).mean(),'better10':(g.best>=10).mean(),'median_best_cents':g.best.median(),'mean_best_cents':g.best.mean(),'median_best_age_ms':g.age.median(),'base30':g.base30.mean()/100}
 for h in [250,500,1000]:
  b=g[np.isfinite(g[f'mark{h}'])&np.isfinite(g[f'bar{h}'])];r[f'n{h}']=len(b);r[f'paired_entry_improvement{h}']=b[f'imp{h}'].mean()/100;r[f'paired_mark_delta{h}']=(b[f'mark{h}']-b.base30).mean()/100;r[f'paired_combined_delta{h}']=(.6*(b[f'mark{h}']-b.base30)+.4*(b[f'bar{h}']-b.basebar)).mean()/100
 out.append(r)
pd.DataFrame(out).to_csv(R/'timing_forensics.csv',index=False);print(pd.DataFrame(out).to_string(index=False))
