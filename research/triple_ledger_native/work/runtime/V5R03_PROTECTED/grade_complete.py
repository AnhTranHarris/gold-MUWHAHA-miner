from pathlib import Path
import csv,json,hashlib,numpy as np
D=Path(__file__).resolve().parent
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
rows=[];summ=[]
for p in sorted((D/'r03_evidence').glob('*/complete.json')):
 c=json.loads(p.read_text());identity=c['identity'];m=identity['month'];cap=identity['capital'];lat=identity['latency'];assert identity['conditional'] is True
 b=None
 for r in c['results']:
  name=r['name'];f=p.parent/(name+'.npz');assert sha(f)==r['receipt_sha'] and r['verified'];a=np.load(f);o=a['o'];u=o[:,14]>0;v=o[u,5];units=o[u,16];assert np.all(units>0) and v.sum()==r['net'] and v[v>0].sum()==r['gross_profit'] and -v[v<0].sum()==r['gross_loss'];assert r['net']==r['gross_profit']-r['gross_loss'];assert int(a['diag'][18])==0
  assert int(r['closed'])==len(v);assert r['wins']==int((v>0).sum());assert r['volume_units']==units.sum();assert r['unit_net']==(v//units).sum()
  row=dict(month=m,capital=cap,latency=lat,configuration=name,opportunities=identity['anchors'],net=r['net']/100,gross_profit=r['gross_profit']/100,gross_loss=r['gross_loss']/100,ending=r['ending']/100,profit_factor=r['gross_profit']/max(1,r['gross_loss']),win_rate=100*r['wins']/max(1,r['closed']),closed=r['closed'],volume_units=int(units.sum()),unit_net=r['unit_net']/100,unit_gross_loss=float(-(v[v<0]//units[v<0]).sum())/100,dd=r['dd'],min_equity=r['min_equity']/100,margin_denied=r['margin_denied'],capacity_denied=r['capacity_denied'],session_denied=r['session_denied'],deadline=r['deadline'],stopouts=r['stopouts'],buy=r['buy']/100,sell=r['sell']/100,holding_actual=r['holding_feedback'][0],holding_corrective=r['holding_feedback'][1],holding_decisions=r['holding_feedback'][4],trail_actual=r['mature_actual'],trail_corrective=r['mature_corrective'],trail_triggers=r['triggers'],release_queries=r['transport_queries'],release=r['transport_release'],veto=r['transport_veto'],watchdog=r['watchdog_requests'],receipt_sha=r['receipt_sha'])
  if name=='R03':b=row
  if name=='Disabled_extension':
   q=np.load(p.parent/'R03.npz');assert all(np.array_equal(a[k],q[k]) for k in a.files)
  assert b is not None
  row.update(net_delta=round(row['net']-b['net'],2),loss_avoided=round(b['gross_loss']-row['gross_loss'],2),unit_net_delta=round(row['unit_net']-b['unit_net'],2),unit_loss_avoided=round(b['unit_gross_loss']-row['unit_gross_loss'],2));rows.append(row)
  if name=='Clean_V5':summ.append(row)
assert rows
for f,data in [('grades.csv',rows),('v5_monthly.csv',summ)]:
 with (D/f).open('w',newline='') as z:w=csv.DictWriter(z,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
print('complete',len(summ),'accounts',len(rows),'native runs');print('\n'.join(str({k:r[k] for k in ['month','capital','latency','net','net_delta','gross_loss','loss_avoided','deadline','closed','unit_net_delta','release_queries','trail_triggers']}) for r in summ))
