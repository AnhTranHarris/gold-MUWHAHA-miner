"""Exercise the missing prior-day reference branch on original archived contexts."""
from pathlib import Path
import json
import plerci_reserve_connection as p
c=p.ColdReference(4);r=p.ReserveReference(4);a=p.enrich(4);a['day']=a.ms//86400000;out={};n=0
for day,g in a.groupby('day',sort=True):
 h=r.current[(r.current.day<day)&(r.current.maturity<day*86400000)]
 if h.group.nunique()<32:continue
 for (act,side),b in g.groupby(['act','x0']):
  q=h[(h.act==act)&(h.x0==side)]
  if len(q)<16:continue
  for _,row in b.head(3).iterrows():
   x=row[[f'x{i}' for i in range(60)]].to_numpy('f8');cf,cd=c.query(x,int(act),int(row.ms));rf,rd=r.query(x,int(act),int(row.ms));assert 'prior_day' in rf;assert h.maturity.max()<day*86400000
   key=f'{day}/{act}/{int(side)}';out.setdefault(key,{'prior_day_rows':len(q),'max_maturity':int(q.maturity.max()),'day_cutoff':int(day*86400000),'queries':0,'cold_reference_forecasts':list(cf),'reserve_forecasts':list(rf)});out[key]['queries']+=1;n+=1
 if n>=18:break
assert n>0
(Path(__file__).resolve().parent/'plerci28_39_prior_day_source_receipt.json').write_text(json.dumps({'source_reference_only':True,'queries':n,'groups':out,'fit_called':False,'authority_changed':False},indent=2)+'\n')
