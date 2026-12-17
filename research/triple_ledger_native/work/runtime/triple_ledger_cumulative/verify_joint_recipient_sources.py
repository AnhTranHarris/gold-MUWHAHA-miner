"""Real January source replay; exact original callbacks, no fitting or authority."""
from pathlib import Path
import os,sys,json
import numpy as np
import test_joint_entry_native as T
from inherited_dual_entry.entry_evidence import DIRECT,LATER
from inherited_dual_entry.route_handoff import RouteHandoff
from inherited_dual_entry.triple_handoff import bind,P,I
W=T.W
os.environ.update(AOVL_V2_SOURCE=str(W/'original_v2'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',V16_NATIVE_UNION='1')
for i in range(9,22):os.environ['ENABLE_V'+str(i)]='1'
os.environ['ENABLE_V11_EVENT']='1';sys.argv=[str(W/'run_native.py'),'v8']
source=(W/'run_native.py').read_text()
def fresh_callbacks():
 namespace={'__file__':str(W/'run_native.py'),'__name__':'original_callbacks'}
 exec(compile(source[:source.index("lib=C.CDLL(str(W/'engine_aovl.so'))")],str(W/'run_native.py'),'exec'),namespace)
 a=source.index(" assert B('hg_aovl_bind'");b=source.index(' # Each decision is issued',a)
 block='def setup(lib,h):\n B=lambda name,args,ret=I:bind(lib,name,args,ret)\n'+source[a:b]
 namespace['bind']=bind;exec(block,namespace)
 return namespace
limit=int(os.environ.get('TL_SOURCE_TEST_QUOTES',str(T.n)));T.q=T.q[:limit];T.n=len(T.q)
keep=T.f0<T.n-1
for name in ('f0','s0','scores','profit','loss','state','group','legacy','valid','fit','available'):
 setattr(T,name,np.ascontiguousarray(getattr(T,name)[keep]))
T.N=len(T.f0);T.f=np.repeat(T.f0,2);T.s=np.tile(np.array([0,1],'i1'),T.N);T.off=np.zeros(len(T.f)+1,'i4')
route=RouteHandoff(T.f0,T.q)
families=('v1_r1','r2',*DIRECT);required=('v1_r1','r2','r34','r5','r5b','r5cde','v4','v5','local','v6','v7','v8','v9','v10','v11');counts={f:np.zeros((3,2),'i8') for f in (*families,*LATER)};edges=np.zeros((3,3),'i8');past=np.zeros((3,2),'i8');expired=[];history_hits={f:np.zeros((3,2),'i8') for f in (*DIRECT,*LATER,'v11_event','observed','v12_targets','transition','v4path')}
def consumer(port,h,k,d,t,state,parent,dual):
 if expired:
  try:expired[-1].decision('v1_r1');raise AssertionError('expired view accepted')
  except RuntimeError:pass
 for r in range(3):
  for s in range(2):
   lane=port.recipient(r,s)
   if r==2 and s==1:expired.append(lane)
   for family in families:
    row=lane.decision(family)
    if row is not None:
     counts[family][r,s]+=1
     if family=='v1_r1':assert row['clock'].tolist()[:4]==[k,d,r,s]
   for family in LATER:
    n=lane.history_count(-2,0,family)
    if n>0:
     row=lane.history(family,n-1,-2,0)
     if row is not None:
      counts[family][r,s]+=1
      assert row['clock'][0]<=d
   for teacher in (-1,0,1,2):
    if teacher==r:continue
    for ts in (0,1):
     n=lane.history_count(teacher,ts)
     if n>0:
      row=lane.history('v1_r1',n-1,teacher,ts)
      if row is not None:
       c=row['clock'];assert c[3]==r and c[4]==s and c[5]<d and (teacher<0 or c[10]<d)
       if teacher<0:past[r,s]+=1
       else:edges[teacher,r]+=1
       if ts==0:
        for family in DIRECT:
         if lane.history(family,n-1,teacher,ts) is not None:history_hits[family][r,s]+=1
        for family in ('v12_targets',):
         if lane.history(family,n-1,teacher,ts) is not None:history_hits[family][r,s]+=1
        if lane.transition(0,n-1,teacher,ts) is not None:history_hits['transition'][r,s]+=1
        if lane.path(30,n-1,teacher,ts) is not None:history_hits['v4path'][r,s]+=1
     if ts==0:
      for family in (*LATER,'v11_event','observed'):
       nh=lane.history_count(teacher,ts,family)
       if nh>0 and lane.history(family,nh-1,teacher,ts) is not None:history_hits[family][r,s]+=1
 return dual
namespace=fresh_callbacks()
base,_,_=T.run('engine_aovl_triple_joint_native.so',0,True,False,route,setup=namespace['setup'])
assert not namespace['errors'],namespace['errors']
namespace=fresh_callbacks()
cand,_,_=T.run('engine_aovl_triple_joint_native.so',0,True,False,route,consumer,setup=namespace['setup'])
for a,b in zip(base,cand):np.testing.assert_array_equal(a,b)
assert not namespace['errors'],namespace['errors']
for f,c in counts.items():assert np.all(c==c[0,0]),(f,c)
assert all(counts[f].min()>0 for f in required),counts
r=dict(quotes=T.n,offers=T.N,recipient_publications={f:c.tolist() for f,c in counts.items()},own_matured_reads=past.tolist(),peer_reads=edges.tolist(),history_publications={f:c.tolist() for f,c in history_hits.items()},protected_execution_equal=True,new_fit=False,policy_promoted=False)
Path(os.environ.get('TL_RECIPIENT_RECEIPT','/tmp/tl_recipient_receipt.json')).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
