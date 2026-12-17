import pandas as pd,pathlib
D=pathlib.Path(__file__).resolve().parent
for name,keys,start in [('month',['config','policy','side'],1),('atlas',['config','age','side','state','regime'],1),('prob',['config','model'],2),('fit',['config','model','group'],2),('memory',['config','policy','side'],1)]:
 a=pd.concat([pd.read_csv(D/f'{name}_{m}.csv') for m in range(start,10)],ignore_index=True);a.to_csv(D/f'{name}_monthly.csv',index=False);b=a.drop(columns='month',errors='ignore').groupby(keys).sum(numeric_only=True).reset_index();b.to_csv(D/f'{name}_all.csv',index=False)
