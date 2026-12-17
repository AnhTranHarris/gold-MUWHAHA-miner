"""Independent scalar checks and regrade compact decisions; create primary/diagnostic scorecards."""
from research import *
import zipfile,csv
raw=Path('/tmp/aovl2/raw');Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);rng=np.random.default_rng(902);source=[];qa=[];stress=[];receipt=[];rows=[]
parentzip=O.parent/'AOVL30_v8_directional_reliability_robustness.zip'
with zipfile.ZipFile(parentzip) as zip:
 assert zip.testzip() is None;prefix='AOVL30_v8/';manifest=zip.read(prefix+'SHA256SUMS').decode().splitlines()
 for line in manifest:
  h,f=line.split(maxsplit=1);assert hashlib.sha256(zip.read(prefix+f.removeprefix('./'))).hexdigest()==h
 pins=pd.read_csv(__import__('io').BytesIO(zip.read(prefix+'source_receipt.csv')));parent_receipt=pd.read_csv(__import__('io').BytesIO(zip.read(prefix+'decision_receipt.csv')))
 with parentzip.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
 pd.DataFrame([dict(archive=parentzip.name,sha256=h,verified_manifest=len(manifest),crc='pass')]).to_csv(O/'parent_receipt.csv',index=False)
for m in range(1,10):
 file=raw/f'month{m:02}.bin';q=np.memmap(file,Q,'r');a=np.fromfile(P/f'input{m}.bin',R);path=np.fromfile(T/f'm{m}.path','i4').reshape(-1,2,4);d=np.fromfile(V8/f'm{m}.stress','i4').reshape(-1,3,3);g=a['valid']>0
 with file.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 assert h==pins[pins.month==m].sha256.iloc[0];assert np.array_equal(path[g,:,0],a['y'][g]);source.append(dict(month=m,quotes=len(q),candidates=len(a),strict=int(g.sum()),sha256=h))
 for i in rng.choice(np.flatnonzero(g),100,replace=False):
  f=int(a['f'][i]);t=int(q['t'][f]);end=np.searchsorted(q['t'],t+30000,side='right');assert end<len(q);ix=np.arange(f+1,end);assert len(ix)>0;v=np.stack([q['b'][ix]-q['a'][f]-2,q['b'][f]-q['a'][ix]-2],axis=1);dur=np.minimum(t+30000,q['t'][ix+1])-q['t'][ix]
  for s in (0,1):
   y=v[:,s];first=int(q['t'][ix[np.flatnonzero(y>0)[0]]]-t) if (y>0).any() else 30001;ans=[int(y.max()),int(dur[y>0].sum()),int(dur[y>20].sum()),first];assert np.array_equal(ans,path[i,s]);qa.append(dict(month=m,candidate=int(i),side=s,metrics=4))
 for mode in (0,1):
  for nm in [f'decisions_{mode}_{m}.npz',f'adaptive_decisions_{mode}_{m}.npz']:
   with np.load(O/nm,allow_pickle=False) as z:
    assert int(z['n'])==len(a)
    for key in z.files:
     if not key.endswith('_chosen'):continue
     name=key[:-7];choose=np.unpackbits(z[key])[:len(a)].astype(bool);sell=np.unpackbits(z[name+'_sell'])[:len(a)].astype(bool);assert not (sell&~choose).any();o=np.where(choose,sell,-1).astype('i1');sh=hashlib.sha256(o.tobytes()).hexdigest();receipt.append(dict(month=m,schedule=mode,model=name,n=len(a),trades=int(choose.sum()),side_sha256=sh));
     if name in ('parent','R29_expert_reliable','R31_rank_parent'):
      pr=parent_receipt[(parent_receipt.month==m)&(parent_receipt.schedule==mode)&(parent_receipt.model==name)];assert sh==pr.side_sha256.iloc[0]
     i=np.flatnonzero(choose);s=o[i];valid=g[i];v=path[i,s,0];vv=v[valid];qpath=path[i,s];ex=valid&(np.sum(a['y'][i]>0,axis=1)==1);parent=np.fromfile((P/'broad_run' if mode else P)/f'm{m}_R19_tree.bin',U)['side'];r=dict(schedule=mode,month=m,model=name,trades=len(i),strict=int(valid.sum()),unknown=int((~valid).sum()),wins=int((vv>0).sum()),losses=int((vv<0).sum()),breakeven=int((vv==0).sum()),gross_profit_cents=int(vv[vv>0].sum(dtype='i8')),gross_loss_cents=int(vv[vv<0].sum(dtype='i8')),net_cents=int(vv.sum(dtype='i8')),exclusive=int(ex.sum()),correct=int((ex&(v>0)).sum()),active_days=len(np.unique(a['t'][i]//86400000)),positive_ms=int(qpath[valid,1].sum(dtype='i8')),margin_ms=int(qpath[valid,2].sum(dtype='i8')),win_10=int((valid&(v>10)).sum()),win_20=int((valid&(v>20)).sum()),net_20=int((vv-20).sum(dtype='i8')),new=int((parent[i]<0).sum()),removed=int(((parent>=0)&(o<0)).sum()));
     for sd,lab in [(0,'buy'),(1,'sell')]:
      zz=s==sd;r[lab+'_trades']=int(zz.sum());r[lab+'_wins']=int((zz&valid&(v>0)).sum());r[lab+'_net_cents']=int(v[zz&valid].sum(dtype='i8'))
     rows.append(r)
     for k,delay in enumerate([100,250,500]):
      good=d[i,k,0]>0;w=d[i,k,1+s];stress.append(dict(schedule=mode,month=m,model=name,scenario=f'delay_{delay}ms',trades=len(i),strict=int(good.sum()),wins=int((good&(w>0)).sum()),net_cents=int(w[good].sum(dtype='i8'))))
     for cost in [5,10,20]:stress.append(dict(schedule=mode,month=m,model=name,scenario=f'extra_{cost}c',trades=len(i),strict=int(valid.sum()),wins=int((vv>cost).sum()),net_cents=int((vv-cost).sum(dtype='i8'))))
 print('verified',m,flush=True)
pd.DataFrame(source).to_csv(O/'source_receipt.csv',index=False);pd.DataFrame(qa).to_csv(O/'scalar_qa.csv',index=False);pd.DataFrame(receipt).to_csv(O/'decision_receipt.csv',index=False)
old=pd.concat([pd.read_csv(O/f'{p}monthly_{mode}.csv') for p in ('','adaptive_') for mode in (0,1)],ignore_index=True);cols=['schedule','month','model','trades','strict','wins','net_cents'];x=pd.DataFrame(rows);keys=cols[:3];both=old[cols].merge(x[cols],on=keys,suffixes=('_old','_new'),validate='one_to_one');assert len(both)==len(old);assert all((both[c+'_old']==both[c+'_new']).all() for c in cols[3:]);print('original scorecard rows checked',len(both),'regenerated rows',len(x),flush=True);x.to_csv(O/'monthly.csv',index=False)
for tag,mask in [('all',x.month>=1),('feb_sep',x.month>=2),('jun_sep',x.month>=6)]:
 g=x[mask].groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g['trades_per_day']=g.trades/g.active_days;g['pf']=g.gross_profit_cents/-g.gross_loss_cents;g['net_per_trade']=g.net_cents/g.trades/100;g['avg_margin_seconds']=g.margin_ms/g.strict/1000;g['avg_positive_seconds']=g.positive_ms/g.strict/1000;g['cost20_accuracy']=g.win_20/g.trades;g['exclusive_accuracy']=g.correct/g.exclusive;g.to_csv(O/f'{tag}.csv',index=False)
s=pd.DataFrame(stress);s.to_csv(O/'stress_monthly.csv',index=False);s=s.groupby(['schedule','model','scenario']).sum(numeric_only=True).drop(columns='month').reset_index();s['accuracy']=s.wins/s.trades;s.to_csv(O/'stress_all.csv',index=False)
print('validated streams',len(receipt),'scalar metric checks',sum(r['metrics'] for r in qa))
