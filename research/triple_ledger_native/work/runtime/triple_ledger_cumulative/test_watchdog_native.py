"""Original watchdog requests/settlements on genuine in-session quote outages.
All protected V5 mechanisms active; research-only recipient capture. No synthetic ticks.
"""
import os,sys,pathlib,json,numpy as np,ctypes as C
W=pathlib.Path(__file__).resolve().parent;D=W/'original_plerci';os.environ['TL_PARENT_ENGINE']=str(W.parent/'TL_TRAIL_CANDIDATE/engine_aovl_source_state_research.so')
p=W/'test_trail_native.py';s=p.read_text();s=s[:s.index('results=[]\nfor month')];assert s.count('entry,mode,shadow):')==1 and s.count(']],2,0,1,ptr(st)')==1;s=s.replace('entry,mode,shadow):','entry,mode,shadow,latency=0):').replace(']],2,0,1,ptr(st)',']],2,latency,1,ptr(st)');exec(compile(s,str(p),'exec'))
q=np.fromfile(W.parent/'work_route/raw/month02.bin',QT,count=60000);n=len(q);z=dict(np.load(W/'original_hft/watchdog_fixture_2.npz'));e=dict(np.load(D/'watchdog_forecast_2.npz'));f=z['f'];side=z['s'];entry=np.load(D/'watchdog_entry_2.npy');month=2
assert hashlib.sha256(q.tobytes()).hexdigest()==json.loads((D/'watchdog_fixture_receipt.json').read_text())['quote_prefix_sha256']
results=[]
for lat in map(int,sys.argv[1:] or [0,1000]):
 capital=500;lev=500;handles=[]
 try:
  h,k=config(old,month,capital,lev,q,f,z,e,entry,1,None,lat);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0
  h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow,lat);handles.append((old,h));baseline=run(old,h,k,n)
  h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow,lat);handles.append((new,h));assert B(new,'hg_trail_received_enable',[P])(h);assert B(new,'hg_watchdog_received_enable',[P])(h);candidate=run(new,h,k,n);exact_run(baseline,candidate);st,o,d,ss,hs,gov,wd,ep=candidate;print('parity',lat,'closed',d[1],'watchdog',wd,'gov',gov,'trail',ss[:8],flush=True)
  m=np.zeros(18,'i8');v=np.zeros(8,'f8');cnt=B(new,'hg_watchdog_received_count',[P]);read0=B(new,'hg_watchdog_received_read',[P,I,L,P,P]);peer=B(new,'hg_watchdog_received_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B(new,'hg_aovl_lane_count',[P,I,I,I,I]);lr=B(new,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);records={};byid={};requests={};settlements={};early=0
  def cash(id,j):return int(q['b'][j])-int(q['a'][f[id]])-2 if side[id]==0 else int(q['b'][f[id]])-int(q['a'][j])-2
  for i in range(cnt(h)):
   if not read0(h,i,n-1,ptr(m),ptr(v)):continue
   a,b=m.copy(),v.copy();kind,id,fill,sd,j,ready,last,last_ms,timer,close,ms,due,flat,units,delay,phase,gap,breach=map(int,a)
   assert f[id]==fill and side[id]==sd and q['t'][last]==last_ms and timer==last_ms+2000 and timer<due and timer<flat and timer<q['t'][fill]+26500 and last>=fill and q['t'][last+1]>timer
   assert b[0]==q['b'][last] and b[1]==q['a'][last] and b[2]==cash(id,last) and b[4]==q['t'][last+1]-last_ms and delay==lat
   assert not read0(h,i,ready,ptr(m),ptr(v));early+=1
   if kind==0:assert j==last+1==ready and close==-1 and phase!=3 and ms==q['t'][j] and id not in requests;requests[id]=(a,b)
   else:
    assert kind==1 and close==j and ready==j+1 and gap==1 and phase==3 and q['t'][j]==ms and id in requests and id not in settlements;req=requests[id][0];assert req[8]==timer
    assert o[id,14]==1 and o[id,1]==j and o[id,2]==-1 and o[id,3]==timer and o[id,16]==units and o[id,5]==units*cash(id,j) and o[id,6]==1 and o[id,7]==breach
    assert b[5]==cash(id,j) and b[7]-b[6]==o[id,5];eligible=np.flatnonzero((q['t'][last+1:j+1]>timer)&(q['t'][last+1:j+1]>=timer+delay));assert len(eligible) and last+1+eligible[0]==j
    settlements[id]=(a,b)
   records[i]=a,b;byid.setdefault(id,[]).append(i)
  assert len(requests)>0 and len(requests)==wd and len(settlements)==len(requests);assert sum(o[:,5])==round(st[0]-capital*100)
  edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');lm=np.zeros(14,'i8');hist=np.zeros(300,'f8');paths=np.zeros(24,'f8');r1=np.zeros(134,'f4');pm=np.zeros(32,'i8')
  for r in range(3):
   for rs in range(2):
    for t in [-1,*[j for j in range(3) if j!=r]]:
     for ts in ([0] if t<0 else [0,1]):
      for lane in range(lc(h,r,rs,t,ts)):
       args=(h,r,rs,t,ts,lane)
       if not lr(*args,n-1,ptr(lm),ptr(hist),ptr(paths),ptr(r1)):continue
       for i in byid.get(int(lm[0]),[]):
        a,b=records[i];assert peer(*args,i,n-1,ptr(pm),ptr(v));np.testing.assert_array_equal(pm[:18],a);np.testing.assert_array_equal(pm[18:],lm);np.testing.assert_array_equal(v,b);assert not peer(*args,i,int(max(lm[5],lm[10],a[5])),ptr(pm),ptr(v));early+=1
        if t<0:own[r,rs]+=1
        else:edges[t,r]+=1
  # Gapped paths are deliberately censored from virtual outcome teaching. Count actual
  # deliveries, not a forced equal balance or a fabricated oracle label.
  rr=dict(month=2,quotes=n,capital=capital,leverage=lev,latency=lat,closed=int(d[1]),request_count=len(requests),settlement_count=len(settlements),requests_by_side=[int(sum(x[0][3]==s for x in requests.values())) for s in [0,1]],deadline_breaches=sum(int(x[0][17]) for x in settlements.values()),largest_trigger_gap_ms=int(max(x[1][4] for x in requests.values())),earliest_quote_settlement=True,exact_predecessor=True,cash_reconciled=True,own=own.tolist(),edges=edges.tolist(),premature_rejections=early,net_cents=int(sum(o[:,5])),trail_stats=ss.tolist(),session_denials=int(gov[0]),source_witnesses=[dict(id=id,fill=int(x[0][2]),side=int(x[0][3]),last=int(x[0][6]),timer=int(x[0][8]),resume=int(x[0][4]),settle=int(settlements[id][0][4]),net=int(settlements[id][1][5])) for id,x in requests.items()]);results.append(rr);print(json.dumps(rr),flush=True)
 finally:
  for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
(W/'watchdog_receipt.json').write_text(json.dumps(dict(status='PASS',scenarios=results),indent=2)+'\n')
