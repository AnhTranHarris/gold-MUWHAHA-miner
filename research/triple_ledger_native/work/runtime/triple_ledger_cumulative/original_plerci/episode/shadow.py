"""Causal shadow account feedback. Compare complete realized flat-account prefixes at the same observed clock; no hindsight after that clock.
Actual policy starts with reserve-recovery latch. One permitted switch after 120/300s, only while both actual and virtual accounts are flat.
Original entry schedule, HFT07/09 and hard exit rules unchanged. Shadow feedback is computed by deterministic prefix replay rather than live parallel processes."""
from episode import *
SS=C.CDLL(str(T/'stream_episode_shadow.so'));SS.stream.argtypes=S.stream.argtypes;SS.configure_chain.argtypes=S.configure_chain.argtypes;SS.configure_capital.argtypes=S.configure_capital.argtypes;SS.configure_cliff.argtypes=S.configure_cliff.argtypes;SS.configure_switch.argtypes=[C.c_int,C.c_int]
for name in ['cliff_actions','cliff_actual','cliff_correct','episode_blocks']:getattr(SS,name).restype=C.c_int64

def setup(a,lo,hi,mode,sw=-1,new=0):
 # New library static state; never share an account's mutable ledgers with another.
 tab=np.load(R.D/f'chain_table_{a.m:02}.npz')['reserve'];SS.configure_chain(tab.ctypes.data);e=np.ascontiguousarray(a.ep[lo:hi]);SS.configure_capital(e.ctypes.data,a.xp.ctypes.data,1);m=a.model;SS.configure_cliff(None if not mode and new==0 else m['nodes'].ctypes.data,None if not mode and new==0 else m['roots'].ctypes.data,None if not mode and new==0 else m['ends'].ctypes.data,mode,0);SS.configure_switch(sw,new);return e

def prefix(a,lo,hi,j,mode,lat):
 # End exactly at observed quote j, no artificial closure or lookahead. Retain unresolved positions as open.
 hi=min(hi,int(np.searchsorted(a.f,j,'right')));e=setup(a,lo,hi,mode);st=R.init(100);o=np.zeros((hi-lo,16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');z=a.z
 ptr=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']]
 SS.stream(a.q.ctypes.data,j+1,a.n,a.f[lo:hi].ctypes.data,a.s[lo:hi].ctypes.data,hi-lo,*[x.ctypes.data for x in ptr],2,lat,1,st.ctypes.data,o.ctypes.data,d.ctypes.data,a.a['off'][lo:hi+1].ctypes.data,a.a['j'].ctypes.data,a.a['typ'].ctypes.data,a.pred.ctypes.data,float(a.a['prior_mean']),float(a.a['loss_weight']),float(a.a['gap_buffer']),13,1,int(a.f[lo]));assert d[17]==hi-lo
 u=o[:,14]>0;assert (o[u,1]<=j).all();assert o[u,5].sum()==round(st[0]-10000);need=(a.q['a'][j]/50.+a.q['a'][j]-a.q['b'][j]+2)/100.;r=dict(mode=mode,net=st[0]/100.-100.,reserve=st[0]/100.-need,min_equity=st[2]/100.,closed=int(u.sum()),open=int(d[18]),late=int(o[u,7].sum()),actions=SS.cliff_actions(),key_ord=j)
 return o,r

def run_one(a,lo,hi,lat,initial=6):
 t0=a.times[a.f[lo]];end=min(len(a.q),int(np.searchsorted(a.times,a.times[a.f[hi-1]]+31000,'right'))+1);dec=[];sw=-1;selected=initial;parent=None
 for h in [120000,300000]:
  j=int(np.searchsorted(a.times,t0+h,'left'))
  if j>=end-1 or j>=a.f[hi-1]:continue
  actual,base=prefix(a,lo,hi,j,initial,lat)
  # positive-only, fully matured alternative; no future account curve input.
  if base['open'] or base['reserve']>=float(a.a['gap_buffer']):continue
  for arm in MODES:
   if arm==initial:continue
   _,alt=prefix(a,lo,hi,j,arm,lat);eligible=(alt['open']==0 and alt['closed']>0 and alt['net']>max(0.,base['net'])+1e-8 and alt['min_equity']>=base['min_equity']-1e-8 and alt['late']<=base['late'] and alt['reserve']>=base['reserve']-1e-8)
   dec.append(dict(month=a.m,key=a.dates[lo],start=lo,latency=lat,horizon=h,clock=int(a.times[j]),base_net=base['net'],base_min_eq=base['min_equity'],base_closed=base['closed'],base_reserve=base['reserve'],**{f'alt_{k}':v for k,v in alt.items()},eligible=int(eligible)))
   if eligible and (parent is None or alt['net']>parent['net']+1e-8):parent=alt;selected=arm;sw=j+1
  if sw>=0:break
 # Full actual execution maintains original position/ledger/account state across the transition.
 e=setup(a,lo,hi,initial,sw,selected);old=R.S;R.S=SS
 try:o,r=R.run_mixed(a.q,a.n,a.f,a.s,a.z,a.a,a.pred,13,lat,1,lo,hi,int(a.f[lo]),end,100)
 finally:R.S=old
 if sw>=0:
  n=len(actual);u=actual[:,14]>0;assert np.array_equal(o[:n][u],actual[u]);assert (o[:n,0]==actual[:,0]).all()
 r.update(risk_reject=int((o[:,0]==4).sum()),cliff_actions=SS.cliff_actions(),cliff_actual=SS.cliff_actual(),cliff_correct=SS.cliff_correct(),episode_blocks=SS.episode_blocks(),switched=int(sw>=0),switch_mode=selected,switch_ord=sw)
 assert r['closed']+r['margin_reject']+r['capacity_reject']+r['risk_reject']==r['scheduled'];return o,r,dec

def run(m,scope='day'):
 a=Replay(m);path=D/f'shadow_{m:02}_{scope}.csv';dp=D/f'shadow_feedback_{m:02}_{scope}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];ds=pd.read_csv(dp).to_dict('records') if dp.exists() else [];done={(r['key'],r['latency']) for r in rows};
 for typ,lo,hi in a.cohorts:
  if typ!=scope:continue
  key=a.dates[lo]
  for lat in LATS:
   if (key,lat) in done:continue
   o,r,dec=run_one(a,lo,hi,lat);rows.append(dict(month=m,period=typ,key=key,latency=lat,**r));ds.extend(dec);save(path,rows)
   if ds:save(dp,ds)
 print('SHADOW',m,scope,len(rows),sum(r['switched'] for r in rows),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else 'day')
