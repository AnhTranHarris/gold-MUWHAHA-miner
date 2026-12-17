from hold_research import *
O=np.dtype([('ord','<i8'),('age','<i8'),('requested','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);V=np.dtype([('ord','<i8'),('t','<i8'),('p','<f4'),('q','<f4'),('side','<i4'),('admit','<i4')]);rows=[];out=[]
models=json.loads((R/'hold_coefficients.json').read_text())['models'];selected=json.loads((R/'hold_selection.json').read_text());print(selected,flush=True)
for m in range(1,10):
 k,y,a,q=read(m);p=np.flatnonzero(y['valid']==1);n=len(k);z=y[p];ii=np.arange(len(p));d=pd.read_csv(W/f'early100_{m:02}.csv.gz');assert np.array_equal(k['ord'][a['LN42_early']],d.fill_quote_ordinal) and np.array_equal(k['side'][a['LN42_early']],d.side)
 for name,mode,mod,margin in [('trail_100_200',1,'mean',0.),('survival_-0.05',0,'survival',-.05),('survival_0.05',0,'survival',.05),('fixed_28000',2,'mean',0.)]:
  subprocess.run([str(W/'hold_replay'),str(U/f'month{m:02}.bin'),str(W/f'key{m:02}.bin'),str(W/'native_hold.bin'),str(mode),str(R/f'{mod}.coef'),str(margin)],check=True);v=np.fromfile(W/'native_hold.bin',O);assert len(v)==n
  ix=decisions(z,'ridge',np.array(models[mod]),margin) if mode==0 else decisions(z,'trail',trail=100,loss=200) if mode==1 else np.full(len(p),10);s=z['stage'][ii,ix];w=v[p];assert (w['status']==1).all();assert np.array_equal(w['ord'],s['ord']) and np.array_equal(w['age'],s['age']) and np.array_equal(w['mark'],s['mark']) and np.array_equal(w['mae'],s['mae']);assert np.array_equal(w['requested'],q['t'][k['ord'][p]]+CLOCK[ix]);assert (v['age'][v['status']==1]<=30000).all()
  rows.append(dict(month=m,policy=name,paths=n,eligible_exact=len(p),timely_all=int((v['status']==1).sum()),deadline_gap=int((v['status']==-1).sum()),end_missing=int((v['status']==0).sum())))
  if name in ('trail_100_200','survival_-0.05'):
   j=a['LN41'];vv=v[j];keep=(y['valid'][j]==1)&(q['t'][k['ord'][j]]-a['LN41_t']<=2000);data=pd.DataFrame(dict(entry_ordinal=k['ord'][j],side=k['side'][j],eligible=keep,close_request_ms=vv['requested'],exit_ordinal=vv['ord'],exit_age_ms=vv['age'],exit_cents=vv['mark'],mae_cents=vv['mae'],status=vv['status'],oracle_exit_ordinal=y['best_ord'][j],oracle_best_cents=y['best'][j]));data.to_csv(R/f'{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':3})
 print(m,rows[-1],flush=True)
pd.DataFrame(rows).to_csv(R/'native_hold_qa.csv',index=False)
