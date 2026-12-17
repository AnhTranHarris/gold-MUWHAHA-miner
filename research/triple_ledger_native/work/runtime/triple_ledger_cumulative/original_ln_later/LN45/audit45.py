import pathlib,sys,hashlib,json,os
os.environ['OPENBLAS_NUM_THREADS']='1'
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'));from common import *
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw'
O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')])
# Check every extracted parent manifest used in the compiled source tree.
parents={}
for name in ['LN35','LN36','LN41','LN42','LN43','LN44']:
 r=P.parent/name;d=json.loads((r/'MANIFEST.json').read_text());n=0
 for f,meta in d.items():
  p=r/f;sha=meta['sha256'] if isinstance(meta,dict) else meta
  assert p.is_file(),p
  with open(p,'rb') as h:assert hashlib.file_digest(h,'sha256').hexdigest()==sha,(name,f)
  n+=1
 parents[name]=n
base=pd.read_csv(P.parent/'LN43/envelope_portfolio_monthly.csv');baseline=pd.read_csv(P/'portfolio_monthly.csv');scores=pd.read_csv(P/'test_scores.csv.gz');day_rows=[];receipts=[]
for m in range(1,10):
 q,k,y,mp=load(m);i=mp['LN41'];o=i^1;ord=k['ord'][i];side=k['side'][i];t=q['t'][ord-1];f=q['t'][ord];assert np.array_equal(k['ord'][i],k['ord'][o]);assert np.array_equal(side,-k['side'][o]);assert (np.diff(ord)>0).all()
 d=pd.read_csv(P.parent/'LN41/results'/f'clean_1.0_{m:02}.csv.gz');assert np.array_equal(ord,d.fill_quote_ordinal);assert np.array_equal(side,d.side);assert np.array_equal(t,d.decision_time_msc);assert np.array_equal(f,d.fill_time_msc)
 a=np.fromfile(W/f'env{m:02}.bin',O).reshape(len(k),3)[:,0];g=a['status']==1;en=k['ord'][g];ex=a['ord'][g];assert (ex>en).all() and (a['age'][g]<=30000).all();assert np.array_equal(a['age'][g],q['t'][ex]-q['t'][en]);assert np.array_equal(a['mark'][g],np.where(k['side'][g]==1,q['b'][ex]-q['a'][en],q['b'][en]-q['a'][ex]));assert (a['mark'][g&(y['valid']==1)]<=y['best'][g&(y['valid']==1)]).all()
 p=dict(v=a['mark']/100.,age=a['age'],mae=a['mae']/100.,ord=a['ord'],status=g);r,_=portfolio(q,k,y,p,i,'all');b=base[(base.month==m)&(base.block=='all')&(base.policy=='LN41_envelope0')].iloc[0];assert all(np.isclose(r[n],b[n],atol=1e-8,rtol=0) for n in r)
 receipts.append(dict(month=m,exact_proposals=len(i),paired_paths=len(k),timely_marks_checked=int(g.sum()),parent_portfolio_exact=True))
 if m<4:continue
 valid=(y['valid'][i]==1)&(y['valid'][o]==1)&g[i]&g[o]&(f-t<=2000)&(t%DAY>=3600000)&(f%DAY<DAY-32000)
 delta=(a['mark'][o]-a['mark'][i])/100.
 for policy,s in scores[scores.month==m].groupby('policy'):
  assert np.array_equal(s['index'],i)
  flip=s.flip.to_numpy(dtype=bool);j=i^flip.astype(int);replayed,_=portfolio(q,k,y,p,j,'all');b=baseline[(baseline.month==m)&(baseline.policy==policy)].iloc[0];assert all(np.isclose(replayed[n],b[n],atol=1e-8,rtol=0) for n in replayed)
  z=pd.DataFrame(dict(day=(t//DAY)[valid],inc=np.where(flip,delta,0)[valid]));zz=z.groupby('day').inc.agg(['sum','size']).reset_index().assign(month=m,policy=policy);day_rows.append(zz)
# Day-block bootstrap descriptive uncertainty, not proof of prospective independence.
day=pd.concat(day_rows,ignore_index=True);day.to_csv(P/'daily_increment.csv',index=False);rng=np.random.default_rng(4501);res=[]
for policy,d in day.groupby('policy'):
 s=d['sum'].to_numpy();n=d['size'].to_numpy();i=rng.integers(0,len(s),(4000,len(s)));v=s[i].sum(1)/n[i].sum(1);res.append(dict(policy=policy,days=len(s),n=int(n.sum()),mean=float(s.sum()/n.sum()),p025=float(np.quantile(v,.025)),p975=float(np.quantile(v,.975))))
pd.DataFrame(res).to_csv(P/'block_uncertainty.csv',index=False);pd.DataFrame(receipts).to_csv(P/'final_qa.csv',index=False);(P/'parent_source_qa.json').write_text(json.dumps(parents,indent=2));print(parents);print(pd.DataFrame(receipts).to_string(index=False));print(pd.DataFrame(res).to_string(index=False))
