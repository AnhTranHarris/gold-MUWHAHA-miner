from forensic import *
rows=[]
for m in range(1,10):
 f=pd.read_csv(W/f'forensic{m:02}.csv');x=np.fromfile(W/f'fx{m:02}.bin','f4').reshape(-1,60);y=np.fromfile(W/f'fy{m:02}.bin','f4').reshape(-1,2,8)/100.;v=y[np.arange(len(f)),(f.side<0).to_numpy('i4')];f['mark']=v[:,3];f['bar']=v[:,5];f['reward']=.6*f.mark+.4*f.bar;f['spreadbin']=pd.cut(f.spread,[-1,.12,.16,.2,.24,.32,100],right=False);f['volbin']=pd.cut(x[:,34],[-1,.6,1.5,10000],right=False);f['block']=np.where(f.t//DAY%5>=2,'fit',np.where(f.t//DAY%5==0,'cal','diag'));ok=np.isfinite(f.reward)&(f.fill-f.t<=2000)&(f.t%DAY>=120000)&(f.fill%DAY<DAY-32000);g=f[ok].groupby(['source','block','spreadbin','volbin'],observed=True).agg(n=('reward','size'),sum_reward=('reward','sum'),sum_mark=('mark','sum'),sum_bar=('bar','sum')).reset_index();g['month']=m;rows.append(g)
pd.concat(rows).to_csv(R/'cost_forensics.csv',index=False)
