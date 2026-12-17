from common import *
OUT=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);rows=[];ports=[];qa=[]
for m in range(1,10):
 q,k,y,mp=load(m);a=np.fromfile(W/f'env{m:02}.bin',OUT).reshape(len(k),3);o=controls(y)
 for i in range(3):
  p=a[:,i];v=p['status']==1;z=p['ord'][v];assert (z>k['ord'][v]).all();assert (p['age'][v]==q['t'][z]-q['t'][k['ord'][v]]).all();assert (p['age'][v]<=30000).all();assert (p['mark'][v]==np.where(k['side'][v]==1,q['b'][z]-q['a'][k['ord'][v]],q['b'][k['ord'][v]]-q['a'][z])).all();o[f'envelope{i}']=dict(v=p['mark']/100.,age=p['age'],mae=p['mae']/100.,ord=p['ord'],status=v);qa.append(dict(month=m,policy=f'envelope{i}',paths=len(k),timely=int(v.sum())))
 for src in ['LN41','LN42']:
  ii=mp[src];dec=q['t'][k['ord'][ii]-1];fill=q['t'][k['ord'][ii]];valid=(y['valid'][ii]==1)&(fill-dec<=2000);emb=(dec%DAY>=120000)&(fill%DAY<DAY-32000)
  for name,z in o.items():
   for block,b in [('all',np.ones(len(ii),bool)),('cal',emb&(dec//DAY%5==0)),('diag',emb&(dec//DAY%5==1))]:
    j=ii[b&valid];assert z['status'][j].all();rows.append(dict(month=m,source=src,block=block,policy=name,**metrics(y,z['v'],z['age'],z['mae'],z['status'],j)))
    r,_=portfolio(q,k,y,z,ii,block);ports.append(dict(month=m,block=block,policy=src+'_'+name,**r))
d=pd.DataFrame(rows);d.to_csv(P/'envelope_monthly.csv',index=False);g=d.groupby(['source','block','policy']).sum(numeric_only=True).drop(columns='month');n=g.n
for v in ['gross','oracle','mae']:g['mean_'+v]=g['sum_'+v]/n
g['mean_net_after_fee']=g.mean_gross-FEE;g['positive_pct']=100*g.positive/n;g['loss200_pct']=100*g.loss200/n;g['mean_hold_s']=g.sum_age/n/1000;g['capture_ratio']=g.sum_capture/g.sum_oracle_positive;g['loss_regret']=g.sum_loss_regret/g.oracle_nonpositive;g['nonpositive_exit']=g.sum_exit_nonpositive/g.oracle_nonpositive;g.to_csv(P/'envelope_summary.csv');cal=g.loc[('LN41','cal')];s=cal.loc[[n for n in cal.index if n.startswith('envelope')]].mean_gross.idxmax();(P/'envelope_selection.json').write_text(json.dumps({'selected_envelope':s},indent=2));print('selected',s);print(g.loc[('LN41','cal'),['n','mean_gross','loss200_pct','nonpositive_exit','capture_ratio','mean_hold_s']]);print(g.loc[('LN41','diag'),['n','mean_gross','loss200_pct','nonpositive_exit','capture_ratio','mean_hold_s']]);d=pd.DataFrame(ports);d.to_csv(P/'envelope_portfolio_monthly.csv',index=False);p=d.groupby(['block','policy']).agg({**{c:'sum' for c in ['proposals','admitted','completed','busy_skipped','order_expired','deadline_failures','terminal_unresolved','full_path_unverified','gross','net','wins']},'booked_dd':'max'});p['mean_net']=p.net/p.completed;p.to_csv(P/'envelope_portfolio_summary.csv');print(p.loc['diag'][['admitted','net','mean_net','deadline_failures']]);pd.DataFrame(qa).to_csv(P/'envelope_qa.csv',index=False)
