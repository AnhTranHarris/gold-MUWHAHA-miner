from research import *
import csv
pins=json.loads((P.parent/'governor_r03'/'quote_pins.json').read_text())
rows=[];trace=[];witnesses=0
for m in range(1,10):
 path=RAW/f'month{m:02}.bin';assert hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==pins[m-1]['sha256'];d=Data(m);h=d.report();q=d.q;f=d.f[d.i];j=d.j;s=d.side;x=d.X
 # independently reconcile quote observable features, position-age, side, mark and spread (all rows)
 v=np.where(s,q['b'][f]-q['a'][j]-2,q['b'][j]-q['a'][f]-2)
 assert np.array_equal(np.rint(x[:,2]*100).astype('i4'),v);assert np.array_equal(np.rint(x[:,1]*1000).astype('i4'),q['t'][j]-q['t'][f]);assert np.array_equal(np.rint(x[:,7]*100).astype('i4'),q['a'][j]-q['b'][j]);assert np.all(x[:,3]>=x[:,2]) and np.all(x[:,4]<=x[:,2]);assert np.all(x[:,23]>=0) and np.all(x[:,23]<=2)
 trace.append(h)
 for variant in 'ABCDE':
  if m<=2:
   rows.append(dict(month=m,variant=variant,gate='cold',anchors=d.N,filled=h['filled'],trace_rows=d.n,changed=0,rescued=0,lost_winners=0,**{f'net_{k}':0 for k in DELAY},**{f'loss_{k}':0 for k in DELAY}));continue
  r=json.loads((OUT/f'{variant}_m{m:02}.json').read_text());z=np.load(OUT/f'{variant}_m{m:02}_witness.npz');t=z['anchor'];j=z['request'];ex=z['exit'];u=z['units'];ss=z['side'];v=z['net'];b=z['base'];f=d.f[t]
  assert len(np.unique(t))==len(t) and np.array_equal(u,d.u[t]) and np.array_equal(ss,d.s[t]) and np.array_equal(b,d.base[t]);assert np.all(j>f);assert np.all(np.where(d.o[t,2]>=0,j<d.o[t,2],q['t'][j]<d.o[t,3]));assert np.all(ex>j[:,None]);
  # Locate actual observer row by ordinal + trade ID, not timestamps alone.
  for a,b0 in zip(t,j):
   lo=np.searchsorted(d.j,b0,'left');hi=np.searchsorted(d.j,b0,'right');assert np.any(d.i[lo:hi]==a)
  for k,delay in enumerate(DELAY):
   jj=ex[:,k];assert np.all(q['t'][jj]>=q['t'][j]+delay);assert np.all((jj==j+1)|(q['t'][jj-1]<q['t'][j]+delay));cash=np.where(ss,q['b'][f]-q['a'][jj]-2,q['b'][jj]-q['a'][f]-2)*u;assert np.array_equal(cash,v[:,k])
  g=r['grade'];assert np.array_equal((v-b[:,None]).sum(0),g['net_delta_cents']);assert np.array_equal((np.maximum(0,-b[:,None])-np.maximum(0,-v)).sum(0),g['loss_avoided_cents']);assert g['changed']==len(t) and g['unknown']==0;witnesses+=4*len(t)
  rows.append(dict(month=m,variant=variant,gate=str(r['gate']),anchors=d.N,filled=h['filled'],trace_rows=d.n,changed=len(t),rescued=g['rescued'],lost_winners=g['lost_winners'],**{f'net_{k}':v/100 for k,v in zip(DELAY,g['net_delta_cents'])},**{f'loss_{k}':v/100 for k,v in zip(DELAY,g['loss_avoided_cents'])}))
  z.close()
 print('verified month',m,h['rows'],flush=True);del d;gc.collect()
with (OUT/'monthly.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
agg=[]
for variant in 'ABCDE':
 z=[r for r in rows if r['variant']==variant];r={'variant':variant,**{k:sum(q[k] for q in z) for k in ['anchors','filled','trace_rows','changed','rescued','lost_winners']+[f'{t}_{k}' for t in ('net','loss') for k in DELAY]}};r['active_months']=sum(q['changed']>0 for q in z);r['all_delay_nonnegative_net_months']=sum(q['changed']>0 and min(q[f'net_{k}'] for k in DELAY)>=0 for q in z);agg.append(r);print(r,flush=True)
with (OUT/'aggregate.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=agg[0].keys());w.writeheader();w.writerows(agg)
summary=dict(months=9,baseline_exact=9,anchors=sum(x['anchors'] for x in trace),filled=sum(x['filled'] for x in trace),trace_rows=sum(x['rows'] for x in trace),plerci_rows=sum(x['plerci_rows'] for x in trace),h7_rows=sum(x['h7_rows'] for x in trace),h9_rows=sum(x['h9_rows'] for x in trace),witnesses=witnesses,policy_months=35,baseline_net_cents=sum(json.loads((P/f'm{m:02}_ladder_100_0.json').read_text())['net_cents'] for m in range(1,10)),baseline_gross_loss_cents=sum(json.loads((P/f'm{m:02}_ladder_100_0.json').read_text())['gross_loss_cents'] for m in range(1,10)))
(OUT/'verification.json').write_text(json.dumps(summary,indent=2));print(summary,flush=True)
