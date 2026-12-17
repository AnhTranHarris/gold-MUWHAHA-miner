import pathlib
import pandas as p
D=pathlib.Path(__file__).resolve().parent
x=p.concat([p.read_csv(D/f'month_{n}.csv') for n in range(1,10)],ignore_index=True);x.to_csv(D/'monthly.csv',index=False)
x.groupby(['config','policy','side'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(D/'all.csv',index=False)
a=p.concat([p.read_csv(D/f'atlas_{n}.csv') for n in range(1,10)],ignore_index=True);a.to_csv(D/'atlas_monthly.csv',index=False);a.groupby(['config','age','side','state','cost_bucket'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(D/'atlas_all.csv',index=False)
x=x[x.side==-1];r=x[x.policy=='reference'].merge(x[x.policy=='abstention'],on=['month','config'],suffixes=('_ref','_abst'));r['random_expected']=r.net_ref*r.executed_abst/r.executed_ref;r['above_random']=r.net_abst-r.random_expected;r.to_csv(D/'abstention_diagnostic.csv',index=False)
