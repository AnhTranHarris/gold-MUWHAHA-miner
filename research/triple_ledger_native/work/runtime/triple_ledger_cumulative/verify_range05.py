import numpy as np

def verify(g,l):
 globals().update(g);globals().update(l)
 assert not binding.errors,binding.errors
 assert B('hg_range05_full_count',[P])(h)==len(f64)
 read=B('hg_range05_full_read',[P,I,L,P,P,P]);peer=B('hg_range05_full_recipient',[P,I,I,I,I,I,L,P,P,P]);teach=B('hg_range05_full_targets',[P,I,L,P,P,P]);meta=np.zeros(21,'i8');x=np.zeros(1051,'f4');v=np.zeros(57,'f8');y=np.zeros(90,'i4');k=np.zeros(90,'u1');req=np.zeros(30,'i4');rows={};edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');counts=0;reject=0;mature=0;unmatched=0
 for i,fi in enumerate(f64):
  assert read(h,i,n-1,ptr(meta),ptr(x),ptr(v));assert meta[0]==fi-1 and meta[1]==fi and meta[3]==pop64[i] and meta[5]==s64[i];rows[int(fi)]=(meta[:7].copy(),x.copy(),v.copy());assert not read(h,i,int(fi)-2,ptr(meta),ptr(x),ptr(v));reject+=1
  if teach(h,i,n-1,ptr(y),ptr(k),ptr(req)):
   a,b,c=binding.source.targets(q,int(fi));assert np.array_equal(y,a.ravel()) and np.array_equal(k,b.ravel()) and np.array_equal(req,c.ravel());mat=int(np.searchsorted(q['t'],q['t'][fi]+32000,'right'));assert not teach(h,i,mat,ptr(y),ptr(k),ptr(req));mature+=1;reject+=1
 lm=np.zeros(14,'i8');hist=np.zeros(300,'f8');paths=np.zeros(24,'f8');r1=np.zeros(134,'f4')
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[j for j in range(3) if j!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lane_count(h,r,rs,t,ts)):
      args=(h,r,rs,t,ts,i)
      if not lane_read(*args,n-1,ptr(lm),ptr(hist),ptr(paths),ptr(r1)):continue
      f1=int(lm[1]);got=peer(*args,n-1,ptr(meta),ptr(x),ptr(v))
      if f1 not in rows:assert not got;unmatched+=1;continue
      assert got and np.array_equal(meta[7:],lm);a,b,c=rows[f1];assert np.array_equal(meta[:7],a) and np.array_equal(x,b) and np.array_equal(v,c);counts+=1108;assert not peer(*args,int(max(lm[5],lm[10])),ptr(meta),ptr(x),ptr(v));reject+=1
      if t<0:own[r,rs]+=1
      else:edges[t,r]+=1
 assert (own>0).all() and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r)
 return dict(status='PASS_RECIPIENT',source_records=len(rows),matured=mature,independent_source_records=len(set(rows)-set(f0)),own=own.tolist(),edges=edges.tolist(),coordinate_checks=counts,rejections=reject,unmatched_native_lanes=unmatched,frames=binding.frames,scope='Archived R64 source clock, source-matched records only in native reciprocal lanes, no fitting or authority, isolated source-only records not relabeled as actual positions. January fixture cannot certify later-month model nominations.')
