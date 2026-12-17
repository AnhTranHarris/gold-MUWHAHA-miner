"""Frozen cooperative candidate generalization; no retuning on June–September.
April uses March model, May–September use exact May model fitted before May.
"""
from capital_model import *

def run(m,periods):
 a=Replay(m);fitmonth=4 if m==4 else 5;mod=Capital(fitmonth);path=D/f'extended_{m:02}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['period'],r['key'],int(r['latency'])) for r in rows};prior=pd.read_csv(D.parent/'plerci_episode'/f'full_{m:02}_6.csv').set_index(['period','key','latency']);
 for typ,lo,hi in a.cohorts:
  if typ not in periods:continue
  key=a.dates[lo]
  for lat in LATS:
   if (typ,key,lat) in done:continue
   b,br,bv=a.run(lo,hi,lat,collect=1);orig,old=a.simulate(lo,hi,6,lat);assert np.array_equal(b,orig);z=prior.loc[(typ,key,lat)];assert abs(br['net']-z.net)<1e-6 and br['late']==z.late and abs(br['min_equity']-z.min_equity)<1e-6
   errors=[];calls=[0];accepted=[]
   def cb(ptr,n,stage):
    try:
     x=np.ctypeslib.as_array(ptr,shape=(n,)).copy();act=2 if x[41] else 1;calls[0]+=1;res=mod.choose(act,x[IDX].astype('f4'),'cooperative')
     if res:accepted.append((act,stage))
     return res
    except Exception as exc:errors.append(repr(exc));return 0
   o,r,v=a.run(lo,hi,lat,callback=cb,max_changes=2) if len(bv) else (b,br,bv);assert not errors,errors
   rows.append(dict(month=m,fit_month=fitmonth,key=key,period=typ,latency=lat,base_net=br['net'],base_equity=br['min_equity'],base_late=br['late'],base_loss=br['gross_loss'],base_closed=br['closed'],candidate_events=len(bv),model_calls=calls[0],release_count=sum(x[0]==1 for x in accepted),veto_count=sum(x[0]==2 for x in accepted),changed_receipts=int((o!=b).any(1).sum()),control_parity=len(b),**r));save_daily(path,rows)
  print('PERIOD',m,typ,key,flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2].split(','))
