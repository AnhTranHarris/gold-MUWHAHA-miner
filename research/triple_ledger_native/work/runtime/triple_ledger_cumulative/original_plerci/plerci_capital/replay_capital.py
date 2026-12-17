import sys,pathlib,ctypes as C
D=pathlib.Path(__file__).resolve().parent;T=pathlib.Path('/tmp/plerci_capital');sys.path.insert(0,str(D.parent/'plerci_seq'))
import chain_replay as R
from chain_replay import np,pd
S=C.CDLL(str(T/'stream_capital.so'));S.stream.argtypes=R.S.stream.argtypes;S.configure_chain.argtypes=[C.c_void_p];S.configure_capital.argtypes=[C.c_void_p,C.c_void_p,C.c_int];R.S=S

def run(m,policies,periods):
 q,n,f,s,z,a,dates,times,cohorts=R.inputs(m);tab=np.load(R.D/f'chain_table_{m:02}.npz')['reserve'];S.configure_chain(tab.ctypes.data);p=np.load(R.T/f'forecast{m:02}.npz');pred=np.ascontiguousarray(np.column_stack([a['pred'][:,0],p['joint']]),'f4');ep=np.load(T/f'pred_entry_{m:02}.npz')['pred'] if (T/f'pred_entry_{m:02}.npz').exists() else np.zeros((len(f),5),'f4');xp=np.load(T/f'pred_exit_{m:02}.npz')['pred'] if (T/f'pred_exit_{m:02}.npz').exists() else np.zeros((len(a['j']),5),'f4');base=pd.read_csv(R.D/f'fresh_{m:02}_chain_route.csv').set_index(['period','key','latency']);assert len(ep)==len(f) and len(xp)==len(a['j']);
 for name,policy in [('control',0),('admission',1),('exit',2),('cooperative',3),('opportunity',1),('opportunity_cooperative',3),('wait',1)]:
  if name not in policies:continue
  if policy&1:assert (T/f'pred_entry_{m:02}.npz').exists()
  if policy&2:assert (T/f'pred_exit_{m:02}.npz').exists()
  ep_used=np.load(T/f'pred_wait_{m:02}.npz')['pred'] if name=='wait' else np.load(T/f'pred_opportunity_{m:02}.npz')['pred'] if name.startswith('opportunity') else ep
  path=D/f'fresh_{m:02}_{name}.csv';old=[] if not path.exists() else pd.read_csv(path).to_dict('records');done={(r['period'],r['key'],r['latency']) for r in old}
  for typ,lo,hi in cohorts:
   if typ not in periods:continue
   key=dates[lo];end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1);e=np.ascontiguousarray(ep_used[lo:hi]);S.configure_capital(e.ctypes.data,xp.ctypes.data,policy)
   for lat in [0,250,1000,-2]:
    if (typ,key,lat) in done:continue
    o,r=R.run_mixed(q,n,f,s,z,a,pred,13,lat,1,lo,hi,int(f[lo]),end,100);r['risk_reject']=int((o[:,0]==4).sum());r['new_early']=r.pop('actual',0);r['new_veto']=r.pop('corrective',0);r['sequence_authority_events']=r.pop('unused',0);assert r['closed']+r['margin_reject']+r['capacity_reject']+r['risk_reject']==r['scheduled'];
    if policy==0:
     b=base.loc[(typ,key,lat)];assert abs(b.net-r['net'])<1e-5 and b.closed==r['closed'] and abs(b.min_equity-r['min_equity'])<1e-5 and b.late==r['late']
    if typ=='day':
     # Loss/zero-trade traces retained compactly; no raw market cache duplication.
     if r['net']<0 or r['closed']==0 or base.loc[(typ,key,lat)].net<0:
      u=np.flatnonzero(o[:,14]);R.atomic(T/f'trace_{key}_{name}_{lat}.npz',i=(lo+u).astype('i4'),o=o[u],status=o[:,0].astype('i1'),lo=np.array(lo))
    old.append(dict(month=m,period=typ,key=key,policy=name,latency=lat,**r));R.N.save_csv(path,pd.DataFrame(old))
  print('FRESH',m,name,len(old),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2].split(','),sys.argv[3].split(','))
