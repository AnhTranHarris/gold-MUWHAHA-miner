"""Original 4O seal aggregation; read-only verification of all-month summaries."""
import json
import pandas as pd
from h06r4o_source import D,W
rows={}
for n in ('score','atlas','qa'):
 a=pd.concat([pd.read_csv(D/f'{n}_{m}.csv') for m in range(1,10)],ignore_index=True);pd.testing.assert_frame_equal(a,pd.read_csv(D/f'{n}_all.csv'));rows[n+'_all']=len(a)
s=pd.read_csv(D/'score_all.csv');summary=s[s.month>1].drop(columns='month').groupby(['config','policy','lat'],as_index=False).sum(numeric_only=True);pd.testing.assert_frame_equal(summary,pd.read_csv(D/'summary.csv'));rows['summary']=len(summary)
a=pd.read_csv(D/'atlas_all.csv');cohort=a.drop(columns='month').groupby(['config','age_ms','group','pressure','velocity'],as_index=False).sum(numeric_only=True);pd.testing.assert_frame_equal(cohort,pd.read_csv(D/'cohort_summary.csv'));rows['cohort_summary']=len(cohort)
out=dict(status='PASS_ORIGINAL_4O_SEAL_AGGREGATE',rows=rows,fit_called=False);(W/'h06r4o_aggregate_receipt.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
