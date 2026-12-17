"""Source-exact R03 account, reservation and settlement evidence; compare predecessor."""
import os,sys,pathlib,json,numpy as np,ctypes as C,hashlib
W=pathlib.Path(__file__).resolve().parent;D=W/'original_plerci';os.environ['TL_PARENT_ENGINE']=str(W.parent/'TL_WATCHDOG_CANDIDATE/engine_aovl_source_state_research.so')
p=W/'test_trail_native.py';s=p.read_text();s=s[:s.index('results=[]\nfor month')];exec(compile(s,str(p),'exec'))
results=[]
for month,capital,lev in [(2,500,500),(3,10100,500),(2,50,50)]:
 q=np.fromfile(W.parent/'work_route/raw'/f'month{month:02}.bin',QT,count=60000 if month==2 else 35116);n=len(q)
 z=dict(np.load(W/'original_hft'/('watchdog_fixture_2.npz' if month==2 else 'forecast_fixture_3.npz')));e=dict(np.load(D/('watchdog_forecast_2.npz' if month==2 else 'forecast_3.npz')));f=z['f'];side=z['s'];entry=np.load(D/('watchdog_entry_2.npy' if month==2 else 'trail_entry_3.npy'));handles=[]
 try:
  h,k=config(old,month,capital,lev,q,f,z,e,entry,1,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);mode=4 if len(shadow) else 1;shadow=shadow if mode==4 else None
  h,k=config(old,month,capital,lev,q,f,z,e,entry,mode,shadow);handles.append((old,h));baseline=run(old,h,k,n)
  h,k=config(new,month,capital,lev,q,f,z,e,entry,mode,shadow);handles.append((new,h))
  for name in ['trail','watchdog','r03']:assert B(new,f'hg_{name}_received_enable',[P])(h)
  candidate=run(new,h,k,n);exact_run(baseline,candidate);st,o,d,ss,hs,gov,wd,ep=candidate
  tr=np.zeros((len(f)//2,12),'i8');assert B(new,'cap31_trace_read',[P,P,I])(h,ptr(tr),len(tr));tr0=np.zeros_like(tr);assert B(old,'cap31_trace_read',[P,P,I])(handles[-2][1],ptr(tr0),len(tr0));np.testing.assert_array_equal(tr,tr0)
  m=np.zeros(24,'i8');v=np.zeros(12,'f8');cnt=B(new,'hg_r03_received_count',[P]);read=B(new,'hg_r03_received_read',[P,I,L,P,P]);peer=B(new,'hg_r03_received_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B(new,'hg_aovl_lane_count',[P,I,I,I,I]);lr=B(new,'hg_aovl_lane_read',[P,I,I,I,I,L,P,P,P,P]);records={};byid={};early=0;unread=0;kinds=np.zeros(6,'i8');admissions={};statuses={};units=set();slots=set();states=set();bal=capital*100;positions={};maxopen=0
  def cash(id,j):return int(q['b'][j])-int(q['a'][f[id]])-2 if side[id]==0 else int(q['b'][f[id]])-int(q['a'][j])-2
  def tier(b):return (0,0) if b<=0 else (min(10,1+int(round(b))//1000000),1 if b<100100 else min(6,3+int(round(b))//10000000))
  def eqm(j):return bal+sum(u*cash(id,j) for id,(u,m) in positions.items()),sum(m for u,m in positions.values())
  for k in range(cnt(h)):
   if not read(h,k,n-1,ptr(m),ptr(v)):unread+=1;continue
   a,b=m.copy(),v.copy();kind,id,fill,sd,j,ready,ms=map(int,a[:7]);assert f[id]==fill and side[id]==sd and q['t'][j]==ms and ready<n-1;assert not read(h,k,ready,ptr(m),ptr(v));early+=1;assert np.isfinite(b).all();kinds[kind]+=1
   if kind==0:
    assert fill==j+1 and ready==fill;np.testing.assert_array_equal(a[7:16],tr[id//2,[0,1,2,3,4,5,6,10,11]]);u,sl=tier(bal);assert a[16]==u and a[8]==sl and a[9]==len(positions) and b[0]==bal and b[1]==eqm(j)[0] and np.isclose(b[2],eqm(j)[1]);states.add(int(a[11]));slots.add(sl)
   elif kind==1:
    assert id not in admissions and j==fill==ready and a[7]==j-1;status=int(a[8]);admissions[id]=status;statuses[status]=statuses.get(status,0)+1;assert o[id,0]==status;u,sl=tier(bal);assert a[9]==u and a[10]==sl and a[11]==len(positions) and b[0]==b[9]==bal;eq,margin=eqm(j);np.testing.assert_allclose(b[1:4],[eq,margin,eq-margin],rtol=0,atol=1e-8);assert b[4]==(q['b'][j] if sd else q['a'][j]);assert b[5]==b[4]*u/lev and b[6]==u*cash(id,j);assert np.isclose(b[8],eq+b[6]-margin-b[5]);
    valid=a[15]>=0 and a[15]==a[19] and ms<a[16]
    expected=5 if not valid else 2 if a[13] or sl<=0 or len(positions)>=sl else 3 if a[14] and (bal<=0 or eq+b[6]<margin+b[5]) else status
    assert status==expected and (expected in [2,3,5] or status in [1,4]);
    if status==1:
     assert a[20]==o[id,16]==u and a[21]==len(positions)+1 and a[21]==o[id,13];positions[id]=(u,b[5]);units.add(u);maxopen=max(maxopen,len(positions))
    else:assert a[20]==0 and a[21]==len(positions)
   elif kind==2:
    assert id in positions and o[id,14]==1 and ready==j+1;u,margin=positions.pop(id);assert a[9]==u==o[id,16] and b[0]==bal and b[2]==cash(id,j) and b[3]==u*cash(id,j)==o[id,5] and b[4]==margin and b[9]==2*u;assert o[id,1]==j and o[id,2]==a[7] and o[id,3]==a[8];bal+=b[3];assert b[1]==bal
   else:
    assert id in positions and a[9]!=3 and a[8]==positions[id][0];assert b[0]==bal
    if kind==3:assert a[10]==a[12] and a[12]<a[11] and ms>=a[12]
    if kind==4:assert a[10]==a[11] and ms>=a[11]
    if kind==5:assert b[2]>0 and b[1]<=.5*b[2] and a[10]==ms
   records[k]=(a,b);byid.setdefault(id,[]).append(k)
  assert kinds[0]>0 and kinds[1]>0;assert kinds[2]<=d[1];assert abs(bal+sum(o[id,5] for id in positions if o[id,14])-st[0])<1e-8
  assert sum(o[:,5])==round(st[0]-capital*100);assert kinds[3]<=gov[1];assert kinds[5]<=d[11]
  edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');lm=np.zeros(14,'i8');hist=np.zeros(300,'f8');paths=np.zeros(24,'f8');r1=np.zeros(134,'f4');pm=np.zeros(38,'i8')
  for r in range(3):
   for rs in range(2):
    for t in [-1,*[j for j in range(3) if j!=r]]:
     for ts in ([0] if t<0 else [0,1]):
      for lane in range(lc(h,r,rs,t,ts)):
       args=(h,r,rs,t,ts,lane)
       if not lr(*args,n-1,ptr(lm),ptr(hist),ptr(paths),ptr(r1)):continue
       for i in byid.get(int(lm[0]),[]):
        a,b=records[i];assert peer(*args,i,n-1,ptr(pm),ptr(v));np.testing.assert_array_equal(pm[:24],a);np.testing.assert_array_equal(pm[24:],lm);np.testing.assert_array_equal(v,b);assert not peer(*args,i,int(max(lm[5],lm[10],a[5])),ptr(pm),ptr(v));early+=1
        if t<0:own[r,rs]+=1
        else:edges[t,r]+=1
  rr=dict(month=month,quotes=n,capital=capital,leverage=lev,trailing_mode=mode,closed=int(d[1]),net_cents=int(sum(o[:,5])),kinds=kinds.tolist(),admission_status=statuses,fill_units=sorted(units),slots=sorted(slots),reservation_states=sorted(states),max_concurrent=maxopen,own=own.tolist(),edges=edges.tolist(),premature_rejections=early,unread=unread,exact_predecessor=True,exact_reservation_trace=True,cash_reconciled=True,session_requests=int(gov[1]),forced_requests=int(d[11]),watchdog_requests=int(wd));results.append(rr);print(json.dumps(rr),flush=True)
 finally:
  for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
(W/'r03_receipt.json').write_text(json.dumps(dict(status='PASS',scenarios=results),indent=2)+'\n')
