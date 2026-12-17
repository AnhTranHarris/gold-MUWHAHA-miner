from pathlib import Path
import pandas as pd
D=Path(__file__).resolve().parent
s=pd.concat([pd.read_csv(x) for x in sorted(D.glob('atlas_[1-9].csv'))]);s.to_csv(D/'atlas_all.csv',index=False);s.groupby(['config','age','rel','positive','lat']).sum(numeric_only=True).drop(columns=['month','side']).to_csv(D/'atlas_summary.csv');pd.concat([pd.read_csv(x) for x in sorted(D.glob('qa_[1-9].csv'))]).to_csv(D/'qa_all.csv',index=False)
