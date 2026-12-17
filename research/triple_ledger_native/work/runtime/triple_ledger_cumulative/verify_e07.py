"""Independent source batch scanner and reciprocal endpoint checks."""
import numpy as np, ctypes as C, json
from pathlib import Path

def source_scan(W,q,f,s):
 P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
 e=C.CDLL(str(W/'e07_original_features.so'));e.extract.argtypes=[P,I,P,P,I,P,P,P];e.extract.restype=I
 g=C.CDLL(str(W/'e07_original_geometry.so'));g.geom.argtypes=[P,I,P,P,I,P,P,P];g.geom.restype=None
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');off=np.zeros(len(f)+1,'i4');j=np.empty(len(f)*32,'i4');x=np.empty((len(j),34),'f4');n=e.extract(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(off),ptr(j),ptr(x));assert n==off[-1] and n<=len(j);j=j[:n];x=x[:n];geom=np.empty((n,24),'f4');g.geom(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(off),ptr(j),ptr(geom));return off,j,np.column_stack([x,geom])

def verify(g,l):
 globals().update(g);globals().update(l)
 fs=np.repeat(book[:,0].astype('i4'),2);ss=np.tile(np.array([0,1],'i1'),len(book));off,j,expected=source_scan(W,q,fs,ss)
 accepted=np.flatnonzero(out[:,0]==1);assert len(accepted)==len(book);assert np.array_equal(f[accepted],book[:,0]);assert np.array_equal(s[accepted],book[:,2]);ids=np.repeat(accepted,2);di={(int(ids[k]),int(ss[k]),int(j[ii])):expected[ii] for k in range(len(fs)) for ii in range(off[k],off[k+1])};seen={};m=np.empty(7,'i8');x=np.empty(58,'f4');pr=np.empty(8,'f4');count=B('hg_e07_count',[P])(h);read=B('hg_e07_frame',[P,I,L,P,P,P]);rej=0
 for k in range(count):
  assert read(h,k,n-1,ptr(m),ptr(x),ptr(pr));key=(int(m[2]),int(m[3]),int(m[0]));assert key in di and key not in seen;np.testing.assert_array_equal(x,di[key]);assert m[4]==1 and m[5]==1;np.testing.assert_array_equal(pr,[0,0,1,0,0,0,1,0]);assert not read(h,k,int(m[0])-1,ptr(m),ptr(x),ptr(pr));rej+=1;seen[key]=bool(m[6]);
 assert set(di)==set(seen),(len(di),len(seen),len(set(di)-set(seen)))
 read_lane=B('hg_e07_lane',[P,I,I,I,I,I,I,I,L,P,P,P,P]);meta=np.empty(27,'i8');y=np.empty(6,'f4');edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');endpoints=np.zeros(3,'i8');labels=0;lane_records=0
 lm=np.empty(14,'i8');hh=np.empty(300,'f8');pp=np.empty(24,'f8');rr=np.empty(134,'f4');id_index={int(i):k for k,i in enumerate(accepted)}
 def cash_at(f,j,s):return int(q['b'][f]-q['a'][j]-2 if s else q['b'][j]-q['a'][f]-2)
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[v for v in range(3) if v!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(lane_count(h,r,rs,t,ts)):
      args=(h,r,rs,t,ts,k)
      if not lane_read(*args,n-1,ptr(lm),ptr(hh),ptr(pp),ptr(rr)):continue
      got=0
      for ep in range(1 if t<0 else 2):
       b,sd=(r,rs) if ep==0 else (t,ts);ii=id_index[int(lm[0])];br=book[ii];z=loss[ii] if b==2 else br;ex=int(br[6] if b==0 else z[19+sd]);ready=int(br[6] if b==0 else z[10]);net=int(br[8] if b==0 else z[17+sd]);ks=2*ii+sd
       expect=[] if b==0 and sd!=br[2] or b!=0 and not z[22] or ready>=n-1 or ex<0 else [int(j[a]) for a in range(off[ks],off[ks+1]) if j[a]<ex and (b!=0 or seen[int(lm[0]),sd,int(j[a])])]
       for a,ord0 in enumerate(expect):
        assert read_lane(*args,ep,a,n-1,ptr(meta),ptr(x),ptr(pr),ptr(y)),(r,rs,t,ts,k,ep,a)
        np.testing.assert_array_equal(meta[7:21],lm);assert tuple(meta[21:26])==(b,sd,ex,ready,net);assert meta[0]==ord0;np.testing.assert_array_equal(x,di[int(lm[0]),sd,ord0]);assert not read_lane(*args,ep,a,int(max(lm[5],lm[10])),ptr(meta),ptr(x),ptr(pr),ptr(y));rej+=1;got+=1;endpoints[b]+=1
        if b==0:
         rec=out[int(lm[0])];valid=bool(rec[14]==1 and rec[6]==0 and rec[7]==0 and ord0+1<=ex and q['t'][ord0]<rec[3] and q['t'][ord0+1]-q['t'][ord0]<=2000 and q['t'][ord0+1]-q['t'][br[0]]<30000);assert bool(meta[26])==valid
         if valid:
          f1=int(br[0]);now=cash_at(f1,ord0+1,sd)/100.;end=net/100.;cur=cash_at(f1,ord0,sd);vv=np.array([cash_at(f1,a1,sd) for a1 in range(ord0+1,ex+1)]);pos=np.flatnonzero(vv>0);tail=max(0,cur-vv.min())*.01;recovery=30. if not len(pos) else (q['t'][ord0+1+pos[0]]-q['t'][ord0])*.001;np.testing.assert_allclose(y,[now-end,min(now,0)-min(end,0),end>0,end,tail,recovery],atol=2e-6,rtol=2e-6);labels+=1
        else:assert meta[26]==0 and np.isnan(y).all()
       assert not read_lane(*args,ep,len(expect),n-1,ptr(meta),ptr(x),ptr(pr),ptr(y))
      if got:
       lane_records+=1
       if t<0:own[r,rs]+=got
       else:edges[t,r]+=got
 assert np.all(endpoints>0) and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r)
 return dict(status='PASS_E07_SOURCE_AND_MATURED_BOOK_ENDPOINTS',source_rows=count,actual_observed_rows=sum(seen.values()),geometry_state_comparisons=count*58,endpoint_coordinate_comparisons=int(endpoints.sum())*58,endpoint_counts=endpoints.tolist(),own=own.tolist(),peers=edges.tolist(),lane_records=lane_records,actual_label_rows=labels,actual_target_comparisons=labels*6,premature_rejections=rej,scope='January REAL original fallback; E07 evidence and native Actual continuation labels only, no E07 own-policy intervention history or authority')
