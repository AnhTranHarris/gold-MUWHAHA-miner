"""Complete received V21 source and selected-side actual trajectory transport.
No fitting, no authority changes, no invented Actual alternatives. Store the
complete original source frame once and lane identities separately.
"""
import ctypes as C
from pathlib import Path
import numpy as np,json,hashlib
from v12_book_inputs import api,ptr,P,I,L
from v21_source import WIDTH,POLICIES,TARGETS
from v9_source import load
from ln_fusion_connection import LANES

def collect(runtime,cutoff,path):
 q=runtime.q;h=runtime.h;lib=runtime.lib
 assert 0<cutoff<len(q)
 meta=np.empty(9,'i8');x=np.empty(WIDTH,'f8');o=np.empty(2*POLICIES,'i4');pr=np.empty(POLICIES,'f4');y=np.empty(TARGETS,'f4');p=np.empty(2,'i4')
 rows={};lanes={};early=0;checks=0
 def read(key,j):
  args=(h,*key,j)
  if not runtime.read(*args,cutoff,ptr(meta),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p)):return None
  z=tuple(a.copy() for a in (meta,x,o,pr,y,p));ident=tuple(map(int,meta[[0,1,3]]));assert 0<=meta[0]<=meta[1]<meta[2]<=cutoff and meta[2]==meta[1]+1 and meta[7]==runtime.month
  if meta[4]<0:assert np.isnan(y).all()
  else:assert meta[2]<=meta[4]<cutoff
  return ident,z,args
 # This is the complete native source universe, including nonparent and
 # delayed stage candidates. All 593 source coordinates and 60 labels kept.
 for b in range(3):
  for s in range(2):
   key=(b,s,-2,0);seen=set()
   for j in range(runtime.count(h,*key)):
    v=read(key,j)
    if v is None:continue
    ident,z,_=v;assert ident not in seen;seen.add(ident)
    if (b,s)==(0,0):rows[ident]=z
    else:
     assert ident in rows
     for a,c in zip(z,rows[ident]):np.testing.assert_array_equal(a,c);checks+=a.size
   assert seen==set(rows)
 assert rows
 known={i for i,z in rows.items() if z[0][4]>=0}
 for key in LANES:
  seen=set()
  for j in range(runtime.count(h,*key)):
   v=read(key,j)
   if v is None:continue
   ident,z,args=v;assert ident in known and ident not in seen;seen.add(ident)
   for a,c in zip(z,rows[ident]):np.testing.assert_array_equal(a,c);checks+=a.size
   assert not runtime.read(*args,int(z[0][4]),ptr(meta),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
  assert seen==known;lanes[key]=seen
 keys=sorted(rows);names=('meta','frame','offer_admit','priority','original_source_target','parent');payload={f'v21_{name}':np.stack([rows[k][j] for k in keys]) for j,name in enumerate(names)}
 lookup={k:i for i,k in enumerate(keys)}
 for key,ids in lanes.items():payload['v21_lane_'+'_'.join(map(str,key))]=np.array([lookup[k] for k in sorted(ids)],'i8')
 # Native Actual path values must be based on the selected realized trade.
 # Keep the selected side's complete original observed-path label. Never use
 # V21's full virtual teacher target as Actual opposite-side evidence.
 B=runtime.ref
 original=load(Path(__file__).resolve().parent.parent/'c34/full/triple_ledger_cumulative/original_observed/observed_path_and_gram.py',{'observed_payload'},{'v21_env':lambda:B.r})['observed_payload']
 n=runtime.dlcount(h);A=np.empty((n,23),'i8');assert runtime.dlread(h,ptr(A),n);byfill={int(a[0]):a for a in A};cnt=api(lib,'hg_aovl_observed_count',[P,I,I,I,I]);rd=api(lib,'hg_aovl_observed_read',[P,I,I,I,I,I,L,P,P,P,P,P]);m=np.empty(16,'i8');X=np.empty(166,'f4');R=np.empty(12,'f4');Y=np.empty(13,'f4');K=np.empty(13,'i4');actual={};actual_lanes={};observed_early=0;observed_checks=0
 for key in LANES:
  rr=[]
  for i in range(cnt(h,*key)):
   args=(h,*key,i)
   if not rd(*args,cutoff,ptr(m),ptr(X),ptr(R),ptr(Y),ptr(K)):continue
   z=tuple(a.copy() for a in (m,X,R,Y,K));assert tuple(m[8:12])==key; f,d,mt,sd,dur,cash=map(int,m[[1,2,3,4,5,6]]);assert d==f-1 and d<f<=mt<cutoff and m[14]<cutoff and m[12]<cutoff
   a=byfill[f];assert (int(a[2]),int(a[6]),int(a[8]))==(sd,mt,cash)
   assert q['t'][mt]-q['t'][f]==dur>=20000 and np.diff(q['t'][f:mt+1]).max(initial=0)<=2000
   pp=q['b'][f+1:mt+1].astype('i8')-int(q['a'][f])-2 if sd==0 else int(q['b'][f])-q['a'][f+1:mt+1].astype('i8')-2
   assert pp[-1]==cash;times=q['t'][f+1:mt+1]-q['t'][f];maxima=[pp[times<=v].max() for v in (1000,3000,5000,10000,20000)];kmax=int(pp.argmax());first=lambda lev:float(times[np.flatnonzero(pp>lev)[0]]) if np.any(pp>lev) else 31000.
   want=np.r_[maxima,pp.max(),first(0)/31000.,first(20)/31000.,times[kmax]/30000.,min(0,pp[:kmax+1].min()),(pp>0).mean(),min(0,pp.min())].astype('f4');np.testing.assert_array_equal(R,want)
   source=rows[(d,d,0)];np.testing.assert_array_equal(X,source[1][240:406].astype('f4'));v,cols=original(want[None,:],sd);np.testing.assert_array_equal(Y,v[0]);np.testing.assert_array_equal(K,cols);observed_checks+=len(R)+len(X)+len(Y)+len(K)
   if key[2]<0:
    assert key[0]==0 and key[1]==sd and f not in actual;actual[f]=z
   rr.append(z)
   assert not rd(*args,max(mt,int(z[0][12]),int(z[0][14])),ptr(m),ptr(X),ptr(R),ptr(Y),ptr(K));observed_early+=1
  actual_lanes[key]=rr
 for key,rr in actual_lanes.items():
  stem='observed_lane_'+'_'.join(map(str,key))
  for j,(name,w,typ) in enumerate((('meta',16,'i8'),('basis',166,'f4'),('raw',12,'f4'),('payload',13,'f4'),('indices',13,'i4'))):payload[stem+'_'+name]=np.stack([r[j] for r in rr]) if rr else np.empty((0,w),typ)
 for rr in actual_lanes.values():
  for z in rr:
   assert int(z[0][1]) in actual
   for a,c in zip(z[1:],actual[int(z[0][1])][1:]):np.testing.assert_array_equal(a,c)
 proof=dict(domain='forward-native received diagnostic',month=runtime.month,quotes=len(q),cutoff=cutoff,complete_period=False,source_rows=len(keys),mature_source_rows=len(known),stage_counts={str(k):sum(x[2]==k for x in keys) for k in set(x[2] for x in keys)},source_lanes=6,mature_lanes=len(lanes),maturity_rejections=early,coordinate_comparisons=checks,actual_observed_own_rows=len(actual),actual_buy=sum(int(z[0][4]==0) for z in actual.values()),actual_sell=sum(int(z[0][4]==1) for z in actual.values()),actual_observed_lane_records=sum(map(len,actual_lanes.values())),actual_observed_maturity_rejections=observed_early,observed_exact_coordinate_comparisons=observed_checks,original_source_target_is_not_actual=True,fit_called=False,authority_changed=False)
 path=Path(path);tmp=path.with_suffix('.pending.npz');np.savez_compressed(tmp,proof=json.dumps(proof),**payload);tmp.replace(path);return proof
