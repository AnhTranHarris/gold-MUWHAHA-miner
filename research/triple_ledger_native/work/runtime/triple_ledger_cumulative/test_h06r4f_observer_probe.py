"""Bounded source-scanner and book transport smoke test, synthetic quote fixture only."""
import json,subprocess,tempfile
from types import SimpleNamespace
from h06r4f_sequence_connection import *
q=np.empty(600,dtype=[('t','<i8'),('b','<i4'),('a','<i4')]);q['t']=np.arange(len(q))*125+1_000_000;q['t'][370:]+=2500
q['b']=200000+np.rint(80*np.sin(np.arange(len(q))/17)+np.arange(len(q))*.09).astype('i4');q['a']=q['b']+12+np.arange(len(q))%7
f=np.array([20,130,260],dtype='i4');s=np.array([0,1,0],dtype='i1');r=np.array([65,90,50],dtype='i4')
gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000)].astype('i4');cutoff=len(q)
lib=C.CDLL(str(W/'h06r4f_observer_probe.so'));h=api(lib,'create_probe',[],P)();dummy=C.CFUNCTYPE(I,*([I]*9))(lambda *a:1)
assert api(lib,'hg_h06r4b_bind',[P,type(dummy),type(dummy)])(h,dummy,dummy);live=SequenceEvent(lib,h,q,2,cutoff)
try:
 assert api(lib,'run_probe',[P,P,I,P,P,P,I])(h,q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,r.ctypes.data,len(f))
 report=live.finish();fs=np.repeat(f,2);ss=np.tile(np.array([0,1],'i1'),len(f));N=len(fs)
 x=np.zeros((N,S,F),'f4');o=np.full((N,S),-1,'i4');g=np.full((N,S),-1,'i1');y=np.full((N,S,3),NA,'i4');oracle=np.full(N,NA,'i4');term=np.full(N,-1,'i4')
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'original.so';subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(D/'exit.cpp'),'-o',str(p)],check=True);orig=C.CDLL(str(p));scan=api(orig,'scan',[P,I,P,P,P,I,P,P,P,P,P,P],None);scan(q.ctypes.data,len(q),gap.ctypes.data,fs.ctypes.data,ss.ctypes.data,N,x.ctypes.data,o.ctypes.data,g.ctypes.data,y.ctypes.data,oracle.ctypes.data,term.ctypes.data)
 checks=0;parent_cache={}
 for i,(fill,side) in enumerate(zip(fs,ss)):
  trade=i//2;rows=live.rows[trade,int(side)];path=live.paths[trade,int(side)];assert int(path[4])==int(oracle[i]);assert len(rows)==np.count_nonzero(o[i]>=0)
  for row,z in rows:
   k=int(row[5]);assert int(row[4])-fill==o[i,k] and row[6]==g[i,k];np.testing.assert_array_equal(z,x[i,k]);np.testing.assert_array_equal(row[9:12],y[i,k]);checks+=F+3+2
  last=int(path[3]);js=np.arange(fill+2,last+1);vs=np.array([cash(q,fill,j,side) for j in js]);assert path[5]==vs.min()
  for book in (0,1,2):
   if book==0 and side!=s[trade]:continue
   ex=int(fill+r[trade]+1) if book==0 else int(js[np.argmax(vs) if book==1 else np.argmin(vs)])
   ident=(trade,book,int(side));parent_cache[ident]=dict(identity=ident,book=book,side=int(side),fill=int(fill),ready=last+1,requests={'reference':[ex-fill-1]},grades={'reference':{'exit':[ex],'known':[True],'cash':[cash(q,fill,ex,side)]}},observed_signed_cash=17 if book==0 else None,observed_exit=ex if book==0 else None)
 sides=tuple((b,s) for b in range(3) for s in range(2));lanes=tuple((b,s,t,ts) for b,s in sides for t,ts in [(-1,0),*[(a,z) for a,z in sides if a!=b]])
 teacher=lambda lane,origin:lane[:2] if origin=='own' else lane[2:]
 states={(lane,origin):SimpleNamespace(identity=SimpleNamespace(teacher=teacher(lane,origin))) for lane in lanes for origin in ('own','peer') if origin=='own' or lane[2]>=0}
 class Parent:
  cache=parent_cache;cutoff=len(q)
  def origin_rows(self,lane,origin,cutoff):return [p for p in self.cache.values() if (p['book'],p['side'])==teacher(lane,origin) and p['ready']<cutoff]
 receiver=SequenceReceiver(Parent(),live,states);result=receiver.consume();assert result['recipient_origins']==54 and result['nonempty']==54
 for p in receiver.cache.values():
  signed=p['signed_labels'];objective=p['data'][3];mask=signed!=NA;assert np.array_equal(objective[mask],signed[mask]*p['sign']);assert np.array_equal(objective==NA,signed==NA)
 try:receiver.fit();raise AssertionError('fit not locked')
 except PermissionError:pass
 out=dict(status='PASS_4F_BOUNDED_SYNTHETIC_OBSERVER_AND_RECIPIENT_TRANSPORT',source_checks=checks,event=report,receiver=result,training_locked=True,protected_replay=False,synthetic=True)
 print(json.dumps(out));(W/'h06r4f_probe_receipt.json').write_text(json.dumps(out,indent=2))
finally:api(lib,'free_probe',[P],None)(h)
