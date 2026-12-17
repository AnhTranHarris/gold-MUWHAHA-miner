import numpy as np,pandas as pd, pathlib as pl, zipfile, hashlib,json,subprocess,sys
P=pl.Path(__file__).resolve().parent;ROOT=P.parent;W=pl.Path('/tmp/ln40');U=pl.Path('/tmp/ln35');R=P/'results';R.mkdir(exist_ok=True)
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);K=np.dtype([('ord','<i8'),('side','<i4')]);V=np.dtype([('ord','<i8'),('t','<i8'),('s','<i4',(4,))]);Y=np.dtype([(k,'<i4') for k in ['valid','mark','mfe','mae','best_age','opp_mfe','mae_before_best']]+[('first','<i4',(4,)),('hit_age','<i4',(4,))]+[(k,'<i4',(4,)) for k in ['hit_price','stop_age','stop_price','hit_ord','stop_ord']]+[(k,'<i4') for k in ['mark3','mark8','mark15']]+[('best_ord','<i8')]); DAY=86400000
levels=[25,50,100,200];parents={};refs={};pins={}
for m in range(35,40):
 p=next((ROOT/f'LN{m}').glob('*.zip'))
 with zipfile.ZipFile(p) as z:
  mf=json.loads(z.read('MANIFEST.json'));assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in mf.items());parents[p.name]=len(mf)
for p in sorted(ROOT.glob('R9_*OUTCOME*.zip')):
 pins[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
 with zipfile.ZipFile(p) as z:
  for n in z.namelist():
   if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):
    d=pd.read_csv(z.open(n));m=pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month;refs[m]=d
