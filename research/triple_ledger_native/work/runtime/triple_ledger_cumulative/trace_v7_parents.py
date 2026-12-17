"""Read received V6/V7 inputs without enabling fitting or changing native execution."""
from pathlib import Path
p=Path(__file__).resolve().parent/'run_native.py';s=p.read_text();a=s.index(' nb=book_count(h);');b=s.index('\nfinally:',a)
s=s[:a]+'''
 pcount=B('hg_aovl_r2_probe_count',[P]);pread=B('hg_aovl_r2_probe_read',[P,I,L,P,P,P,P]);r6=B('hg_aovl_v6_probe',[P,I,L,P]);r7=B('hg_aovl_v7_probe',[P,I,L,P]);rf6=B('hg_aovl_v6_final_probe',[P,I,L,P]);rf7=B('hg_aovl_v7_final_probe',[P,I,L,P]);pm=np.empty(4,'i8');px=np.empty(234,'f4');py=np.empty(24,'f4');pmeta=np.empty(2,'i4');z6=np.empty(524,'f8');z7=np.empty(410,'f8');f6=np.empty(64,'f4');f7=np.empty(96,'f4');result={}
 for k in range(pcount(h)):
  assert pread(h,k,n-1,ptr(pm),ptr(px),ptr(py),ptr(pmeta));d,f=map(int,pm[:2])
  if f!=d+1 or f<1 or f in result:continue
  assert r6(h,k,n-1,ptr(z6)) and r7(h,k,n-1,ptr(z7)) and rf6(h,k,n-1,ptr(f6)) and rf7(h,k,n-1,ptr(f7));result[f]=(z6.copy(),z7.copy(),f6.copy(),f7.copy())
 f=np.array(sorted(result),'i4');z=[result[k] for k in f];np.savez_compressed(W/'v7_parent_trace.npz',f=f,v6=np.stack([x[0] for x in z]),v7=np.stack([x[1] for x in z]),final6=np.stack([x[2] for x in z]),final7=np.stack([x[3] for x in z]));print('TRACE',len(f),'control exact',flush=True)
'''+s[b:];exec(compile(s,str(p),'exec'))
