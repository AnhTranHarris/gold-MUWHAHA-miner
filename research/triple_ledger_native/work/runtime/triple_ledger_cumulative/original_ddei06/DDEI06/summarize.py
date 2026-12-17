import pathlib,pandas as pd
p=pathlib.Path(__file__).resolve().parent
s=pd.concat([pd.read_csv(p/f'score_{i}.csv') for i in range(1,10)]);s.to_csv(p/'score_all.csv',index=False);s.query('month>=2').groupby(['config','kind','policy','lat'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(p/'score_summary.csv',index=False)
q=pd.concat([pd.read_csv(p/f'qa_{i}.csv') for i in range(1,10)]);q.to_csv(p/'qa_all.csv',index=False)
b=pd.concat([pd.read_csv(p/f'atlas_{i}.csv') for i in range(2,10)]);b.to_csv(p/'atlas_all.csv',index=False);b.groupby(['config','relation','role','aligned'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(p/'atlas_summary.csv',index=False)