assert sum(map(len,refs.values()))==272352 and len(refs)==9
rows=[];probes=[];qa=[];rng=np.random.default_rng(1234)
for m in range(1,10):
 qpath=U/f'month{m:02}.bin';q=np.memmap(qpath,Q,'r');r=refs[m];pops={};names=['LN36','LN37','LN38','LN39'];streams=[];ledger=r.entry_quote_ordinal.to_numpy('i8')-1;rs=np.where(r.side=='BUY',1,-1).astype('i4')
 for l in ['entry','exit']:
  ix=r[l+'_quote_ordinal'].to_numpy('i8')-1;assert (ix>=0).all() and (ix<len(q)).all();assert np.array_equal(q['t'][ix],r[l+'_time_msc']);assert np.array_equal(q['b'][ix],np.rint(r[l+'_bid_usd']*100));assert np.array_equal(q['a'][ix],np.rint(r[l+'_ask_usd']*100))
 def add(name,idx,s,decision,score=None):
  k=np.empty(len(idx),K);k['ord']=idx;k['side']=s;pops[name]=(k,np.asarray(decision,dtype='i8'),score)
 add('Ledger',ledger,rs,q['t'][ledger]);
 for n in names:
  p=ROOT/n/'results'/f'{"ordinal_confirmed" if n=="LN36" else "native"}_{m:02}.csv.gz';d=pd.read_csv(p);i=d.fill_quote_ordinal_zero_based.to_numpy('i8');s=d.side.to_numpy('i4');t=d.decision_time_msc.to_numpy('i8');assert np.array_equal(q['t'][i-1],t) and np.array_equal(q['t'][i],d.fill_time_msc) and (np.diff(i)>0).all() and (np.diff(t)>=1500).all();add(n,i,s,t,d.score.to_numpy());streams.append(pd.Series(s,index=i,name=n));
  if n=='LN36':
   for th in [0.,.10]:
    mask=d.score.to_numpy()>=th;add(f'LN36_score_{th:.2f}',i[mask],s[mask],t[mask],d.score.to_numpy()[mask])
 # Causal vote at identical observed quote ordinal; no future or fill fields used by voter.
 v=pd.concat(streams,axis=1).fillna(0).sort_index();a=np.empty(len(v),V);a['ord']=v.index.to_numpy('i8')-1;a['t']=q['t'][a['ord']];a['s']=v[names].to_numpy('i4');a.tofile(W/'votes.bin');
 for quorum,base in [(2,False),(3,False),(4,False),(2,True),(3,True)]:
  name=f'vote{quorum}'+('_base' if base else '');subprocess.run([str(W/'vote'),str(W/'votes.bin'),str(W/'voted.bin'),str(quorum),str(int(base))],check=True);b=np.fromfile(W/'voted.bin',K);i=b['ord']+1;add(name,i,b['side'],q['t'][b['ord']]);assert (np.diff(q['t'][b['ord']])>=1500).all()
  # Independent vote replay, includes conflicts and global cooldown.
  bb=(a['s']==1).sum(1);ss=(a['s']==-1).sum(1);side=np.where((bb>ss)&(bb>=quorum),1,np.where((ss>bb)&(ss>=quorum),-1,0));side=np.where((side==a['s'][:,0])|(not base),side,0);last=-10**18;chosen=[]
  for j in np.flatnonzero(side):
   if a['t'][j]-last>=1500:chosen.append(j);last=a['t'][j]
  assert np.array_equal(a['ord'][chosen],b['ord']) and np.array_equal(side[chosen],b['side'])
 # earlier economic challengers with grouped timestamp fill, explicitly distinct provenance
 for name,n,stem in [('LN35_positive_grouped','LN35','feedback_8h_positive'),('LN36_fast_grouped','LN36','fast_mix_0.5x')]:
  d=pd.read_csv(ROOT/n/'results'/f'{stem}_{m:02}.csv.gz');t=d.decision_time_msc.to_numpy('i8');i=np.searchsorted(q['t'],t,side='right');ok=(i<len(q));assert ok.all() and np.array_equal(q['t'][i],d.fill_time_msc),name;add(name,i,d.side.to_numpy('i4'),t,d.score.to_numpy())
 if m>=5:
  with zipfile.ZipFile(next((ROOT/'LN34').glob('*.zip'))) as z:d=pd.read_csv(z.open(f'results/economic_only_{m:02}.csv.gz'),compression='gzip')
  t=d.decision_time_msc.to_numpy('i8');i=np.searchsorted(q['t'],t,side='right');assert (i<len(q)).all() and np.array_equal(q['t'][i],d.fill_time_msc);add('LN34_economic_grouped',i,d.side.to_numpy('i4'),t)
 # Unique paths only: multiple policies intentionally share entries.
 ks,inv=np.unique(np.concatenate([x[0] for x in pops.values()]),return_inverse=True);ks.tofile(W/'keys.bin');subprocess.run([str(W/'grade'),str(qpath),str(W/'keys.bin'),str(W/'y.bin')],check=True);yy=np.fromfile(W/'y.bin',Y);assert len(yy)==len(ks)
 # independent raw quote-path checks, including exact first passage and best exit.
 eligible=np.flatnonzero(yy['valid']);sample=rng.choice(eligible,min(300,len(eligible)),replace=False)
 for j in sample:
  k=ks[j];i=int(k['ord']);s=int(k['side']);end=np.searchsorted(q['t'],q['t'][i]+30000,side='right');p=q[i+1:end];x=(p['b']-q['a'][i]) if s==1 else (q['b'][i]-p['a']);o=(q['b'][i]-p['a']) if s==1 else (p['b']-q['a'][i]);y=yy[j];ix=int(np.argmax(x));assert y['mfe']==x[ix] and y['opp_mfe']==o.max() and y['mark']==x[-1] and y['best_ord']==i+1+ix and y['mae_before_best']==min(int(x[:ix+1].min()),int(q['b'][i]-q['a'][i]));
  for h,l in enumerate(levels):
   hit=np.flatnonzero(x>=l);fp=np.flatnonzero(abs(x)>=l);assert y['hit_age'][h]==(p['t'][hit[0]]-q['t'][i] if len(hit) else -1);assert y['first'][h]==(np.sign(x[fp[0]]) if len(fp) else 0);st=np.flatnonzero(x<=-[50,100,200,400][h]);assert y['hit_ord'][h]==(hit[0]+1 if len(hit) else 0) and y['stop_ord'][h]==(st[0]+1 if len(st) else 0)
 pos=0
 for name,(k,t,score) in pops.items():
  y=yy[inv[pos:pos+len(k)]];pos+=len(k);fill=q['t'][k['ord']];strict=(fill-t<=2000)&(t%DAY>=120000)&(fill%DAY<DAY-32000);valid=(y['valid']==1)&(fill-t<=2000)
  for block,b in [('all',np.ones(len(t),bool)),('cal',strict&(t//DAY%5==0)),('diag',strict&(t//DAY%5==1))]:
   mask=b&valid;z=y[mask];n=len(z);row=dict(month=m,policy=name,block=block,proposals=int(b.sum()),eligible=n,positive=int((z['mfe']>0).sum()),correct_direction=int((z['mfe']>z['opp_mfe']).sum()),tie=int((z['mfe']==z['opp_mfe']).sum()),sum_mark=int(z['mark'].sum()),sum_mfe=int(z['mfe'].sum()),sum_mae=int(z['mae'].sum()),sum_mae_before_best=int(z['mae_before_best'].sum()),sum_best_age=int(z['best_age'].sum()),positive_mark=int((z['mark']>0).sum()))
   for h,l in enumerate(levels):
    hit=z['hit_age'][:,h]>=0;row.update({f'hit{l}':int(hit.sum()),f'first{l}':int((z['first'][:,h]==1).sum()),f'stop{l}':int((z['first'][:,h]==-1).sum()),f'hit_age{l}':int(z['hit_age'][hit,h].sum())})
   for j,l in enumerate(levels):
    for h,sl in enumerate([50,100,200,400]):
     hit=z['hit_ord'][:,j];stop=z['stop_ord'][:,h];win=(hit>0)&((stop==0)|(hit<stop));loss=(stop>0)&((hit==0)|(stop<hit));assert not (win&loss).any();end=np.where(win,z['hit_price'][:,j],np.where(loss,z['stop_price'][:,h],z['mark']));probes.append(dict(month=m,policy=name,block=block,target=l,adverse=sl,eligible=n,target_first=int(win.sum()),adverse_first=int(loss.sum()),neither=int((~(win|loss)).sum()),sum_mark=int(end.sum())))
   for h,l in enumerate(levels):
    for tsec in [1,3,5,10,15,30]:row[f'hit{l}_by{tsec}']=int(((z['hit_age'][:,h]>=0)&(z['hit_age'][:,h]<=1000*tsec)).sum())
   rows.append(row)
  if name in ['LN36','vote3','vote4','LN36_score_0.00','LN36_score_0.10']:
   # compact executable evidence for every proposed entry; not used by inference.
   pd.DataFrame(dict(decision_time_msc=t,fill_quote_ordinal=k['ord'],side=k['side'],eligible=valid,best_exit_quote_ordinal=np.where(valid,y['best_ord'],-1),best_exit_cents=np.where(valid,y['mfe'],np.nan),last_mark_cents=np.where(valid,y['mark'],np.nan),first50=np.where(valid,y['first'][:,1],np.nan),first100=np.where(valid,y['first'][:,2],np.nan))).to_csv(R/f'{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
 qa.append(dict(month=m,quotes=len(q),unique_paths=len(ks),scalar_checks=len(sample),ledger=len(r),vote_events=len(v)));print(m,qa[-1],flush=True)
D=pd.DataFrame(rows);D.to_csv(R/'monthly.csv',index=False)
pr=pd.DataFrame(probes);pr.to_csv(R/'probe_monthly.csv',index=False);g=pr.groupby(['policy','block','target','adverse']).sum(numeric_only=True).drop(columns='month');g['target_first_pct']=100*g.target_first/g.eligible;g['adverse_first_pct']=100*g.adverse_first/g.eligible;g['mean_mark']=g.sum_mark/g.eligible/100;g.to_csv(R/'probe_summary.csv')
def summarize(d,fn):
 g=d.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');n=g.eligible;g['positive_pct']=100*g.positive/n;g['correct_direction_pct']=100*g.correct_direction/n;g['tie_pct']=100*g.tie/n;g['mean_mark']=g.sum_mark/n/100;g['mean_mfe']=g.sum_mfe/n/100;g['mean_mae']=g.sum_mae/n/100;g['mean_mae_before_best']=g.sum_mae_before_best/n/100;g['positive_mark_pct']=100*g.positive_mark/n;g['mean_best_s']=g.sum_best_age/n/1000
 for l in levels:
  for k in ['hit','first','stop']:g[f'{k}{l}_pct']=100*g[f'{k}{l}']/n
  g[f'mean_hit{l}_s']=g[f'hit_age{l}']/g[f'hit{l}']/1000
  for tsec in [1,3,5,10,15,30]:g[f'hit{l}_by{tsec}_pct']=100*g[f'hit{l}_by{tsec}']/n
 g.to_csv(R/fn);print(g.loc[(slice(None),'diag'),['proposals','eligible','hit50_pct','first50_pct','hit100_pct','first100_pct','mean_mark','mean_mfe']].to_string(),flush=True)
summarize(D[D.policy!='LN34_economic_grouped'],'summary.csv');summarize(D[D.month>=5],'may_sep.csv');(R/'qa.json').write_text(json.dumps(dict(parents=parents,source_pins=pins,monthly=qa),indent=2))
